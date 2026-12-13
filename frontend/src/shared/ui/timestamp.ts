/**
 * IMP11-T01 (`CA-03`) — formato visible de `documents.created_at`.
 *
 * El backend persiste `created_at` en UTC (`func.now()`). El ISO puede llegar
 * con zona (`Z`/`±hh:mm`) o sin ella; en este último caso se interpreta como
 * UTC. La UI convierte el instante a la zona del navegador (o a `timeZone`
 * cuando se pasa, útil en pruebas) y muestra `DD-MM-AAAA HH:MM`
 * (`IMP19-T02`, `CA-03`). La ISO original permanece en `<time dateTime>`.
 */

/** Fecha + hora ISO; las fracciones y la zona son opcionales. */
const TIMESTAMP_PATTERN = /^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?$/i;
/** Zona explícita al final del valor (`Z` u offset numérico). */
const ZONE_PATTERN = /(?:Z|[+-]\d{2}:?\d{2})$/i;

/** Devuelve `DD-MM-AAAA HH:MM` en la zona indicada o `null` si no es válido. */
export function formatUploadedAt(
  value: string | null | undefined,
  timeZone?: string,
): string | null {
  if (typeof value !== "string") {
    return null;
  }
  const text = value.trim();
  if (!TIMESTAMP_PATTERN.test(text)) {
    return null;
  }
  // Sin zona explícita el backend habla UTC: se marca antes de parsear para
  // que `Date` no lo interprete como hora local.
  const normalized = text.replace(" ", "T");
  const iso = ZONE_PATTERN.test(normalized) ? normalized : `${normalized}Z`;
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) {
    return null;
  }
  try {
    const parts = new Intl.DateTimeFormat("en-CA", {
      ...(timeZone ? { timeZone } : {}),
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      hourCycle: "h23",
    }).formatToParts(date);
    const part = (type: Intl.DateTimeFormatPartTypes) =>
      parts.find((candidate) => candidate.type === type)?.value ?? "";
    const year = part("year").padStart(4, "0");
    const month = part("month");
    const day = part("day");
    const hour = part("hour");
    const minute = part("minute");
    if (!year || !month || !day || !hour || !minute) {
      return null;
    }
    return `${day}-${month}-${year} ${hour}:${minute}`;
  } catch {
    // `timeZone` inválida u otra restricción de `Intl`: no se inventa fecha.
    return null;
  }
}
