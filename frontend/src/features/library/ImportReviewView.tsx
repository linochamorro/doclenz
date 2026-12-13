/**
 * Página de revisión post-lote (`/import-review`, RF-02b / CA-05).
 *
 * Diseño CA-07: resumen superior, listado ordenado (primero cargados bien,
 * luego alertas, al final ilegibles/fallidos/omitidos), miniaturas de cada
 * documento, vista abreviada (tipo, número, emisor, fecha, total), acciones
 * «Revisar», «Volver a cargar», «Eliminar» por fila y «Aceptar y guardar todo
 * el lote» arriba y abajo (IMP12-T02 · `CA-03`). Paridad ES/EN, WCAG AA
 * Claro/Oscuro, 0 gradientes.
 *
 * IMP5-T03 (`A04`/`M08`/`B01`/`B06`): «Volver a cargar» sube el archivo nuevo
 * como borrador y sustituye la fila; el documento anterior solo se elimina si
 * la subida tuvo éxito. Los errores de eliminar/guardar son visibles (con
 * rollback de fila) y los `ObjectURL` de las miniaturas se revocan.
 *
 * IMP12-T02 (`CA-03`): «Revisar» sustituye a «Ver completo»; aceptar todo el
 * lote vive en la barra del resumen y en el pie con la misma acción, y
 * «← Volver a Biblioteca» queda remarcado en ambos extremos.
 */

import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import { endpoints } from "../../shared/api/endpoints";
import { ApiError, request, requestBlob } from "../../shared/api/client";
import {
  useCheckDuplicates,
  useConfirmBatch,
  useDeleteDocument,
  useUploadDocument,
  keys,
} from "../../shared/api/hooks";
import { useQueryClient } from "@tanstack/react-query";
import type {
  DocumentDetailResponse,
  DuplicateCheckItem,
  DuplicateMatch,
  ImportFolderSummary,
  ReplacePair,
} from "../../shared/api/v1-planned-types";
import { useI18n } from "../../shared/i18n/I18nProvider";
import type { TranslationKey } from "../../shared/i18n/dictionaries";
import { BackButton } from "../../shared/ui/BackButton";
import { formatDateDMY } from "../../shared/ui/dates";
import { formatMoney, uploadErrorKey } from "../receipts/receiptModel";
import { reasonTranslationKey, warningTranslationKey } from "./importFolder";
import {
  loadImportReviewBatch as loadBatch,
  removeBatchDocuments,
  saveImportReviewBatch as saveBatch,
  type BatchSummaryItem,
} from "./importReviewBatch";

type ReviewRowKind = "ok" | "warnings" | "skipped" | "failed";

interface ReviewRow {
  kind: ReviewRowKind;
  name: string;
  receiptType?: "boleta" | "factura" | null;
  receiptNumber?: string | null;
  issuerName?: string | null;
  issueDate?: string | null;
  totalAmount?: string | null;
  warnings?: string[];
  reason?: string | null;
  documentId?: string | null;
  /** `IMP10-T02` (`CA-02`): el comprobante se editó y guardó desde el visor. */
  edited: boolean;
  accepted: boolean;
  thumbnailUrl: string | null;
  thumbnailError: boolean;
}

/** `CA-03`: decisión explícita del usuario para una fila duplicada. */
type DuplicateDecision = "keep" | "replace";

interface DuplicateState {
  matches: DuplicateMatch[];
  batchDuplicateIds: string[];
  decision: DuplicateDecision | null;
}

type DuplicateMap = Record<string, DuplicateState>;

/** Motivo por el que «Reemplazar anterior» no está disponible en una fila. */
type ReplaceBlockReason = "permission" | "taken" | "batchOnly";

function hasDuplicates(item: DuplicateCheckItem): boolean {
  return (item.matches?.length ?? 0) > 0 || (item.batch_duplicate_ids?.length ?? 0) > 0;
}

/** Confirmado que la fila reemplazaría: el primer match con permiso. */
function replaceTarget(duplicate: DuplicateState): string | null {
  return duplicate.matches.find((match) => match.can_replace)?.document_id ?? null;
}

/**
 * Reconcilia la foto nueva de `check-duplicates` con las decisiones vigentes:
 * una fila que ya no es duplicada deja de bloquear y una decisión «replace»
 * caduca si el match perdió `can_replace`.
 */
function reconcileDuplicates(previous: DuplicateMap, items: DuplicateCheckItem[]): DuplicateMap {
  const next: DuplicateMap = {};
  for (const item of items) {
    if (!hasDuplicates(item)) {
      continue;
    }
    const matches = item.matches ?? [];
    const previousDecision = previous[item.document_id]?.decision ?? null;
    const decision =
      previousDecision === "replace" && !matches.some((match) => match.can_replace)
        ? null
        : previousDecision;
    next[item.document_id] = {
      matches,
      batchDuplicateIds: item.batch_duplicate_ids ?? [],
      decision,
    };
  }
  return next;
}

function isDocumentRow(row: ReviewRow): boolean {
  return (row.kind === "ok" || row.kind === "warnings") && row.documentId != null;
}

const KIND_ORDER: Record<ReviewRowKind, number> = {
  ok: 0,
  warnings: 1,
  skipped: 2,
  failed: 3,
};

function buildRows(data: ImportFolderSummary): ReviewRow[] {
  const rows: ReviewRow[] = [];

  const imported: ReviewRow[] = (data.imported_items ?? []).map((item) => ({
    kind: item.validation_warnings.length === 0 ? "ok" : "warnings",
    name: item.name,
    receiptType: item.receipt_type,
    receiptNumber: item.receipt_number ?? null,
    warnings: item.validation_warnings,
    documentId: item.document_id ?? null,
    edited: (item as BatchSummaryItem).is_manually_edited === true,
    accepted: false,
    thumbnailUrl: null,
    thumbnailError: false,
  }));
  const skipped: ReviewRow[] = (data.skipped ?? []).map((issue) => ({
    kind: "skipped",
    name: issue.name,
    reason: issue.reason ?? null,
    edited: false,
    accepted: false,
    thumbnailUrl: null,
    thumbnailError: false,
  }));
  const failed: ReviewRow[] = (data.failed ?? []).map((issue) => ({
    kind: "failed",
    name: issue.name,
    reason: issue.reason ?? null,
    edited: false,
    accepted: false,
    thumbnailUrl: null,
    thumbnailError: false,
  }));

  rows.push(...imported, ...skipped, ...failed);
  rows.sort((a, b) => KIND_ORDER[a.kind] - KIND_ORDER[b.kind]);
  return rows;
}

function sortRows(rows: ReviewRow[]): ReviewRow[] {
  return [...rows].sort((a, b) => KIND_ORDER[a.kind] - KIND_ORDER[b.kind]);
}

/**
 * Resume las filas vigentes con la misma forma que devuelve el backend. Se usa
 * para persistir el lote tras reemplazar un archivo o descartar un documento
 * que ya no existe, de modo que F5 no reconstruya filas obsoletas.
 */
function toSummary(rows: ReviewRow[]): ImportFolderSummary {
  const documentRows = rows.filter(
    (row) => (row.kind === "ok" || row.kind === "warnings") && row.documentId,
  );
  return {
    imported: documentRows.length,
    total_found: rows.length,
    imported_documents: documentRows.map((row) => row.documentId!),
    imported_items: documentRows.map(
      (row) =>
        ({
          document_id: row.documentId!,
          name: row.name,
          receipt_type: row.receiptType ?? "boleta",
          receipt_number: row.receiptNumber ?? null,
          validation_warnings: row.warnings ?? [],
          // `CA-02`: la marca viaja en el resumen local para hidratarla al volver.
          is_manually_edited: row.edited,
        }) satisfies BatchSummaryItem,
    ),
    skipped: rows
      .filter((row) => row.kind === "skipped")
      .map((row) => ({ name: row.name, reason: row.reason ?? "" })),
    failed: rows
      .filter((row) => row.kind === "failed")
      .map((row) => ({ name: row.name, reason: row.reason ?? "" })),
  };
}

/** Fila real a partir de la respuesta 201 de `POST /documents`. */
function buildReloadedRow(file: File, detail: DocumentDetailResponse): ReviewRow {
  const receipt = detail.receipt ?? null;
  const warnings = receipt?.validation_warnings_json ?? [];
  return {
    kind: warnings.length > 0 ? "warnings" : "ok",
    name: file.name,
    receiptType: receipt?.receipt_type ?? null,
    receiptNumber: receipt?.receipt_number ?? null,
    issuerName: receipt?.issuer_name ?? null,
    issueDate: receipt?.issue_date ?? null,
    totalAmount: receipt?.total_amount ?? null,
    warnings,
    reason: null,
    documentId: detail.id,
    edited: receipt?.is_manually_edited === true,
    accepted: false,
    thumbnailUrl: null,
    thumbnailError: false,
  };
}

/**
 * `CA-03` + `IMP15-T02` (`CA-01`): alerta y dos decisiones de una fila
 * duplicada. La decisión es exclusiva (`aria-pressed`) y «Reemplazar anterior»
 * se deshabilita con motivo cuando ningún match confirmado permite reemplazo.
 * Descartar el borrador o volver a cargar el archivo son acciones exclusivas
 * de la fila (sin duplicarlas dentro de la alerta).
 */
function DuplicateResolution({
  documentId,
  duplicate,
  batchNames,
  replaceReason,
  onDecision,
}: {
  documentId: string;
  duplicate: DuplicateState;
  batchNames: string[];
  replaceReason: ReplaceBlockReason | null;
  onDecision: (decision: DuplicateDecision) => void;
}) {
  const { t } = useI18n();
  const canReplace = replaceReason === null;
  const reasonId = `duplicate-replace-reason-${documentId}`;
  const reasonKey: TranslationKey | null =
    replaceReason === "permission"
      ? "view.importReview.duplicates.replaceBlocked"
      : replaceReason === "taken"
        ? "view.importReview.duplicates.replaceBlockedTaken"
        : replaceReason === "batchOnly"
          ? "view.importReview.duplicates.replaceBlockedBatchOnly"
          : null;
  return (
    <div className="import-duplicate">
      <span className="badge badge-warnings" data-testid="import-duplicate-badge">
        {t("view.importReview.duplicates.badge")}
      </span>

      {duplicate.matches.length > 0 ? (
        <ul className="import-duplicate-detail">
          {duplicate.matches.map((match) => (
            <li key={match.document_id}>
              {t("view.importReview.duplicates.existingDetail", {
                number: match.receipt_number ?? "—",
                issuer: match.issuer_name ?? "—",
                date: formatDateDMY(match.issue_date) ?? "—",
                total: formatMoney(match.total_amount),
              })}
            </li>
          ))}
        </ul>
      ) : null}

      {batchNames.length > 0 ? (
        <p className="import-duplicate-detail">
          {t("view.importReview.duplicates.batchDetail", { names: batchNames.join(", ") })}
        </p>
      ) : null}

      <div
        className="import-duplicate-actions"
        data-testid="import-duplicate-actions"
        role="group"
        aria-label={t("view.importReview.duplicates.actions")}
      >
        <button
          type="button"
          className={duplicate.decision === "keep" ? "button-primary" : "button-secondary"}
          aria-pressed={duplicate.decision === "keep"}
          onClick={() => onDecision("keep")}
        >
          {duplicate.decision === "keep" ? (
            <span className="duplicate-decision-mark" aria-hidden="true">
              ✓
            </span>
          ) : null}
          {t("view.importReview.duplicates.keep")}
        </button>
        <button
          type="button"
          className={duplicate.decision === "replace" ? "button-primary" : "button-secondary"}
          aria-pressed={duplicate.decision === "replace"}
          disabled={!canReplace}
          aria-describedby={!canReplace ? reasonId : undefined}
          onClick={() => onDecision("replace")}
        >
          {duplicate.decision === "replace" ? (
            <span className="duplicate-decision-mark" aria-hidden="true">
              ✓
            </span>
          ) : null}
          {t("view.importReview.duplicates.replace")}
        </button>
      </div>

      {!canReplace && reasonKey ? (
        <p id={reasonId} className="import-duplicate-reason">
          {t(reasonKey)}
        </p>
      ) : null}
    </div>
  );
}

/** FIX-04: refresca los datos de una fila con el documento vigente en la BD. */
function mergeDetail(row: ReviewRow, detail: DocumentDetailResponse): ReviewRow {
  const receipt = detail.receipt ?? null;
  const warnings = receipt?.validation_warnings_json ?? row.warnings ?? [];
  return {
    ...row,
    kind: warnings.length > 0 ? "warnings" : "ok",
    receiptType: receipt?.receipt_type ?? row.receiptType ?? null,
    receiptNumber: receipt?.receipt_number ?? row.receiptNumber ?? null,
    issuerName: receipt?.issuer_name ?? row.issuerName ?? null,
    issueDate: receipt?.issue_date ?? row.issueDate ?? null,
    totalAmount: receipt?.total_amount ?? row.totalAmount ?? null,
    warnings,
    documentId: detail.id,
    edited: receipt?.is_manually_edited === true,
  };
}

export function ImportReviewView() {
  const { t } = useI18n();
  const navigate = useNavigate();
  const [rows, setRows] = useState<ReviewRow[]>([]);
  const [summary, setSummary] = useState<ImportFolderSummary | null>(null);
  const [reloadErrorKey, setReloadErrorKey] = useState<TranslationKey | null>(null);
  const [deleteErrorKey, setDeleteErrorKey] = useState<TranslationKey | null>(null);
  const [saveErrorKey, setSaveErrorKey] = useState<TranslationKey | null>(null);
  const [duplicates, setDuplicates] = useState<DuplicateMap>({});
  const [duplicatesChecking, setDuplicatesChecking] = useState(false);
  const confirmBatch = useConfirmBatch();
  const deleteDocument = useDeleteDocument();
  const upload = useUploadDocument();
  const checkDuplicates = useCheckDuplicates();
  const queryClient = useQueryClient();
  const thumbnailCache = useRef<Map<string, string>>(new Map());
  const hydratedRef = useRef(false);
  // Espejo sincrónico de `rows` para que la subida asíncrona de FIX-01 no
  // reemplace sobre una lista obsoleta ni resucite filas reconciliadas.
  const rowsRef = useRef<ReviewRow[]>([]);
  // Resumen vigente para restaurar contadores si falla un borrado.
  const summaryRef = useRef<ImportFolderSummary | null>(null);
  // `CA-03`: espejo sincrónico de duplicados y secuencia de la última consulta
  // (evita que una respuesta vieja pise una decisión reciente).
  const duplicatesRef = useRef<DuplicateMap>({});
  const duplicateCheckSeq = useRef(0);
  const checkDuplicatesRef = useRef(checkDuplicates.mutateAsync);
  checkDuplicatesRef.current = checkDuplicates.mutateAsync;
  const mountedRef = useRef(true);

  function fetchThumbnail(
    documentId: string,
    onLoad: (url: string) => void,
    onError?: () => void,
  ) {
    const cached = thumbnailCache.current.get(documentId);
    if (cached) {
      onLoad(cached);
      return;
    }
    void requestBlob(`${endpoints.documentPreview(documentId)}?thumbnail=true`)
      .then(({ blob }) => {
        // `B06`: si la vista ya se desmontó, no se crea un `ObjectURL` que
        // nadie va a poder revocar.
        if (!mountedRef.current) {
          return;
        }
        const url = URL.createObjectURL(blob);
        thumbnailCache.current.set(documentId, url);
        onLoad(url);
      })
      .catch(() => {
        // La miniatura no es crítica, pero el fallo se refleja en la fila.
        onError?.();
      });
  }

  function releaseThumbnail(documentId: string | null | undefined): void {
    if (!documentId) {
      return;
    }
    const url = thumbnailCache.current.get(documentId);
    if (url) {
      URL.revokeObjectURL(url);
      thumbnailCache.current.delete(documentId);
    }
  }

  function markThumbnailError(documentId: string): void {
    setRows((current) =>
      current.map((row) =>
        row.documentId === documentId ? { ...row, thumbnailError: true } : row,
      ),
    );
  }

  function commitRows(next: ReviewRow[]): void {
    rowsRef.current = next;
    setRows(next);
    const nextSummary = toSummary(next);
    setSummary(nextSummary);
    saveBatch(nextSummary);
  }

  /**
   * `CA-03`: consulta duplicados por `document_id` y reconcilia la foto. Si la
   * consulta falla se conserva la última foto conocida (nunca se inventan
   * duplicados) y el usuario puede reintentar recargando la revisión.
   */
  const requestDuplicateCheck = useCallback(async (documentIds: string[]): Promise<void> => {
    const sequence = duplicateCheckSeq.current + 1;
    duplicateCheckSeq.current = sequence;
    if (documentIds.length === 0) {
      duplicatesRef.current = {};
      setDuplicates({});
      setDuplicatesChecking(false);
      return;
    }
    setDuplicatesChecking(true);
    try {
      const response = await checkDuplicatesRef.current({ document_ids: documentIds });
      if (!mountedRef.current || duplicateCheckSeq.current !== sequence) {
        return;
      }
      const next = reconcileDuplicates(duplicatesRef.current, response.items ?? []);
      duplicatesRef.current = next;
      setDuplicates(next);
    } catch {
      // Se conserva la foto anterior; el usuario puede reintentar al recargar.
    } finally {
      if (mountedRef.current && duplicateCheckSeq.current === sequence) {
        setDuplicatesChecking(false);
      }
    }
  }, []);

  const requestDuplicateCheckForRows = useCallback(
    (currentRows: ReviewRow[]): Promise<void> =>
      requestDuplicateCheck(
        currentRows.filter(isDocumentRow).map((row) => row.documentId as string),
      ),
    [requestDuplicateCheck],
  );

  function setDuplicateDecision(documentId: string, decision: DuplicateDecision): void {
    const current = duplicatesRef.current[documentId];
    if (!current) {
      return;
    }
    const nextDecision = current.decision === decision ? null : decision;
    if (nextDecision === "replace" && !current.matches.some((match) => match.can_replace)) {
      return;
    }
    const next = { ...duplicatesRef.current };
    // `A02`: un `replace_document_id` solo puede reservarse desde una fila. Al
    // elegir «Reemplazar anterior», cualquier otra fila que apuntaba al mismo
    // confirmado pierde su decisión (y queda bloqueada con motivo propio).
    const target = nextDecision === "replace" ? replaceTarget(current) : null;
    if (target) {
      for (const [otherId, other] of Object.entries(next)) {
        if (
          otherId !== documentId &&
          other.decision === "replace" &&
          replaceTarget(other) === target
        ) {
          next[otherId] = { ...other, decision: null };
        }
      }
    }
    next[documentId] = { ...current, decision: nextDecision };
    duplicatesRef.current = next;
    setDuplicates(next);
  }

  function replaceRow(row: ReviewRow, replacement: ReviewRow, index: number): void {
    const currentRows = rowsRef.current;
    const byIdentity = currentRows.findIndex((candidate) => candidate === row);
    const byKey = currentRows.findIndex(
      (candidate) =>
        candidate.name === row.name &&
        candidate.kind === row.kind &&
        candidate.documentId === row.documentId,
    );
    const targetIndex = byIdentity >= 0 ? byIdentity : byKey >= 0 ? byKey : index;
    const safeIndex = Math.min(
      Math.max(targetIndex, 0),
      Math.max(currentRows.length - 1, 0),
    );
    commitRows(
      sortRows(
        currentRows.map((currentRow, currentIndex) =>
          currentIndex === safeIndex ? replacement : currentRow,
        ),
      ),
    );
  }

  const buildRowsCb = useCallback((data: ImportFolderSummary): ReviewRow[] => {
    return buildRows(data);
  }, []);

  useEffect(() => {
    rowsRef.current = rows;
  }, [rows]);

  useEffect(() => {
    summaryRef.current = summary;
  }, [summary]);

  useEffect(() => {
    mountedRef.current = true;
    const cache = thumbnailCache.current;
    return () => {
      // `B06`: revoca todas las miniaturas vivas al desmontar.
      mountedRef.current = false;
      for (const url of cache.values()) {
        URL.revokeObjectURL(url);
      }
      cache.clear();
    };
  }, []);

  useEffect(() => {
    if (hydratedRef.current) {
      return;
    }
    const data = loadBatch();
    if (!data) {
      return;
    }
    hydratedRef.current = true;
    setSummary(data);
    const initialRows = buildRowsCb(data);
    setRows(initialRows);

    // FIX-04 (D02): F5 reconstruía el resumen desde `sessionStorage` y
    // resucitaba documentos ya eliminados. Se reconcilia cada fila con la BD:
    // 404 ⇒ se descarta la fila y se ajustan contadores/lote persistido;
    // existe ⇒ se refrescan sus datos. La miniatura se pide después, solo para
    // documentos vigentes, evitando 404 de `preview`.
    const removals = new Set<string>();
    const updates = new Map<string, ReviewRow>();
    const tasks = initialRows.map(async (row) => {
      const documentId = row.documentId;
      if (!documentId) {
        return;
      }
      try {
        const detail = await request<DocumentDetailResponse>(
          "GET",
          endpoints.document(documentId),
        );
        updates.set(documentId, mergeDetail(row, detail));
      } catch (error) {
        if (error instanceof ApiError && error.status === 404) {
          removals.add(documentId);
        }
        // Otros errores: se conserva la fila con los datos locales.
      }
    });

    void Promise.all(tasks).then(() => {
      if (updates.size > 0) {
        setRows((current) =>
          sortRows(
            current.map((row) =>
              row.documentId && updates.has(row.documentId)
                ? { ...updates.get(row.documentId)!, name: row.name }
                : row,
            ),
          ),
        );
        for (const documentId of updates.keys()) {
          fetchThumbnail(
            documentId,
            (url) => {
              setRows((current) =>
                current.map((r) =>
                  r.documentId === documentId ? { ...r, thumbnailUrl: url } : r,
                ),
              );
            },
            () => markThumbnailError(documentId),
          );
        }
      }

      if (removals.size > 0) {
        setRows((current) =>
          sortRows(
            current.filter((row) => !(row.documentId && removals.has(row.documentId))),
          ),
        );
        for (const documentId of removals) {
          releaseThumbnail(documentId);
        }
        setSummary((current) =>
          current
            ? {
                ...current,
                imported: Math.max(0, current.imported - removals.size),
                total_found: Math.max(0, current.total_found - removals.size),
              }
            : current,
        );
        const stored = loadBatch();
        if (stored) {
          saveBatch({
            ...stored,
            imported: Math.max(0, stored.imported - removals.size),
            total_found: Math.max(0, stored.total_found - removals.size),
            imported_documents: stored.imported_documents.filter(
              (documentId) => !removals.has(documentId),
            ),
            imported_items: (stored.imported_items ?? []).filter(
              (item) => !removals.has(item.document_id),
            ),
          });
        }
      }

      // `CA-03`/`CA-04`: al montar (incluida la vuelta desde el visor) se
      // re-evalúan los duplicados con los `document_id` vigentes. La consulta
      // llega después de reconciliar los datos editados del borrador.
      void requestDuplicateCheck(
        initialRows
          .filter(isDocumentRow)
          .map((row) => row.documentId as string)
          .filter((documentId) => !removals.has(documentId)),
      );
    });
  }, [buildRowsCb, requestDuplicateCheck]);

  function goToLibrary() {
    navigate("/library");
  }

  function handleViewComplete(documentId: string) {
    // `CA-04`: el visor conserva el lote en `sessionStorage` y sabe volver.
    navigate(`/documents/${encodeURIComponent(documentId)}?from=import-review`);
  }

  function handleReload(row: ReviewRow, index: number) {
    const input = document.createElement("input");
    input.type = "file";
    input.accept = "application/pdf,image/*";
    input.onchange = async (event) => {
      const file = (event.target as HTMLInputElement).files?.[0];
      if (!file) return;
      // `A04`: tanto una fila correcta/con alertas como una omitida/fallida
      // suben el archivo elegido como borrador (`review_status: "draft"`).
      // El documento anterior solo se elimina DESPUÉS del éxito de la subida.
      const isDocumentRow = row.kind === "ok" || row.kind === "warnings";
      setReloadErrorKey(null);
      try {
        const detail = await upload.mutateAsync({
          file,
          profile_id: "auto",
          title: file.name,
        });
        const replacement = buildReloadedRow(file, detail);
        replaceRow(row, replacement, index);

        if (isDocumentRow && row.documentId) {
          try {
            await deleteDocument.mutateAsync(row.documentId);
          } catch {
            // El archivo nuevo ya está cargado: nunca se descarta. Se avisa
            // que el borrador anterior quedó pendiente de limpieza.
            setReloadErrorKey("view.importReview.error.deleteOld");
          } finally {
            releaseThumbnail(row.documentId);
          }
        }

        if (replacement.documentId) {
          const newDocumentId = replacement.documentId;
          fetchThumbnail(
            newDocumentId,
            (url) => {
              setRows((current) =>
                current.map((r) =>
                  r.documentId === newDocumentId ? { ...r, thumbnailUrl: url } : r,
                ),
              );
            },
            () => markThumbnailError(newDocumentId),
          );
        }

        // `CA-03`: el archivo recargado puede coincidir con otro comprobante.
        void requestDuplicateCheckForRows(rowsRef.current);
      } catch (error) {
        // Se conserva la fila original y se muestra el motivo real.
        setReloadErrorKey(uploadErrorKey(error));
      }
    };
    input.click();
  }

  async function handleDelete(row: ReviewRow): Promise<void> {
    const documentId = row.documentId;
    if (!documentId) {
      return;
    }
    const snapshotRows = rowsRef.current;
    const snapshotSummary = summaryRef.current;
    setDeleteErrorKey(null);
    // Borrado optimista: si la API falla se restaura la fila y los contadores.
    const next = snapshotRows.filter((candidate) => candidate.documentId !== documentId);
    rowsRef.current = next;
    setRows(next);
    setSummary(toSummary(next));
    try {
      await deleteDocument.mutateAsync(documentId);
      releaseThumbnail(documentId);
      saveBatch(toSummary(next));
      // `CA-03`/`IMP15-T02`: «Eliminar» de la fila descarta el borrador y no
      // toca el comprobante existente; solo se re-evalúan las filas restantes.
      const nextDuplicates = { ...duplicatesRef.current };
      delete nextDuplicates[documentId];
      duplicatesRef.current = nextDuplicates;
      setDuplicates(nextDuplicates);
      void requestDuplicateCheckForRows(next);
    } catch {
      rowsRef.current = snapshotRows;
      setRows(snapshotRows);
      setSummary(snapshotSummary);
      setDeleteErrorKey("view.importReview.error.delete");
    }
  }

  async function handleSaveBatch() {
    const documentIds: string[] = [];
    const replacePairs: ReplacePair[] = [];
    const reservedTargets = new Set<string>();
    for (const row of rows) {
      if (!isDocumentRow(row) || !row.documentId) {
        continue;
      }
      documentIds.push(row.documentId);
      const duplicate = duplicates[row.documentId];
      if (duplicate?.decision === "replace") {
        const target = replaceTarget(duplicate);
        // `A02`: nunca se envían dos pares contra el mismo confirmado.
        if (target && !reservedTargets.has(target)) {
          reservedTargets.add(target);
          replacePairs.push({
            document_id: row.documentId,
            replace_document_id: target,
          });
        }
      }
    }
    // `CA-03`: un duplicado sin decisión bloquea el lote completo.
    if (unresolvedDuplicateCount(rows, duplicates) > 0) {
      return;
    }
    setSaveErrorKey(null);
    try {
      await confirmBatch.mutateAsync({
        document_ids: documentIds,
        ...(replacePairs.length > 0 ? { replace_pairs: replacePairs } : {}),
      });
      // `IMP11-T01` Loop 1: los comprobantes ya confirmados salen del lote
      // persistido antes de navegar; si se vuelve a `/import-review` no se
      // reenvían a `confirm-batch`.
      removeBatchDocuments(documentIds);
      // Invalidar las consultas individuales de cada documento confirmado
      // para que el visor y la biblioteca reflejen review_status = "confirmed".
      for (const documentId of documentIds) {
        void queryClient.invalidateQueries({ queryKey: keys.document(documentId) });
      }
      void queryClient.invalidateQueries({ queryKey: keys.documents });
      navigate("/library");
    } catch (error) {
      // `M08`: el fallo se muestra junto al botón; la revisión no se pierde.
      // `A02`/`A11`: un par rechazado por el servidor explica cómo resolverlo.
      setSaveErrorKey(
        error instanceof ApiError && error.code === "INVALID_REPLACE_PAIR"
          ? "view.importReview.error.invalidReplacePair"
          : "view.importReview.error.saveBatch",
      );
    }
  }

  const totalFound = summary?.total_found ?? 0;
  const totalImported = summary?.imported ?? 0;
  const hasData = summary !== null;

  const warningsCount = rows.filter((r) => r.kind === "warnings").length;
  // `CA-02`: contador visible de comprobantes editados desde el visor.
  const editedCount = rows.filter((r) => isDocumentRow(r) && r.edited).length;
  // `B01`: omitidos y fallidos son contadores distintos.
  const skippedCount = rows.filter((r) => r.kind === "skipped").length;
  const failedCount = rows.filter((r) => r.kind === "failed").length;
  const unresolvedDuplicates = unresolvedDuplicateCount(rows, duplicates);

  // `A02`: confirmados ya reservados por una fila con decisión «replace».
  const reservedReplaceTargets = new Map<string, string>();
  for (const [documentId, duplicate] of Object.entries(duplicates)) {
    if (duplicate.decision !== "replace") {
      continue;
    }
    const target = replaceTarget(duplicate);
    if (target) {
      reservedReplaceTargets.set(target, documentId);
    }
  }

  // IMP12-T02 (`CA-03`): una sola acción de aceptación para todo el lote,
  // replicada arriba (resumen) y abajo (pie) con el mismo handler y el mismo
  // bloqueo por duplicados sin decisión.
  const acceptAllDisabled =
    rows.length === 0 ||
    confirmBatch.isPending ||
    duplicatesChecking ||
    unresolvedDuplicates > 0 ||
    documentIdsCount(rows) === 0;

  function renderAcceptAll(testId: string) {
    return (
      <button
        type="button"
        className="button-primary"
        data-testid={testId}
        disabled={acceptAllDisabled}
        onClick={handleSaveBatch}
        aria-busy={confirmBatch.isPending || duplicatesChecking}
      >
        {confirmBatch.isPending
          ? t("view.importReview.button.saving")
          : t("view.importReview.button.saveBatch")}
      </button>
    );
  }

  function renderBackToLibrary(testId: string) {
    return (
      <button
        type="button"
        className="button-secondary button-back"
        data-testid={testId}
        onClick={goToLibrary}
      >
        {t("view.importReview.backToLibraryArrow")}
      </button>
    );
  }

  function renderDuplicateResolution(row: ReviewRow) {
    const documentId = row.documentId;
    if (!documentId) {
      return null;
    }
    const duplicate = duplicates[documentId];
    if (!duplicate) {
      return null;
    }
    const batchNames = duplicate.batchDuplicateIds
      .filter((candidate) => candidate !== documentId)
      .map((candidate) => rows.find((current) => current.documentId === candidate)?.name)
      .filter((name): name is string => typeof name === "string" && name.length > 0);
    const target = replaceTarget(duplicate);
    // `A05`: distingue «sin permiso» de «duplicado solo intra-lote» y, con
    // `A02`, de un objetivo ya reservado por otra fila del lote.
    let replaceReason: ReplaceBlockReason | null = null;
    if (!duplicate.matches.some((match) => match.can_replace)) {
      replaceReason = duplicate.matches.length > 0 ? "permission" : "batchOnly";
    } else if (
      target &&
      reservedReplaceTargets.has(target) &&
      reservedReplaceTargets.get(target) !== documentId
    ) {
      replaceReason = "taken";
    }
    return (
      <DuplicateResolution
        documentId={documentId}
        duplicate={duplicate}
        batchNames={batchNames}
        replaceReason={replaceReason}
        onDecision={(decision) => setDuplicateDecision(documentId, decision)}
      />
    );
  }

  return (
    <section className="view import-review">
      <header className="view-header">
        <BackButton fallback="/library" testId="import-review-back" />
        <h1>{t("view.importReview.title")}</h1>
        <p className="view-subtitle">{t("view.importReview.subtitle")}</p>
      </header>

      {!hasData ? (
        <div className="empty-state" role="status">
          <h2>{t("view.importReview.empty.title")}</h2>
          <p>{t("view.importReview.empty.description")}</p>
          <button type="button" className="button-primary" onClick={goToLibrary}>
            {t("view.importReview.empty.button")}
          </button>
        </div>
      ) : (
        <>
          <div className="import-review-summary" aria-label={t("view.importReview.summary.title")}>
            <h2>{t("view.importReview.summary.title")}</h2>
            <p className="import-review-count">
              {t("view.importReview.summary.found", { count: totalFound })}
            </p>
            <p className="import-review-count import-review-count-ok">
              {t("view.importReview.summary.imported", { count: totalImported })}
            </p>
            <p className="import-review-count import-review-count-warnings">
              {t("view.importReview.summary.warnings", { count: warningsCount })}
            </p>
            <p className="import-review-count import-review-count-skipped">
              {t("view.importReview.summary.skipped", { count: skippedCount })}
            </p>
            <p className="import-review-count import-review-count-failed">
              {t("view.importReview.summary.failed", { count: failedCount })}
            </p>
            <p
              className="import-review-count import-review-count-edited"
              data-testid="import-edited-count"
            >
              {t("view.importReview.summary.edited", { count: editedCount })}
            </p>
            <div className="import-review-summary-actions">
              {renderAcceptAll("import-accept-all-top")}
              {renderBackToLibrary("import-back-to-library-top")}
            </div>
          </div>

          {reloadErrorKey ? (
            <p className="form-error" role="alert">
              {t(reloadErrorKey)}
            </p>
          ) : null}

          {deleteErrorKey ? (
            <p className="form-error" role="alert">
              {t(deleteErrorKey)}
            </p>
          ) : null}

          {rows.length === 0 ? (
            <p className="cell-secondary" role="status">
              {t("view.importReview.empty.description")}
            </p>
          ) : (
            <div className="import-review-list" role="region" aria-label={t("view.importReview.title")}>
              {rows.map((row, index) => (
                <article
                  key={`${row.kind}-${index}-${row.name}`}
                  className={`import-review-row import-review-row-${row.kind}`}
                >
                  <div className="import-review-thumbnail">
                    {row.thumbnailUrl ? (
                      <img
                        src={row.thumbnailUrl}
                        alt=""
                        className="import-review-thumb"
                        width="64"
                        height="64"
                        aria-hidden="true"
                        loading="lazy"
                      />
                    ) : row.documentId && !row.thumbnailError ? (
                      <div className="import-review-thumb-placeholder" />
                    ) : (
                      <span className="cell-secondary">—</span>
                    )}
                  </div>

                  <div className="import-review-content">
                    <div className="import-review-name">
                      <span className="cell-monospace">{row.name}</span>
                    </div>
                    <div className="import-review-abbrev">
                      {row.kind === "ok" || row.kind === "warnings" ? (
                        <>
                          <span className="import-review-field">
                            <strong>{t("library.table.receiptType")}: </strong>
                            {row.receiptType ? t(`receipt.type.${row.receiptType}` as TranslationKey) : "—"}
                          </span>
                          <span className="import-review-field">
                            <strong>{t("library.table.number")}: </strong>
                            {row.receiptNumber ?? "—"}
                          </span>
                          <span className="import-review-field">
                            <strong>{t("library.table.issuer")}: </strong>
                            {row.issuerName ?? "—"}
                          </span>
                          <span className="import-review-field">
                            <strong>{t("library.table.date")}: </strong>
                            {formatDateDMY(row.issueDate) ?? "—"}
                          </span>
                          <span className="import-review-field">
                            <strong>{t("library.table.total")}: </strong>
                            {formatMoney(row.totalAmount)}
                          </span>
                        </>
                      ) : (
                        <span className="cell-secondary">
                          {t(reasonTranslationKey(row.reason ?? ""))}
                        </span>
                      )}
                    </div>
                    {row.kind === "warnings" && (row.warnings ?? []).length > 0 ? (
                      <ul className="import-review-warnings" aria-label={t("view.importReview.table.warnings")}>
                        {(row.warnings ?? []).map((warning, warningIndex) => (
                          <li key={warningIndex}>
                            {t(warningTranslationKey(warning) as TranslationKey)}
                          </li>
                        ))}
                      </ul>
                    ) : null}
                    <div className="import-review-status">
                      {row.edited && (row.kind === "ok" || row.kind === "warnings") ? (
                        <span
                          className="badge badge-edited"
                          data-testid="import-edited-badge"
                          aria-label={t("view.importReview.edited.badge")}
                        >
                          {t("view.importReview.edited.badge")}
                        </span>
                      ) : null}
                      {row.kind === "ok" ? (
                        <span className="badge badge-ok" aria-label={t("view.importReview.status.ok")}>
                          {t("view.importReview.status.ok")}
                        </span>
                      ) : row.kind === "warnings" ? (
                        row.accepted ? (
                          <span className="badge badge-accepted" aria-label={t("view.importReview.status.accepted")}>
                            {t("view.importReview.status.accepted")}
                          </span>
                        ) : (
                          <span className="badge badge-warnings" aria-label={t("view.importReview.status.warnings")}>
                            {t("view.importReview.status.warnings")}
                          </span>
                        )
                      ) : row.kind === "skipped" ? (
                        <span className="badge badge-skipped" aria-label={t("view.importReview.status.skipped")}>
                          {t("view.importReview.status.skipped")}
                        </span>
                      ) : (
                        <span className="badge badge-failed" aria-label={t("view.importReview.status.failed")}>
                          {t("view.importReview.status.failed")}
                        </span>
                      )}
                    </div>
                    {renderDuplicateResolution(row)}
                  </div>

                  <div className="import-review-actions">
                    {row.kind === "ok" || row.kind === "warnings" ? (
                      <>
                        {row.documentId ? (
                          <button
                            type="button"
                            className="button-secondary"
                            onClick={() => handleViewComplete(row.documentId!)}
                            aria-label={`${t("view.importReview.button.viewFull")} ${row.name}`}
                          >
                            {t("view.importReview.button.viewFull")}
                          </button>
                        ) : null}
                        <button
                          type="button"
                          className="button-secondary"
                          onClick={() => handleReload(row, index)}
                          aria-label={`${t("view.importReview.button.reload")} ${row.name}`}
                        >
                          {t("view.importReview.button.reload")}
                        </button>
                        {row.documentId ? (
                          <button
                            type="button"
                            className="button-danger"
                            onClick={() => void handleDelete(row)}
                            aria-label={`${t("view.importReview.button.delete")} ${row.name}`}
                          >
                            {t("view.importReview.button.delete")}
                          </button>
                        ) : null}
                      </>
                    ) : (
                      <>
                        <button
                          type="button"
                          className="button-secondary"
                          onClick={() => handleReload(row, index)}
                          aria-label={`${t("view.importReview.button.reload")} ${row.name}`}
                        >
                          {t("view.importReview.button.reload")}
                        </button>
                      </>
                    )}
                  </div>
                </article>
              ))}
            </div>
          )}

          {saveErrorKey ? (
            <p className="form-error" role="alert">
              {t(saveErrorKey)}
            </p>
          ) : null}

          {unresolvedDuplicates > 0 ? (
            <p className="import-save-blocked" data-testid="import-save-blocked" role="status">
              {t(
                unresolvedDuplicates === 1
                  ? "view.importReview.duplicates.saveBlockedOne"
                  : "view.importReview.duplicates.saveBlockedOther",
                { count: unresolvedDuplicates },
              )}
            </p>
          ) : null}

          <nav
            className="import-review-actions import-review-footer-actions"
            aria-label={t("view.importReview.actions")}
          >
            {renderAcceptAll("import-accept-all-bottom")}
            {renderBackToLibrary("import-back-to-library-bottom")}
          </nav>
        </>
      )}
    </section>
  );
}

function documentIdsCount(rows: ReviewRow[]): number {
  return rows.filter(
    (row) => (row.kind === "ok" || row.kind === "warnings") && row.documentId != null,
  ).length;
}

/** Duplicados vigentes (de filas presentes) que aún no tienen decisión. */
function unresolvedDuplicateCount(rows: ReviewRow[], duplicates: DuplicateMap): number {
  return rows.filter((row) => {
    if (!isDocumentRow(row) || !row.documentId) {
      return false;
    }
    const duplicate = duplicates[row.documentId];
    return duplicate != null && duplicate.decision === null;
  }).length;
}
