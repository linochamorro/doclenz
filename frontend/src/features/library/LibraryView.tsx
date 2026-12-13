/**
 * IMP-T03 — Biblioteca de comprobantes SUNAT. Sin selector de perfil en la
 * subida (la clasificación es automática), filtro rápido por tipo, tabla
 * orientada a boletas/facturas con badge, serie-número, emisor+RUC, fecha,
 * moneda+total y borrado conforme a RBAC. `IMP11-T01`: columna `Fecha de
 * carga` separada de la fecha de emisión. Avisos i18n explícitos para los
 * códigos de rechazo `NOT_A_RECEIPT`, `UNREADABLE_RECEIPT` y
 * `UNSUPPORTED_MEDIA_TYPE`.
 */

import { useEffect, useLayoutEffect, useRef, useState } from "react";

import {
  useDocuments,
  useExportReceiptsXlsx,
  useQuota,
} from "../../shared/api/hooks";
import type { BulkDeleteResponse } from "../../shared/api/v1-planned-types";
import { canDeleteDocument, canImportFolder } from "../../shared/domain/rbac";
import { useI18n } from "../../shared/i18n/I18nProvider";
import type { TranslationKey } from "../../shared/i18n/dictionaries";
import { BackButton } from "../../shared/ui/BackButton";
import { SelectionBar } from "../../shared/ui/SelectionBar";
import { formatUploadedAt } from "../../shared/ui/timestamp";
import { formatDateDMY } from "../../shared/ui/dates";
import { ViewSizeSelector, type ViewSizeValue } from "../../shared/ui/ViewSizeSelector";
import { useAuth } from "../auth/AuthProvider";
import { BulkDeleteDialog } from "../receipts/components/BulkDeleteDialog";
import { formatMoney, normalizeReceipt } from "../receipts/receiptModel";
import { DropZone } from "./components/DropZone";
import { ImportFolderDialog } from "./components/ImportFolderDialog";
import { useFolderImportWorkflow } from "./importWorkflow";
import { useReceiptUpload } from "./uploadWorkflow";
import { QuotaBar } from "./components/QuotaBar";
import { ReceiptDeleteButton } from "./components/ReceiptDeleteButton";

const DEFAULT_QUOTA_MB = 512;
const PAGE_SIZE = 10;
/** `IMP17-T02` (`CA-06`): «Todos» pide la vista completa (tope seguro del API). */
const ALL_PAGE_SIZE = 1000;
const VIEW_SIZES = [10, 25, 50] as const;
const FILTERS = ["all", "boleta", "factura"] as const;
type ReceiptFilter = (typeof FILTERS)[number];

interface LibraryDocument {
  id: string;
  title: string;
  profile_id: string;
  document_date: string | null;
  status: string;
  uploaded_by: string;
  /** `IMP11-T01` (`CA-03`): fecha/hora de carga expuesta por el resumen. */
  created_at?: string | null;
  receipt?: unknown;
}

export function LibraryView() {
  const { t } = useI18n();
  const { user } = useAuth();
  const [page, setPage] = useState(1);
  // `IMP18-T02` Loop 1 (`M01`): último total confirmado por el servidor. Se
  // actualiza antes de pintar para calcular `currentPage` sin consultar una
  // página fuera de rango cuando el total baja tras un borrado.
  const [knownTotal, setKnownTotal] = useState(0);
  // `IMP17-T02` (`CA-06`): 10/25/50/Todos; por defecto 10.
  const [viewSize, setViewSize] = useState<ViewSizeValue>(PAGE_SIZE);
  const pageSize = viewSize === "all" ? ALL_PAGE_SIZE : viewSize;
  const allView = viewSize === "all";
  const totalPages = Math.max(1, Math.ceil(knownTotal / pageSize));
  const currentPage = Math.min(page, totalPages);
  const [filter, setFilter] = useState<ReceiptFilter>("all");
  const [exportState, setExportState] = useState<
    { kind: "idle" } | { kind: "success"; filename: string } | { kind: "error" }
  >({ kind: "idle" });
  // `CA-04`: distingue la descarga global de la del subconjunto marcado.
  const [exporting, setExporting] = useState<null | "all" | "selected">(null);
  // IMP10-T02 (`CA-05`): selección múltiple acotada a las filas visibles y
  // eliminables; nunca se conserva una selección de otra página/filtro.
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [bulkNotice, setBulkNotice] = useState<{
    deleted: number;
    forbidden: number;
    notFound: number;
  } | null>(null);
  const selectAllRef = useRef<HTMLInputElement>(null);

  const documentsQuery = useDocuments({
    // `IMP18-T02` Loop 1 (`M01`): nunca se consulta una página fuera de rango.
    // Si el total baja tras borrar, `currentPage` acota la consulta a la última
    // página válida en el mismo render.
    page: currentPage,
    page_size: pageSize,
    // IMP5-T03 (`M07`): el tipo se filtra en el servidor (`profile_id`) para
    // no limitar el filtro a los 10 documentos de la página actual.
    profile_id: filter === "all" ? null : filter,
  });
  // `A07`: la cuota real es legible por `admin` y `user`; nunca se consulta
  // `settings/system` desde aquí (esa ruta es solo para administradores).
  const quotaQuery = useQuota();
  const exportReceipts = useExportReceiptsXlsx();
  // `IMP8-T01`: flujos compartidos con Inicio; la vista solo consume su API.
  const uploadWorkflow = useReceiptUpload();
  const folderImport = useFolderImportWorkflow();
  const importAllowed = canImportFolder(user);

  const quota = quotaQuery.data;
  const quotaMb = quota && quota.quota_mb > 0 ? quota.quota_mb : DEFAULT_QUOTA_MB;
  const usedMb = quota ? quota.used_mb : 0;
  const blocked = quota?.blocked ?? false;
  // `CA-04`: la descarga global y la del subconjunto comparten la misma
  // mutación; se deshabilitan mientras cualquiera esté en curso.
  const exportBusy = exporting !== null || exportReceipts.isPending;
  const exportingAll = exporting === "all" || (exporting === null && exportReceipts.isPending);

  const documents = (documentsQuery.data?.items ?? []) as LibraryDocument[];
  const total = documentsQuery.data?.total ?? knownTotal;
  // Filas seleccionables de la vista actual: solo las que el RBAC permite
  // eliminar. El checkbox ajeno queda deshabilitado y nunca entra al payload.
  const deletableIds = documents
    .filter((document) => canDeleteDocument(user, document))
    .map((document) => document.id);
  const deletableKey = deletableIds.join("|");
  const selectedCount = selectedIds.length;
  const allSelected = deletableIds.length > 0 && selectedCount === deletableIds.length;
  const someSelected = selectedCount > 0 && !allSelected;

  /**
   * `IMP18-T02` Loop 1 (`M01`): el total del servidor se aplica antes del
   * pintado para que `currentPage` se acote en el mismo commit. Sin bucle: solo
   * actualiza cuando el total cambia de forma real.
   */
  useLayoutEffect(() => {
    const nextTotal = documentsQuery.data?.total;
    if (nextTotal !== undefined && nextTotal !== knownTotal) {
      setKnownTotal(nextTotal);
    }
  }, [documentsQuery.data, knownTotal]);

  // `M01`: sincroniza el estado `page` con la última página válida. Si ya está
  // dentro de rango devuelve el mismo valor y no provoca un render extra.
  useEffect(() => {
    setPage((current) => (current > totalPages ? totalPages : current));
  }, [totalPages]);

  // Poda defensiva: si la consulta cambia (borrado, filtro o página), ninguna
  // selección puede apuntar a una fila que ya no está visible.
  useEffect(() => {
    const allowed = new Set(deletableKey === "" ? [] : deletableKey.split("|"));
    setSelectedIds((previous) => {
      const next = previous.filter((id) => allowed.has(id));
      return next.length === previous.length ? previous : next;
    });
  }, [deletableKey]);

  useEffect(() => {
    if (selectAllRef.current) {
      selectAllRef.current.indeterminate = someSelected;
    }
  }, [someSelected]);

  function clearSelection() {
    setSelectedIds([]);
    setConfirmOpen(false);
  }

  /**
   * `IMP17-T02` (`CA-06`): cambiar el tamaño de vista reinicia página y
   * selección para no actuar sobre filas que dejan de estar visibles.
   */
  function changeViewSize(next: ViewSizeValue) {
    clearSelection();
    setPage(1);
    setViewSize(next);
  }

  function toggleRow(id: string) {
    setSelectedIds((previous) =>
      previous.includes(id) ? previous.filter((value) => value !== id) : [...previous, id],
    );
  }

  function handleBulkDeleted(summary: BulkDeleteResponse) {
    setConfirmOpen(false);
    setSelectedIds([]);
    setBulkNotice({
      deleted: summary.deleted_ids.length,
      forbidden: summary.forbidden_ids.length,
      notFound: summary.not_found_ids.length,
    });
  }

  /** `CA-05`: descarga el libro Excel con el filtro de tipo vigente. */
  async function handleExport() {
    setExportState({ kind: "idle" });
    setExporting("all");
    try {
      const result = await exportReceipts.mutateAsync({
        receipt_type: filter === "all" ? null : filter,
      });
      setExportState({ kind: "success", filename: result.filename });
    } catch {
      setExportState({ kind: "error" });
    } finally {
      setExporting(null);
    }
  }

  /**
   * `CA-04` (`IMP12-T02`): exporta solo los comprobantes marcados. La selección
   * de la Biblioteca solo admite filas confirmadas y propias (RBAC).
   */
  async function handleExportSelected() {
    if (selectedIds.length === 0) {
      return;
    }
    setExportState({ kind: "idle" });
    setExporting("selected");
    try {
      const result = await exportReceipts.mutateAsync({ document_ids: selectedIds });
      setExportState({ kind: "success", filename: result.filename });
    } catch {
      setExportState({ kind: "error" });
    } finally {
      setExporting(null);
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

  /**
   * `IMP18-T02` (`CA-04`): el total filtrado viene del servidor y `documents`
   * es la página vigente. Si todo cabe en la vista se muestra el total; si hay
   * paginación se muestran las filas visibles y el total. Cambia al filtrar,
   * al cambiar el tamaño de vista, al borrar y al refrescar.
   */
  const visibleCount = documents.length;
  const allFilteredVisible = total <= pageSize;
  const counterText = allFilteredVisible
    ? t(total === 1 ? "library.counter.one" : "library.counter.all", { total })
    : t("library.counter.paged", { shown: visibleCount, total });

  return (
    <section className="view">
      <header className="view-header library-header">
        <div>
          <BackButton fallback="/" testId="library-back" />
          <h1>{t("view.library.title")}</h1>
          <p className="view-subtitle">{t("view.library.subtitle")}</p>
        </div>
        <div className="library-actions">
          {importAllowed ? (
            <button type="button" className="button-secondary" onClick={folderImport.openImport}>
              {t("library.importFolder.action")}
            </button>
          ) : null}
          <button
            type="button"
            className="button-secondary"
            disabled={exportBusy}
            aria-busy={exportingAll}
            onClick={() => {
              void handleExport();
            }}
          >
            {exportingAll ? t("export.downloading") : t("export.action")}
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
      {bulkNotice ? (
        <div className="selection-notice" role="status" data-testid="selection-notice">
          <p>{t("selection.deleted", { count: bulkNotice.deleted })}</p>
          {bulkNotice.forbidden > 0 ? (
            <p>{t("selection.forbiddenNotice", { count: bulkNotice.forbidden })}</p>
          ) : null}
          {bulkNotice.notFound > 0 ? (
            <p>{t("selection.notFoundNotice", { count: bulkNotice.notFound })}</p>
          ) : null}
        </div>
      ) : null}

      <div className="library-grid">
        <QuotaBar usedMb={usedMb} quotaMb={quotaMb} />
        <div className="panel upload-panel">
          <DropZone
            usedMb={usedMb}
            quotaMb={quotaMb}
            disabled={uploadWorkflow.progress !== null}
            progress={uploadWorkflow.progress}
            onFile={(file) => {
              void uploadWorkflow.upload(file);
            }}
          />
          {uploadWorkflow.errorKey ? (
            <p className="form-error" role="alert">
              {t(uploadWorkflow.errorKey)}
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
        <div className="library-toolbar-summary">
          <span className="counter">{t("library.filter.title")}</span>
          <span
            className="library-counter"
            data-testid="library-counter"
            aria-live="polite"
            aria-atomic="true"
          >
            {counterText}
          </span>
        </div>
        <div className="library-toolbar-controls">
          <ViewSizeSelector
            id="library-view-size"
            label={t("library.viewSize.label")}
            sizes={VIEW_SIZES}
            value={viewSize}
            onChange={changeViewSize}
            testId="library-view-size"
          />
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
                  // IMP10-T02 (`CA-05`): nunca actuar sobre filas no visibles.
                  clearSelection();
                }}
              >
                {t(value === "all" ? "library.filter.all" : `library.filter.${value}` as TranslationKey)}
              </button>
            ))}
          </div>
        </div>
      </div>

      {selectedCount > 0 ? (
        <SelectionBar testId="selection-bar" countTestId="selection-count" count={selectedCount}>
          <button
            type="button"
            className="button-secondary"
            data-testid="selection-export"
            disabled={exportBusy}
            aria-busy={exporting === "selected"}
            onClick={() => {
              void handleExportSelected();
            }}
          >
            {exporting === "selected"
              ? t("export.selectedDownloading")
              : t("export.selectedAction")}
          </button>
          <button
            type="button"
            className="button-danger"
            data-testid="selection-delete"
            onClick={() => setConfirmOpen(true)}
          >
            {t("selection.deleteSelected")}
          </button>
          <button
            type="button"
            className="button-secondary"
            data-testid="selection-clear"
            onClick={clearSelection}
          >
            {t("selection.clear")}
          </button>
        </SelectionBar>
      ) : null}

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
        <div
          className={allView ? "table-scroll table-scroll-all" : "table-scroll"}
          data-testid="library-table-scroll"
        >
          <table className="data-table receipt-table">
            <thead>
              <tr>
                <th scope="col" className="selection-cell">
                  <input
                    ref={selectAllRef}
                    type="checkbox"
                    data-testid="library-select-all"
                    aria-label={t("selection.selectAll")}
                    checked={allSelected}
                    onChange={(event) => {
                      setSelectedIds(event.target.checked ? deletableIds : []);
                    }}
                  />
                </th>
                <th scope="col">{t("library.table.receiptType")}</th>
                <th scope="col">{t("library.table.number")}</th>
                <th scope="col">{t("library.table.issuer")}</th>
                <th scope="col">{t("library.table.date")}</th>
                <th scope="col">{t("library.table.uploaded")}</th>
                <th scope="col">{t("library.table.total")}</th>
                <th scope="col">{t("common.actions")}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map(({ document, receipt, type }) => {
                const number = receipt?.receipt_number || document.title;
                const issuer = receipt?.issuer_name || "—";
                const ruc = receipt?.issuer_ruc || "";
                const date =
                  formatDateDMY(receipt?.issue_date) ??
                  formatDateDMY(document.document_date) ??
                  "—";
                const uploadedAt = formatUploadedAt(document.created_at) ?? "—";
                const money = `${receipt?.currency || "PEN"} ${formatMoney(receipt?.total_amount)}`;
                const deletable = canDeleteDocument(user, document);
                const selectionLabel = t("selection.row.select", { title: number });
                return (
                  <tr key={document.id}>
                    <td className="selection-cell">
                      <input
                        type="checkbox"
                        data-testid="library-row-select"
                        aria-label={
                          deletable
                            ? selectionLabel
                            : `${selectionLabel} — ${t("selection.noPermission")}`
                        }
                        title={deletable ? undefined : t("selection.noPermission")}
                        disabled={!deletable}
                        checked={selectedIds.includes(document.id)}
                        onChange={() => toggleRow(document.id)}
                      />
                    </td>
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
                    <td className="cell-timestamp">{uploadedAt}</td>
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

      {total > pageSize ? (
        <nav className="pagination" aria-label={t("library.pagination.label")}>
          <button
            type="button"
            disabled={currentPage <= 1}
            onClick={() => {
              clearSelection();
              setPage((current) => Math.max(1, current - 1));
            }}
          >
            {t("library.pagination.prev")}
          </button>
          <span>
            {currentPage} / {totalPages}
          </span>
          <button
            type="button"
            disabled={currentPage >= totalPages}
            onClick={() => {
              clearSelection();
              setPage((current) => Math.min(totalPages, current + 1));
            }}
          >
            {t("library.pagination.next")}
          </button>
        </nav>
      ) : null}

      {confirmOpen && selectedCount > 0 ? (
        <BulkDeleteDialog
          documentIds={selectedIds}
          count={selectedCount}
          confirmTestId="selection-confirm"
          onCancel={() => setConfirmOpen(false)}
          onDeleted={handleBulkDeleted}
        />
      ) : null}

      {folderImport.importOpen ? (
        <ImportFolderDialog
          state={folderImport.importState}
          onImport={(payload) => {
            void folderImport.importManual(payload);
          }}
          onImportBatch={(payload) => {
            void folderImport.importSelection(payload);
          }}
          onClose={folderImport.closeImport}
          onPickNativeFolder={folderImport.pickNativeFolder}
          onPreviewNativeFolder={folderImport.previewNativeFolder}
        />
      ) : null}
    </section>
  );
}
