/**
 * Catálogo centralizado de rutas relativas a `/api/v1`.
 * `client.ts` antepona la base, de modo que aquí nunca aparece el prefijo.
 * Contrato: docs/sdd/packages/P-04-frontend-ui.md §2 (F01 + F02 + F03).
 */

export interface DocumentListParams {
  profile_id?: string | null;
  page?: number;
  page_size?: number;
}

/** Compone una ruta relativa a partir de segmentos codificados. */
function route(...parts: string[]): string {
  return `/${parts.map((part) => encodeURIComponent(part)).join("/")}`;
}

export const endpoints = {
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
  importFolder: () => route("documents", "import-folder"),

  profiles: () => route("profiles"),
  profile: (id: string) => route("profiles", id),

  receiptsSummary: () => route("receipts", "summary"),

  systemSettings: () => route("settings", "system"),
  /** IMP5-T02 / `A07`: cuota real disponible para `admin` y `user`. */
  quota: () => route("settings", "quota"),
  backup: () => route("settings", "backup"),

  search: () => route("search"),
  query: () => route("query"),

  evalsRuns: () => route("evals", "runs"),
  evalsRun: (id: string) => route("evals", "runs", id),
};
