/**
 * Página de revisión post-lote (`/import-review`, RF-02b / CA-05).
 *
 * Lee el resultado del lote guardado en `sessionStorage` por `LibraryView`
 * tras `importFolder` y lo muestra fila a fila con su estado:
 * - sin alertas: solo `Editar` (visor del documento),
 * - con alertas de validación: `Aceptar` (autorizar en la revisión) + `Editar`,
 * - omitido / fallido: estado y motivo traducido.
 *
 * El Designer pulirá la UI; esta versión asegura navegación y datos.
 */

import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import type { ImportFolderSummary } from "../../shared/api/v1-planned-types";
import { useI18n } from "../../shared/i18n/I18nProvider";
import type { TranslationKey } from "../../shared/i18n/dictionaries";
import { reasonTranslationKey, warningTranslationKey } from "./importFolder";

const STORAGE_KEY = "doclenz.importReviewBatch";

type ReviewRowKind = "ok" | "warnings" | "skipped" | "failed";

interface ReviewRow {
  kind: ReviewRowKind;
  /** Nombre del archivo (siempre presente). */
  name: string;
  /** Tipo de comprobante (solo importados). */
  receiptType?: "boleta" | "factura" | null;
  /** Número de comprobante (solo importados). */
  receiptNumber?: string | null;
  /** Alertas de validación (solo importados). */
  warnings?: string[];
  /** Código de motivo del resumen (solo omitidos / fallidos). */
  reason?: string | null;
  /** Id del documento para Editar (solo importados). */
  documentId?: string | null;
  /** El ítem fue autorizado en la revisión (solo warnings). */
  accepted: boolean;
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

export function ImportReviewView() {
  const { t } = useI18n();
  const navigate = useNavigate();
  const [rows, setRows] = useState<ReviewRow[]>([]);
  const [summary, setSummary] = useState<ImportFolderSummary | null>(null);

  const buildRows = useCallback((data: ImportFolderSummary): ReviewRow[] => {
    const imported: ReviewRow[] = (data.imported_items ?? []).map((item) => ({
      kind: item.validation_warnings.length === 0 ? "ok" : "warnings",
      name: item.name,
      receiptType: item.receipt_type,
      receiptNumber: item.receipt_number ?? null,
      warnings: item.validation_warnings,
      documentId: item.document_id ?? null,
      accepted: false,
    }));
    const skipped: ReviewRow[] = (data.skipped ?? []).map((issue) => ({
      kind: "skipped",
      name: issue.name,
      reason: issue.reason ?? null,
      accepted: false,
    }));
    const failed: ReviewRow[] = (data.failed ?? []).map((issue) => ({
      kind: "failed",
      name: issue.name,
      reason: issue.reason ?? null,
      accepted: false,
    }));
    return [...imported, ...skipped, ...failed];
  }, []);

  function handleAccept(index: number) {
    setRows((current) => {
      const next = [...current];
      if (next[index] && next[index].kind === "warnings") {
        next[index] = { ...next[index], accepted: true };
      }
      return next;
    });
  }

  function goToLibrary() {
    navigate("/library");
  }

  useEffect(() => {
    const data = loadBatch();
    if (data && summary === null && rows.length === 0) {
      setSummary(data);
      setRows(buildRows(data));
    }
  }, []);

  const totalFound = summary?.total_found ?? 0;
  const totalImported = summary?.imported ?? 0;
  const totalSkipped = summary?.skipped?.length ?? 0;
  const totalFailed = summary?.failed?.length ?? 0;
  const hasData = summary !== null;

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
            <p className="import-review-count">
              {t("view.importReview.summary.imported", { count: totalImported })}
            </p>
            <p className="import-review-count">
              {t("view.importReview.summary.skipped", { count: totalSkipped })}
            </p>
            <p className="import-review-count">
              {t("view.importReview.summary.failed", { count: totalFailed })}
            </p>
          </div>

          {rows.length === 0 ? (
            <p className="cell-secondary" role="status">
              {t("view.importReview.empty.description")}
            </p>
          ) : (
            <table className="data-table import-review-table" aria-label={t("view.importReview.title")}>
              <thead>
                <tr>
                  <th scope="col">{t("view.importReview.table.file")}</th>
                  <th scope="col">{t("view.importReview.table.type")}</th>
                  <th scope="col">{t("view.importReview.table.number")}</th>
                  <th scope="col">{t("view.importReview.table.warnings")}</th>
                  <th scope="col">{t("view.importReview.table.status")}</th>
                  <th scope="col">{t("view.importReview.table.actions")}</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row, index) => {
                  const statusKey: TranslationKey = `view.importReview.status.${row.kind}`;
                  const acceptAria = t("view.importReview.button.accept");
                  const editAria = t("view.importReview.button.edit");
                  return (
                    <tr key={`${row.kind}-${index}-${row.name}`}>
                      <td>
                        <span className="cell-monospace">{row.name}</span>
                      </td>
                      <td>
                        {row.receiptType ? t(`receipt.type.${row.receiptType}` as TranslationKey) : "—"}
                      </td>
                      <td>{row.receiptNumber ?? "—"}</td>
                      <td>
                        {row.kind === "warnings" ? (
                          <ul className="import-review-warnings" aria-label={t("view.importReview.table.warnings")}>
                            {(row.warnings ?? []).map((warning, warningIndex) => (
                              <li key={warningIndex}>
                                {t(warningTranslationKey(warning))}
                              </li>
                            ))}
                          </ul>
                        ) : row.kind === "skipped" || row.kind === "failed" ? (
                          <span className="cell-secondary">
                            {t(reasonTranslationKey(row.reason ?? ""))}
                          </span>
                        ) : (
                          <span aria-hidden="true">—</span>
                        )}
                      </td>
                      <td>
                        {row.kind === "ok" ? (
                          <span className="badge badge-ok" aria-label={t(statusKey)}>
                            {t(statusKey)}
                          </span>
                        ) : row.kind === "warnings" ? (
                          row.accepted ? (
                            <span className="badge badge-accepted" aria-label={t("view.importReview.status.accepted")}>
                              {t("view.importReview.status.accepted")}
                            </span>
                          ) : (
                            <span className="badge badge-warnings" aria-label={t(statusKey)}>
                              {t(statusKey)}
                            </span>
                          )
                        ) : row.kind === "skipped" ? (
                          <span className="badge badge-skipped" aria-label={t(statusKey)}>
                            {t(statusKey)}
                          </span>
                        ) : (
                          <span className="badge badge-failed" aria-label={t(statusKey)}>
                            {t(statusKey)}
                          </span>
                        )}
                      </td>
                      <td className="table-actions">
                        {row.documentId ? (
                          <Link
                            to={`/documents/${encodeURIComponent(row.documentId)}`}
                            className="button-secondary"
                            aria-label={`${editAria} ${row.name}`}
                          >
                            {t("view.importReview.button.edit")}
                          </Link>
                        ) : (
                          <button
                            type="button"
                            className="button-secondary"
                            disabled
                            aria-disabled="true"
                          >
                            {t("view.importReview.button.edit")}
                          </button>
                        )}
                        {row.kind === "warnings" && !row.accepted ? (
                          <button
                            type="button"
                            className="button-primary"
                            onClick={() => handleAccept(index)}
                            aria-label={`${acceptAria} ${row.name}`}
                          >
                            {t("view.importReview.button.accept")}
                          </button>
                        ) : row.kind === "warnings" && row.accepted ? (
                          <span className="badge badge-accepted" aria-hidden="true">
                            {t("view.importReview.status.accepted")}
                          </span>
                        ) : null}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}

          <nav className="import-review-actions">
            <button type="button" className="button-secondary" onClick={goToLibrary}>
              {t("view.importReview.backToLibrary")}
            </button>
          </nav>
        </>
      )}
    </section>
  );
}
