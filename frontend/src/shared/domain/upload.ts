/**
 * Validación de extensiones en cliente (RF-02).
 * La comprobación definitiva de magic bytes y tamaño real la hace el backend.
 */

export const ALLOWED_EXTENSIONS: readonly string[] = [
  "pdf",
  "txt",
  "md",
  "png",
  "jpg",
  "jpeg",
  "webp",
  "bmp",
  "tif",
  "tiff",
  "gif",
  "heic",
  "heif",
];

/** Devuelve la extensión en minúsculas y sin punto, o "" si no existe. */
export function extensionOf(filename: string): string {
  const trimmed = filename.trim();
  const dot = trimmed.lastIndexOf(".");
  return dot < 0 || dot === trimmed.length - 1 ? "" : trimmed.slice(dot + 1).toLowerCase();
}

export function isAllowedExtension(filename: string): boolean {
  return ALLOWED_EXTENSIONS.includes(extensionOf(filename));
}
