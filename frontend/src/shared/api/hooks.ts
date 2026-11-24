/**
 * Hooks de React Query para la API v1. Todas las claves de caché son
 * estables y las mutaciones invalidan las consultas afectadas.
 */

import {
  useMutation,
  useQuery,
  useQueryClient,
  type UseMutationResult,
  type UseQueryResult,
} from "@tanstack/react-query";

import {
  adaptDocumentDetail,
  adaptFieldPatches,
  adaptProfileList,
  type RawDocumentDetail,
} from "./adapters";
import { clearSession, request, writeSession } from "./client";
import { endpoints, type DocumentListParams } from "./endpoints";
import type {
  BackupRequest,
  BackupResponse,
  DocumentDetail,
  DocumentFieldsPatch,
  DocumentList,
  DocumentSummary,
  EvalsRun,
  EvalsRunCreate,
  EvalsRunList,
  ImportFolderRequest,
  ImportFolderSummary,
  LoginRequest,
  LoginResponse,
  Profile,
  ProfileCreate,
  ProfileList,
  ProfileUpdate,
  QueryRequest,
  QueryResponse,
  ReceiptSummary,
  SearchRequest,
  SearchResponse,
  SystemSettings,
  SystemSettingsUpdate,
  UserCreate,
  UserResponse,
  UserUpdate,
} from "./v1-planned-types";

const keys = {
  me: ["auth", "me"] as const,
  users: ["users"] as const,
  documents: ["documents"] as const,
  document: (id: string) => ["documents", "detail", id] as const,
  profiles: ["profiles"] as const,
  profile: (id: string) => ["profiles", "detail", id] as const,
  receiptsSummary: ["receipts", "summary"] as const,
  systemSettings: ["settings", "system"] as const,
  search: (req: SearchRequest) => ["search", JSON.stringify(req)] as const,
  evalsRuns: ["evals", "runs"] as const,
  evalsRun: (id: string) => ["evals", "runs", id] as const,
};

/* -------------------------------- Autenticación -------------------------------- */

export function useLogin(): UseMutationResult<LoginResponse, Error, LoginRequest> {
  const queryClient = useQueryClient();
  return useMutation<LoginResponse, Error, LoginRequest>({
    mutationFn: (credentials) => request<LoginResponse>("POST", endpoints.login(), credentials),
    onSuccess: (session) => {
      writeSession(session);
      void queryClient.invalidateQueries({ queryKey: keys.me });
    },
  });
}

export function useLogout(): UseMutationResult<void, Error, void> {
  const queryClient = useQueryClient();
  return useMutation<void, Error, void>({
    mutationFn: async () => {
      try {
        await request<void>("POST", endpoints.logout());
      } finally {
        clearSession();
      }
    },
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

export function useUsers(): UseQueryResult<UserResponse[], Error> {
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
    queryFn: async ({ signal }) =>
      adaptDocumentDetail(
        await request<RawDocumentDetail>("GET", endpoints.document(id), undefined, signal),
      ),
    enabled: id.length > 0,
  });
}

export function useUploadDocument(): UseMutationResult<
  DocumentSummary,
  Error,
  { file: File; profile_id: string; title?: string; document_date?: string }
> {
  const queryClient = useQueryClient();
  return useMutation<
    DocumentSummary,
    Error,
    { file: File; profile_id: string; title?: string; document_date?: string }
  >({
    mutationFn: ({ file, profile_id, title, document_date }) => {
      const form = new FormData();
      form.append("file", file);
      form.append("profile_id", profile_id);
      if (title !== undefined) {
        form.append("title", title);
      }
      if (document_date !== undefined) {
        form.append("document_date", document_date);
      }
      return request<DocumentSummary>("POST", endpoints.documents(), form);
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: keys.documents });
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
      void queryClient.invalidateQueries({ queryKey: keys.document(id) });
      void queryClient.invalidateQueries({ queryKey: keys.documents });
    },
  });
}

export function useDeleteDocument(): UseMutationResult<void, Error, string> {
  const queryClient = useQueryClient();
  return useMutation<void, Error, string>({
    mutationFn: (id) => request<void>("DELETE", endpoints.document(id)),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: keys.documents });
    },
  });
}

/**
 * RF-02b: importación por lote desde una carpeta. Disponible para `admin` y
 * `user` (decisión de Lino 2026-11-22): no se añade ninguna ruta de administración.
 */
export function useImportFolder(): UseMutationResult<
  ImportFolderSummary,
  Error,
  ImportFolderRequest
> {
  const queryClient = useQueryClient();
  return useMutation<ImportFolderSummary, Error, ImportFolderRequest>({
    mutationFn: (payload) => request<ImportFolderSummary>("POST", endpoints.importFolder(), payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: keys.documents });
    },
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

export function useCreateProfile(): UseMutationResult<Profile, Error, ProfileCreate> {
  const queryClient = useQueryClient();
  return useMutation<Profile, Error, ProfileCreate>({
    mutationFn: (payload) => request<Profile>("POST", endpoints.profiles(), payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: keys.profiles });
    },
  });
}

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

/* ------------------------------- Configuración --------------------------------- */

export function useSystemSettings(): UseQueryResult<SystemSettings, Error> {
  return useQuery<SystemSettings, Error>({
    queryKey: keys.systemSettings,
    queryFn: ({ signal }) =>
      request<SystemSettings>("GET", endpoints.systemSettings(), undefined, signal),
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
    },
  });
}

export function useBackup(): UseMutationResult<BackupResponse, Error, BackupRequest> {
  return useMutation<BackupResponse, Error, BackupRequest>({
    mutationFn: (payload) => request<BackupResponse>("POST", endpoints.backup(), payload),
  });
}

/* --------------------------- Búsqueda y consulta -------------------------------- */

export function useSearch(req: SearchRequest): UseQueryResult<SearchResponse, Error> {
  return useQuery<SearchResponse, Error>({
    queryKey: keys.search(req),
    queryFn: ({ signal }) => request<SearchResponse>("POST", endpoints.search(), req, signal),
  });
}

export function useQueryAnswer(): UseMutationResult<QueryResponse, Error, QueryRequest> {
  return useMutation<QueryResponse, Error, QueryRequest>({
    mutationFn: (payload) => request<QueryResponse>("POST", endpoints.query(), payload),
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
