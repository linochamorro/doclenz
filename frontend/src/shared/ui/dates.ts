/**
 * IMP19-T02 (`CA-03`) — fechas visibles y editables en `DD-MM-AAAA`.
 *
 * Regla de oro: la API, la base de datos y los parámetros de consulta siguen en
 * ISO `YYYY-MM-DD`. Este módulo es la **única** conversión de presentación e
 * entrada de la UI:
 *
 * - `formatDateDMY(value)`: ISO válido → `DD-MM-AAAA`; vacío o inválido → `null`.
 * - `parseDateDMYToISO(value)`: `DD-MM-AAAA` con calendario real → ISO; vacío →
 *   `""` (el llamador lo traduce a `null` en el PATCH); inválido → `null`.
 *
 * La validación es estricta: dos dígitos por campo, meses 01..12 y días reales
 * del mes (`30-02-2026` y `32-01-2026` se rechazan). Un ISO `2026-05-22` o
 * texto libre tampoco son entrada válida para un campo de fecha de la UI.
 */

const ISO_DATE_PATTERN = /^(\d{4})-(\d{2})-(\d{2})$/;
const DMY_PATTERN = /^(\d{2})-(\d{2})-(\d{4})$/;

/** Comprueba un día real del calendario gregoriano (UTC, sin desbordes). */
function isRealDate(year: number, month: number, day: number): boolean {
  if (year < 1000 || year > 9999 || month < 1 || month > 12 || day < 1 || day > 31) {
    return false;
  }
  const candidate = new Date(Date.UTC(year, month - 1, day));
  return (
    candidate.getUTCFullYear() === year &&
    candidate.getUTCMonth() === month - 1 &&
    candidate.getUTCDate() === day
  );
}

/**
 * Convierte un ISO `YYYY-MM-DD` (o el inicio de un instante ISO-8601) a
 * `DD-MM-AAAA`. Cualquier valor vacío, no textual o con fecha inexistente
 * devuelve `null` para que la vista decida su propio marcador (`—`).
 */
export function formatDateDMY(value: string | null | undefined): string | null {
  if (typeof value !== "string") {
    return null;
  }
  const text = value.trim();
  if (text === "") {
    return null;
  }
  const datePart = text.slice(0, 10);
  // Solo se acepta el día o un instante ISO que empiece por él.
  if (text.length > 10 && text.charAt(10) !== "T" && text.charAt(10) !== " ") {
    return null;
  }
  const match = ISO_DATE_PATTERN.exec(datePart);
  if (!match) {
    return null;
  }
  const year = Number(match[1]);
  const month = Number(match[2]);
  const day = Number(match[3]);
  if (!isRealDate(year, month, day)) {
    return null;
  }
  return `${match[3]}-${match[2]}-${match[1]}`;
}

/**
 * Convierte `DD-MM-AAAA` a ISO `YYYY-MM-DD` con validación estricta de
 * calendario. Vacío → `""` (el formulario lo envía como `null`); inválido →
 * `null` (el formulario muestra el error y no hace PATCH).
 */
export function parseDateDMYToISO(value: string | null | undefined): string | null {
  if (value === null || value === undefined) {
    return "";
  }
  const text = value.trim();
  if (text === "") {
    return "";
  }
  const match = DMY_PATTERN.exec(text);
  if (!match) {
    return null;
  }
  const day = Number(match[1]);
  const month = Number(match[2]);
  const year = Number(match[3]);
  if (!isRealDate(year, month, day)) {
    return null;
  }
  return `${match[3]}-${match[2]}-${match[1]}`;
}
