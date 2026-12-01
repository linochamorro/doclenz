/**
 * Modal «Importar carpeta» (RF-02b, F05-T00).
 *
 * Dirección A · Mesa de trabajo Navy: superficies planas, tokens semánticos,
 * tipografía Lexend/Source Sans 3 y cero gradientes. Muestra únicamente nombres
 * saneados y razones traducidas: nunca rutas del servidor ni `detail`/`str(exc)`.
 * Sin selector de perfil documental (clasificación automática); con barra de
 * progreso visible durante la carga del lote.
 */

import { useRef, useState, type FormEvent } from "react";

import { useFocusTrap } from "../../../shared/a11y/useFocusTrap";
import type {
  ImportFolderIssue,
  ImportFolderSummary,
} from "../../../shared/api/v1-planned-types";
import type { TranslationKey } from "../../../shared/i18n/dictionaries";
import { useI18n } from "../../../shared/i18n/I18nProvider";
import { reasonTranslationKey, safeDisplayName } from "../importFolder";

/** Estados explícitos y excluyentes del modal (normal/carga/éxito/error). */
export type ImportFolderState =
  | { kind: "idle" }
  | { kind: "loading" }
  | { kind: "success"; summary: ImportFolderSummary }
  | { kind: "error"; messageKey: TranslationKey };

interface ImportFolderDialogProps {
  state: ImportFolderState;
  onImport: (payload: { folder_path: string; recursive: boolean }) => void;
  onClose: () => void;
}

function IssueList({
  issues,
  labelKey,
}: {
  issues: ImportFolderIssue[];
  labelKey: TranslationKey;
}) {
  const { t } = useI18n();
  if (issues.length === 0) {
    return null;
  }
  return (
    <ul className="import-issues" aria-label={t(labelKey)}>
      {issues.map((issue, index) => (
        <li key={`${index}-${issue.name}`}>
          <span className="issue-name">{safeDisplayName(issue.name)}</span>
          <span aria-hidden="true"> — </span>
          <span className="issue-reason">{t(reasonTranslationKey(issue.reason))}</span>
        </li>
      ))}
    </ul>
  );
}

export function ImportFolderDialog({
  state,
  onImport,
  onClose,
}: ImportFolderDialogProps) {
  const { t } = useI18n();
  const [folderPath, setFolderPath] = useState("");
  const [recursive, setRecursive] = useState(false);
  const dialogRef = useRef<HTMLDivElement>(null);
  const pathRef = useRef<HTMLInputElement>(null);

  useFocusTrap({
    active: true,
    containerRef: dialogRef,
    onClose,
    initialFocusRef: pathRef,
  });

  const busy = state.kind === "loading";

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy || folderPath.trim() === "") {
      return;
    }
    onImport({ folder_path: folderPath.trim(), recursive });
  }

  return (
    <div className="dialog-backdrop">
      <div
        className="dialog import-folder-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="import-folder-title"
        aria-describedby="import-folder-description"
        tabIndex={-1}
        ref={dialogRef}
      >
        <h2 id="import-folder-title">{t("library.importFolder.title")}</h2>
        <p id="import-folder-description" className="cell-secondary">
          {t("library.importFolder.description")}
        </p>
        <div className="import-limits" role="note" aria-label={t("library.importFolder.limits.title")}>
          <strong>{t("library.importFolder.limits.title")}</strong>
          <p>{t("library.importFolder.limits.text")}</p>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="field">
            <label htmlFor="import-folder-path">
              {t("library.importFolder.field.folderPath")}
            </label>
            <input
              id="import-folder-path"
              ref={pathRef}
              type="text"
              value={folderPath}
              onChange={(event) => setFolderPath(event.target.value)}
              disabled={busy}
              required
              aria-describedby="import-folder-path-hint"
            />
            <span id="import-folder-path-hint" className="field-hint">
              {t("library.importFolder.field.folderPathHint")}
            </span>
          </div>

          <div className="field inline-check">
            <input
              id="import-folder-recursive"
              type="checkbox"
              checked={recursive}
              onChange={(event) => setRecursive(event.target.checked)}
              disabled={busy}
            />
            <label htmlFor="import-folder-recursive">
              {t("library.importFolder.field.recursive")}
            </label>
          </div>

          {state.kind === "loading" ? (
            <div className="import-progress" role="status" aria-live="polite">
              <p className="state-loading">{t("library.importFolder.submitting")}</p>
              {/*
                IMP5-T03 (`B02`): la API devuelve el resumen en una sola
                respuesta, así que el avance real es desconocido. La barra es
                indeterminada (sin `value`/`aria-valuenow`, nunca fija en 0) y
                anuncia la etapa con `aria-valuetext`.
              */}
              <progress
                className="import-progress-bar"
                aria-label={t("library.importFolder.progress.label")}
                aria-valuetext={t("library.importFolder.progress.text")}
                aria-valuemin={0}
                aria-valuemax={100}
              />
              <span className="import-progress-text">
                {t("library.importFolder.progress.text")}
              </span>
            </div>
          ) : null}

          {state.kind === "error" ? (
            <p className="form-error" role="alert">
              {t(state.messageKey)}
            </p>
          ) : null}

          {state.kind === "success" ? (
            <div className="import-summary" role="status" data-testid="import-folder-summary">
              <p className="form-success">{t("library.importFolder.success")}</p>
              <p className="import-count">
                {t("library.importFolder.summary.total", { count: state.summary.total_found })}
              </p>
              <p className="import-count">
                {t("library.importFolder.summary.imported", { count: state.summary.imported })}
              </p>
              <p className="import-count">
                {t("library.importFolder.summary.skipped", { count: state.summary.skipped.length })}
              </p>
              <p className="import-count">
                {t("library.importFolder.summary.failed", { count: state.summary.failed.length })}
              </p>
              <IssueList issues={state.summary.skipped} labelKey="library.importFolder.summary.skippedList" />
              <IssueList issues={state.summary.failed} labelKey="library.importFolder.summary.failedList" />
            </div>
          ) : null}

          <div className="form-actions">
            <button
              type="submit"
              className="button-primary"
              disabled={busy || folderPath.trim() === ""}
            >
              {busy ? t("library.importFolder.submitting") : t("library.importFolder.submit")}
            </button>
            <button type="button" className="button-secondary" onClick={onClose} disabled={busy}>
              {t("common.cancel")}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
