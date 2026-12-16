/**
 * Cliente HTTP tipado para la API v1.
 * Los tipos congelados de F01 se importan de `./schema` sin modificarlos.
 */

import type { components } from "./schema";

export type ApiErrorBody = components["schemas"]["ApiError"];
export type LoginResponse = components["schemas"]["LoginResponse"];
export type HttpMethod = "GET" | "POST" | "PATCH" | "PUT" | "DELETE";

export const API_BASE = "/api/v1";

/* ----------------------------------- Progreso ---------------------------------- */

export interface ProgressEvent {
  phase: "uploading" | "processing";
  percent: number;
}

export type ProgressHandler = (event: ProgressEvent) => void;

/**
 * Guarda un `File` en memoria (sin persistir en BD) para la vista de revisión
 * de archivo ilegible (`/unreadable-review`) y devuelve una clave de un solo
 * uso que viaja en la URL. Los archivos no son serializables, por lo que no
 * caben en el estado de navegación de forma fiable.
 */
const unreadableFiles = new Map<string, File>();

export function storeUnreadableFile(file: File): string {
  const key = crypto.randomUUID();
  unreadableFiles.set(key, file);
  return key;
}

export function takeUnreadableFile(key: string): File | null {
  const file = unreadableFiles.get(key);
  if (file !== undefined) {
    unreadableFiles.delete(key);
  }
  return file ?? null;
}

/**
 * Sube un cuerpo `FormData` con `XMLHttpRequest` para exponer el porcentaje
 * real de subida (`upload.onprogress`) y una fase de procesamiento (`processing`
 * al 100 % mientras el servidor responde). No usa `fetch` porque éste no
 * expone progreso de subida.
 */
export async function requestWithProgress<T>(
  method: HttpMethod,
  path: string,
  body: FormData,
  onProgress: ProgressHandler,
): Promise<T> {
  return new Promise<T>((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    const url = `${API_BASE}${path}`;

    xhr.open(method, url, true);
    // `D07/D09`: la sesión viaja en la cookie `HttpOnly`; el navegador nunca
    // lee ni envía el token, y `withCredentials` incluye la cookie en el XHR.
    xhr.withCredentials = true;
    // `FormData` lleva su propio `Content-Type` (boundary): no se fija manualmente.

    let settled = false;
    let uploadFinished = false;
    const markProcessing = () => {
      if (!uploadFinished) {
        uploadFinished = true;
        onProgress({ phase: "processing", percent: 100 });
      }
    };

    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable) {
        const percent = Math.round((event.loaded / event.total) * 100);
        onProgress({ phase: "uploading", percent });
        if (event.loaded === event.total) {
          markProcessing();
        }
      }
    };
    xhr.upload.onload = () => markProcessing();

    const settle = (status: number, ok: boolean, payload: unknown, code?: string) => {
      if (settled) {
        return;
      }
      settled = true;
      if (ok) {
        resolve(payload as T);
      } else {
        reject(new ApiError(status, code ?? `http_${status}`, errorMessage(payload)));
      }
    };

    xhr.onload = () => {
      markProcessing();
      const status = xhr.status;
      if (status === 401) {
        notifyUnauthorized();
        settle(401, false, null, "unauthorized");
        return;
      }
      let payload: unknown;
      try {
        payload = xhr.responseText ? JSON.parse(xhr.responseText) : null;
      } catch {
        payload = null;
      }
      if (status >= 200 && status < 300) {
        settle(status, true, payload);
      } else {
        settle(status, false, payload, errorCode(payload));
      }
    };

    xhr.onerror = () => {
      if (settled) {
        return;
      }
      settled = true;
      reject(new ApiError(0, "http_error", "Error de red al subir el documento."));
    };

    xhr.send(body);
  });
}

/**
 * Canal de sesión: no hay token en `localStorage` que limpiar (`D07/D09`).
 * El 401 solo notifica al `AuthProvider` para que baje `isAuthenticated` y
 * `user` en el mismo instante, sin acoplar el cliente a React.
 */
type UnauthorizedListener = () => void;
const unauthorizedListeners = new Set<UnauthorizedListener>();

export function onUnauthorized(listener: UnauthorizedListener): () => void {
  unauthorizedListeners.add(listener);
  return () => {
    unauthorizedListeners.delete(listener);
  };
}

function notifyUnauthorized(): void {
  for (const listener of unauthorizedListeners) {
    listener();
  }
}

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;

  constructor(status: number, code: string, message?: string) {
    super(message ?? code);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

function errorMessage(payload: unknown): string | undefined {
  if (typeof payload !== "object" || payload === null) {
    return undefined;
  }
  const candidate = payload as Record<string, unknown>;
  if (typeof candidate.detail === "string") {
    return candidate.detail;
  }
  if (typeof candidate.message === "string") {
    return candidate.message;
  }
  return undefined;
}

function errorCode(payload: unknown): string | undefined {
  if (typeof payload !== "object" || payload === null) {
    return undefined;
  }
  const candidate = payload as Record<string, unknown>;
  if (typeof candidate.error === "object" && candidate.error !== null) {
    const nested = candidate.error as Record<string, unknown>;
    if (typeof nested.code === "string") {
      return nested.code;
    }
  }
  // El backend de documentos devuelve `{"detail": {"code": "..."}}` en los
  // rechazos de ingesta (`NOT_A_RECEIPT`, `TOO_MANY_FILES`, cuota...). Sin
  // esto, `ApiError.code` se quedaba en el genérico `http_<status>`.
  if (typeof candidate.detail === "object" && candidate.detail !== null) {
    const nested = candidate.detail as Record<string, unknown>;
    if (typeof nested.code === "string") {
      return nested.code;
    }
  }
  return undefined;
}

export async function request<T>(
  method: HttpMethod,
  path: string,
  body?: unknown,
  signal?: AbortSignal,
): Promise<T> {
  const headers = new Headers();

  // `D07/D09`: cookie `HttpOnly` de sesión, sin `Authorization: Bearer`.
  const init: RequestInit = { method, headers, credentials: "include" };
  if (signal) {
    init.signal = signal;
  }
  if (body !== undefined) {
    if (typeof FormData !== "undefined" && body instanceof FormData) {
      init.body = body;
    } else {
      headers.set("Content-Type", "application/json");
      init.body = JSON.stringify(body);
    }
  }

  const response = await fetch(`${API_BASE}${path}`, init);

  if (response.status === 401) {
    notifyUnauthorized();
    throw new ApiError(401, "unauthorized", "Unauthorized");
  }

  if (!response.ok) {
    let payload: unknown;
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
    throw new ApiError(
      response.status,
      errorCode(payload) ?? `http_${response.status}`,
      errorMessage(payload),
    );
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

/* --------------------------- Progreso NDJSON (IMP19) -------------------------- */

/** Objeto de una línea NDJSON ya parseado (contrato estable por `type`). */
export type NdjsonMessage = Record<string, unknown>;

/** Resultado del intento de streaming: servidor NDJSON o entorno sin soporte. */
export type NdjsonStreamStatus = "streamed" | "unsupported";

export interface NdjsonStreamOptions {
  method?: HttpMethod;
  /** Cuerpo JSON (la ruta de importación espera `ImportFolderRequest`). */
  body?: unknown;
  signal?: AbortSignal;
  /** Se invoca por cada objeto NDJSON completo, en orden de llegada. */
  onMessage: (message: NdjsonMessage) => void;
}

const NDJSON_MEDIA_TYPE = /^application\/x-ndjson\b/i;

function isImportSummaryPayload(value: unknown): value is NdjsonMessage {
  if (typeof value !== "object" || value === null) {
    return false;
  }
  const record = value as Record<string, unknown>;
  return (
    typeof record.imported === "number" &&
    typeof record.total_found === "number" &&
    Array.isArray(record.imported_documents)
  );
}

/** `P05BP-T01` (`L01`): cualquier 2xx no interpretable es error terminal, sin re-POST. */
function invalidImportStream(message = "Invalid import stream response."): ApiError {
  return new ApiError(502, "IMPORT_STREAM_INVALID", message);
}

/**
 * `IMP19-T02` (`CA-02`): consume una respuesta NDJSON en streaming con la misma
 * cookie `HttpOnly` y semántica de error que `request`.
 *
 * `P05BP-T01` (`L01`): solo devuelve `"unsupported"` cuando el endpoint no
 * existe (`404`/`405`), para que el llamador use el endpoint legado sin miedo a
 * duplicar archivos. Cualquier `2xx` ya pudo procesar la carpeta: si no declara
 * `application/x-ndjson` pero trae un resumen JSON válido, se entrega como
 * evento `complete`; si es un `2xx` no interpretable, falta el lector o falla la
 * lectura, se lanza `ApiError(502, "IMPORT_STREAM_INVALID")` sin reintentar. Un
 * error de red también lanza `ApiError(0, "http_error")` sin segundo POST. El
 * `401` notifica a la sesión y el resto de `4xx/5xx` previos se propagan como
 * `ApiError` con su código.
 */
export async function requestNdjsonStream(
  path: string,
  options: NdjsonStreamOptions,
): Promise<NdjsonStreamStatus> {
  const headers = new Headers();
  headers.set("Content-Type", "application/json");
  const init: RequestInit = {
    method: options.method ?? "POST",
    headers,
    credentials: "include",
  };
  if (options.signal) {
    init.signal = options.signal;
  }
  if (options.body !== undefined) {
    init.body = JSON.stringify(options.body);
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, init);
  } catch {
    throw new ApiError(0, "http_error", "Error de red al importar la carpeta.");
  }

  if (response.status === 401) {
    notifyUnauthorized();
    throw new ApiError(401, "unauthorized", "Unauthorized");
  }
  if (response.status === 404 || response.status === 405) {
    return "unsupported";
  }
  if (!response.ok) {
    let payload: unknown;
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
    throw new ApiError(
      response.status,
      errorCode(payload) ?? `http_${response.status}`,
      errorMessage(payload),
    );
  }

  const contentType = response.headers.get("Content-Type") ?? "";
  if (!NDJSON_MEDIA_TYPE.test(contentType.trim())) {
    let payload: unknown;
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
    if (!isImportSummaryPayload(payload)) {
      throw invalidImportStream();
    }
    options.onMessage({ type: "complete", summary: payload });
    return "streamed";
  }
  const reader = response.body?.getReader?.();
  if (!reader) {
    throw invalidImportStream("Import stream reader unavailable.");
  }

  const decoder = new TextDecoder();
  let buffer = "";
  const emit = (rawLine: string) => {
    const line = rawLine.trim();
    if (line === "") {
      return;
    }
    let parsed: unknown;
    try {
      parsed = JSON.parse(line);
    } catch {
      throw invalidImportStream("Invalid NDJSON line.");
    }
    if (typeof parsed === "object" && parsed !== null) {
      options.onMessage(parsed as NdjsonMessage);
    }
  };

  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) {
        break;
      }
      buffer += decoder.decode(value, { stream: true });
      let newline = buffer.indexOf("\n");
      while (newline >= 0) {
        emit(buffer.slice(0, newline));
        buffer = buffer.slice(newline + 1);
        newline = buffer.indexOf("\n");
      }
    }
    buffer += decoder.decode();
    emit(buffer);
    return "streamed";
  } catch (error) {
    try {
      await reader.cancel();
    } catch {
      // El cuerpo ya estaba cerrado: no hay nada más que liberar.
    }
    if (error instanceof ApiError) {
      throw error;
    }
    throw invalidImportStream("Import stream read failed.");
  }
}

/* ------------------------------ Descarga (INFO-01) ----------------------------- */

export interface BlobResponse {
  blob: Blob;
  filename: string | null;
  contentType: string | null;
}

/** Normaliza el nombre para el atributo `download`: nunca separadores de ruta. */
export function sanitizeFilename(name: string): string {
  const printable = Array.from(name)
    .filter((char) => {
      const code = char.charCodeAt(0);
      return code > 31 && code !== 127;
    })
    .join("");
  const cleaned = printable.replace(/[\\/]/g, "_").replace(/^\.+/, "").trim();
  return cleaned.length > 0 ? cleaned : "document";
}

/**
 * Prioriza `filename*=UTF-8''…` (RFC 5987) y cae a `filename="…"`.
 * El backend emite ambos en `Content-Disposition`.
 */
export function filenameFromContentDisposition(header: string | null): string | null {
  if (!header) {
    return null;
  }
  const extended = /(?:^|;)\s*filename\*\s*=\s*(?:UTF-8'')?([^;]+)/i.exec(header);
  if (extended?.[1]) {
    const raw = extended[1].trim().replace(/^"|"$/g, "");
    try {
      return sanitizeFilename(decodeURIComponent(raw));
    } catch {
      // Cabecera mal formada: se intenta con el valor ASCII.
    }
  }
  const plain = /(?:^|;)\s*filename\s*=\s*(?:"([^"]*)"|([^;]+))/i.exec(header);
  const raw = plain?.[1] ?? plain?.[2];
  return raw ? sanitizeFilename(raw.trim()) : null;
}

/**
 * Opciones de {@link requestBlob}. El método por defecto es `GET` (compatibilidad
 * con descargas y vistas previas); `body` se serializa como JSON y exige un
 * método que lo transporte (p. ej. `POST`).
 */
export interface RequestBlobOptions {
  signal?: AbortSignal;
  method?: HttpMethod;
  body?: unknown;
}

/** Diferencia el segundo argumento posicional antiguo (`AbortSignal`) de las opciones. */
function isAbortSignal(value: unknown): value is AbortSignal {
  return (
    typeof value === "object" &&
    value !== null &&
    typeof (value as AbortSignal).aborted === "boolean" &&
    typeof (value as AbortSignal).addEventListener === "function"
  );
}

/**
 * Descarga binaria con la misma cookie `HttpOnly` y la misma semántica de
 * error que `request`. No parsea JSON: el cuerpo es el documento original.
 *
 * `IMP17-T02` Loop 2 (`M01-R`): acepta `{ method, body }` para no enviar
 * cientos de ids por query string (límite de cabeceras del navegador). El
 * segundo argumento posicional `AbortSignal` se conserva.
 */
export async function requestBlob(
  path: string,
  options: RequestBlobOptions | AbortSignal = {},
): Promise<BlobResponse> {
  const config: RequestBlobOptions = isAbortSignal(options) ? { signal: options } : options;
  const headers = new Headers();

  const init: RequestInit = {
    method: config.method ?? "GET",
    headers,
    credentials: "include",
  };
  if (config.signal) {
    init.signal = config.signal;
  }
  if (config.body !== undefined) {
    headers.set("Content-Type", "application/json");
    init.body = JSON.stringify(config.body);
  }

  const response = await fetch(`${API_BASE}${path}`, init);
  if (response.status === 401) {
    notifyUnauthorized();
    throw new ApiError(401, "unauthorized", "Unauthorized");
  }
  if (!response.ok) {
    throw new ApiError(
      response.status,
      response.status === 403 ? "forbidden" : `http_${response.status}`,
    );
  }

  return {
    blob: await response.blob(),
    filename: filenameFromContentDisposition(response.headers.get("Content-Disposition")),
    contentType: response.headers.get("Content-Type"),
  };
}

/** Dispara la descarga del Blob con un nombre saneado y libera la URL objeto. */
export function saveBlobAs(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = sanitizeFilename(filename);
  anchor.rel = "noopener";
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}
