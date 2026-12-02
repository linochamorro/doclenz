/**
 * IMP-T03 — Biblioteca de comprobantes SUNAT. Sin selector de perfil en la
 * subida (la clasificación es automática), filtro rápido por tipo, tabla
 * orientada a boletas/facturas con badge, serie-número, emisor+RUC, fecha,
 * moneda+total y borrado conforme a RBAC. Avisos i18n explícitos para los
 * códigos de rechazo `NOT_A_RECEIPT`, `UNREADABLE_RECEIPT` y
 * `UNSUPPORTED_MEDIA_TYPE`.
 */

import { useRef, useState } from "react";
import { flushSync } from "react-dom";
import { useNavigate } from "react-router-dom";

import { ApiError, ProgressEvent, storeUnreadableFile } from "../../shared/api/client";
import {
  useDocuments,
  useExportReceiptsXlsx,
  useImportBatchSequential,
  useImportFolder,
  useProfiles,
  useQuota,
  useUploadDocument,
} from "../../shared/api/hooks";
import type { BatchProgress, ImportFolderRequest } from "../../shared/api/v1-planned-types";
import { canDeleteDocument, canImportFolder } from "../../shared/domain/rbac";
import { useI18n } from "../../shared/i18n/I18nProvider";
import type { TranslationKey } from "../../shared/i18n/dictionaries";
import { useAuth } from "../auth/AuthProvider";
import { formatMoney, normalizeReceipt, uploadErrorKey } from "../receipts/receiptModel";
import { DropZone } from "./components/DropZone";
import { importRequestErrorKey } from "./importFolder";
import {
  ImportFolderDialog,
  type ImportFolderState,
} from "./components/ImportFolderDialog";
import { QuotaBar } from "./components/QuotaBar";
import { ReceiptDeleteButton } from "./components/ReceiptDeleteButton";

const DEFAULT_QUOTA_MB = 512;
const PAGE_SIZE = 10;
const FILTERS = ["all", "boleta", "factura"] as const;
type ReceiptFilter = (typeof FILTERS)[number];

interface LibraryDocument {
  id: string;
  title: string;
  profile_id: string;
  document_date: string | null;
  status: string;
  uploaded_by: string;
  receipt?: unknown;
}

const IMPORT_REVIEW_STORAGE_KEY = "doclenz.importReviewBatch";

export function LibraryView() {
  const { t } = useI18n();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [page, setPage] = useState(1);
  const [filter, setFilter] = useState<ReceiptFilter>("all");
  const [errorKey, setErrorKey] = useState<TranslationKey | null>(null);
  const [importOpen, setImportOpen] = useState(false);
  const [importState, setImportState] = useState<ImportFolderState>({ kind: "idle" });
  const [exportState, setExportState] = useState<
    { kind: "idle" } | { kind: "success"; filename: string } | { kind: "error" }
  >({ kind: "idle" });
  const [uploadProgress, setUploadProgress] = useState<{
    percent: number;
    phase: "uploading" | "processing";
  } | null>(null);
  // `CA-02`: último progreso emitido por el hook secuencial; permite fijar el
  // 100 % antes de navegar a `/import-review`.
  const lastBatchProgressRef = useRef<BatchProgress | null>(null);
  /** Lectura indirecta: evita que TS estreche el ref a `null` tras reiniciarlo. */
  const readLastBatchProgress = (): BatchProgress | null => lastBatchProgressRef.current;

  const documentsQuery = useDocuments({
    page,
    page_size: PAGE_SIZE,
    // IMP5-T03 (`M07`): el tipo se filtra en el servidor (`profile_id`) para
    // no limitar el filtro a los 10 documentos de la página actual.
    profile_id: filter === "all" ? null : filter,
  });
  // `A07`: la cuota real es legible por `admin` y `user`; nunca se consulta
  // `settings/system` desde aquí (esa ruta es solo para administradores).
  const quotaQuery = useQuota();
  const profilesQuery = useProfiles();
  const upload = useUploadDocument();
  const importFolder = useImportFolder();
  const importBatch = useImportBatchSequential();
  const exportReceipts = useExportReceiptsXlsx();
  const importAllowed = canImportFolder(user);

  const quota = quotaQuery.data;
  const quotaMb = quota && quota.quota_mb > 0 ? quota.quota_mb : DEFAULT_QUOTA_MB;
  const usedMb = quota ? quota.used_mb : 0;
  const blocked = quota?.blocked ?? false;

  const profiles = profilesQuery.data?.items ?? [];
  // El perfil ya no se elige al subir: el catálogo fijo (boleta/factura) solo
  // aporta el valor por defecto del diálogo de importación por lote (RF-02b).
  const selectedProfile = profiles[0]?.id ?? "";
  const documents = (documentsQuery.data?.items ?? []) as LibraryDocument[];
  const total = documentsQuery.data?.total ?? 0;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  function handleFile(file: File) {
    setErrorKey(null);
    setUploadProgress({ percent: 0, phase: "uploading" });
    // `profile_id` es un campo legacy que el backend acepta pero ignora: la
    // clasificación boleta/factura es automática. Se envía un centinela corto
    // para que el hook actual siga construyendo un FormData válido. El
    // documento se sube como borrador (`review_status: "draft"`).
    void upload
      .mutateAsync({
        file,
        profile_id: "auto",
        title: file.name,
        onProgress: (event: ProgressEvent) =>
          setUploadProgress({ percent: event.percent, phase: event.phase }),
      } as unknown as Parameters<typeof upload.mutateAsync>[0])
      .then((detail) => {
        setUploadProgress(null);
        // 201: navegar inmediatamente al visor de revisión del documento,
        // sin mostrarlo antes en la tabla de Biblioteca.
        void navigate(`/documents/${encodeURIComponent(detail.id)}`);
      })
      .catch((error: unknown) => {
        setUploadProgress(null);
        if (error instanceof ApiError && error.status === 422 && error.code === "UNREADABLE_RECEIPT") {
          // No se guarda en BD: se pasa el `File` en memoria a la vista de
          // revisión de archivo ilegible.
          const key = storeUnreadableFile(file);
          void navigate(`/unreadable-review?file=${encodeURIComponent(key)}`);
          return;
        }
        // `NOT_A_RECEIPT` / `415 UNSUPPORTED_MEDIA_TYPE` y el resto: rechazo
        // claro mantenido (clave i18n estable, nunca `str(exc)`).
        setErrorKey(uploadErrorKey(error));
      });
  }

  function openImport() {
    setImportState({ kind: "idle" });
    setImportOpen(true);
  }

  function closeImport() {
    setImportOpen(false);
    setImportState({ kind: "idle" });
  }

  async function handleImport(payload: { folder_path: string; recursive: boolean }) {
    setImportState({ kind: "loading" });
    try {
      const summary = await importFolder.mutateAsync({
        ...payload,
        profile_id: selectedProfile,
        // IMP5-T03 (`A03`): el lote nace como borrador y no aparece en
        // Inicio/Biblioteca hasta confirmar con «Guardar lote».
        as_draft: true,
      } as ImportFolderRequest);
      // Conserva el resultado del lote en sessionStorage (acotado) para que la
      // página de revisión lo lea incluso si el usuario entra a editar un
      // documento y regresa. Luego navega a /import-review (cierra el modal al
      // cambiar de ruta en la aplicación real).
      sessionStorage.setItem(IMPORT_REVIEW_STORAGE_KEY, JSON.stringify(summary));
      setImportState({ kind: "success", summary });
      navigate("/import-review");
    } catch (error) {
      // IMP5-T03 (`D08`): cada código del backend tiene su mensaje ES/EN; el
      // genérico de red queda solo para fallos sin código.
      setImportState({ kind: "error", messageKey: importRequestErrorKey(error) });
    }
  }

  /**
   * `CA-02`: importa la selección (archivos sueltos o carpeta) **de uno en
   * uno** con `useImportBatchSequential`, que aplica `selectBatchFiles` antes
   * de cada `multipart/form-data` y emite progreso real archivo por archivo.
   */
  async function handleImportBatch(payload: { files: File[]; recursive: boolean }) {
    lastBatchProgressRef.current = null;
    setImportState({ kind: "loading" });
    try {
      const summary = await importBatch.mutateAsync({
        files: payload.files,
        recursive: payload.recursive,
        onProgress: (progress) => {
          lastBatchProgressRef.current = progress;
          setImportState({ kind: "loading", progress });
        },
      });
      const last = readLastBatchProgress();
      if (last) {
        // `CA-02` (IMP7-T03 Loop 1): el hook emite el tick `processed: total`
        // y `mutateAsync` resuelve en la misma microtarea, así que React agrupa
        // ese estado con `success` + `navigate` y el modal se desmonta sin
        // pintar nunca el 100 %. `flushSync` commitea el estado final de forma
        // síncrona (fuera de render/efectos: continuación async del handler) y
        // el siguiente frame lo pinta antes de abandonar la ruta.
        flushSync(() => {
          setImportState({
            kind: "loading",
            progress: { ...last, processed: last.total, currentName: "" },
          });
        });
        await new Promise<void>((resolve) => {
          if (typeof requestAnimationFrame === "function") {
            requestAnimationFrame(() => resolve());
          } else {
            resolve();
          }
        });
      }
      sessionStorage.setItem(IMPORT_REVIEW_STORAGE_KEY, JSON.stringify(summary));
      setImportState({ kind: "success", summary });
      navigate("/import-review");
    } catch (error) {
      setImportState({ kind: "error", messageKey: importRequestErrorKey(error) });
    }
  }

  /** `CA-05`: descarga el libro Excel con el filtro de tipo vigente. */
  async function handleExport() {
    setExportState({ kind: "idle" });
    try {
      const result = await exportReceipts.mutateAsync({
        receipt_type: filter === "all" ? null : filter,
      });
      setExportState({ kind: "success", filename: result.filename });
    } catch {
      setExportState({ kind: "error" });
    }
  }

  if (documentsQuery.isPending) {
    return (
      <section className="view">
        <p className="state-loading" role="status">
          {t("common.loading")}
        </p>
      </section>
    );
  }

  if (documentsQuery.isError) {
    return (
      <section className="view">
        <div className="empty-state" role="alert">
          <h2>{t("state.error.title")}</h2>
          <p>{t("state.error.description")}</p>
        </div>
      </section>
    );
  }

  const rows = documents.map((document) => {
    const receipt = normalizeReceipt(document);
    const inferred = document.profile_id === "boleta" ? "boleta" : "factura";
    return { document, receipt, type: (receipt?.receipt_type ?? inferred) as ReceiptFilter };
  });

  return (
    <section className="view">
      <header className="view-header library-header">
        <div>
          <h1>{t("view.library.title")}</h1>
          <p className="view-subtitle">{t("view.library.subtitle")}</p>
        </div>
        <div className="library-actions">
          {importAllowed ? (
            <button type="button" className="button-secondary" onClick={openImport}>
              {t("library.importFolder.action")}
            </button>
          ) : null}
          <button
            type="button"
            className="button-secondary"
            disabled={exportReceipts.isPending}
            aria-busy={exportReceipts.isPending}
            onClick={() => {
              void handleExport();
            }}
          >
            {exportReceipts.isPending ? t("export.downloading") : t("export.action")}
          </button>
        </div>
      </header>

      {exportState.kind === "error" ? (
        <p className="form-error" role="alert">
          {t("export.error")}
        </p>
      ) : null}
      {exportState.kind === "success" ? (
        <p className="form-success" role="status">
          {t("export.success", { filename: exportState.filename })}
        </p>
      ) : null}

      <div className="library-grid">
        <QuotaBar usedMb={usedMb} quotaMb={quotaMb} />
        <div className="panel upload-panel">
          <DropZone
            usedMb={usedMb}
            quotaMb={quotaMb}
            disabled={upload.isPending}
            progress={uploadProgress}
            onFile={handleFile}
          />
          {uploadProgress ? (
            <p className="state-loading" role="status">
              {uploadProgress.phase === "processing"
                ? t("library.upload.processing")
                : `${uploadProgress.percent} %`}
            </p>
          ) : null}
          {errorKey ? (
            <p className="form-error" role="alert">
              {t(errorKey)}
            </p>
          ) : null}
          {blocked ? (
            <p className="notice" role="note">
              {t("quota.blocked")}
            </p>
          ) : null}
        </div>
      </div>

      <div className="library-toolbar">
        <span className="counter">{t("library.filter.title")}</span>
        <div className="segmented" role="group" aria-label={t("library.filter.title")}>
          {FILTERS.map((value) => (
            <button
              key={value}
              type="button"
              aria-pressed={filter === value}
              className={filter === value ? "segmented-active" : undefined}
              onClick={() => {
                // IMP5-T03 (`M07`): al cambiar el filtro se vuelve a la
                // página 1 para no consultar una página fuera del rango.
                setFilter(value);
                setPage(1);
              }}
            >
              {t(value === "all" ? "library.filter.all" : `library.filter.${value}` as TranslationKey)}
            </button>
          ))}
        </div>
      </div>

      {total === 0 && filter === "all" ? (
        <div className="empty-state" role="status">
          <h2>{t("library.empty.title")}</h2>
          <p>{t("library.empty.description")}</p>
        </div>
      ) : rows.length === 0 ? (
        // IMP5-T03 (`M07`): hay datos (u otra página/filtro) pero esta
        // consulta no devuelve filas: «Sin resultados», nunca «Todavía no hay
        // documentos».
        <div className="empty-state" role="status">
          <h2>{t("state.empty.title")}</h2>
          <p>{t("state.empty.description")}</p>
        </div>
      ) : (
        <div className="table-scroll">
          <table className="data-table receipt-table">
            <thead>
              <tr>
                <th scope="col">{t("library.table.receiptType")}</th>
                <th scope="col">{t("library.table.number")}</th>
                <th scope="col">{t("library.table.issuer")}</th>
                <th scope="col">{t("library.table.date")}</th>
                <th scope="col">{t("library.table.total")}</th>
                <th scope="col">{t("common.actions")}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map(({ document, receipt, type }) => {
                const number = receipt?.receipt_number || document.title;
                const issuer = receipt?.issuer_name || "—";
                const ruc = receipt?.issuer_ruc || "";
                const date = receipt?.issue_date || document.document_date || "—";
                const money = `${receipt?.currency || "PEN"} ${formatMoney(receipt?.total_amount)}`;
                return (
                  <tr key={document.id}>
                    <td>
                      <span className="receipt-badge">{t(`receipt.type.${type}` as TranslationKey)}</span>
                    </td>
                    <td>
                      <a href={`/documents/${encodeURIComponent(document.id)}`}>{number}</a>
                    </td>
                    <td>
                      {issuer}
                      {ruc ? <span className="cell-secondary">{ruc}</span> : null}
                    </td>
                    <td>{date}</td>
                    <td>{money}</td>
                    <td className="table-actions">
                      {canDeleteDocument(user, document) ? (
                        <ReceiptDeleteButton documentId={document.id} title={number} />
                      ) : null}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      {total > PAGE_SIZE ? (
        <nav className="pagination" aria-label={t("library.pagination.label")}>
          <button
            type="button"
            disabled={page <= 1}
            onClick={() => setPage((current) => Math.max(1, current - 1))}
          >
            {t("library.pagination.prev")}
          </button>
          <span>
            {page} / {totalPages}
          </span>
          <button
            type="button"
            disabled={page >= totalPages}
            onClick={() => setPage((current) => Math.min(totalPages, current + 1))}
          >
            {t("library.pagination.next")}
          </button>
        </nav>
      ) : null}

      {importOpen ? (
        <ImportFolderDialog
          state={importState}
          onImport={(payload) => void handleImport(payload)}
          onImportBatch={(payload) => void handleImportBatch(payload)}
          onClose={closeImport}
        />
      ) : null}
    </section>
  );
}
