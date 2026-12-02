/**
 * Utilidades puras del modal «Importar carpeta» (RF-02b).
 *
 * El backend devuelve nombres saneados y códigos `reason` estables (Auditoría
 * PRE-07). Esta capa añade defensa en profundidad: nunca muestra rutas del
 * servidor ni `detail`/`str(exc)`, y traduce cada código a una clave i18n.
 */

import type { TranslationKey } from "../../shared/i18n/dictionaries";

const REASON_KEYS: Record<string, TranslationKey> = {
  // IMP-T03: códigos propios del clasificador SUNAT (POST-02 de P-05a).
  NOT_A_RECEIPT: "library.importFolder.reason.NOT_A_RECEIPT",
  UNREADABLE_RECEIPT: "library.importFolder.reason.UNREADABLE_RECEIPT",
  FILE_TOO_LARGE: "library.importFolder.reason.FILE_TOO_LARGE",
  UNSUPPORTED_EXTENSION: "library.importFolder.reason.UNSUPPORTED_MEDIA_TYPE",
  UNSUPPORTED_MEDIA_TYPE: "library.importFolder.reason.UNSUPPORTED_MEDIA_TYPE",
  PATH_OUTSIDE_ROOT: "library.importFolder.reason.PATH_OUTSIDE_ROOT",
  SYMLINK_ESCAPE: "library.importFolder.reason.SYMLINK_ESCAPE",
  QUOTA_EXCEEDED: "library.importFolder.reason.QUOTA_EXCEEDED",
  OCR_FAILED: "library.importFolder.reason.OCR_FAILED",
  INVALID_PATH: "library.importFolder.reason.INVALID_PATH",
  DIRECTORY_NOT_FOUND: "library.importFolder.reason.DIRECTORY_NOT_FOUND",
  TOO_MANY_FILES: "library.importFolder.reason.TOO_MANY_FILES",
  DEPTH_EXCEEDED: "library.importFolder.reason.DEPTH_EXCEEDED",
  DISK_RESERVE_PROTECTED: "library.importFolder.reason.DISK_RESERVE_PROTECTED",
  // IMP5-T03 (`D08`): códigos reales del backend que antes caían en UNKNOWN.
  INVALID_UPLOAD: "library.importFolder.reason.INVALID_UPLOAD",
  UNREADABLE_FILE: "library.importFolder.reason.UNREADABLE_FILE",
  NOT_A_REGULAR_FILE: "library.importFolder.reason.NOT_A_REGULAR_FILE",
  FOLDER_UNREADABLE: "library.importFolder.reason.FOLDER_UNREADABLE",
  PERSISTENCE_FAILED: "library.importFolder.reason.PERSISTENCE_FAILED",
  BATCH_TOO_LARGE: "library.importFolder.reason.BATCH_TOO_LARGE",
  BATCH_TIME_BUDGET_EXCEEDED: "library.importFolder.reason.BATCH_TIME_BUDGET_EXCEEDED",
  FOLDER_NOT_FOUND: "library.importFolder.reason.FOLDER_NOT_FOUND",
  NOT_A_DIRECTORY: "library.importFolder.reason.NOT_A_DIRECTORY",
  PROTECTED_PATH: "library.importFolder.reason.PROTECTED_PATH",
  PATH_OUTSIDE_ALLOWED_ROOT: "library.importFolder.reason.PATH_OUTSIDE_ALLOWED_ROOT",
  INVALID_FOLDER_PATH: "library.importFolder.reason.INVALID_FOLDER_PATH",
  UNSUPPORTED_PATH_FORM: "library.importFolder.reason.UNSUPPORTED_PATH_FORM",
  STORAGE_UNAVAILABLE: "library.importFolder.reason.STORAGE_UNAVAILABLE",
};

/**
 * Códigos de error de la **petición** de importación (respuesta 4xx/5xx del
 * endpoint, no de cada archivo) con mensajes accionables para el diálogo.
 */
const REQUEST_ERROR_KEYS: Record<string, TranslationKey> = {
  FOLDER_NOT_FOUND: "library.importFolder.error.folderNotFound",
  NOT_A_DIRECTORY: "library.importFolder.error.notADirectory",
  PROTECTED_PATH: "library.importFolder.error.protectedPath",
  PATH_OUTSIDE_ALLOWED_ROOT: "library.importFolder.error.pathOutsideRoot",
  INVALID_FOLDER_PATH: "library.importFolder.error.invalidPath",
  UNSUPPORTED_PATH_FORM: "library.importFolder.error.unsupportedPathForm",
  SYMLINK_ESCAPE: "library.importFolder.error.symlinkEscape",
  QUOTA_EXCEEDED: "library.importFolder.error.quotaExceeded",
  DISK_RESERVE_PROTECTED: "library.importFolder.error.diskReserve",
  STORAGE_UNAVAILABLE: "library.importFolder.error.storageUnavailable",
  // IMP7-T02 (`CA-01`/`CA-02`): límites del lote secuencial.
  TOO_MANY_FILES: "library.importFolder.error.tooManyFiles",
  BATCH_TOO_LARGE: "library.importFolder.error.batchTooLarge",
};

const UNKNOWN_REASON_KEY: TranslationKey = "library.importFolder.reason.UNKNOWN";
const UNKNOWN_WARNING_KEY: TranslationKey = "receiptWarning.UNKNOWN";
const PATH_SEPARATORS = /[\\/]/;
const MAX_NAME_LENGTH = 120;

const WARNING_KEYS: Record<string, TranslationKey> = {
  MISSING_ISSUER_RUC: "receiptWarning.MISSING_ISSUER_RUC",
  TOTAL_MISMATCH: "receiptWarning.TOTAL_MISMATCH",
  INVALID_RUC_CHECK_DIGIT: "receiptWarning.INVALID_RUC_CHECK_DIGIT",
  MISSING_ISSUE_DATE: "receiptWarning.MISSING_ISSUE_DATE",
};

/** Traduce un código de alerta de validación a su clave i18n. */
export function warningTranslationKey(warning: string): TranslationKey {
  return WARNING_KEYS[warning] ?? UNKNOWN_WARNING_KEY;
}

/** Único mensaje de error expuesto en la UI; el servidor nunca se muestra. */
export const IMPORT_NETWORK_ERROR_KEY: TranslationKey = "library.importFolder.error.network";

/** Traduce un código `reason` del resumen a una clave del diccionario tipado. */
export function reasonTranslationKey(reason: string): TranslationKey {
  return REASON_KEYS[reason] ?? UNKNOWN_REASON_KEY;
}

/**
 * Traduce el error de la petición de importación (no de un archivo concreto).
 * `ApiError.code` ya transporta el código estable del backend; cualquier otro
 * fallo conserva el aviso genérico de red.
 */
export function importRequestErrorKey(error: unknown): TranslationKey {
  const record = typeof error === "object" && error !== null ? (error as { code?: unknown }) : null;
  const code = typeof record?.code === "string" ? record.code.toUpperCase() : "";
  return REQUEST_ERROR_KEYS[code] ?? IMPORT_NETWORK_ERROR_KEY;
}

/** Devuelve solo el nombre de archivo, sin componentes de ruta del servidor. */
export function safeDisplayName(name: string): string {
  const base = name.split(PATH_SEPARATORS).pop() ?? "";
  const trimmed = base.trim();
  return trimmed.length > MAX_NAME_LENGTH
    ? `${trimmed.slice(0, MAX_NAME_LENGTH - 1)}…`
    : trimmed;
}

/* ------------------- IMP6-T02 (CA-02): selector nativo --------------------- */

/** Límites del lote (`import-batch`), replicados en cliente para avisar antes. */
export const BATCH_MAX_FILES = 200;
export const BATCH_MAX_FILE_BYTES = 50 * 1024 * 1024;
export const BATCH_MAX_TOTAL_BYTES = 512 * 1024 * 1024;
/** `MAX_IMPORT_DEPTH = 5` del backend para `import-folder`. */
export const BATCH_MAX_DEPTH = 5;

const SUPPORTED_BATCH_EXTENSIONS = new Set(["pdf", "png", "jpg", "jpeg", "webp"]);

/** Extensión en minúsculas, sin punto; cadena vacía si no hay. */
export function batchFileExtension(name: string): string {
  const dot = name.lastIndexOf(".");
  return dot >= 0 ? name.slice(dot + 1).toLowerCase() : "";
}

/**
 * Profundidad de carpeta del archivo elegido con `webkitdirectory`
 * (raíz de la carpeta = 0). `null` cuando la selección no aporta jerarquía.
 */
export function batchFileDepth(file: File): number | null {
  const relative = file.webkitRelativePath;
  if (!relative) {
    return null;
  }
  return Math.max(0, relative.split("/").length - 2);
}

/** Origen de la selección del modal (`CA-01`): archivos sueltos o carpeta. */
export type BatchSelectionSource = "files" | "folder";

/** Resumen previo a importar: origen, conteos y error accionable. */
export interface FolderSelectionSummary {
  source: BatchSelectionSource;
  folderName: string | null;
  isFolder: boolean;
  supported: File[];
  supportedCount: number;
  ignoredCount: number;
  totalBytes: number;
  errorKey: TranslationKey | null;
}

/**
 * Evalúa la selección nativa **antes** de llamar a `useImportBatchSequential`.
 * El envío real vuelve a filtrar con `selectBatchFiles` (fuente única de la
 * profundidad); aquí solo se anticipa el mismo resultado para informar al
 * usuario y bloquear lotes inválidos.
 *
 * `source: "files"` no tiene jerarquía: todos los archivos están en alcance y
 * nunca se evalúa «no es una carpeta». `source: "folder"` conserva la regla de
 * profundidad (1 nivel, o hasta 5 con recursivo).
 */
export function summarizeBatchSelection(
  files: Iterable<File>,
  recursive: boolean,
  source: BatchSelectionSource,
): FolderSelectionSummary {
  const list = Array.from(files);
  const isFolder =
    source === "folder" &&
    list.length > 0 &&
    list.every(
      (file) => typeof file.webkitRelativePath === "string" && file.webkitRelativePath !== "",
    );
  const folderName =
    isFolder && list[0]?.webkitRelativePath
      ? list[0].webkitRelativePath.split("/")[0]
      : null;

  const inScope =
    source === "files"
      ? list
      : list.filter((file) => {
          const depth = batchFileDepth(file);
          return depth !== null && depth <= BATCH_MAX_DEPTH && (recursive || depth === 0);
        });
  const candidates = inScope.filter((file) =>
    SUPPORTED_BATCH_EXTENSIONS.has(batchFileExtension(file.name)),
  );
  const supported = candidates.filter((file) => file.size <= BATCH_MAX_FILE_BYTES);
  const totalBytes = supported.reduce((sum, file) => sum + file.size, 0);

  let errorKey: TranslationKey | null = null;
  if (list.length === 0) {
    errorKey =
      source === "files"
        ? "library.importFolder.selection.emptyFiles"
        : "library.importFolder.selection.empty";
  } else if (source === "folder" && !isFolder) {
    errorKey = "library.importFolder.selection.notAFolder";
  } else if (supported.length > BATCH_MAX_FILES) {
    errorKey = "library.importFolder.selection.tooMany";
  } else if (candidates.some((file) => file.size > BATCH_MAX_FILE_BYTES)) {
    errorKey = "library.importFolder.selection.tooLargeFile";
  } else if (totalBytes > BATCH_MAX_TOTAL_BYTES) {
    errorKey = "library.importFolder.selection.tooLargeTotal";
  } else if (supported.length === 0) {
    errorKey =
      source === "files"
        ? "library.importFolder.selection.noSupportedFiles"
        : "library.importFolder.selection.noSupported";
  }

  return {
    source,
    folderName,
    isFolder,
    supported,
    supportedCount: supported.length,
    ignoredCount: list.length - supported.length,
    totalBytes,
    errorKey,
  };
}

/** Compatibilidad: la carpeta mantiene exactamente la regla histórica. */
export function summarizeFolderSelection(
  files: Iterable<File>,
  recursive: boolean,
): FolderSelectionSummary {
  return summarizeBatchSelection(files, recursive, "folder");
}
