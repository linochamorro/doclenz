/**
 * Modal «Importar carpeta» (RF-02b, F05-T00 · IMP6-T02 CA-02).
 *
 * `IMP11-T03`: el diálogo tiene un **único origen**, la carpeta elegida con
 * `webkitdirectory`, con su nota de confirmación local, el checkbox de
 * subcarpetas, los límites del lote y la ruta manual plegable. «Seleccionar
 * archivos» se retiró: los archivos sueltos se cargan desde la DropZone.
 * Se mantienen el progreso real archivo por archivo y los estados
 * normal/carga/éxito/error.
 *
 * Dirección A · Mesa de trabajo Navy: superficies planas, tokens semánticos,
 * tipografía Lexend/Source Sans 3 y cero gradientes. Muestra únicamente nombres
 * saneados y razones traducidas: nunca rutas del servidor ni `detail`/`str(exc)`.
 */

import { useEffect, useRef, useState, type ChangeEvent, type FormEvent } from "react";

import { useFocusTrap } from "../../../shared/a11y/useFocusTrap";
import type {
  BatchProgress,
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
  | { kind: "loading"; progress?: BatchProgress }
  | { kind: "success"; summary: ImportFolderSummary }
  | { kind: "error"; messageKey: TranslationKey };

export interface ImportFolderDialogProps {
  state: ImportFolderState;
  /** Ruta manual (opción secundaria y compatibilidad con el lote local). */
  onImport: (payload: { folder_path: string; recursive: boolean }) => void;
  /** Selección nativa de carpeta; `useImportBatch` filtra la profundidad. */
  onImportBatch?: (payload: { files: File[]; recursive: boolean }) => void;
  onClose: () => void;
  /**
   * IMP12-T02 (`CA-02`): intenta el diálogo nativo del SO. `undefined` cuando
   * el entorno no lo ofrece (el botón conserva el input `webkitdirectory`).
   */
  onPickNativeFolder?: () => Promise<NativeFolderPickResult>;
  /** Preview sin rutas de la carpeta elegida; recalcula con «subcarpetas». */
  onPreviewNativeFolder?: (payload: {
    folder_path: string;
    recursive: boolean;
  }) => Promise<NativeFolderPreviewResult>;
}

/** Resultado del selector nativo, ya normalizado y sin exponer excepciones. */
export type NativeFolderPickResult =
  | { kind: "picked"; folderPath: string }
  | { kind: "cancelled" }
  | { kind: "unsupported" }
  | { kind: "error" };

/** Preview nativo: nombre saneado y conteos, o clave i18n estable de error. */
export type NativeFolderPreviewResult =
  | {
      kind: "ready";
      folderName: string;
      supportedCount: number;
      ignoredCount: number;
      issues: ImportFolderIssue[];
    }
  | { kind: "error"; messageKey: TranslationKey };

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

/**
 * `CA-02`: barra determinada con texto vivo. `processed` es 0-based antes de
 * subir el archivo `processed + 1`; al 100 % llega con `currentName` vacío.
 */
function BatchProgressMeter({ progress }: { progress: BatchProgress }) {
  const { t } = useI18n();
  const total = Math.max(0, progress.total);
  const processed = Math.max(0, Math.min(progress.processed, total || progress.processed));
  const percent = total > 0 ? Math.round((processed / total) * 100) : 0;
  const hasName = progress.currentName.trim() !== "";
  const done = total > 0 && processed >= total && !hasName;
  const stopped = total > 0 && processed < total && !hasName;

  let text: string;
  if (done) {
    text = t("library.importFolder.progress.done", { total });
  } else if (stopped) {
    text = t("library.importFolder.progress.stopped", { processed, total });
  } else if (hasName) {
    text = t("library.importFolder.progress.live", {
      current: Math.min(processed + 1, total),
      total,
      percent,
      name: safeDisplayName(progress.currentName),
    });
  } else {
    text = t("library.importFolder.progress.preparing");
  }

  return (
    <div className="import-progress">
      <progress
        className="import-progress-bar"
        data-testid="import-progress"
        aria-label={t("library.importFolder.progress.label")}
        value={processed}
        max={total}
        aria-valuenow={processed}
        aria-valuemin={0}
        aria-valuemax={total}
      />
      <span
        className="import-progress-text"
        data-testid="import-progress-text"
        aria-live="polite"
      >
        {text}
      </span>
    </div>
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
  onPickNativeFolder,
  onPreviewNativeFolder,
}: ImportFolderDialogProps) {
  const { t } = useI18n();
  const [folderPath, setFolderPath] = useState("");
  const [recursive, setRecursive] = useState(false);
  const [folderFiles, setFolderFiles] = useState<File[]>([]);
  const [selection, setSelection] = useState<FolderSelectionSummary | null>(null);
  // `IMP12-T02` (`CA-02`): la ruta nativa vive solo en una ref; nunca se pinta.
  const nativePathRef = useRef<string | null>(null);
  const [nativePreview, setNativePreview] = useState<
    Extract<NativeFolderPreviewResult, { kind: "ready" }> | null
  >(null);
  const [nativeErrorKey, setNativeErrorKey] = useState<TranslationKey | null>(null);
  const [picking, setPicking] = useState(false);
  const [pickerSource, setPickerSource] = useState<"none" | "native" | "input">("none");
  const mountedRef = useRef(true);
  const dialogRef = useRef<HTMLDivElement>(null);
  const selectFolderRef = useRef<HTMLButtonElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  useFocusTrap({
    active: true,
    containerRef: dialogRef,
    onClose,
    initialFocusRef: selectFolderRef,
  });

  const busy = state.kind === "loading";
  const batchReady = selection !== null && selection.supportedCount > 0 && !selection.errorKey;
  const nativeReady = nativePreview !== null && nativePreview.supportedCount > 0;
  const manualReady = folderPath.trim() !== "";
  const canSubmit = !busy && !picking && (nativeReady || batchReady || manualReady);

  /**
   * `IMP6-T03-A02`: se conserva siempre el resumen (también con 0 archivos)
   * para que «No se seleccionó ninguna carpeta» sea alcanzable.
   */
  function applySelection(files: File[], nextRecursive: boolean) {
    setFolderFiles(files);
    setSelection(summarizeFolderSelection(files, nextRecursive));
  }

  /**
   * `CA-02`: recalcula el preview de la carpeta nativa (también al cambiar
   * «Incluir subcarpetas»). Un fallo invalida la ruta y muestra una clave i18n
   * estable, sin rutas ni detalles internos.
   */
  async function refreshNativePreview(nextRecursive: boolean): Promise<void> {
    const path = nativePathRef.current;
    if (!path || !onPreviewNativeFolder) {
      return;
    }
    try {
      const result = await onPreviewNativeFolder({ folder_path: path, recursive: nextRecursive });
      if (!mountedRef.current) {
        return;
      }
      if (result.kind === "ready") {
        setNativePreview(result);
        setNativeErrorKey(null);
        setPickerSource("native");
      } else {
        nativePathRef.current = null;
        setNativePreview(null);
        setNativeErrorKey(result.messageKey);
      }
    } catch {
      if (!mountedRef.current) {
        return;
      }
      nativePathRef.current = null;
      setNativePreview(null);
      setNativeErrorKey("library.importFolder.native.previewError");
    }
  }

  /**
   * `CA-02`: un solo gesto. Picker nativo cuando el entorno lo soporta; si no
   * (o si falla) cae transparente al input `webkitdirectory`. Cancelar no
   * cambia nada.
   */
  async function handleSelectFolder(): Promise<void> {
    if (!onPickNativeFolder) {
      setPickerSource("input");
      fileInputRef.current?.click();
      return;
    }
    setPicking(true);
    setNativeErrorKey(null);
    try {
      const pick = await onPickNativeFolder();
      if (!mountedRef.current) {
        return;
      }
      if (pick.kind === "picked") {
        nativePathRef.current = pick.folderPath;
        // La selección por archivos y la ruta manual dejan de aplicar.
        setFolderFiles([]);
        setSelection(null);
        setFolderPath("");
        await refreshNativePreview(recursive);
        return;
      }
      if (pick.kind === "cancelled") {
        return;
      }
      // `unsupported` o `error`: fallback transparente al input actual.
      nativePathRef.current = null;
      setNativePreview(null);
      setPickerSource("input");
      fileInputRef.current?.click();
    } catch {
      if (!mountedRef.current) {
        return;
      }
      nativePathRef.current = null;
      setNativePreview(null);
      setPickerSource("input");
      fileInputRef.current?.click();
    } finally {
      if (mountedRef.current) {
        setPicking(false);
      }
    }
  }

  // Cancelar el explorador nativo no dispara `change`; el evento `cancel` de
  // `<input type="file">` deja el aviso visible y deshabilita «Importar».
  useEffect(() => {
    const input = fileInputRef.current;
    if (!input) {
      return;
    }
    const handleCancel = () => {
      applySelection([], recursive);
    };
    input.addEventListener("cancel", handleCancel);
    return () => input.removeEventListener("cancel", handleCancel);
  }, [recursive]);

  function handleFolderChange(event: ChangeEvent<HTMLInputElement>) {
    applySelection(Array.from(event.target.files ?? []), recursive);
  }

  function handleRecursiveChange(next: boolean) {
    setRecursive(next);
    if (nativePathRef.current) {
      void refreshNativePreview(next);
      return;
    }
    if (folderFiles.length > 0) {
      setSelection(summarizeFolderSelection(folderFiles, next));
    }
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!canSubmit) {
      return;
    }
    if (nativePathRef.current && nativeReady) {
      onImport({ folder_path: nativePathRef.current, recursive });
      return;
    }
    if (batchReady && selection) {
      onImportBatch?.({ files: folderFiles, recursive });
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

        <form className="import-folder-form" onSubmit={handleSubmit}>
          {/*
            `IMP18-T02` (`CA-02`): en escritorio los límites ocupan la columna
            izquierda y la selección/resumen/progreso la derecha. Así el modal
            completo y los botones inferiores caben sin scroll vertical.
          */}
          <div
            className="import-folder-layout"
            data-testid="import-folder-layout"
          >
            <div className="import-folder-column import-folder-column-side">
              <div
                className="import-limits"
                role="note"
                aria-label={t("library.importFolder.limits.title")}
              >
                <strong>{t("library.importFolder.limits.title")}</strong>
                <p>{t("library.importFolder.limits.text")}</p>
              </div>
            </div>

            <div className="import-folder-column import-folder-column-main">
              <div className="import-origin">
                <div
                  className="import-folder-picker"
                  data-testid="import-folder-picker"
                  data-picker-source={pickerSource}
                >
                  <button
                    ref={selectFolderRef}
                    type="button"
                    className="button-secondary"
                    data-testid="import-folder-select"
                    onClick={() => {
                      void handleSelectFolder();
                    }}
                    disabled={busy || picking}
                    aria-describedby="import-folder-hint"
                  >
                    {picking
                      ? t("library.importFolder.native.picking")
                      : t("library.importFolder.selectFolder")}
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
                    onChange={handleFolderChange}
                    {...DIRECTORY_INPUT_ATTRIBUTES}
                  />
                </div>
                <p className="import-origin-note" id="import-folder-hint">
                  {pickerSource === "native"
                    ? t("library.importFolder.native.hint")
                    : t("library.importFolder.folderPermissionNote")}
                </p>
              </div>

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

              {nativeErrorKey ? (
                <p className="form-error" role="alert" data-testid="import-native-error">
                  {t(nativeErrorKey)}
                </p>
              ) : null}

              {nativePreview ? (
                <div
                  className="import-folder-selection import-native-preview"
                  role="group"
                  aria-label={t("library.importFolder.selection.label")}
                  data-testid="import-native-preview"
                >
                  <p className="import-folder-name" data-testid="import-native-preview-name">
                    {t("library.importFolder.selection.folder", {
                      name: nativePreview.folderName,
                    })}
                  </p>
                  <p className="import-count" data-testid="import-native-preview-supported">
                    {t("library.importFolder.selection.supported", {
                      count: nativePreview.supportedCount,
                    })}
                  </p>
                  <p className="import-count" data-testid="import-native-preview-ignored">
                    {t("library.importFolder.selection.ignored", {
                      count: nativePreview.ignoredCount,
                    })}
                  </p>
                  <IssueList
                    issues={nativePreview.issues}
                    labelKey="library.importFolder.native.issues"
                  />
                </div>
              ) : null}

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

              {state.kind === "loading" ? (
                state.progress ? (
                  <div role="status">
                    <p className="state-loading">{t("library.importFolder.submitting")}</p>
                    <BatchProgressMeter progress={state.progress} />
                  </div>
                ) : (
                  <div className="import-progress" role="status" aria-live="polite">
                    <p className="state-loading">{t("library.importFolder.submitting")}</p>
                    {/*
                      Ruta manual: la API devuelve el resumen en una sola respuesta,
                      así que el avance real es desconocido. La barra es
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
                )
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
                    {t("library.importFolder.summary.total", {
                      count: state.summary.total_found,
                    })}
                  </p>
                  <p className="import-count">
                    {t("library.importFolder.summary.imported", {
                      count: state.summary.imported,
                    })}
                  </p>
                  <p className="import-count">
                    {t("library.importFolder.summary.skipped", {
                      count: state.summary.skipped.length,
                    })}
                  </p>
                  <p className="import-count">
                    {t("library.importFolder.summary.failed", {
                      count: state.summary.failed.length,
                    })}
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
            </div>
          </div>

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
