/**
 * Cliente HTTP tipado para la API v1.
 * Los tipos congelados de F01 se importan de `./schema` sin modificarlos.
 */

import type { components } from "./schema";
import { readStoredValue, removeStoredValue, writeStoredValue } from "../storage";

export type ApiErrorBody = components["schemas"]["ApiError"];
export type LoginResponse = components["schemas"]["LoginResponse"];
export type HttpMethod = "GET" | "POST" | "PATCH" | "PUT" | "DELETE";

export const API_BASE = "/api/v1";
const SESSION_KEY = "doclenz.session";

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

export function writeSession(session: LoginResponse): void {
  writeStoredValue(SESSION_KEY, JSON.stringify(session));
}

export function clearSession(): void {
  removeStoredValue(SESSION_KEY);
}

export function readAccessToken(): string | null {
  const raw = readStoredValue(SESSION_KEY);
  if (!raw) {
    return null;
  }
  try {
    const parsed: unknown = JSON.parse(raw);
    if (
      typeof parsed === "object" &&
      parsed !== null &&
      "access_token" in parsed &&
      typeof parsed.access_token === "string"
    ) {
      return parsed.access_token;
    }
  } catch {
    // Sesión corrupta: se trata como ausente.
  }
  return null;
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
  return undefined;
}

export async function request<T>(
  method: HttpMethod,
  path: string,
  body?: unknown,
  signal?: AbortSignal,
): Promise<T> {
  const headers = new Headers();
  const token = readAccessToken();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const init: RequestInit = { method, headers };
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
    clearSession();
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
