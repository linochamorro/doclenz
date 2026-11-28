/**
 * Página de revisión post-lote (`/import-review`, RF-02b / CA-05).
 *
 * Diseño CA-07: resumen superior, listado ordenado (primero cargados bien,
 * luego alertas, al final ilegibles/fallidos/omitidos), miniaturas de cada
 * documento, vista abreviada (tipo, número, emisor, fecha, total), acciones
 * «Ver completo», «Volver a cargar», «Eliminar» por fila y botón final
 * «Guardar lote». Paridad ES/EN, WCAG AA Claro/Oscuro, 0 gradientes.
 */

import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import { endpoints } from "../../shared/api/endpoints";
import { ApiError, request, requestBlob } from "../../shared/api/client";
import {
  useConfirmBatch,
  useDeleteDocument,
  useUploadDocument,
  keys,
} from "../../shared/api/hooks";
import { useQueryClient } from "@tanstack/react-query";
import type {
  DocumentDetailResponse,
  ImportFolderSummary,
} from "../../shared/api/v1-planned-types";
import { useI18n } from "../../shared/i18n/I18nProvider";
import type { TranslationKey } from "../../shared/i18n/dictionaries";
import { formatMoney, uploadErrorKey } from "../receipts/receiptModel";
import { reasonTranslationKey, warningTranslationKey } from "./importFolder";

const STORAGE_KEY = "doclenz.importReviewBatch";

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
  accepted: boolean;
  thumbnailUrl: string | null;
  thumbnailError: boolean;
}

function loadBatch(): ImportFolderSummary | null {
  if (typeof sessionStorage === "undefined") {
    return null;
  }
  const raw = sessionStorage.getItem(STORAGE_KEY);
  if (!raw) {
    return null;
  }
  try {
    return JSON.parse(raw) as ImportFolderSummary;
  } catch {
    return null;
  }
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
    accepted: false,
    thumbnailUrl: null,
    thumbnailError: false,
  }));
  const skipped: ReviewRow[] = (data.skipped ?? []).map((issue) => ({
    kind: "skipped",
    name: issue.name,
    reason: issue.reason ?? null,
    accepted: false,
    thumbnailUrl: null,
    thumbnailError: false,
  }));
  const failed: ReviewRow[] = (data.failed ?? []).map((issue) => ({
    kind: "failed",
    name: issue.name,
    reason: issue.reason ?? null,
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

function saveBatch(data: ImportFolderSummary): void {
  if (typeof sessionStorage === "undefined") {
    return;
  }
  try {
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(data));
  } catch {
    // Sin persistencia local la revisión sigue funcionando en memoria.
  }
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
    imported_items: documentRows.map((row) => ({
      document_id: row.documentId!,
      name: row.name,
      receipt_type: row.receiptType ?? "boleta",
      receipt_number: row.receiptNumber ?? null,
      validation_warnings: row.warnings ?? [],
    })),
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
    accepted: false,
    thumbnailUrl: null,
    thumbnailError: false,
  };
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
  };
}

export function ImportReviewView() {
  const { t } = useI18n();
  const navigate = useNavigate();
  const [rows, setRows] = useState<ReviewRow[]>([]);
  const [summary, setSummary] = useState<ImportFolderSummary | null>(null);
  const [reloadErrorKey, setReloadErrorKey] = useState<TranslationKey | null>(null);
  const confirmBatch = useConfirmBatch();
  const deleteDocument = useDeleteDocument();
  const upload = useUploadDocument();
  const queryClient = useQueryClient();
  const thumbnailCache = useRef<Map<string, string>>(new Map());
  const hydratedRef = useRef(false);
  // Espejo sincrónico de `rows` para que la subida asíncrona de FIX-01 no
  // reemplace sobre una lista obsoleta ni resucite filas reconciliadas.
  const rowsRef = useRef<ReviewRow[]>([]);

  function fetchThumbnail(documentId: string, onLoad: (url: string) => void) {
    if (thumbnailCache.current.has(documentId)) {
      onLoad(thumbnailCache.current.get(documentId)!);
      return;
    }
    void requestBlob(
      `${endpoints.documentPreview(documentId)}?thumbnail=true`,
    )
      .then(({ blob }) => {
        const url = URL.createObjectURL(blob);
        thumbnailCache.current.set(documentId, url);
        onLoad(url);
      })
      .catch(() => {
        // Silencioso: la miniatura no es crítica.
      });
  }

  const buildRowsCb = useCallback((data: ImportFolderSummary): ReviewRow[] => {
    return buildRows(data);
  }, []);

  useEffect(() => {
    rowsRef.current = rows;
  }, [rows]);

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
          fetchThumbnail(documentId, (url) => {
            setRows((current) =>
              current.map((r) =>
                r.documentId === documentId ? { ...r, thumbnailUrl: url } : r,
              ),
            );
          });
        }
      }

      if (removals.size > 0) {
        setRows((current) =>
          sortRows(
            current.filter((row) => !(row.documentId && removals.has(row.documentId))),
          ),
        );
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
    });
  }, [buildRowsCb]);

  function goToLibrary() {
    navigate("/library");
  }

  function handleViewComplete(documentId: string) {
    navigate(`/documents/${encodeURIComponent(documentId)}`);
  }

  function handleReload(row: ReviewRow, index: number) {
    const input = document.createElement("input");
    input.type = "file";
    input.accept = "application/pdf,image/*";
    input.onchange = async (event) => {
      const file = (event.target as HTMLInputElement).files?.[0];
      if (!file) return;
      if (row.kind === "failed" || row.kind === "skipped") {
        // FIX-01 (D01): subir de verdad el archivo elegido y sustituir la fila
        // por el documento real para que «Guardar lote» lo incluya.
        setReloadErrorKey(null);
        try {
          const detail = await upload.mutateAsync({
            file,
            profile_id: "auto",
            title: file.name,
          });
          const replacement = buildReloadedRow(file, detail);
          const currentRows = rowsRef.current;
          const byIdentity = currentRows.findIndex((candidate) => candidate === row);
          const byName = currentRows.findIndex(
            (candidate) =>
              candidate.name === row.name &&
              candidate.kind === row.kind &&
              !candidate.documentId,
          );
          const targetIndex = byIdentity >= 0 ? byIdentity : byName;
          const next = sortRows(
            currentRows.map((currentRow, currentIndex) =>
              currentIndex === (targetIndex >= 0 ? targetIndex : index)
                ? replacement
                : currentRow,
            ),
          );
          setRows(next);
          const nextSummary = toSummary(next);
          setSummary(nextSummary);
          saveBatch(nextSummary);
          if (replacement.documentId) {
            fetchThumbnail(replacement.documentId, (url) => {
              setRows((current) =>
                current.map((r) =>
                  r.documentId === replacement.documentId
                    ? { ...r, thumbnailUrl: url }
                    : r,
                ),
              );
            });
          }
        } catch (error) {
          // Se conserva la fila original y se muestra el motivo real.
          setReloadErrorKey(uploadErrorKey(error));
        }
      } else if (row.documentId) {
        void deleteDocument.mutateAsync(row.documentId);
        setRows((current) => current.filter((r) => r.documentId !== row.documentId));
      }
    };
    input.click();
  }

  function handleDelete(row: ReviewRow) {
    if (!row.documentId) return;
    void deleteDocument.mutateAsync(row.documentId);
    setRows((current) => current.filter((r) => r.documentId !== row.documentId));
  }

  async function handleSaveBatch() {
    const documentIds: string[] = [];
    for (const row of rows) {
      if ((row.kind === "ok" || row.kind === "warnings") && row.documentId) {
        documentIds.push(row.documentId);
      }
    }
    try {
      await confirmBatch.mutateAsync({ document_ids: documentIds });
      // Invalidar las consultas individuales de cada documento confirmado
      // para que el visor y la biblioteca reflejen review_status = "confirmed".
      for (const documentId of documentIds) {
        void queryClient.invalidateQueries({ queryKey: keys.document(documentId) });
      }
      void queryClient.invalidateQueries({ queryKey: keys.documents });
      navigate("/library");
    } catch {
      // Error manejado por la UI.
    }
  }

  const totalFound = summary?.total_found ?? 0;
  const totalImported = summary?.imported ?? 0;
  const hasData = summary !== null;

  const warningsCount = rows.filter((r) => r.kind === "warnings").length;
  const failedCount = rows.filter(
    (r) => r.kind === "failed" || r.kind === "skipped",
  ).length;

  return (
    <section className="view import-review">
      <header className="view-header">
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
            <p className="import-review-count import-review-count-failed">
              {t("view.importReview.summary.failed", { count: failedCount })}
            </p>
          </div>

          {reloadErrorKey ? (
            <p className="form-error" role="alert">
              {t(reloadErrorKey)}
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
                            {row.issueDate ?? "—"}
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
                            onClick={() => handleDelete(row)}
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

          <nav className="import-review-actions">
            <button
              type="button"
              className="button-primary"
              disabled={
                rows.length === 0 ||
                confirmBatch.isPending ||
                documentIdsCount(rows) === 0
              }
              onClick={handleSaveBatch}
              aria-busy={confirmBatch.isPending}
            >
              {confirmBatch.isPending
                ? t("view.importReview.button.saving")
                : t("view.importReview.button.saveBatch")}
            </button>
            <button type="button" className="button-secondary" onClick={goToLibrary}>
              {t("view.importReview.backToLibrary")}
            </button>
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