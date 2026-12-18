/**
 * Hooks de React Query para la API v1. Todas las claves de caché son
 * estables y las mutaciones invalidan las consultas afectadas.
 */

import { useEffect } from "react";

import {
  useMutation,
  useQuery,
  useQueryClient,
  type QueryClient,
  type UseMutationResult,
  type UseQueryResult,
} from "@tanstack/react-query";

import {
  adaptDocumentDetail,
  adaptFieldPatches,
  adaptProfileList,
  type RawDocumentDetail,
} from "./adapters";
import {
  ApiError,
  request,
  requestBlob,
  requestNdjsonStream,
  requestWithProgress,
  saveBlobAs,
  type ProgressHandler,
} from "./client";
import { endpoints, type DocumentListParams } from "./endpoints";
import type {
  BackupListResponse,
  BackupRequest,
  BackupResponse,
  BatchProgress,
  BulkDeleteRequest,
  BulkDeleteResponse,
  BulkUpdateRequest,
  BulkUpdateResponse,
  ConfirmBatchRequest,
  DocumentDetail,
  DocumentDetailResponse,
  DocumentFieldsPatch,
  DocumentList,
  DuplicateCheckRequest,
  DuplicateCheckResponse,
  EvalsRun,
  EvalsRunCreate,
  EvalsRunList,
  ExportReceiptsParams,
  ExportSelectionRequest,
  FolderPreviewRequest,
  FolderPreviewResponse,
  HealthResponse,
  ImportBatchSummary,
  ImportFolderIssue,
  ImportFolderRequest,
  ImportFolderSummary,
  ImportFolderSuccessItem,
  LoginRequest,
  LoginResponse,
  PickFolderResponse,
  Profile,
  ProfileCreate,
  ProfileList,
  ProfileUpdate,
  QueryRequest,
  QueryResponse,
  QuotaResponse,
  ReceiptPatchRequest,
  ReceiptResponseDto,
  ReceiptSummary,
  ReceiptSummaryResponse,
  RestoreResponse,
  SearchRequest,
  SearchResponse,
  SystemSettings,
  SystemSettingsUpdate,
  UpdateApplyResponse,
  UpdateInspectionResponse,
  UpdateStatusResponse,
  UserCreate,
  UserResponse,
  UserUpdate,
} from "./v1-planned-types";

export const keys = {
  /** `IMP22-T02` (`CA-02`): salud pública con la versión activa del sistema. */
  health: ["health"] as const,
  me: ["auth", "me"] as const,
  users: ["users"] as const,
  documents: ["documents"] as const,
  document: (id: string) => ["documents", "detail", id] as const,
  profiles: ["profiles"] as const,
  profile: (id: string) => ["profiles", "detail", id] as const,
  receiptsSummary: ["receipts", "summary"] as const,
  systemSettings: ["settings", "system"] as const,
  /** `IMP13-T02`: lista de respaldos locales del administrador. */
  backups: ["settings", "backups"] as const,
  /** `IMP20-T02` (`CA-04`): versión canónica y soporte de actualización. */
  updateStatus: ["settings", "update", "status"] as const,
  /** IMP5-T02 / `A07`: cuota real compartida por Biblioteca y Sistema. */
  quota: ["settings", "quota"] as const,
  /** Prefijo estable para invalidar todas las búsquedas tras una mutación. */
  searchAll: ["search"] as const,
  /**
   * `IMP24-T02` / `IMP24B-T01` (`CA-02`): serializa el request completo, de
   * modo que `exact` y `field` distinguen sus propias entradas de caché.
   */
  search: (req: SearchRequest) => ["search", JSON.stringify(req)] as const,
  evalsRuns: ["evals", "runs"] as const,
  evalsRun: (id: string) => ["evals", "runs", id] as const,
};

/**
 * IMP-T03: el contrato congelado de `SearchRequest` no tiene `receipt_type`.
 * El backend persiste el tipo de comprobante en `profile_id` (`boleta` /
 * `factura`), así que el filtro se traduce a ese campo y el literal
 * `receipt_type` nunca sale del cliente (sin romper el contrato).
 */
function toSearchWire(
  req: SearchRequest,
): Omit<SearchRequest, "receipt_type" | "exact" | "field"> {
  const typed =
    req.receipt_type === "boleta" || req.receipt_type === "factura"
      ? req.receipt_type
      : null;
  // `IMP24-T02` / `IMP24B-T01` (`CA-02`): `exact` y `field` viajan solo como
  // query params, nunca en el cuerpo JSON; `receipt_type` se traduce a perfil.
  return {
    query: req.query,
    profile_id: typed ?? req.profile_id ?? null,
    date_eq: req.date_eq,
    date_from: req.date_from,
    date_to: req.date_to,
    phrase: req.phrase,
    mode: req.mode,
    page: req.page,
    page_size: req.page_size,
    amount_min: req.amount_min,
    amount_max: req.amount_max,
  };
}

/**
 * REFACTOR: una sola definición de "vistas afectadas" para toda mutación que
 * cambia comprobantes (listado, resumen de Inicio y búsquedas activas).
 */
function invalidateReceiptViews(queryClient: QueryClient, documentId?: string): void {
  if (documentId) {
    void queryClient.invalidateQueries({ queryKey: keys.document(documentId) });
  }
  void queryClient.invalidateQueries({ queryKey: keys.documents });
  void queryClient.invalidateQueries({ queryKey: keys.receiptsSummary });
  void queryClient.invalidateQueries({ queryKey: keys.searchAll });
  // Subir, borrar o reextraer cambia el espacio ocupado: la cuota real se refresca.
  void queryClient.invalidateQueries({ queryKey: keys.quota });
}

/* ----------------------- IMP22-T02 (`CA-02`): salud y versión ---------------- */

/** Refresco moderado del Footer cuando la ventana sigue activa. */
export const HEALTH_REFETCH_INTERVAL_MS = 30_000;

type HealthRefreshListener = () => void;
const healthRefreshListeners = new Set<HealthRefreshListener>();

/**
 * `IMP22-T02` (`CA-01`/`CA-02`): `SystemTab` avisa al confirmar una versión
 * nueva (aplicación inmediata o reconexión tras reinicio) para invalidar
 * `keys.health` y refrescar el Footer sin recargar la página.
 */
export function requestHealthRefresh(): void {
  for (const listener of healthRefreshListeners) {
    listener();
  }
}

function subscribeHealthRefresh(listener: HealthRefreshListener): () => void {
  healthRefreshListeners.add(listener);
  return () => {
    healthRefreshListeners.delete(listener);
  };
}

/** Normaliza `version` de `GET api/v1/health`: recorta y quita una `v` inicial. */
export function normalizeHealthVersion(raw: unknown): string | null {
  if (typeof raw !== "string") {
    return null;
  }
  const clean = raw.trim().replace(/^v/i, "");
  return clean.length > 0 ? clean : null;
}

/**
 * `IMP22-T02` (`CA-02`): `GET api/v1/health` es público y no bloquea la UI.
 * `retry: false` evita esperas cuando el servidor se reinicia; el Footer pinta
 * el fallback de build mientras carga o si falla. El aviso de `SystemTab`,
 * el intervalo moderado y el retorno de foco invalidan `keys.health` para
 * mostrar la versión nueva sin recargar.
 */
export function useHealth(enabled = true): UseQueryResult<HealthResponse, Error> {
  const queryClient = useQueryClient();
  useEffect(() => {
    if (!enabled) {
      return undefined;
    }
    return subscribeHealthRefresh(() => {
      void queryClient.invalidateQueries({ queryKey: keys.health });
    });
  }, [enabled, queryClient]);
  return useQuery<HealthResponse, Error>({
    queryKey: keys.health,
    queryFn: ({ signal }) =>
      request<HealthResponse>("GET", endpoints.health(), undefined, signal),
    enabled,
    retry: false,
    staleTime: 5_000,
    refetchInterval: HEALTH_REFETCH_INTERVAL_MS,
    refetchIntervalInBackground: false,
    refetchOnWindowFocus: true,
  });
}

/** Versión activa normalizada (o `null` mientras carga/falla). */
export function useHealthVersion(enabled = true): string | null {
  const { data } = useHealth(enabled);
  return normalizeHealthVersion(data?.version);
}

/* -------------------------------- Autenticación -------------------------------- */

export function useLogin(): UseMutationResult<LoginResponse, Error, LoginRequest> {
  const queryClient = useQueryClient();
  return useMutation<LoginResponse, Error, LoginRequest>({
    // La cookie `HttpOnly` la fija el backend; el navegador no guarda el token.
    mutationFn: (credentials) => request<LoginResponse>("POST", endpoints.login(), credentials),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: keys.me });
    },
  });
}

export function useLogout(): UseMutationResult<void, Error, void> {
  const queryClient = useQueryClient();
  return useMutation<void, Error, void>({
    // El backend revoca la cookie (`session_version`); no hay sesión local.
    mutationFn: () => request<void>("POST", endpoints.logout()),
    onSuccess: () => {
      queryClient.clear();
    },
  });
}

export function useMe(): UseQueryResult<UserResponse, Error> {
  return useQuery<UserResponse, Error>({
    queryKey: keys.me,
    queryFn: ({ signal }) => request<UserResponse>("GET", endpoints.me(), undefined, signal),
  });
}

/* ----------------------------------- Equipo ------------------------------------ */

export function useUsers(enabled = true): UseQueryResult<UserResponse[], Error> {
  return useQuery<UserResponse[], Error>({
    queryKey: keys.users,
    queryFn: async ({ signal }) => {
      const payload = await request<UserResponse[] | { items: UserResponse[] }>(
        "GET",
        endpoints.users(),
        undefined,
        signal,
      );
      return Array.isArray(payload) ? payload : payload.items;
    },
    enabled,
  });
}

export function useCreateUser(): UseMutationResult<UserResponse, Error, UserCreate> {
  const queryClient = useQueryClient();
  return useMutation<UserResponse, Error, UserCreate>({
    mutationFn: (payload) => request<UserResponse>("POST", endpoints.users(), payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: keys.users });
    },
  });
}

export function useUpdateUser(id: string): UseMutationResult<UserResponse, Error, UserUpdate> {
  const queryClient = useQueryClient();
  return useMutation<UserResponse, Error, UserUpdate>({
    mutationFn: (payload) => request<UserResponse>("PATCH", endpoints.user(id), payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: keys.users });
      void queryClient.invalidateQueries({ queryKey: keys.me });
    },
  });
}

export function useDeleteUser(): UseMutationResult<void, Error, string> {
  const queryClient = useQueryClient();
  return useMutation<void, Error, string>({
    mutationFn: (id) => request<void>("DELETE", endpoints.user(id)),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: keys.users });
    },
  });
}

/* --------------------------------- Documentos ---------------------------------- */

export function useDocuments(params?: DocumentListParams): UseQueryResult<DocumentList, Error> {
  return useQuery<DocumentList, Error>({
    queryKey: [
      ...keys.documents,
      "list",
      params?.profile_id ?? null,
      params?.page ?? null,
      params?.page_size ?? null,
    ],
    queryFn: ({ signal }) =>
      request<DocumentList>("GET", endpoints.documents(params), undefined, signal),
  });
}

export function useDocument(id: string): UseQueryResult<DocumentDetail, Error> {
  return useQuery<DocumentDetail, Error>({
    queryKey: keys.document(id),
    queryFn: async ({ signal }) => {
      const raw = await request<RawDocumentDetail & { receipt?: ReceiptResponseDto | null }>(
        "GET",
        endpoints.document(id),
        undefined,
        signal,
      );
      // El adaptador normaliza páginas/campos; la ficha de comprobante se
      // conserva tal cual viene del DTO congelado para el visor editable.
      return { ...adaptDocumentDetail(raw), receipt: raw.receipt ?? null };
    },
    enabled: id.length > 0,
  });
}

export function useUploadDocument(): UseMutationResult<
  DocumentDetailResponse,
  Error,
  {
    file: File;
    profile_id: string;
    title?: string;
    document_date?: string;
    onProgress?: ProgressHandler;
  }
> {
  const queryClient = useQueryClient();
  return useMutation<
    DocumentDetailResponse,
    Error,
    {
      file: File;
      profile_id: string;
      title?: string;
      document_date?: string;
      onProgress?: ProgressHandler;
    }
  >({
    mutationFn: ({ file, profile_id, title, document_date, onProgress }) => {
      const form = new FormData();
      form.append("file", file);
      form.append("profile_id", profile_id);
      // Borrador hasta que el usuario confirme explícitamente en el visor.
      form.append("review_status", "draft");
      if (title !== undefined) {
        form.append("title", title);
      }
      if (document_date !== undefined) {
        form.append("document_date", document_date);
      }
      return requestWithProgress<DocumentDetailResponse>(
        "POST",
        endpoints.documents(),
        form,
        onProgress ?? (() => {}),
      );
    },
    onSuccess: () => {
      invalidateReceiptViews(queryClient);
    },
  });
}

export function useUpdateDocumentFields(
  id: string,
): UseMutationResult<DocumentDetail, Error, DocumentFieldsPatch> {
  const queryClient = useQueryClient();
  return useMutation<DocumentDetail, Error, DocumentFieldsPatch>({
    mutationFn: async (payload) =>
      adaptDocumentDetail(
        await request<RawDocumentDetail>("PATCH", endpoints.documentFields(id), {
          ...payload,
          fields: adaptFieldPatches(payload.fields),
        }),
      ),
    onSuccess: () => {
      invalidateReceiptViews(queryClient, id);
    },
  });
}

/** IMP-T03: edición de la ficha SUNAT; devuelve `DocumentDetailResponse`. */
export function useUpdateReceipt(
  id: string,
): UseMutationResult<DocumentDetailResponse, Error, ReceiptPatchRequest> {
  const queryClient = useQueryClient();
  return useMutation<DocumentDetailResponse, Error, ReceiptPatchRequest>({
    mutationFn: (payload) =>
      request<DocumentDetailResponse>("PATCH", endpoints.documentReceipt(id), payload),
    onSuccess: () => {
      invalidateReceiptViews(queryClient, id);
    },
  });
}

/**
 * IMP2-T02: re-extracción SUNAT desde el archivo almacenado. Devuelve el
 * `DocumentDetailResponse` congelado y refresca todas las vistas derivadas.
 */
export function useReextractReceipt(
  id: string,
): UseMutationResult<DocumentDetailResponse, Error, void> {
  const queryClient = useQueryClient();
  return useMutation<DocumentDetailResponse, Error, void>({
    mutationFn: () =>
      request<DocumentDetailResponse>(
        "POST",
        `/${["documents", encodeURIComponent(id), "reextract"].join("/")}`,
      ),
    onSuccess: () => {
      invalidateReceiptViews(queryClient, id);
    },
  });
}

export function useDeleteDocument(): UseMutationResult<void, Error, string> {
  const queryClient = useQueryClient();
  return useMutation<void, Error, string>({
    mutationFn: (id) => request<void>("DELETE", endpoints.document(id)),
    onSuccess: () => {
      invalidateReceiptViews(queryClient);
    },
  });
}

/* ------------- IMP10-T02 (`CA-05`): borrado en lote y `can_delete` ------------- */

/**
 * La regla pura vive en `shared/domain/selection.ts` para que la UI la importe
 * sin arrastrar los hooks de React Query; se reexporta aquí para conservar la
 * API pública de `IMP10-T02` (Developer) sin duplicar la implementación.
 */
export { selectedDeletableIds } from "../domain/selection";

/**
 * IMP10-T01 (`CA-05`): borra en lote los comprobantes indicados. El backend
 * aplica RBAC por documento y responde `{deleted_ids, forbidden_ids,
 * not_found_ids}`; el hook lo devuelve íntegro para que la UI distinga los tres
 * casos. Un 403/422 llega como `ApiError` con su `status` y `code` intactos.
 * Al confirmarse el borrado se refrescan documentos, cuota, resumen y todas las
 * búsquedas activas (prefijo global), sin invalidar nada si falla.
 */
export function useBulkDeleteDocuments(): UseMutationResult<
  BulkDeleteResponse,
  ApiError,
  BulkDeleteRequest
> {
  const queryClient = useQueryClient();
  return useMutation<BulkDeleteResponse, ApiError, BulkDeleteRequest>({
    mutationFn: (payload) =>
      request<BulkDeleteResponse>("POST", endpoints.bulkDeleteDocuments(), payload),
    onSuccess: () => {
      invalidateReceiptViews(queryClient);
    },
  });
}

/**
 * Variables de `useImportFolder`. `IMP19-T02` (`CA-02`) añade `onProgress`
 * para la ruta con stream NDJSON (archivo por archivo); el resto del cuerpo es
 * exactamente el contrato `ImportFolderRequest` que espera el backend.
 */
export interface ImportFolderVariables extends ImportFolderRequest {
  /** Progreso real del stream: 0..total archivos (nunca inventado). */
  onProgress?: (progress: BatchProgress) => void;
}

/**
 * RF-02b: importación por lote desde una carpeta. Disponible para `admin` y
 * `user` (decisión de Lino 2026-11-22): no se añade ninguna ruta de administración.
 *
 * `IMP19-T02` (`CA-02`): intenta `import-folder/stream` (NDJSON) para exponer
 * progreso real archivo por archivo. `P05BP-T01` (`L01`): solo cae al endpoint
 * compatible `import-folder` si `import-folder/stream` no existe (`404`/`405`);
 * cualquier `2xx` ya pudo procesar archivos y nunca se reenvía a ciegas (un
 * resumen JSON 2xx se entrega como `complete`; uno inválido o un fallo de red
 * se propaga como `ApiError`). El 100 % visible lo fija el flujo del modal
 * antes de navegar; la invalidación de vistas es la misma en ambos caminos.
 */
export function useImportFolder(): UseMutationResult<
  ImportFolderSummary,
  Error,
  ImportFolderVariables
> {
  const queryClient = useQueryClient();
  return useMutation<ImportFolderSummary, Error, ImportFolderVariables>({
    mutationFn: async ({ onProgress, ...payload }) => {
      const streamed: { summary: ImportFolderSummary | null } = { summary: null };
      const status = await requestNdjsonStream(endpoints.importFolderStream(), {
        method: "POST",
        body: payload,
        onMessage: (message) => {
          const type = typeof message.type === "string" ? message.type : "";
          if (type === "progress") {
            const processed = Number(message.processed);
            const total = Number(message.total);
            if (!Number.isFinite(processed) || !Number.isFinite(total) || total < 0) {
              return;
            }
            onProgress?.({
              processed: Math.max(0, processed),
              total: Math.max(0, total),
              currentName:
                typeof message.current_name === "string" ? message.current_name : "",
            });
            return;
          }
          if (type === "complete") {
            const candidate = message.summary;
            if (typeof candidate === "object" && candidate !== null) {
              streamed.summary = candidate as ImportFolderSummary;
            }
            return;
          }
          if (type === "error") {
            // Código estable del backend (`FOLDER_NOT_FOUND`, cuotas…).
            throw new ApiError(
              502,
              typeof message.code === "string" ? message.code : "IMPORT_FAILED",
            );
          }
        },
      });
      if (status === "streamed") {
        if (!streamed.summary) {
          // El stream no cerró con `complete`: se informa sin reintentar para
          // no duplicar los archivos que sí se procesaron.
          throw new ApiError(502, "IMPORT_STREAM_INCOMPLETE");
        }
        return streamed.summary;
      }
      // Solo `404`/`405` llegan aquí: el endpoint de stream no existe y el
      // endpoint compatible es seguro. Cualquier 2xx ya se consumió arriba.
      return request<ImportFolderSummary>("POST", endpoints.importFolder(), payload);
    },
    onSuccess: () => {
      invalidateReceiptViews(queryClient);
    },
  });
}

/* ----------------------- IMP6-T01 (`CA-02`): lote por archivos ------------------ */

/** Niveles de subcarpetas admitidos por el backend (`MAX_IMPORT_DEPTH = 5`). */
const MAX_BATCH_DEPTH = 5;

/** Profundidad de carpeta de un archivo del selector nativo (raíz = 0). */
function folderDepth(file: File): number | null {
  const relative = file.webkitRelativePath;
  if (!relative) {
    // Sin `webkitdirectory` no hay jerarquía que filtrar: se envía tal cual.
    return null;
  }
  return Math.max(0, relative.split("/").length - 2);
}

/**
 * `CA-02`: aplica el checkbox «Incluir subcarpetas» antes de construir el
 * `FormData`. El backend de `import-batch` solo acepta `files`/`file`/`as_draft`
 * (rechaza campos multipart desconocidos), de modo que la recursividad se
 * resuelve en cliente: sin recursivo viaja solo el primer nivel; con recursivo,
 * hasta 5 niveles (el backend reporta `DEPTH_EXCEEDED` más allá de 5 en
 * `import-folder`, así que el límite se replica aquí).
 */
export function selectBatchFiles(files: Iterable<File>, recursive = false): File[] {
  const selected: File[] = [];
  for (const file of files) {
    const depth = folderDepth(file);
    if (depth === null || depth === 0 || (recursive && depth <= MAX_BATCH_DEPTH)) {
      selected.push(file);
    }
  }
  return selected;
}

/** Variables de `useImportBatch`: archivos ya elegidos por el diálogo. */
export interface ImportBatchVariables {
  files: File[];
  /** «Incluir subcarpetas (recursivo)»: filtra en cliente hasta 5 niveles. */
  recursive?: boolean;
  onProgress?: ProgressHandler;
}

/**
 * IMP6-T01 (`CA-02`): sube la carpeta elegida con el selector nativo como
 * `multipart/form-data` (`files` múltiples + `as_draft=true`) reutilizando el
 * pipeline de borradores de `import-folder`. La sesión viaja en la cookie
 * `HttpOnly` (`D07`/`D09`) y el progreso real se expone con
 * `requestWithProgress`.
 */
export function useImportBatch(): UseMutationResult<
  ImportBatchSummary,
  ApiError,
  ImportBatchVariables
> {
  const queryClient = useQueryClient();
  return useMutation<ImportBatchSummary, ApiError, ImportBatchVariables>({
    mutationFn: ({ files, recursive = false, onProgress }) => {
      const form = new FormData();
      for (const file of selectBatchFiles(files, recursive)) {
        form.append("files", file);
      }
      form.append("as_draft", "true");
      return requestWithProgress<ImportBatchSummary>(
        "POST",
        endpoints.importBatch(),
        form,
        onProgress ?? (() => {}),
      );
    },
    onSuccess: () => {
      invalidateReceiptViews(queryClient);
    },
  });
}

/* ---------------- IMP7-T02 (`CA-02`): lote secuencial con progreso ------------ */

/**
 * Límites del lote archivado en cliente. Espejo de
 * `features/library/importFolder.ts` (la UI los muestra en el resumen previo):
 * esta capa no importa `features/` para mantener la dirección de dependencia.
 */
export const SEQUENTIAL_BATCH_LIMITS = {
  maxFiles: 200,
  maxFileBytes: 50 * 1024 * 1024,
  maxTotalBytes: 512 * 1024 * 1024,
} as const;

const SEQUENTIAL_BATCH_EXTENSIONS = new Set(["pdf", "png", "jpg", "jpeg", "webp"]);

/**
 * Errores globales del lote: si el **primer** archivo falla por cuota o
 * almacenamiento no disponible, no tiene sentido seguir subiendo el resto
 * (todos fallarían y llenarían la lista de fallos). Cualquier otro código
 * (p. ej. `NOT_A_RECEIPT`, `UNREADABLE_RECEIPT`, un 500 puntual) es un fallo
 * individual: se registra en `failed` y el lote continúa hasta el 100 %.
 */
const GLOBAL_BATCH_FAILURE_CODES = new Set([
  "STORAGE_QUOTA_EXCEEDED",
  "STORAGE_UNAVAILABLE",
  // IMP23-T02 (CA-02): sin modelos OCR el resto de archivos fallaría igual;
  // se aborta el lote con el mensaje accionable en el diálogo.
  "OCR_MODEL_UNAVAILABLE",
]);

/** Extensión en minúsculas, sin punto; cadena vacía si el archivo no tiene. */
function sequentialBatchExtension(name: string): string {
  const dot = name.lastIndexOf(".");
  return dot >= 0 ? name.slice(dot + 1).toLowerCase() : "";
}

/** Código estable del fallo de un archivo; `UNKNOWN` si no es un `ApiError`. */
function batchFailureReason(error: unknown): string {
  const code =
    typeof error === "object" && error !== null
      ? (error as { code?: unknown }).code
      : undefined;
  return typeof code === "string" && code.length > 0 ? code : "UNKNOWN";
}

/** Una petición `import-batch` con un único archivo, siempre `as_draft`. */
function uploadSingleBatchFile(file: File): Promise<ImportBatchSummary> {
  const form = new FormData();
  form.append("files", file);
  form.append("as_draft", "true");
  return requestWithProgress<ImportBatchSummary>(
    "POST",
    endpoints.importBatch(),
    form,
    () => {},
  );
}

/** Opciones de la agregación pura del resumen secuencial. */
export interface AggregateBatchOptions {
  /** Ignorados en cliente (extensión/tamaño) que el backend nunca vio. */
  skipped?: readonly ImportFolderIssue[];
  /** Fallos de transporte por archivo (petición rechazada o error de red). */
  failed?: readonly ImportFolderIssue[];
  /** Archivos en alcance; por defecto `skipped + Σ total_found` de las partes. */
  totalFound?: number;
}

/**
 * Agrega los resúmenes de N peticiones de un archivo en uno solo, sin red.
 * `total_found` cuenta **todos** los archivos en alcance (procesados +
 * ignorados + fallidos), de modo que
 * `imported + skipped + failed === total_found` se puede verificar en UI.
 */
export function aggregateBatchSummary(
  parts: readonly ImportBatchSummary[],
  options: AggregateBatchOptions = {},
): ImportBatchSummary {
  const skipped = [...(options.skipped ?? [])];
  const failed = [...(options.failed ?? [])];
  const importedDocuments: string[] = [];
  const importedItems: ImportFolderSuccessItem[] = [];
  let imported = 0;
  let foundInParts = 0;
  let batchId = "";

  for (const part of parts) {
    imported += part.imported;
    foundInParts += part.total_found;
    importedDocuments.push(...part.imported_documents);
    importedItems.push(...part.imported_items);
    skipped.push(...part.skipped);
    failed.push(...part.failed);
    if (batchId.length === 0 && part.batch_id) {
      batchId = part.batch_id;
    }
  }

  return {
    imported,
    total_found: options.totalFound ?? skipped.length + foundInParts,
    imported_documents: importedDocuments,
    skipped,
    failed,
    imported_items: importedItems,
    batch_id: batchId,
    document_ids: [...importedDocuments],
  };
}

/** Variables de `useImportBatchSequential`: archivos y callback de progreso. */
export interface ImportBatchSequentialVariables {
  files: File[];
  /** «Incluir subcarpetas»: filtra en cliente hasta 5 niveles. */
  recursive?: boolean;
  /** Se invoca antes de cada archivo (0-based) y al 100 % (`currentName=""`). */
  onProgress?: (progress: BatchProgress) => void;
}

/**
 * `CA-02`: sube los archivos **de uno en uno y en orden** (nunca en paralelo)
 * para exponer progreso real archivo por archivo. Cada petición lleva un solo
 * `files` + `as_draft=true`; la cookie `HttpOnly` y el CSRF ya los resuelve el
 * cliente. Los archivos no soportados o > 50 MB se omiten sin petición y un
 * fallo individual se registra en `failed` sin abortar el lote. Solo se aborta
 * si el primer archivo falla por cuota/almacenamiento (`GLOBAL_BATCH_FAILURE_CODES`).
 */
export function useImportBatchSequential(): UseMutationResult<
  ImportBatchSummary,
  ApiError,
  ImportBatchSequentialVariables
> {
  const queryClient = useQueryClient();
  return useMutation<ImportBatchSummary, ApiError, ImportBatchSequentialVariables>({
    mutationFn: async ({ files, recursive = false, onProgress }) => {
      const inScope = selectBatchFiles(files, recursive);
      const supported: File[] = [];
      const preSkipped: ImportFolderIssue[] = [];

      for (const file of inScope) {
        if (!SEQUENTIAL_BATCH_EXTENSIONS.has(sequentialBatchExtension(file.name))) {
          preSkipped.push({ name: file.name, reason: "UNSUPPORTED_EXTENSION" });
        } else if (file.size > SEQUENTIAL_BATCH_LIMITS.maxFileBytes) {
          preSkipped.push({ name: file.name, reason: "FILE_TOO_LARGE" });
        } else {
          supported.push(file);
        }
      }

      if (supported.length > SEQUENTIAL_BATCH_LIMITS.maxFiles) {
        throw new ApiError(422, "TOO_MANY_FILES", "Demasiados archivos para el lote.");
      }
      const totalBytes = supported.reduce((sum, file) => sum + file.size, 0);
      if (totalBytes > SEQUENTIAL_BATCH_LIMITS.maxTotalBytes) {
        throw new ApiError(422, "BATCH_TOO_LARGE", "El lote supera el tamaño máximo.");
      }

      const total = supported.length;
      const parts: ImportBatchSummary[] = [];
      const transportFailures: ImportFolderIssue[] = [];

      // Barra visible desde 0 % incluso antes de la primera subida.
      onProgress?.({ processed: 0, total, currentName: "" });

      let processed = 0;
      for (const file of supported) {
        onProgress?.({ processed, total, currentName: file.name });
        try {
          parts.push(await uploadSingleBatchFile(file));
        } catch (error) {
          const reason = batchFailureReason(error);
          transportFailures.push({ name: file.name, reason });
          if (processed === 0 && GLOBAL_BATCH_FAILURE_CODES.has(reason)) {
            throw error;
          }
        }
        processed += 1;
      }

      onProgress?.({ processed: total, total, currentName: "" });
      return aggregateBatchSummary(parts, {
        skipped: preSkipped,
        failed: transportFailures,
        totalFound: total + preSkipped.length,
      });
    },
    onSuccess: () => {
      invalidateReceiptViews(queryClient);
    },
  });
}

/* ----------------------- IMP6-T01 (`CA-05`): exportación Excel ----------------- */

/** Libro descargado: se devuelve para feedback/telemetría de la UI. */
export interface ExportReceiptsResult {
  blob: Blob;
  filename: string;
}

/** `doclenz-comprobantes-YYYY-MM-DD.xlsx` con la fecha local (como el backend). */
function defaultExportFilename(today = new Date()): string {
  const month = String(today.getMonth() + 1).padStart(2, "0");
  const day = String(today.getDate()).padStart(2, "0");
  return `doclenz-comprobantes-${today.getFullYear()}-${month}-${day}.xlsx`;
}

/**
 * IMP6-T01 (`CA-05`): descarga el `.xlsx` con los filtros activos usando la
 * cookie de sesión (`requestBlob`) y respeta el `filename` del backend; si no
 * llega, usa `doclenz-comprobantes-YYYY-MM-DD.xlsx`. `isPending` cubre todo el
 * ciclo de descarga y el error se expone como `ApiError` sin romper la vista.
 */
export function useExportReceiptsXlsx(): UseMutationResult<
  ExportReceiptsResult,
  ApiError,
  ExportReceiptsParams | undefined
> {
  return useMutation<ExportReceiptsResult, ApiError, ExportReceiptsParams | undefined>({
    mutationFn: async (params) => {
      // `IMP17-T02` Loop 2 (`M01-R`): la selección explícita viaja por POST con
      // cuerpo JSON; el GET solo lleva filtros y nunca cientos de ids en la URL.
      const documentIds = (params?.document_ids ?? [])
        .map((documentId) => documentId.trim())
        .filter((documentId) => documentId !== "");
      const { blob, filename } =
        documentIds.length > 0
          ? await requestBlob(endpoints.exportReceiptsSelected(), {
              method: "POST",
              body: { document_ids: documentIds } satisfies ExportSelectionRequest,
            })
          : await requestBlob(endpoints.exportReceiptsXlsx(params));
      const resolved = filename ?? defaultExportFilename();
      saveBlobAs(blob, resolved);
      return { blob, filename: resolved };
    },
  });
}

/** IMP4-T02: confirma borradores en lote (`POST` a `confirm-batch`). */
export function useConfirmBatch(): UseMutationResult<
  { confirmed: number; document_ids: string[] },
  Error,
  ConfirmBatchRequest
> {
  const queryClient = useQueryClient();
  return useMutation<
    { confirmed: number; document_ids: string[] },
    Error,
    ConfirmBatchRequest
  >({
    mutationFn: (payload) =>
      request<{ confirmed: number; document_ids: string[] }>(
        "POST",
        endpoints.confirmBatch(),
        payload,
      ),
    onSuccess: () => {
      invalidateReceiptViews(queryClient);
    },
  });
}

/**
 * IMP12-T02 (`CA-02`): intenta abrir el diálogo nativo de carpeta del SO. El
 * backend responde `{supported, cancelled, folder_path}` y solo lo intenta en
 * local con display; en headless/CI devuelve `supported:false` sin error. La
 * ruta nunca se persiste ni se muestra: la consume `folderPreview`/import.
 */
export function usePickFolder(): UseMutationResult<PickFolderResponse, ApiError, void> {
  return useMutation<PickFolderResponse, ApiError, void>({
    mutationFn: () => request<PickFolderResponse>("POST", endpoints.systemPickFolder()),
  });
}

/**
 * IMP12-T02 (`CA-02`): preview de la carpeta elegida con las mismas reglas del
 * import-folder. Devuelve nombre saneado y conteos; nunca rutas del servidor.
 */
export function useFolderPreview(): UseMutationResult<
  FolderPreviewResponse,
  ApiError,
  FolderPreviewRequest
> {
  return useMutation<FolderPreviewResponse, ApiError, FolderPreviewRequest>({
    mutationFn: (payload) =>
      request<FolderPreviewResponse>("POST", endpoints.folderPreview(), payload),
  });
}

/**
 * IMP12-T02 (`CA-05`): propaga campos comunes a los comprobantes indicados. El
 * backend aplica RBAC por documento y responde `{updated_ids, forbidden_ids,
 * not_found_ids}`; al confirmarse se refrescan documentos, resumen y búsquedas
 * activas (mismos filtros, sin reiniciar la vista).
 */
export function useBulkUpdateReceipts(): UseMutationResult<
  BulkUpdateResponse,
  ApiError,
  BulkUpdateRequest
> {
  const queryClient = useQueryClient();
  return useMutation<BulkUpdateResponse, ApiError, BulkUpdateRequest>({
    mutationFn: (payload) =>
      request<BulkUpdateResponse>("POST", endpoints.bulkUpdateReceipts(), payload),
    onSuccess: () => {
      invalidateReceiptViews(queryClient);
    },
  });
}

/* ---------------------- IMP7-T02 (`CA-03`): duplicados ----------------------- */
/**
 * `CA-03`: consulta duplicados contra la Biblioteca confirmada y dentro del
 * mismo lote para los borradores de `/import-review`. Es de solo lectura (aunque
 * el contrato use `POST` por volumen de ids), así que no invalida cachés: cada
 * llamada devuelve la foto actual y la vista decide cuándo repetirla.
 */
export function useCheckDuplicates(): UseMutationResult<
  DuplicateCheckResponse,
  ApiError,
  DuplicateCheckRequest
> {
  return useMutation<DuplicateCheckResponse, ApiError, DuplicateCheckRequest>({
    mutationFn: (payload) =>
      request<DuplicateCheckResponse>("POST", endpoints.checkDuplicates(), payload),
  });
}

/* ---------------------------------- Perfiles ----------------------------------- */

export function useProfiles(): UseQueryResult<ProfileList, Error> {
  return useQuery<ProfileList, Error>({
    queryKey: keys.profiles,
    queryFn: async ({ signal }) =>
      adaptProfileList(await request<unknown>("GET", endpoints.profiles(), undefined, signal)),
  });
}

/**
 * @deprecated IMP-T01 retiró la gestión libre de perfiles: el backend responde
 * 403 a POST/PATCH/DELETE. `useProfiles` es solo lectura (boleta/factura).
 */
export function useCreateProfile(): UseMutationResult<Profile, Error, ProfileCreate> {
  const queryClient = useQueryClient();
  return useMutation<Profile, Error, ProfileCreate>({
    mutationFn: (payload) => request<Profile>("POST", endpoints.profiles(), payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: keys.profiles });
    },
  });
}

/**
 * @deprecated IMP-T01 retiró la gestión libre de perfiles: el backend responde
 * 403 a POST/PATCH/DELETE. `useProfiles` es solo lectura (boleta/factura).
 */
export function useUpdateProfile(id: string): UseMutationResult<Profile, Error, ProfileUpdate> {
  const queryClient = useQueryClient();
  return useMutation<Profile, Error, ProfileUpdate>({
    mutationFn: (payload) => request<Profile>("PATCH", endpoints.profile(id), payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: keys.profiles });
      void queryClient.invalidateQueries({ queryKey: keys.profile(id) });
    },
  });
}

/**
 * @deprecated IMP-T01 retiró la gestión libre de perfiles: el backend responde
 * 403 a POST/PATCH/DELETE. `useProfiles` es solo lectura (boleta/factura).
 */
export function useDeleteProfile(): UseMutationResult<void, Error, string> {
  const queryClient = useQueryClient();
  return useMutation<void, Error, string>({
    mutationFn: (id) => request<void>("DELETE", endpoints.profile(id)),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: keys.profiles });
    },
  });
}

/* --------------------------- Resumen para Inicio -------------------------------- */

/** IMP-T02: tarjetas y tabla de recientes de `GET /api/v1/receipts/summary`. */
export function useReceiptsSummary(): UseQueryResult<ReceiptSummary, Error> {
  return useQuery<ReceiptSummary, Error>({
    queryKey: keys.receiptsSummary,
    queryFn: ({ signal }) =>
      request<ReceiptSummary>("GET", endpoints.receiptsSummary(), undefined, signal),
  });
}

/**
 * IMP-T03: nombre contractual (singular) tipado con el DTO congelado
 * `ReceiptSummaryResponse`. Comparte clave de caché con `useReceiptsSummary`.
 */
export function useReceiptSummary(): UseQueryResult<ReceiptSummaryResponse, Error> {
  return useQuery<ReceiptSummaryResponse, Error>({
    queryKey: keys.receiptsSummary,
    queryFn: ({ signal }) =>
      request<ReceiptSummaryResponse>("GET", endpoints.receiptsSummary(), undefined, signal),
  });
}

/* ------------------------------- Configuración --------------------------------- */

export function useSystemSettings(): UseQueryResult<SystemSettings, Error> {
  return useQuery<SystemSettings, Error>({
    queryKey: keys.systemSettings,
    queryFn: ({ signal }) =>
      request<SystemSettings>("GET", endpoints.systemSettings(), undefined, signal),
  });
}

/**
 * IMP5-T02 / `A07`: cuota real de solo lectura disponible para `admin` y
 * `user` (sin exponer la ruta de almacenamiento).
 */
export function useQuota(): UseQueryResult<QuotaResponse, Error> {
  return useQuery<QuotaResponse, Error>({
    queryKey: keys.quota,
    queryFn: ({ signal }) =>
      request<QuotaResponse>("GET", endpoints.quota(), undefined, signal),
  });
}

export function useUpdateSystemSettings(): UseMutationResult<
  SystemSettings,
  Error,
  SystemSettingsUpdate
> {
  const queryClient = useQueryClient();
  return useMutation<SystemSettings, Error, SystemSettingsUpdate>({
    mutationFn: (payload) =>
      request<SystemSettings>("PATCH", endpoints.systemSettings(), payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: keys.systemSettings });
      // Cambiar la cuota configurada altera la cuota real derivada.
      void queryClient.invalidateQueries({ queryKey: keys.quota });
    },
  });
}

export function useBackup(): UseMutationResult<BackupResponse, Error, BackupRequest> {
  const queryClient = useQueryClient();
  return useMutation<BackupResponse, Error, BackupRequest>({
    mutationFn: (payload) => request<BackupResponse>("POST", endpoints.backup(), payload),
    onSuccess: () => {
      // `IMP13-T02` (`CA-03`): el respaldo nuevo aparece en la lista al instante.
      void queryClient.invalidateQueries({ queryKey: keys.backups });
      void queryClient.invalidateQueries({ queryKey: keys.quota });
      void queryClient.invalidateQueries({ queryKey: keys.systemSettings });
    },
  });
}

/** `IMP13-T02` (`CA-03`): respaldos locales retenidos en `<storage>/.backups/`. */
export function useBackups(enabled = true): UseQueryResult<BackupListResponse, Error> {
  return useQuery<BackupListResponse, Error>({
    queryKey: keys.backups,
    queryFn: () => request<BackupListResponse>("GET", endpoints.backups()),
    enabled,
  });
}

export interface DownloadBackupResult {
  blob: Blob;
  filename: string;
}

/**
 * `IMP13-T02` (`CA-03`): descarga segura del `.zip` con la cookie de sesión y
 * el `filename` real del `Content-Disposition` (o el de la fila como respaldo).
 */
export function useDownloadBackup(): UseMutationResult<
  DownloadBackupResult,
  ApiError,
  string
> {
  return useMutation<DownloadBackupResult, ApiError, string>({
    mutationFn: async (filename) => {
      const { blob, filename: headerFilename } = await requestBlob(
        endpoints.downloadBackup(filename),
      );
      const resolved = headerFilename ?? filename;
      saveBlobAs(blob, resolved);
      return { blob, filename: resolved };
    },
  });
}

/**
 * `IMP20-T02` (`CA-01`): elimina un respaldo local por nombre validado en
 * backend (`DELETE` + CSRF/cookie). Invalida la lista y la cuota real.
 */
export function useDeleteBackup(): UseMutationResult<void, ApiError, string> {
  const queryClient = useQueryClient();
  return useMutation<void, ApiError, string>({
    mutationFn: (filename) => request<void>("DELETE", endpoints.deleteBackup(filename)),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: keys.backups });
      void queryClient.invalidateQueries({ queryKey: keys.quota });
    },
  });
}

export interface RestoreBackupInput {
  file?: File;
  backupName?: string;
}

/**
 * `IMP13-T02` (`CA-03`): restaura un respaldo verificado (multipart con `file`
 * o `backup_name`). Al terminar invalida documentos, resumen, búsquedas,
 * cuota, configuración y la propia lista de respaldos.
 */
export function useRestoreBackup(): UseMutationResult<
  RestoreResponse,
  ApiError,
  RestoreBackupInput
> {
  const queryClient = useQueryClient();
  return useMutation<RestoreResponse, ApiError, RestoreBackupInput>({
    mutationFn: async ({ file, backupName }) => {
      const form = new FormData();
      if (file) {
        form.append("file", file);
      } else if (backupName) {
        form.append("backup_name", backupName);
      }
      return request<RestoreResponse>("POST", endpoints.restore(), form);
    },
    onSuccess: () => {
      invalidateReceiptViews(queryClient);
      void queryClient.invalidateQueries({ queryKey: keys.backups });
      void queryClient.invalidateQueries({ queryKey: keys.quota });
      void queryClient.invalidateQueries({ queryKey: keys.systemSettings });
    },
  });
}

/** `IMP20-T02` (`CA-04`): estado de actualización (solo `admin`). */
export function useUpdateStatus(enabled = true): UseQueryResult<UpdateStatusResponse, ApiError> {
  return useQuery<UpdateStatusResponse, ApiError>({
    queryKey: keys.updateStatus,
    queryFn: ({ signal }) =>
      request<UpdateStatusResponse>("GET", endpoints.updateStatus(), undefined, signal),
    enabled,
  });
}

/** `IMP20-T02` (`CA-04`): inspección previa del `.zip` (multipart `file`). */
export function useInspectUpdate(): UseMutationResult<UpdateInspectionResponse, ApiError, File> {
  return useMutation<UpdateInspectionResponse, ApiError, File>({
    mutationFn: (file) => {
      const form = new FormData();
      form.append("file", file);
      return request<UpdateInspectionResponse>("POST", endpoints.updateInspect(), form);
    },
  });
}

/** `IMP20-T02` (`CA-04`): aplica el `.zip` verificado con confirmación explícita. */
export function useApplyUpdate(): UseMutationResult<UpdateApplyResponse, ApiError, File> {
  const queryClient = useQueryClient();
  return useMutation<UpdateApplyResponse, ApiError, File>({
    mutationFn: (file) => {
      const form = new FormData();
      form.append("file", file);
      form.append("confirm", "true");
      return request<UpdateApplyResponse>("POST", endpoints.updateApply(), form);
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: keys.updateStatus });
    },
  });
}

/* --------------------------- Búsqueda y consulta -------------------------------- */

export function useSearch(req: SearchRequest): UseQueryResult<SearchResponse, Error> {
  return useQuery<SearchResponse, Error>({
    // La clave incluye `receipt_type`, `exact` y `field`: cada combinación tiene su caché.
    queryKey: keys.search(req),
    queryFn: ({ signal }) =>
      request<SearchResponse>(
        "POST",
        endpoints.search(req.exact === true, req.field ?? "all"),
        toSearchWire(req),
        signal,
      ),
  });
}

export function useQueryAnswer(): UseMutationResult<QueryResponse, Error, QueryRequest> {
  return useMutation<QueryResponse, Error, QueryRequest>({
    mutationFn: (payload) => {
      const filters = payload.filters;
      if (!filters) {
        return request<QueryResponse>("POST", endpoints.query(), payload);
      }
      // Mismo criterio que `useSearch`: `receipt_type` se traduce a `profile_id`
      // y no se envía como campo literal del contrato congelado.
      const typed =
        filters.receipt_type === "boleta" || filters.receipt_type === "factura"
          ? filters.receipt_type
          : null;
      return request<QueryResponse>("POST", endpoints.query(), {
        ...payload,
        filters: {
          profile_id: typed ?? filters.profile_id ?? null,
          date_eq: filters.date_eq,
          date_from: filters.date_from,
          date_to: filters.date_to,
        },
      });
    },
  });
}

/* ----------------------------------- Evals ------------------------------------- */

export function useEvalsRuns(): UseQueryResult<EvalsRunList, Error> {
  return useQuery<EvalsRunList, Error>({
    queryKey: keys.evalsRuns,
    queryFn: ({ signal }) => request<EvalsRunList>("GET", endpoints.evalsRuns(), undefined, signal),
  });
}

export function useEvalsRun(id: string): UseQueryResult<EvalsRun, Error> {
  return useQuery<EvalsRun, Error>({
    queryKey: keys.evalsRun(id),
    queryFn: ({ signal }) => request<EvalsRun>("GET", endpoints.evalsRun(id), undefined, signal),
    enabled: id.length > 0,
  });
}

export function useCreateEvalsRun(): UseMutationResult<EvalsRun, Error, EvalsRunCreate> {
  const queryClient = useQueryClient();
  return useMutation<EvalsRun, Error, EvalsRunCreate>({
    mutationFn: (payload) => request<EvalsRun>("POST", endpoints.evalsRuns(), payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: keys.evalsRuns });
    },
  });
}
