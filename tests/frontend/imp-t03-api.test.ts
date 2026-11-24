/**
 * IMP-T03 · Capa API de comprobantes (Developer).
 * RED → GREEN → REFACTOR sobre endpoints, hooks y tipos expuestos al Designer.
 * Sin mocks en producto: el fetch se simula solo en este arnés de prueba.
 */

import { act, renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { writeSession } from "../../frontend/src/shared/api/client";
import { endpoints } from "../../frontend/src/shared/api/endpoints";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import type { ReceiptPatchRequest } from "../../frontend/src/shared/api/schema";
import {
  useDocuments,
  useReceiptSummary,
  useSearch,
  useUpdateReceipt,
} from "../../frontend/src/shared/api/hooks";

interface FetchCall {
  url: string;
  init?: RequestInit;
}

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

const summaryBody = {
  total_count: 2,
  boleta_count: 1,
  factura_count: 1,
  totals_by_currency: [{ currency: "PEN", total: "123.50" }],
  recent: [],
  generated_at: "2026-11-23T10:00:00Z",
};

const detailBody = {
  id: "doc-1",
  title: "Factura F001-00000001 — Nexo S.A.C.",
  profile_id: "factura",
  uploaded_by: "u-admin",
  ocr_status: "ready",
  page_count: 1,
  mime_type: "application/pdf",
  detected_format: "pdf",
  original_filename: "factura.pdf",
  size_bytes: 1024,
  can_delete: true,
  pages: [],
  fields: [],
  chunks: [],
  receipt: {
    id: "r-1",
    receipt_type: "factura",
    series: "F001",
    correlative: "00000001",
    receipt_number: "F001-00000001",
    issuer_name: "Nexo S.A.C.",
    issuer_ruc: "20123456789",
    currency: "PEN",
    total_amount: "123.50",
    items: [],
  },
};

const listBody = {
  items: [
    {
      id: "doc-1",
      title: detailBody.title,
      profile_id: "factura",
      document_date: "2026-11-20",
      status: "ready",
      page_count: 1,
      uploaded_by: "u-admin",
      created_at: "2026-11-23T10:00:00Z",
      receipt: {
        id: "r-1",
        receipt_type: "factura",
        series: "F001",
        correlative: "00000001",
        issuer_name: "Nexo S.A.C.",
        issuer_ruc: "20123456789",
        currency: "PEN",
        total_amount: "123.50",
      },
    },
  ],
  total: 1,
  page: 1,
  page_size: 20,
};

const emptySearch = { items: [], total: 0, page: 1, page_size: 20 };

beforeEach(() => {
  window.localStorage.clear();
  writeSession({ access_token: "test-token", expires_in: 3600, token_type: "Bearer" });
  calls.length = 0;
  vi.stubGlobal(
    "fetch",
    vi.fn((input: unknown, init?: RequestInit) => {
      const url = String(input ?? "");
      const method = init?.method ?? "GET";
      calls.push({ url, init });
      if (method === "POST" && url.endsWith("/search")) {
        return Promise.resolve(fakeResponse(emptySearch));
      }
      if (method === "GET" && url.endsWith(summaryPath)) {
        return Promise.resolve(fakeResponse(summaryBody));
      }
      if (method === "PATCH" && url.endsWith("/receipt")) {
        return Promise.resolve(fakeResponse(detailBody));
      }
      if (method === "GET" && url.includes("/documents")) {
        return Promise.resolve(fakeResponse(listBody));
      }
      return Promise.resolve(fakeResponse({}));
    }),
  );
});

afterEach(() => {
  vi.unstubAllGlobals();
});

const docReceiptPath = "/" + ["documents", "doc-1", "receipt"].join("/");
const summaryPath = "/" + ["receipts", "summary"].join("/");
const apiDocReceiptPath = "/" + ["api", "v1", "documents", "doc-1", "receipt"].join("/");
const apiSummaryPath = "/" + ["api", "v1", "receipts", "summary"].join("/");

describe("IMP-T03 — endpoints de comprobantes", () => {
  it("expone la ruta relativa PATCH /documents/{id}/receipt", () => {
    expect(endpoints.documentReceipt("doc-1")).toBe(docReceiptPath);
  });

  it("expone la ruta relativa GET del resumen de comprobantes", () => {
    expect(endpoints.receiptsSummary()).toBe(summaryPath);
  });
});

describe("IMP-T03 — hooks de comprobantes", () => {
  it("useUpdateReceipt hace PATCH al documento y devuelve el detalle con receipt", async () => {
    const { result } = renderHook(() => useUpdateReceipt("doc-1"), { wrapper: QueryProvider });
    const payload: ReceiptPatchRequest = {
      receipt_type: "factura",
      series: "F001",
      correlative: "00000001",
      total_amount: "123.50",
      items: [],
    };

    let returned: unknown;
    await act(async () => {
      returned = await result.current.mutateAsync(payload);
    });

    const patch = calls.find((call) => call.init?.method === "PATCH");
    expect(patch?.url).toBe(apiDocReceiptPath);
    expect(JSON.parse(String(patch?.init?.body))).toEqual(payload);
    const detail = returned as { receipt?: { receipt_type?: string; series?: string } };
    expect(detail.receipt?.receipt_type).toBe("factura");
    expect(detail.receipt?.series).toBe("F001");
  });

  it("useReceiptSummary consulta GET del resumen y lo tipa", async () => {
    const { result } = renderHook(() => useReceiptSummary(), { wrapper: QueryProvider });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(result.current.data?.total_count).toBe(2);
    expect(result.current.data?.boleta_count).toBe(1);
    expect(result.current.data?.factura_count).toBe(1);
    expect(calls.some((call) => call.url === apiSummaryPath)).toBe(true);
  });

  it("useSearch traduce receipt_type=boleta a profile_id sin enviar el campo al backend", async () => {
    const { result } = renderHook(
      () =>
        useSearch({
          query: "Nexo",
          mode: "hybrid",
          page: 1,
          page_size: 20,
          receipt_type: "boleta",
        }),
      { wrapper: QueryProvider },
    );
    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    const post = calls.find(
      (call) => call.init?.method === "POST" && call.url.endsWith("/search"),
    );
    const body = JSON.parse(String(post?.init?.body)) as Record<string, unknown>;
    expect(body).not.toHaveProperty("receipt_type");
    expect(body.profile_id).toBe("boleta");
    expect(body.query).toBe("Nexo");
  });

  it("useSearch con receipt_type=all omite el filtro de tipo", async () => {
    const { result } = renderHook(
      () =>
        useSearch({
          query: "Nexo",
          mode: "hybrid",
          page: 1,
          page_size: 20,
          receipt_type: "all",
        }),
      { wrapper: QueryProvider },
    );
    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    const post = calls.find(
      (call) => call.init?.method === "POST" && call.url.endsWith("/search"),
    );
    const body = JSON.parse(String(post?.init?.body)) as Record<string, unknown>;
    expect(body).not.toHaveProperty("receipt_type");
    expect(body.profile_id).toBeNull();
  });

  it("useDocuments conserva el bloque receipt del DTO DocumentSummaryResponse", async () => {
    const { result } = renderHook(() => useDocuments(), { wrapper: QueryProvider });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    const receipt = result.current.data?.items[0]?.receipt;
    expect(receipt?.receipt_type).toBe("factura");
    expect(receipt?.series).toBe("F001");
    expect(receipt?.issuer_ruc).toBe("20123456789");
    expect(receipt?.total_amount).toBe("123.50");
  });
});
