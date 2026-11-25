/**
 * IMP2-T02 · CA-05 — Capa API de la re-extracción.
 * RED → GREEN → REFACTOR con fetch simulado solo en el arnés de prueba; sin
 * mocks en producto y sin rutas del host (P4 = 0).
 */

import { act, renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { writeSession } from "../../frontend/src/shared/api/client";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";

interface FetchCall {
  url: string;
  method: string;
}

type ReextractHook = (id: string) => {
  mutateAsync: () => Promise<unknown>;
  isPending: boolean;
};

const calls: FetchCall[] = [];

function fakeResponse(body: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    statusText: String(status),
    json: async () => body,
    headers: new Headers(),
  } as Response;
}

const detailBody = {
  id: "doc-imp2",
  title: "Factura re-extraída",
  profile_id: "factura",
  ocr_status: "ready",
  uploaded_by: "u-admin",
  page_count: 1,
  pages: [],
  fields: [],
  receipt: {
    id: "r-imp2",
    receipt_type: "factura",
    series: "F001",
    correlative: "00012345",
    issuer_name: "Proveedor S.A.C.",
    currency: "PEN",
    total_amount: "118.00",
    items: [],
  },
};

const emptyList = { items: [], total: 0, page: 1, page_size: 20 };
const summaryBody = {
  total_count: 0,
  boleta_count: 0,
  factura_count: 0,
  totals_by_currency: [],
  recent: [],
};

async function loadReextractHook(): Promise<ReextractHook> {
  const module = (await import("../../frontend/src/shared/api/hooks")) as unknown as Record<
    string,
    unknown
  >;
  expect(typeof module.useReextractReceipt).toBe("function");
  return module.useReextractReceipt as ReextractHook;
}

const isDetail = (call: FetchCall): boolean =>
  call.method === "GET" && call.url.endsWith(["documents", "doc-imp2"].join("/"));
const isList = (call: FetchCall): boolean =>
  call.method === "GET" && call.url.endsWith("/documents");
const isSummary = (call: FetchCall): boolean =>
  call.method === "GET" && call.url.endsWith(["receipts", "summary"].join("/"));
const isSearch = (call: FetchCall): boolean =>
  call.method === "POST" && call.url.endsWith("/search");
const isReextract = (call: FetchCall): boolean =>
  call.method === "POST" && call.url.endsWith(["reextract"].join("/"));

function countOf(predicate: (call: FetchCall) => boolean): number {
  return calls.filter(predicate).length;
}

beforeEach(() => {
  window.localStorage.clear();
  writeSession({ access_token: "test-token", expires_in: 3600, token_type: "Bearer" });
  calls.length = 0;
  vi.stubGlobal(
    "fetch",
    vi.fn((input: unknown, init?: RequestInit) => {
      const call: FetchCall = { url: String(input ?? ""), method: init?.method ?? "GET" };
      calls.push(call);
      if (isReextract(call)) {
        return Promise.resolve(fakeResponse(detailBody));
      }
      if (isSearch(call)) {
        return Promise.resolve(fakeResponse(emptyList));
      }
      if (isSummary(call)) {
        return Promise.resolve(fakeResponse(summaryBody));
      }
      if (isDetail(call)) {
        return Promise.resolve(fakeResponse(detailBody));
      }
      if (isList(call)) {
        return Promise.resolve(fakeResponse(emptyList));
      }
      return Promise.resolve(fakeResponse({}));
    }),
  );
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("IMP2-T02 · hook useReextractReceipt", () => {
  it("14. hace POST al endpoint de re-extracción y devuelve el detalle tipado", async () => {
    const useReextractReceipt = await loadReextractHook();
    const { result } = renderHook(() => useReextractReceipt("doc-imp2"), {
      wrapper: QueryProvider,
    });

    let returned: unknown;
    await act(async () => {
      returned = await result.current.mutateAsync();
    });

    const expectedPath = "/" + ["api", "v1", "documents", "doc-imp2", "reextract"].join("/");
    const post = calls.find(isReextract);
    expect(post?.url).toBe(expectedPath);
    const detail = returned as { receipt?: { issuer_name?: string } };
    expect(detail.receipt?.issuer_name).toBe("Proveedor S.A.C.");
  });

  it("15. invalida detalle, listado, resumen y búsquedas tras el éxito", async () => {
    const api = (await import("../../frontend/src/shared/api/hooks")) as unknown as {
      useDocument: (id: string) => { isSuccess: boolean };
      useDocuments: () => { isSuccess: boolean };
      useReceiptSummary: () => { isSuccess: boolean };
      useSearch: (req: Record<string, unknown>) => { isSuccess: boolean };
    };
    const useReextractReceipt = await loadReextractHook();

    const { result } = renderHook(
      () => ({
        detail: api.useDocument("doc-imp2"),
        list: api.useDocuments(),
        summary: api.useReceiptSummary(),
        search: api.useSearch({ query: "Nexo", mode: "hybrid", page: 1, page_size: 20 }),
        reextract: useReextractReceipt("doc-imp2"),
      }),
      { wrapper: QueryProvider },
    );

    await waitFor(() => expect(result.current.detail.isSuccess).toBe(true));
    await waitFor(() => expect(result.current.list.isSuccess).toBe(true));
    await waitFor(() => expect(result.current.summary.isSuccess).toBe(true));
    await waitFor(() => expect(result.current.search.isSuccess).toBe(true));

    const before = {
      detail: countOf(isDetail),
      list: countOf(isList),
      summary: countOf(isSummary),
      search: countOf(isSearch),
    };

    await act(async () => {
      await result.current.reextract.mutateAsync();
    });

    await waitFor(() => {
      expect(countOf(isDetail)).toBeGreaterThan(before.detail);
      expect(countOf(isList)).toBeGreaterThan(before.list);
      expect(countOf(isSummary)).toBeGreaterThan(before.summary);
      expect(countOf(isSearch)).toBeGreaterThan(before.search);
    });
  });
});
