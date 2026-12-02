/**
 * Modal «Importar carpeta» (RF-02b, F05-T00 · IMP6-T02 CA-02).
 *
 * Flujo principal: selector nativo de carpetas del sistema operativo
 * (`<input type="file" webkitdirectory multiple />`) con conteo de archivos
 * soportados/ignorados antes de importar. La ruta manual se conserva como
 * opción secundaria para no romper el lote local ya soportado.
 *
 * Dirección A · Mesa de trabajo Navy: superficies planas, tokens semánticos,
 * tipografía Lexend/Source Sans 3 y cero gradientes. Muestra únicamente nombres
 * saneados y razones traducidas: nunca rutas del servidor ni `detail`/`str(exc)`.
 */

import { useEffect, useRef, useState, type ChangeEvent, type FormEvent } from "react";

import { useFocusTrap } from "../../../shared/a11y/useFocusTrap";
import type {
  ImportFolderIssue,
  ImportFolderSummary,
} from "../../../shared/api/v1-planned-types";
import type { TranslationKey } from "../../../shared/i18n/dictionaries";
import { useI18n } from "../../../shared/i18n/I18nProvider";
import {
  reasonTranslationKey,
  safeDisplayName,
  summarizeFolderSelection,
  type FolderSelectionSummary,
} from "../importFolder";

/** Estados explícitos y excluyentes del modal (normal/carga/éxito/error). */
export type ImportFolderState =
  | { kind: "idle" }
  | { kind: "loading" }
  | { kind: "success"; summary: ImportFolderSummary }
  | { kind: "error"; messageKey: TranslationKey };

export interface ImportFolderDialogProps {
  state: ImportFolderState;
  /** Ruta manual (opción secundaria y compatibilidad con el lote local). */
  onImport: (payload: { folder_path: string; recursive: boolean }) => void;
  /** Selección nativa de carpeta; `useImportBatch` filtra la profundidad. */
  onImportBatch?: (payload: { files: File[]; recursive: boolean }) => void;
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

/** Atributos no tipados de React para abrir el explorador de carpetas. */
const DIRECTORY_INPUT_ATTRIBUTES = { webkitdirectory: "", directory: "" } as Record<
  string,
  string
>;

export function ImportFolderDialog({
  state,
  onImport,
  onImportBatch,
  onClose,
}: ImportFolderDialogProps) {
  const { t } = useI18n();
  const [folderPath, setFolderPath] = useState("");
  const [recursive, setRecursive] = useState(false);
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [selection, setSelection] = useState<FolderSelectionSummary | null>(null);
  const dialogRef = useRef<HTMLDivElement>(null);
  const selectFolderRef = useRef<HTMLButtonElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  useFocusTrap({
    active: true,
    containerRef: dialogRef,
    onClose,
    initialFocusRef: selectFolderRef,
  });

  const busy = state.kind === "loading";
  const batchReady = selection !== null && selection.supportedCount > 0 && !selection.errorKey;
  const manualReady = folderPath.trim() !== "";
  const canSubmit = !busy && (batchReady || manualReady);

  /**
   * `IMP6-T03-A02`: se conserva siempre el resumen (también con 0 archivos)
   * para que «No se seleccionó ninguna carpeta» sea alcanzable.
   */
  function applySelection(files: File[], nextRecursive: boolean) {
    setSelectedFiles(files);
    setSelection(summarizeFolderSelection(files, nextRecursive));
  }

  // Cancelar el explorador nativo no dispara `change`; el evento `cancel` de
  // `<input type="file">` deja el aviso visible y deshabilita «Importar».
  useEffect(() => {
    const input = fileInputRef.current;
    if (!input) {
      return;
    }
    const handleCancel = () => {
      setSelectedFiles([]);
      setSelection(summarizeFolderSelection([], recursive));
    };
    input.addEventListener("cancel", handleCancel);
    return () => input.removeEventListener("cancel", handleCancel);
  }, [recursive]);

  function handleFilesChange(event: ChangeEvent<HTMLInputElement>) {
    applySelection(Array.from(event.target.files ?? []), recursive);
  }

  function handleRecursiveChange(next: boolean) {
    setRecursive(next);
    if (selectedFiles.length > 0) {
      setSelection(summarizeFolderSelection(selectedFiles, next));
    }
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!canSubmit) {
      return;
    }
    if (batchReady && selection) {
      onImportBatch?.({ files: selectedFiles, recursive });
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
        <div
          className="import-limits"
          role="note"
          aria-label={t("library.importFolder.limits.title")}
        >
          <strong>{t("library.importFolder.limits.title")}</strong>
          <p>{t("library.importFolder.limits.text")}</p>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="import-folder-picker">
            <button
              ref={selectFolderRef}
              type="button"
              className="button-secondary"
              onClick={() => fileInputRef.current?.click()}
              disabled={busy}
            >
              {t("library.importFolder.selectFolder")}
            </button>
            <input
              ref={fileInputRef}
              data-testid="import-folder-input"
              className="visually-hidden-file"
              type="file"
              multiple
              aria-hidden="true"
              tabIndex={-1}
              disabled={busy}
              onChange={handleFilesChange}
              {...DIRECTORY_INPUT_ATTRIBUTES}
            />
          </div>

          {selection ? (
            <div
              className="import-folder-selection"
              role="group"
              aria-label={t("library.importFolder.selection.label")}
            >
              {selection.folderName ? (
                <p className="import-folder-name">
                  {t("library.importFolder.selection.folder", {
                    name: selection.folderName,
                  })}
                </p>
              ) : null}
              <p className="import-count">
                {t("library.importFolder.selection.supported", {
                  count: selection.supportedCount,
                })}
              </p>
              <p className="import-count">
                {t("library.importFolder.selection.ignored", {
                  count: selection.ignoredCount,
                })}
              </p>
              {selection.errorKey ? (
                <p className="form-error" role="alert">
                  {t(selection.errorKey)}
                </p>
              ) : null}
            </div>
          ) : null}

          <div className="field inline-check">
            <input
              id="import-folder-recursive"
              type="checkbox"
              checked={recursive}
              onChange={(event) => handleRecursiveChange(event.target.checked)}
              disabled={busy}
            />
            <label htmlFor="import-folder-recursive">
              {t("library.importFolder.field.recursive")}
            </label>
          </div>

          <details className="import-folder-manual">
            <summary>{t("library.importFolder.manual.toggle")}</summary>
            <p className="field-hint">{t("library.importFolder.manual.hint")}</p>
            <div className="field">
              <label htmlFor="import-folder-path">
                {t("library.importFolder.field.folderPath")}
              </label>
              <input
                id="import-folder-path"
                type="text"
                value={folderPath}
                onChange={(event) => setFolderPath(event.target.value)}
                disabled={busy}
                aria-describedby="import-folder-path-hint"
              />
              <span id="import-folder-path-hint" className="field-hint">
                {t("library.importFolder.field.folderPathHint")}
              </span>
            </div>
          </details>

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
              <IssueList
                issues={state.summary.skipped}
                labelKey="library.importFolder.summary.skippedList"
              />
              <IssueList
                issues={state.summary.failed}
                labelKey="library.importFolder.summary.failedList"
              />
            </div>
          ) : null}

          <div className="form-actions">
            <button type="submit" className="button-primary" disabled={!canSubmit}>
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
