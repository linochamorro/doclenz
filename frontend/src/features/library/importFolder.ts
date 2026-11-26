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

/** Devuelve solo el nombre de archivo, sin componentes de ruta del servidor. */
export function safeDisplayName(name: string): string {
  const base = name.split(PATH_SEPARATORS).pop() ?? "";
  const trimmed = base.trim();
  return trimmed.length > MAX_NAME_LENGTH
    ? `${trimmed.slice(0, MAX_NAME_LENGTH - 1)}…`
    : trimmed;
}
