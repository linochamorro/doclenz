import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  API_BASE,
  ApiError,
  clearSession,
  readAccessToken,
  request,
  writeSession,
} from "../../frontend/src/shared/api/client";

const SESSION = {
  access_token: "tok_test_123",
  token_type: "Bearer",
  expires_in: 3600,
};

function fakeResponse(body: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    statusText: String(status),
    json: async () => body,
    headers: new Headers(),
  } as Response;
}

describe("cliente API tipado", () => {
  beforeEach(() => {
    window.localStorage.clear();
    writeSession(SESSION);
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(fakeResponse({ items: [] })));
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("construye la URL base y envía el header Bearer de la sesión", async () => {
    await request("GET", "/documents");

    expect(API_BASE).toBe("/api/v1");
    expect(fetch).toHaveBeenCalledTimes(1);
    const [url, init] = vi.mocked(fetch).mock.calls[0];
    expect(url).toBe("/api/v1/documents");
    expect(new Headers(init?.headers).get("Authorization")).toBe(
      "Bearer tok_test_123",
    );
  });

  it("serializa el cuerpo JSON y reenvía el AbortSignal", async () => {
    const controller = new AbortController();

    await request("POST", "/search", { query: "suiza" }, controller.signal);

    const [url, init] = vi.mocked(fetch).mock.calls[0];
    expect(url).toBe("/api/v1/search");
    expect(init?.method).toBe("POST");
    expect(new Headers(init?.headers).get("Content-Type")).toBe("application/json");
    expect(init?.body).toBe(JSON.stringify({ query: "suiza" }));
    expect(init?.signal).toBe(controller.signal);
  });

  it("parsea el ApiError del cuerpo y expone su código", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(
      fakeResponse({ error: { code: "validation_error" } }, 422),
    );

    const promise = request("GET", "/documents");
    await expect(promise).rejects.toBeInstanceOf(ApiError);
    await expect(promise).rejects.toMatchObject({ status: 422, code: "validation_error" });
  });

  it("limpia la sesión y lanza ApiError ante un 401", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(fakeResponse({ error: { code: "unauthorized" } }, 401));

    await expect(request("GET", "/me")).rejects.toBeInstanceOf(ApiError);
    expect(readAccessToken()).toBeNull();
    expect(vi.mocked(fetch)).toHaveBeenCalledTimes(1);
  });

  it("devuelve undefined para respuestas sin contenido", async () => {
    vi.mocked(fetch).mockResolvedValueOnce({
      ok: true,
      status: 204,
      statusText: "No Content",
      json: async () => {
        throw new Error("no body");
      },
      headers: new Headers(),
    } as Response);

    await expect(request("DELETE", "/documents")).resolves.toBeUndefined();
  });
});
