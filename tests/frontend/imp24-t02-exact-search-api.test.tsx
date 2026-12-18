/**
 * IMP24-T02 · Designer — CA-02: contrato HTTP de `useSearch` con `exact=true`
 * como query param de `POST api/v1/search`, cuerpo sin `exact` y clave de caché
 * que distingue el modo exacto.
 *
 * RED → GREEN con fetch simulado y datos 100 % sintéticos. No usa rutas del
 * host ni toca `temporary/`.
 */

import { renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { API_BASE } from "../../frontend/src/shared/api/client";
import { endpoints } from "../../frontend/src/shared/api/endpoints";
import { keys, useSearch } from "../../frontend/src/shared/api/hooks";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import type { SearchRequest } from "../../frontend/src/shared/api/v1-planned-types";

interface FetchCall {
  url: string;
  init?: RequestInit;
}

const calls: FetchCall[] = [];

function fakeResponse(body: unknown): Response {
  return {
    ok: true,
    status: 200,
    statusText: "200",
    json: async () => body,
    headers: new Headers(),
  } as Response;
}

function baseRequest(overrides: Partial<SearchRequest> = {}): SearchRequest {
  return {
    query: "BOTICA PRÓCERES FARMA",
    profile_id: "boleta",
    mode: "hybrid",
    page: 1,
    page_size: 20,
    ...overrides,
  };
}

beforeEach(() => {
  calls.length = 0;
  vi.stubGlobal(
    "fetch",
    vi.fn((input: unknown, init?: RequestInit) => {
      calls.push({ url: String(input ?? ""), init });
      return Promise.resolve(
        fakeResponse({ items: [], total: 0, page: 1, page_size: 20 }),
      );
    }),
  );
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("IMP24-T02 · CA-02 · wire de búsqueda exacta", () => {
  it("1. endpoints.search solo añade ?exact=true cuando está marcado", () => {
    const base = endpoints.search();
    expect(base).toBe(["", "search"].join("/"));
    expect(endpoints.search(false)).toBe(base);
    expect(endpoints.search(true)).toBe(`${base}?exact=true`);
  });

  it("2. useSearch con exact=true envía exact=true en la query y lo omite del cuerpo JSON", async () => {
    const { result } = renderHook(
      () => useSearch(baseRequest({ exact: true })),
      { wrapper: QueryProvider },
    );
    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(calls).toHaveLength(1);
    expect(calls[0].url).toBe(`${API_BASE}${endpoints.search(true)}`);
    expect(calls[0].url.endsWith("/search?exact=true")).toBe(true);
    expect(calls[0].init?.method).toBe("POST");
    const body = JSON.parse(String(calls[0].init?.body)) as Record<string, unknown>;
    expect(body).not.toHaveProperty("exact");
    expect(body).not.toHaveProperty("receipt_type");
    expect(body.query).toBe("BOTICA PRÓCERES FARMA");
    expect(body.profile_id).toBe("boleta");
  });

  it("3. useSearch sin exact o exact=false no añade query param ni campo en el cuerpo", async () => {
    const first = renderHook(() => useSearch(baseRequest()), { wrapper: QueryProvider });
    await waitFor(() => expect(first.result.current.isSuccess).toBe(true));
    const second = renderHook(
      () => useSearch(baseRequest({ exact: false })),
      { wrapper: QueryProvider },
    );
    await waitFor(() => expect(second.result.current.isSuccess).toBe(true));

    expect(calls).toHaveLength(2);
    expect(calls[0].url).toBe(`${API_BASE}${endpoints.search()}`);
    expect(calls[1].url).toBe(`${API_BASE}${endpoints.search()}`);
    expect(calls.every((call) => !call.url.includes("exact="))).toBe(true);
    for (const call of calls) {
      const body = JSON.parse(String(call.init?.body)) as Record<string, unknown>;
      expect(body).not.toHaveProperty("exact");
    }
  });

  it("4. keys.search distingue exact=true de exact=false/ausente", () => {
    const plain = keys.search(baseRequest());
    const falseKey = keys.search(baseRequest({ exact: false }));
    const exactKey = keys.search(baseRequest({ exact: true }));
    expect(plain).not.toEqual(exactKey);
    expect(exactKey).not.toEqual(falseKey);
    expect(keys.search(baseRequest({ exact: true }))).toEqual(exactKey);
  });
});
