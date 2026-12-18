/**
 * IMP24B-T01 · Designer — CA-02: contrato HTTP de `useSearch` con `field` y
 * `exact` como query params de `POST api/v1/search`, cuerpo JSON sin `field`
 * ni `exact`, y clave de caché que distingue la combinación completa.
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
import type {
  SearchField,
  SearchRequest,
} from "../../frontend/src/shared/api/v1-planned-types";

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

describe("IMP24B-T01 · CA-02 · wire de búsqueda por campo y exacta", () => {
  it("1. endpoints.search combina exact y field de forma estable y omite valores por defecto", () => {
    const base = endpoints.search();
    expect(base).toBe(["", "search"].join("/"));
    expect(endpoints.search(false)).toBe(base);
    expect(endpoints.search(false, "all")).toBe(base);
    expect(endpoints.search(true)).toBe(`${base}?exact=true`);
    expect(endpoints.search(true, "all")).toBe(`${base}?exact=true`);

    expect(endpoints.search(false, "issuer_name")).toBe(`${base}?field=issuer_name`);
    expect(endpoints.search(true, "issuer_ruc")).toBe(
      `${base}?exact=true&field=issuer_ruc`,
    );
    // Orden estable en llamadas repetidas.
    expect(endpoints.search(true, "issuer_ruc")).toBe(
      endpoints.search(true, "issuer_ruc"),
    );

    const fields: readonly SearchField[] = [
      "issuer_name",
      "issuer_ruc",
      "customer_name",
      "customer_doc_number",
      "receipt_number",
      "items",
    ];
    for (const field of fields) {
      expect(endpoints.search(false, field)).toBe(`${base}?field=${field}`);
      expect(endpoints.search(true, field)).toContain("exact=true");
      expect(endpoints.search(true, field)).toContain(`field=${field}`);
    }
  });

  it("2. useSearch envía field y exact en la query y los omite del cuerpo JSON", async () => {
    const { result } = renderHook(
      () => useSearch(baseRequest({ exact: true, field: "issuer_name" })),
      { wrapper: QueryProvider },
    );
    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(calls).toHaveLength(1);
    expect(calls[0].url).toBe(`${API_BASE}${endpoints.search(true, "issuer_name")}`);
    expect(calls[0].url.endsWith("/search?exact=true&field=issuer_name")).toBe(true);
    expect(calls[0].init?.method).toBe("POST");
    const body = JSON.parse(String(calls[0].init?.body)) as Record<string, unknown>;
    expect(body).not.toHaveProperty("exact");
    expect(body).not.toHaveProperty("field");
    expect(body).not.toHaveProperty("receipt_type");
    expect(body.query).toBe("BOTICA PRÓCERES FARMA");
    expect(body.profile_id).toBe("boleta");
  });

  it("3. useSearch con field concreto sin exact añade solo field y nunca lo mete en el cuerpo", async () => {
    const { result } = renderHook(
      () => useSearch(baseRequest({ field: "items" })),
      { wrapper: QueryProvider },
    );
    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(calls).toHaveLength(1);
    expect(calls[0].url).toBe(`${API_BASE}${endpoints.search(false, "items")}`);
    expect(calls[0].url.endsWith("/search?field=items")).toBe(true);
    expect(calls[0].url).not.toContain("exact=");
    const body = JSON.parse(String(calls[0].init?.body)) as Record<string, unknown>;
    expect(body).not.toHaveProperty("field");
    expect(body).not.toHaveProperty("exact");
  });

  it("4. useSearch con field=all (o ausente) y exact=false no añade query ni campos al cuerpo", async () => {
    const first = renderHook(
      () => useSearch(baseRequest({ field: "all", exact: false })),
      { wrapper: QueryProvider },
    );
    await waitFor(() => expect(first.result.current.isSuccess).toBe(true));
    const second = renderHook(() => useSearch(baseRequest()), {
      wrapper: QueryProvider,
    });
    await waitFor(() => expect(second.result.current.isSuccess).toBe(true));

    expect(calls).toHaveLength(2);
    expect(calls[0].url).toBe(`${API_BASE}${endpoints.search()}`);
    expect(calls[1].url).toBe(`${API_BASE}${endpoints.search()}`);
    expect(calls.every((call) => !call.url.includes("exact="))).toBe(true);
    expect(calls.every((call) => !call.url.includes("field="))).toBe(true);
    for (const call of calls) {
      const body = JSON.parse(String(call.init?.body)) as Record<string, unknown>;
      expect(body).not.toHaveProperty("field");
      expect(body).not.toHaveProperty("exact");
    }
  });

  it("5. keys.search distingue field, exact y la combinación completa", () => {
    const allExplicit = keys.search(baseRequest({ field: "all", exact: false }));
    const defaultKey = keys.search(baseRequest());
    expect(defaultKey).not.toEqual(
      keys.search(baseRequest({ field: "issuer_name", exact: false })),
    );
    expect(defaultKey).not.toEqual(keys.search(baseRequest({ exact: true })));
    expect(allExplicit).not.toEqual(
      keys.search(baseRequest({ field: "all", exact: true })),
    );

    const issuer = keys.search(baseRequest({ field: "issuer_name" }));
    const ruc = keys.search(baseRequest({ field: "issuer_ruc" }));
    const issuerExact = keys.search(
      baseRequest({ field: "issuer_name", exact: true }),
    );
    expect(issuer).not.toEqual(ruc);
    expect(issuerExact).not.toEqual(issuer);
    expect(issuerExact).not.toEqual(
      keys.search(baseRequest({ field: "issuer_ruc", exact: true })),
    );
    expect(keys.search(baseRequest({ field: "issuer_name" }))).toEqual(issuer);
  });
});
