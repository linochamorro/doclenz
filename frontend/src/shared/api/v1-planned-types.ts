/**
 * DTOs planificados de F02/F03, alineados 1:1 con el contrato de
 * `docs/sdd/packages/P-04-frontend-ui.md §2`. Se mantienen aquí mientras
 * el OpenAPI congelado de F01 no incorpora estas rutas.
 * Los tipos de F01 se reexportan desde `schema.ts` sin modificarlo.
 */

import type { components } from "./schema";

type Frozen = components["schemas"];

export type ApiError = Frozen["ApiError"];
export type HealthPayload = Frozen["HealthPayload"];
export type LoginRequest = Frozen["LoginRequest"];
export type LoginResponse = Frozen["LoginResponse"];
export type PreferencesUpdate = Frozen["PreferencesUpdate"];
export type UserCreate = Frozen["UserCreate"];
export type UserResponse = Frozen["UserResponse"];
export type UserUpdate = Frozen["UserUpdate"];
export type ValidationError = Frozen["ValidationError"];
export type HTTPValidationError = Frozen["HTTPValidationError"];

/**
 * `IMP21-T02` (`CA-02`): cuerpo de `PATCH api/v1/auth/me`, alias del
 * `ProfileUpdate` regenerado por `IMP21-T01` (`extra="forbid"`). Solo permite
 * editar los datos propios de la cuenta; nunca `role`, `is_active`,
 * `password_hash` ni `session_version`. `email` vacío o `null` borra el correo.
 */
export type AccountProfileUpdate = Frozen["ProfileUpdate"];

/* --------------------- IMP-T03: DTOs congelados de comprobantes ----------------- */

/** Alias cortos de los DTO regenerados en IMP-T02 (nunca editar `schema.ts`). */
export type DocumentDetailResponse = Frozen["DocumentDetailResponse"];
export type ReceiptPatchRequest = Frozen["ReceiptPatchRequest"];
export type ReceiptResponseDto = Frozen["ReceiptResponse"];
export type ReceiptSummaryResponse = Frozen["ReceiptSummaryResponse"];
/** IMP5-T02 / `A07`: cuota real de solo lectura para `admin` y `user`. */
export type QuotaResponse = Frozen["QuotaResponse"];

/**
 * IMP7-T02 (`CA-03`): par explícito de reemplazo aceptado por
 * `POST /api/v1/documents/confirm-batch`. `document_id` es el borrador nuevo
 * y `replace_document_id` el comprobante confirmado que se elimina.
 */
export interface ReplacePair {
  document_id: string;
  replace_document_id: string;
}

/** Cuerpo de `POST /api/v1/documents/confirm-batch` (regenerado en IMP4-T02). */
export interface ConfirmBatchRequest {
  document_ids: string[];
  /**
   * IMP7-T02 (`CA-03`): reemplazos elegidos por el usuario. Se reenvía tal
   * cual (sin filtrar); el backend valida RBAC y atomicidad.
   */
  replace_pairs?: ReplacePair[];
}

/**
 * IMP10-T01 (`CA-05`): cuerpo de `POST /api/v1/documents/bulk-delete`.
 * El backend deduplica los ids y exige entre 1 y 200 elementos.
 */
export interface BulkDeleteRequest {
  document_ids: string[];
}

/**
 * IMP10-T01 (`CA-05`): clasificación del borrado en lote. Las tres listas
 * llegan siempre (vacías cuando no aplica) y respetan el orden de entrada, de
 * modo que la UI puede informar exactamente qué se borró, qué quedó prohibido
 * por RBAC y qué ya no existía.
 */
export interface BulkDeleteResponse {
  deleted_ids: string[];
  forbidden_ids: string[];
  not_found_ids: string[];
}

/**
 * Filtro de tipo de comprobante ofrecido a la UI. El contrato congelado de
 * búsqueda no incluye un campo `receipt_type`; se traduce a `profile_id`
 * (que el backend almacena con el tipo de comprobante) antes de enviarlo.
 */
export type ReceiptTypeFilter = "boleta" | "factura" | "all";

/* ---------------------------------- Documentos --------------------------------- */

export interface DocumentSummary {
  id: string;
  title: string;
  profile_id: string;
  document_date: string | null;
  status: string;
  page_count: number;
  uploaded_by: string;
  created_at: string;
  /** IMP4-T02: `draft` hasta confirmar; la Biblioteca solo expone `confirmed`. */
  review_status?: "draft" | "confirmed";
  /** IMP-T03: cabecera reducida del comprobante (`DocumentSummaryResponse` del contrato). */
  receipt?: ReceiptResponseDto | null;
}

export interface DocumentList {
  items: DocumentSummary[];
  total: number;
  page: number;
  page_size: number;
}

export interface DocumentUploadRequest {
  file: File;
  profile_id: string;
  title?: string;
  document_date?: string;
}

export interface DocumentPage {
  page_number: number;
  text: string;
  image_url: string | null;
}

/**
 * IMP5-T03 (`U05`/tipos): fragmento OCR real devuelto por el backend en
 * `DocumentDetailResponse.chunks` (fuente de las citas verificables).
 */
export type DocumentChunkDto = Frozen["DocumentChunkResponse"];

export interface ExtractedField {
  name: string;
  value: string;
  page: number | null;
  confidence: number | null;
}

export interface DocumentDetail extends DocumentSummary {
  pages: DocumentPage[];
  fields: ExtractedField[];
  /** IMP5-T03: fragmentos OCR citables (`page_number/chunk_index/…`). */
  chunks: DocumentChunkDto[];
  /** IMP-T03: ficha completa (ítems incluidos) para el visor editable. */
  receipt?: ReceiptResponseDto | null;
}

export interface DocumentDownload {
  url: string;
  filename: string;
  expires_in: number | null;
}

export interface FieldPatch {
  name: string;
  value: string;
}

export interface DocumentFieldsPatch {
  fields: FieldPatch[];
}

/* ---------------------------------- Perfiles ----------------------------------- */

export interface ProfileFieldRule {
  name: string;
  label: string;
  type: string;
  required: boolean;
  pattern: string | null;
}

export interface Profile {
  id: string;
  name: string;
  description: string | null;
  rules: ProfileFieldRule[];
  created_at: string;
  updated_at: string;
}

export interface ProfileList {
  items: Profile[];
  total: number;
}

export interface ProfileCreate {
  name: string;
  description?: string | null;
  rules?: ProfileFieldRule[];
}

export interface ProfileUpdate {
  name?: string;
  description?: string | null;
  rules?: ProfileFieldRule[];
}

/* ------------------ IMP22-T02 (`CA-02`): salud con versión activa ------------- */

/**
 * `GET api/v1/health` (público). Añade `version` en `IMP22-T01` (`VERSION`);
 * el frontend tolera su ausencia mientras el servidor antiguo siga activo y
 * usa el fallback de build en el Footer.
 */
export interface HealthResponse {
  status: "ok";
  db_backend: "sqlite" | "postgres";
  llm_enabled: boolean;
  version: string;
}

/* -------------------------------- Configuración -------------------------------- */

export interface SystemSettings {
  storage_path: string;
  quota_mb: number;
  llm_enabled: boolean;
  llm_provider: string | null;
}

export interface SystemSettingsUpdate {
  storage_path?: string;
  quota_mb?: number;
  llm_enabled?: boolean;
  llm_provider?: string | null;
}

export interface BackupRequest {
  include_documents?: boolean;
}

/**
 * IMP5-T03 (`B08`): contrato real de `POST <API>/settings/backup`, alineado
 * con `BackupResponse` del OpenAPI regenerado (`backup_id`, `artifact_name`,
 * `size_bytes`, `sha256`, `objects_checked`, `integrity_verified`,
 * `retained`). Evita el cast local y los `undefined` en la UI.
 */
export type BackupResponse = Frozen["BackupResponse"];
/** `IMP13-T01`: entradas públicas de `.backups/` (sin rutas del host). */
export type BackupArtifact = Frozen["BackupArtifact"];
export type BackupListResponse = Frozen["BackupListResponse"];
/** `IMP13-T01`: resumen de la restauración verificada. */
export type RestoreResponse = Frozen["RestoreResponse"];

/* --------------------- IMP20-T02 (`CA-04`): actualización ZIP ------------------ */

export type UpdateLastStatus = "applied" | "restarting" | "failed" | null;

/** `GET settings/update/status`: estado y versión canónica instalada. */
export interface UpdateStatusResponse {
  current_version: string;
  update_supported: boolean;
  last_update_status: UpdateLastStatus;
}

/** `POST settings/update/inspect`: verificación previa sin exponer rutas. */
export interface UpdateInspectionResponse {
  valid: boolean;
  current_version: string;
  target_version: string;
  file_count: number;
  total_bytes: number;
  sha256_verified: boolean;
  is_same_version: boolean;
  is_downgrade: boolean;
}

/** `POST settings/update/apply`: resultado de aplicar el paquete verificado. */
export interface UpdateApplyResponse {
  status: "applied" | "restarting";
  previous_version: string;
  target_version: string;
  backup_created: boolean;
  restart_required: boolean;
}

/* ---------------------------------- Búsqueda ----------------------------------- */

export type SearchMode = "hybrid" | "lexical" | "semantic";

/**
 * `IMP24B-T01` (`CA-02`): campo estructurado sobre el que busca la consulta.
 * Viaja como query param `field` de `POST api/v1/search`; nunca en el JSON.
 */
export type SearchField =
  | "all"
  | "issuer_name"
  | "issuer_ruc"
  | "customer_name"
  | "customer_doc_number"
  | "receipt_number"
  | "items";

export interface SearchRequest {
  query: string;
  profile_id?: string | null;
  date_eq?: string | null;
  date_from?: string | null;
  date_to?: string | null;
  phrase?: string | null;
  mode: SearchMode;
  page: number;
  page_size: number;
  /** IMP-T03: se traduce a `profile_id`; nunca se envía como campo literal. */
  receipt_type?: ReceiptTypeFilter;
  /** IMP6-T01 (`CA-04`): rango de montos sobre `receipts.total_amount`. */
  amount_min?: MoneyValue | null;
  amount_max?: MoneyValue | null;
  /**
   * `IMP24-T02` (`CA-02`): coincidencia literal sensible a tildes. Viaja como
   * query param `exact=true` de `POST api/v1/search`; nunca en el cuerpo JSON.
   */
  exact?: boolean;
  /**
   * `IMP24B-T01` (`CA-02`): campo «Buscar en» (`all` por defecto). Viaja como
   * query param `field` de `POST api/v1/search`; nunca en el cuerpo JSON.
   */
  field?: SearchField;
}

/**
 * IMP6-T01 (`CA-03`): bloque estructurado del comprobante confirmado/editado
 * que acompaña a cada resultado. Se reexporta el DTO regenerado en lugar de
 * duplicar campos a mano.
 */
export type SearchReceipt = Frozen["SearchReceipt"];
export type SearchReceiptItem = Frozen["SearchReceiptItem"];

export interface SearchResult {
  document_id: string;
  title: string;
  page: number;
  /** IMP5-T02 / `A05`: fragmento exacto dentro de la página para enfocar y resaltar. */
  chunk_index: number;
  snippet: string;
  score: number;
  citation: string;
  /**
   * `CA-03`: ficha limpia del comprobante (cabecera + `matched_items`). Es
   * opcional porque un resultado puede no tener `Receipt` asociado.
   */
  receipt?: SearchReceipt | null;
  /**
   * IMP10-T01 (`CA-05`): el backend siempre envía si el usuario puede borrar
   * el comprobante (`admin` o propietario). Se declara opcional para tolerar
   * respuestas antiguas o cacheadas: la ausencia se interpreta como `true` y
   * solo un `false` explícito bloquea el borrado (ver `selectedDeletableIds`).
   */
  can_delete?: boolean;
}

export interface SearchResponse {
  items: SearchResult[];
  total: number;
  page: number;
  page_size: number;
}

/* ----------------------------------- Consulta ---------------------------------- */

export type QueryMode = "local_extractive" | "llm_assisted";

export interface QueryFilters {
  profile_id?: string | null;
  date_eq?: string | null;
  date_from?: string | null;
  date_to?: string | null;
  /** IMP-T03: se traduce a `profile_id`; no existe en el contrato congelado. */
  receipt_type?: ReceiptTypeFilter;
}

export interface QueryRequest {
  question: string;
  filters?: QueryFilters | null;
  mode: QueryMode;
  external_llm_consent: boolean;
}

export interface Citation {
  document_id: string;
  title: string;
  page: number;
  /** IMP5-T02 / `A05`: fragmento exacto dentro de la página para enfocar y resaltar. */
  chunk_index: number;
  snippet: string;
  citation: string;
}

export interface QueryResponse {
  answer: string;
  mode_used: QueryMode;
  provider: string | null;
  citations: Citation[];
}

/* ------------------------------------ Evals ------------------------------------ */

export interface EvalsMetrics {
  ocr_cer: number;
  ocr_wer: number;
  extraction_accuracy: number;
  recall_at_k: number;
  mrr: number;
  citation_accuracy: number;
}

export interface EvalsRun {
  id: string;
  status: string;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  summary: EvalsMetrics | null;
}

export interface EvalsRunCreate {
  profile_id?: string | null;
  suite?: string | null;
}

export interface EvalsRunList {
  items: EvalsRun[];
  total: number;
}

/* ------------------------ RF-02b: importación por carpeta ---------------------- */

/** Cuerpo de `POST /api/v1/documents/import-folder`. */
export interface ImportFolderRequest {
  folder_path: string;
  profile_id: string;
  recursive?: boolean;
  /** IMP4-T02: importar los documentos del lote como borradores (`draft`). */
  as_draft?: boolean;
}

/** Un elemento omitido o fallido del resumen; `detail` nunca se muestra en UI. */
export interface ImportFolderIssue {
  name: string;
  reason: string;
  detail?: string;
}

/** Ítem importado con éxito: identidad del documento y resultado de extracción. */
export interface ImportFolderSuccessItem {
  document_id: string;
  name: string;
  receipt_type: "boleta" | "factura";
  receipt_number: string | null;
  validation_warnings: string[];
}

/** Resumen cerrado devuelto por el endpoint de importación por lote. */
export interface ImportFolderSummary {
  imported: number;
  total_found: number;
  imported_documents: string[];
  skipped: ImportFolderIssue[];
  failed: ImportFolderIssue[];
  imported_items: ImportFolderSuccessItem[];
}

/**
 * IMP6-T01 (`CA-02`): respuesta de `POST /api/v1/documents/import-batch`.
 * Comparte el resumen del lote local y añade la identidad del lote y los
 * documentos importados, necesarios para abrir `/import-review` con el flujo
 * existente.
 */
export interface ImportBatchSummary extends ImportFolderSummary {
  batch_id: string;
  document_ids?: string[];
}

/* ------------- IMP7-T02 (`CA-02`/`CA-03`): duplicados y progreso ------------- */

/**
 * `IMP16-T01` (`CA-02`, `M01`): tupla SUNAT **local** del formulario que el
 * visor reenvía junto al id del documento. Sin ella, editar
 * `receipt_type/series/correlative` sin guardar no detectaba el duplicado.
 */
export interface DuplicateCandidate {
  document_id: string;
  receipt_type: "boleta" | "factura";
  series: string;
  correlative: string;
}

/**
 * Cuerpo de `POST /api/v1/documents/check-duplicates` (contrato de IMP7-T01,
 * ampliado por `IMP16-T01` con `candidates`).
 */
export type DuplicateCheckRequest = Frozen["DuplicateCheckRequest"] & {
  candidates?: DuplicateCandidate[];
};

/**
 * Comprobante confirmado que coincide con la tupla SUNAT
 * `(receipt_type, series, correlative)` del borrador. `total_amount` viaja
 * como decimal serializado (cadena) y la UI lo formatea, nunca lo suma.
 */
export interface DuplicateMatch {
  document_id: string;
  receipt_number: string | null;
  issuer_name: string | null;
  issue_date: string | null;
  total_amount: string | null;
  /** `admin` o propietario del comprobante existente. */
  can_replace: boolean;
}

/**
 * Resultado de duplicados para un borrador: `matches` son coincidencias contra
 * la Biblioteca confirmada y `batch_duplicate_ids` los borradores hermanos del
 * mismo lote con igual tupla. Los tres campos SUNAT van normalizados y son
 * `null` cuando la tupla está incompleta (nunca se marca duplicado).
 */
export interface DuplicateCheckItem {
  document_id: string;
  receipt_type: "boleta" | "factura" | null;
  series: string | null;
  correlative: string | null;
  matches: DuplicateMatch[];
  batch_duplicate_ids: string[];
}

export interface DuplicateCheckResponse {
  items: DuplicateCheckItem[];
}

/**
 * Progreso real archivo por archivo de `useImportBatchSequential`.
 * `processed` es 0-based antes de subir el archivo `processed + 1` y llega a
 * `total` al cerrar el lote; `currentName` es el nombre crudo del archivo (la
 * UI lo sanea con `safeDisplayName`) y queda vacío al 100 %.
 */
export interface BatchProgress {
  processed: number;
  total: number;
  currentName: string;
}

/* --------------- IMP-T02: GET /api/v1/receipts/summary ---------------------- */

/** Los importes llegan como decimales serializados (cadena) desde el backend. */
export type MoneyValue = string | number;

export interface CurrencyTotal {
  currency: string;
  total: MoneyValue;
}

export interface RecentReceipt {
  id: string;
  document_id: string;
  receipt_type: "boleta" | "factura";
  receipt_number?: string | null;
  issuer_name?: string | null;
  issuer_ruc?: string | null;
  issue_date?: string | null;
  total_amount?: MoneyValue | null;
  currency: string;
}

export interface ReceiptSummary {
  total_count: number;
  boleta_count: number;
  factura_count: number;
  totals_by_currency: CurrencyTotal[];
  recent: RecentReceipt[];
  generated_at?: string | null;
}

/* ------------- IMP6-T01 (`CA-05`): exportación Excel de comprobantes ------------- */

/**
 * Filtros opcionales de `GET /api/v1/receipts/export.xlsx`. Todos son
 * independientes y vacíos se omiten de la query; `receipt_type: "all"`
 * equivale a no filtrar.
 */
export interface ExportReceiptsParams {
  receipt_type?: ReceiptTypeFilter | null;
  date_from?: string | null;
  date_to?: string | null;
  amount_min?: MoneyValue | null;
  amount_max?: MoneyValue | null;
  q?: string | null;
  /**
   * `IMP17-T02` Loop 2 (`M01-R`): ids confirmados marcados por el equipo.
   * `useExportReceiptsXlsx` los envía por **POST** en
   * `ExportSelectionRequest`; el GET global nunca los serializa en la URL
   * (1000 ids superaban el límite de cabeceras). Con la lista vacía se mantiene
   * el export global.
   */
  document_ids?: string[] | null;
}

/**
 * `POST /api/v1/receipts/export.xlsx` (`IMP17-T02` Loop 2): exporta solo los
 * comprobantes seleccionados. Entre 1 y 1000 ids; el servidor aplica RBAC y
 * filtra los confirmados. Tipo del contrato congelado (`schema.ts`).
 */
export type ExportSelectionRequest = Frozen["ExportSelectionRequest"];

/* ------------- IMP12-T02: picker nativo, preview y edición masiva ------------- */

/** `POST /api/v1/system/pick-folder` (solo local con display). */
export type PickFolderResponse = Frozen["PickFolderResponse"];
/** Cuerpo de `POST /api/v1/documents/import-folder/preview` (sin rutas en la respuesta). */
export type FolderPreviewRequest = Frozen["FolderPreviewRequest"];
export type FolderPreviewResponse = Frozen["FolderPreviewResponse"];
export type FolderPreviewIssue = Frozen["FolderPreviewIssue"];
/** `POST /api/v1/receipts/bulk-update`: campos comunes seguros para propagar. */
export type BulkUpdateFields = Frozen["BulkUpdateFields"];
export type BulkUpdateRequest = Frozen["BulkUpdateRequest"];
export type BulkUpdateResponse = Frozen["BulkUpdateResponse"];
