/**
 * IMP11-T01 (`CA-03`) — formato visible de `documents.created_at`.
 *
 * El backend entrega un `datetime` ISO (`2026-11-10T10:05:00`, con o sin zona).
 * La UI muestra `YYYY-MM-DD HH:MM` sin reinterpretar la zona horaria del
 * navegador: el mismo instante almacenado se presenta tal cual, evitando
 * desfases entre la Biblioteca, el visor y la hoja Excel.
 */

const TIMESTAMP_PATTERN = /^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2})/;

/** Devuelve `YYYY-MM-DD HH:MM` o `null` si el valor no es utilizable. */
export function formatUploadedAt(value: string | null | undefined): string | null {
  if (typeof value !== "string") {
    return null;
  }
  const match = TIMESTAMP_PATTERN.exec(value.trim());
  if (!match) {
    return null;
  }
  return `${match[1]} ${match[2]}`;
}
