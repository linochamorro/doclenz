/**
 * Reglas de cuota y validación de subida (RF-02 / RF-09).
 * Toda la lógica es pura y determinista para poder verificarse con TDD.
 */

/** Límite máximo por archivo: 50 MiB. */
export const MAX_UPLOAD_BYTES = 50 * 1024 * 1024;

/** Umbral de aviso visual de cuota: 85 %. */
export const QUOTA_ALERT_RATIO = 0.85;

export type QuotaLevel = "ok" | "alert" | "blocked";

const BYTES_PER_MB = 1024 * 1024;

/** Porcentaje de uso de la cuota, redondeado y acotado a [0, 100]. */
export function quotaPercent(usedMb: number, quotaMb: number): number {
  if (!Number.isFinite(usedMb) || !Number.isFinite(quotaMb) || quotaMb <= 0) {
    return 0;
  }
  const ratio = usedMb / quotaMb;
  if (!Number.isFinite(ratio)) {
    return 0;
  }
  return Math.max(0, Math.min(100, Math.round(ratio * 100)));
}

/** Nivel de cuota: bloqueo al 100 %, alerta desde el 85 %, ok en el resto. */
export function quotaLevel(usedMb: number, quotaMb: number): QuotaLevel {
  if (!Number.isFinite(usedMb) || !Number.isFinite(quotaMb) || quotaMb <= 0) {
    return "blocked";
  }
  const ratio = usedMb / quotaMb;
  if (!Number.isFinite(ratio) || ratio >= 1) {
    return "blocked";
  }
  if (ratio >= QUOTA_ALERT_RATIO) {
    return "alert";
  }
  return "ok";
}

/** Validación combinada de tamaño de archivo y cuota disponible. */
export function validateUpload(
  file: { size: number; name: string },
  usedMb: number,
  quotaMb: number,
): { ok: true } | { ok: false; reason: "file_too_large" | "quota_exceeded" } {
  if (!Number.isFinite(file.size) || file.size > MAX_UPLOAD_BYTES) {
    return { ok: false, reason: "file_too_large" };
  }
  if (quotaLevel(usedMb, quotaMb) === "blocked") {
    return { ok: false, reason: "quota_exceeded" };
  }
  const projectedMb = usedMb + Math.max(0, file.size) / BYTES_PER_MB;
  if (!Number.isFinite(projectedMb) || projectedMb >= quotaMb) {
    return { ok: false, reason: "quota_exceeded" };
  }
  return { ok: true };
}
