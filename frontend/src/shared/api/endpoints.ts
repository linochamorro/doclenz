/**
 * Catálogo centralizado de rutas relativas a `/api/v1`.
 * `client.ts` antepona la base, de modo que aquí nunca aparece el prefijo.
 * Contrato: docs/sdd/packages/P-04-frontend-ui.md §2 (F01 + F02 + F03).
 */

import type { ExportReceiptsParams, SearchField } from "./v1-planned-types";

export interface DocumentListParams {
  profile_id?: string | null;
  page?: number;
  page_size?: number;
}

/** Compone una ruta relativa a partir de segmentos codificados. */
function route(...parts: string[]): string {
  return `/${parts.map((part) => encodeURIComponent(part)).join("/")}`;
}

/** Añade un parámetro solo cuando tiene contenido real (no `null`/vacío). */
function setIfActive(
  search: URLSearchParams,
  key: string,
  value: string | number | null | undefined,
): void {
  if (value === null || value === undefined) {
    return;
  }
  const text = String(value).trim();
  if (text.length > 0) {
    search.set(key, text);
  }
}

export const endpoints = {
  /** `IMP22-T02` (`CA-02`): salud pública con `version` activa. */
  health: () => route("health"),
  login: () => route("auth", "login"),
  logout: () => route("auth", "logout"),
  me: () => route("auth", "me"),
  preferences: () => route("auth", "me", "preferences"),
  users: () => route("users"),
  user: (id: string) => route("users", id),

  documents: (params?: DocumentListParams) => {
    const search = new URLSearchParams();
    if (params?.profile_id != null) {
      search.set("profile_id", params.profile_id);
    }
    if (params?.page != null) {
      search.set("page", String(params.page));
    }
    if (params?.page_size != null) {
      search.set("page_size", String(params.page_size));
    }
    const query = search.toString();
    const path = route("documents");
    return query ? `${path}?${query}` : path;
  },
  document: (id: string) => route("documents", id),
  documentDownload: (id: string) => route("documents", id, "download"),
  documentFields: (id: string) => route("documents", id, "fields"),
  /** IMP-T03: edición estructurada de la ficha del comprobante. */
  documentReceipt: (id: string) => route("documents", id, "receipt"),
  /**
   * IMP4-T02 / IMP5-T02: vista previa visual del documento (imagen o página
   * de PDF). `page` selecciona la página exacta (`?page=N`) y `thumbnail`
   * solicita la miniatura usada por la revisión del lote.
   */
  documentPreview: (id: string, page?: number, thumbnail?: boolean) => {
    const search = new URLSearchParams();
    if (page != null) {
      search.set("page", String(page));
    }
    if (thumbnail) {
      search.set("thumbnail", "true");
    }
    const query = search.toString();
    const path = route("documents", id, "preview");
    return query ? `${path}?${query}` : path;
  },
  /** IMP4-T02: confirma borradores en lote. */
  confirmBatch: () => route("documents", "confirm-batch"),
  /**
   * IMP10-T01 (`CA-05`): borrado en lote con RBAC por documento
   * (`POST`, cookie `HttpOnly` + verificación CSRF `Origin`).
   */
  bulkDeleteDocuments: () => route("documents", "bulk-delete"),
  /**
   * IMP7-T02 (`CA-03`): detección de duplicados contra la Biblioteca
   * confirmada y dentro del mismo lote (`POST`, exige cookie/CSRF).
   */
  checkDuplicates: () => route("documents", "check-duplicates"),
  importFolder: () => route("documents", "import-folder"),
  /**
   * `IMP19-T02` (`CA-02`): la misma importación de carpeta con progreso real
   * archivo por archivo (`application/x-ndjson`).
   */
  importFolderStream: () => route("documents", "import-folder", "stream"),
  /**
   * IMP6-T01 (`CA-02`): lote multipart subido con el selector nativo de
   * carpetas. Acepta `files` múltiples y `as_draft=true`.
   */
  importBatch: () => route("documents", "import-batch"),

  profiles: () => route("profiles"),
  profile: (id: string) => route("profiles", id),

  receiptsSummary: () => route("receipts", "summary"),
  /**
   * IMP6-T01 (`CA-05`): libro `.xlsx` de comprobantes confirmados. Solo los
   * filtros activos viajan en la query (`receipt_type` excluye `"all"`).
   *
   * `IMP17-T02` Loop 2 (`M01-R`): `document_ids` **nunca** se serializa aquí;
   * la selección viaja por `POST` con cuerpo JSON (`exportReceiptsSelected`).
   */
  exportReceiptsXlsx: (params?: ExportReceiptsParams) => {
    const search = new URLSearchParams();
    const receiptType = params?.receipt_type;
    if (receiptType === "boleta" || receiptType === "factura") {
      search.set("receipt_type", receiptType);
    }
    setIfActive(search, "date_from", params?.date_from);
    setIfActive(search, "date_to", params?.date_to);
    setIfActive(search, "amount_min", params?.amount_min);
    setIfActive(search, "amount_max", params?.amount_max);
    setIfActive(search, "q", params?.q);
    const query = search.toString();
    const path = route("receipts", "export.xlsx");
    return query ? `${path}?${query}` : path;
  },

  /**
   * `IMP17-T02` Loop 2 (`M01-R`): mismo recurso `.xlsx` para la selección
   * explícita, por `POST` con `ExportSelectionRequest{document_ids}`.
   */
  exportReceiptsSelected: () => route("receipts", "export.xlsx"),

  /** IMP12-T02 (`CA-02`): diálogo nativo de carpeta (solo local con display). */
  systemPickFolder: () => route("system", "pick-folder"),
  /** IMP12-T02 (`CA-02`): preview sin rutas de la carpeta elegida en el SO. */
  folderPreview: () => route("documents", "import-folder", "preview"),
  /** IMP12-T02 (`CA-05`): propagación de campos comunes a varios comprobantes. */
  bulkUpdateReceipts: () => route("receipts", "bulk-update"),

  systemSettings: () => route("settings", "system"),
  /** IMP5-T02 / `A07`: cuota real disponible para `admin` y `user`. */
  quota: () => route("settings", "quota"),
  backup: () => route("settings", "backup"),
  /** `IMP13-T01`/`IMP13-T02`: respaldos locales retenidos en `.backups/`. */
  backups: () => route("settings", "backups"),
  downloadBackup: (filename: string) => route("settings", "backups", filename, "download"),
  /** `IMP20-T02` (`CA-01`): elimina un respaldo local verificado (`204`). */
  deleteBackup: (filename: string) => route("settings", "backups", filename),
  /** `IMP20-T02` (`CA-04`): estado, inspección y aplicación de actualizaciones ZIP. */
  updateStatus: () => route("settings", "update", "status"),
  updateInspect: () => route("settings", "update", "inspect"),
  updateApply: () => route("settings", "update", "apply"),
  restore: () => route("settings", "restore"),

  /**
   * `IMP24-T02` (`CA-02`) e `IMP24B-T01` (`CA-02`): añade `?exact=true` solo
   * cuando el modo exacto está activo y `field=<valor>` solo cuando el campo
   * no es `all`. Orden estable: primero `exact`, después `field`.
   */
  search: (exact = false, field: SearchField = "all") => {
    const search = new URLSearchParams();
    if (exact) {
      search.set("exact", "true");
    }
    if (field !== "all") {
      search.set("field", field);
    }
    const query = search.toString();
    const path = route("search");
    return query ? `${path}?${query}` : path;
  },
  query: () => route("query"),

  evalsRuns: () => route("evals", "runs"),
  evalsRun: (id: string) => route("evals", "runs", id),
};
