/**
 * IMP10-T02 · Fase Developer — capa API/lógica de `bulk-delete` y `can_delete`
 * (`CA-05` frontend, sin UI todavía). Datos 100 % sintéticos.
 *
 * RED → GREEN: estas pruebas fijan la ruta y el cuerpo de
 * `POST /api/v1/documents/bulk-delete`, el resumen
 * `{deleted_ids, forbidden_ids, not_found_ids}`, la invalidación real de las
 * vistas de comprobantes (documentos, cuota, resumen y búsquedas activas), el
 * helper puro que respeta `can_delete` y la propagación tipada de errores
 * 403/422 antes de que exista la implementación.
 */

import { act, render, renderHook, screen, waitFor } from "@testing-library/react";
import { useEffect } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "../../frontend/src/shared/api/client";
import { endpoints } from "../../frontend/src/shared/api/endpoints";
import {
  selectedDeletableIds,
  useBulkDeleteDocuments,
  useDocuments,
  useQuota,
  useReceiptsSummary,
  useSearch,
} from "../../frontend/src/shared/api/hooks";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import type {
  BulkDeleteRequest,
  BulkDeleteResponse,
  SearchResult,
} from "../../frontend/src/shared/api/v1-planned-types";

/* ------------------------------- Utilidades ---------------------------------- */

function jsonResponse(payload: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    statusText: String(status),
    headers: new Headers({ "Content-Type": "application/json" }),
    json: async () => payload,
  } as Response;
}

/** Compone la ruta relativa con el mismo formato que `endpoints`. */
function rel(...parts: string[]): string {
  return `/${parts.join("/")}`;
}

function apiPath(...parts: string[]): string {
  return `/api/v1${rel(...parts)}`;
}

/** Resultado de búsqueda sintético; `can_delete` se omite cuando no aplica. */
function searchResult(
  document_id: string,
  can_delete?: boolean,
): Pick<SearchResult, "document_id" | "can_delete"> {
  return can_delete === undefined ? { document_id } : { document_id, can_delete };
}

/* ------------------ Contador de peticiones por vista (invalidación) ----------- */

interface ViewCounts {
  documents: number;
  quota: number;
  summary: number;
  search: number;
  bulk: number;
}

function emptyViewCounts(): ViewCounts {
  return { documents: 0, quota: 0, summary: 0, search: 0, bulk: 0 };
}

/**
 * Mock de `fetch` que cuenta peticiones por vista. Las cuatro consultas
 * montadas en el arnés deben volver a pedirse solo si el hook las invalida.
 */
function installApiMock(
  bulkBody: unknown = { deleted_ids: ["doc-1"], forbidden_ids: [], not_found_ids: [] },
  bulkStatus = 200,
): ViewCounts {
  const counts = emptyViewCounts();
  const bulkDeleteUrl = apiPath("documents", "bulk-delete");
  const quotaUrl = apiPath("settings", "quota");
  const summaryUrl = apiPath("receipts", "summary");
  const searchUrl = apiPath("search");
  const documentsUrl = apiPath("documents");
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes(bulkDeleteUrl)) {
        counts.bulk += 1;
        return jsonResponse(bulkBody, bulkStatus);
      }
      if (url.includes(quotaUrl)) {
        counts.quota += 1;
        return jsonResponse({
          alert_threshold: 0.85,
          blocked: false,
          quota_bytes: 536870912,
          quota_mb: 512,
          usage_ratio: 0.1,
          used_bytes: 53687091,
          used_mb: 51.2,
        });
      }
      if (url.includes(summaryUrl)) {
        counts.summary += 1;
        return jsonResponse({
          total_count: 0,
          boleta_count: 0,
          factura_count: 0,
          totals_by_currency: [],
          recent: [],
        });
      }
      if (url.includes(searchUrl)) {
        counts.search += 1;
        return jsonResponse({ items: [], total: 0, page: 1, page_size: 20 });
      }
      if (url.includes(documentsUrl)) {
        counts.documents += 1;
        return jsonResponse({ items: [], total: 0, page: 1, page_size: 20 });
      }
      return jsonResponse({}, 404);
    }),
  );
  return counts;
}

let runBulkDelete: ((payload: BulkDeleteRequest) => Promise<BulkDeleteResponse>) | undefined;

/**
 * Arnés con las cuatro vistas afectadas montadas y el hook real. Cuando todas
 * las consultas están resueltas expone `runBulkDelete` y muestra «ready».
 */
function BulkDeleteHarness() {
  const documents = useDocuments();
  const quota = useQuota();
  const summary = useReceiptsSummary();
  const search = useSearch({ query: "sintetico", mode: "hybrid", page: 1, page_size: 20 });
  const mutation = useBulkDeleteDocuments();

  useEffect(() => {
    runBulkDelete = (payload) => mutation.mutateAsync(payload);
  }, [mutation]);

  const ready =
    documents.isSuccess && quota.isSuccess && summary.isSuccess && search.isSuccess;
  return <output>{ready ? "ready" : "loading"}</output>;
}

async function renderHarness(): Promise<void> {
  render(
    <QueryProvider retry={0}>
      <BulkDeleteHarness />
    </QueryProvider>,
  );
  await screen.findByText("ready");
}

beforeEach(() => {
  runBulkDelete = undefined;
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

/* -------------------------------- Endpoint ----------------------------------- */

describe("IMP10-T02 — endpoint de bulk-delete", () => {
  it("1. expone la ruta relativa del borrado en lote", () => {
    expect(endpoints.bulkDeleteDocuments()).toBe(rel("documents", "bulk-delete"));
  });
});

/* ----------------------- useBulkDeleteDocuments ------------------------------ */

describe("IMP10-T02 — useBulkDeleteDocuments", () => {
  it("2. envía {document_ids} al endpoint correcto y devuelve el resumen", async () => {
    const payload: BulkDeleteResponse = {
      deleted_ids: ["doc-1", "doc-2"],
      forbidden_ids: ["doc-ajeno"],
      not_found_ids: ["doc-fantasma"],
    };
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(payload));
    vi.stubGlobal("fetch", fetchMock);
    const { result } = renderHook(() => useBulkDeleteDocuments(), {
      wrapper: QueryProvider,
    });

    const request: BulkDeleteRequest = {
      document_ids: ["doc-1", "doc-2", "doc-ajeno", "doc-fantasma"],
    };
    let returned: BulkDeleteResponse | undefined;
    await act(async () => {
      returned = await result.current.mutateAsync(request);
    });

    const call = fetchMock.mock.calls[0];
    expect(String(call[0])).toBe(apiPath("documents", "bulk-delete"));
    expect(call[1]?.method).toBe("POST");
    expect(call[1]?.credentials).toBe("include");
    // La sesión viaja en la cookie `HttpOnly`; nunca en cabeceras locales.
    expect(new Headers(call[1]?.headers).get("Authorization")).toBeNull();
    expect(JSON.parse(String(call[1]?.body))).toEqual(request);
    expect(returned).toEqual(payload);
  });

  it("3. devuelve las tres listas para que la UI distinga deleted/forbidden/not_found", async () => {
    const payload: BulkDeleteResponse = {
      deleted_ids: [],
      forbidden_ids: ["doc-ajeno"],
      not_found_ids: [],
    };
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse(payload)));
    const { result } = renderHook(() => useBulkDeleteDocuments(), {
      wrapper: QueryProvider,
    });

    let returned: BulkDeleteResponse | undefined;
    await act(async () => {
      returned = await result.current.mutateAsync({ document_ids: ["doc-ajeno"] });
    });

    expect(returned).toEqual({
      deleted_ids: [],
      forbidden_ids: ["doc-ajeno"],
      not_found_ids: [],
    });
    expect(returned?.deleted_ids).toHaveLength(0);
    expect(returned?.not_found_ids).toHaveLength(0);
  });

  it("4. invalida documentos, cuota, resumen y búsquedas tras el borrado", async () => {
    const counts = installApiMock();
    await renderHarness();
    expect(counts).toMatchObject({ documents: 1, quota: 1, summary: 1, search: 1 });

    await act(async () => {
      await runBulkDelete?.({ document_ids: ["doc-1"] });
    });

    // Cada vista activa se vuelve a consultar: la invalidación es real.
    await waitFor(() => expect(counts.documents).toBe(2));
    await waitFor(() => expect(counts.quota).toBe(2));
    await waitFor(() => expect(counts.summary).toBe(2));
    await waitFor(() => expect(counts.search).toBe(2));
    expect(counts.bulk).toBe(1);
  });

  it("5. un 403 se propaga como ApiError sin perder status ni código", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(jsonResponse({ error: { code: "FORBIDDEN" } }, 403)),
    );
    const { result } = renderHook(() => useBulkDeleteDocuments(), {
      wrapper: QueryProvider,
    });

    let caught: unknown;
    await act(async () => {
      try {
        await result.current.mutateAsync({ document_ids: ["doc-ajeno"] });
      } catch (error) {
        caught = error;
      }
    });

    expect(caught).toBeInstanceOf(ApiError);
    expect(caught).toMatchObject({ status: 403, code: "FORBIDDEN" });
  });

  it("6. un 422 de validación conserva el código del backend", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(jsonResponse({ detail: { code: "BULK_DELETE_INVALID" } }, 422)),
    );
    const { result } = renderHook(() => useBulkDeleteDocuments(), {
      wrapper: QueryProvider,
    });

    await act(async () => {
      await expect(
        result.current.mutateAsync({ document_ids: [] }),
      ).rejects.toMatchObject({ name: "ApiError", status: 422, code: "BULK_DELETE_INVALID" });
    });
    await waitFor(() => {
      expect(result.current.error).toBeInstanceOf(ApiError);
    });
  });

  it("7. no invalida ninguna vista cuando el backend rechaza la petición", async () => {
    const counts = installApiMock({ error: { code: "FORBIDDEN" } }, 403);
    await renderHarness();

    await act(async () => {
      await expect(
        runBulkDelete?.({ document_ids: ["doc-ajeno"] }),
      ).rejects.toBeInstanceOf(ApiError);
    });

    expect(counts).toEqual({
      documents: 1,
      quota: 1,
      summary: 1,
      search: 1,
      bulk: 1,
    });
  });
});

/* --------------------------- Helper can_delete -------------------------------- */

describe("IMP10-T02 — selectedDeletableIds", () => {
  it("8. devuelve solo los permitidos y trata can_delete ausente como permitido", () => {
    const results = [
      searchResult("doc-1", true),
      searchResult("doc-2", false),
      searchResult("doc-3"),
      searchResult("doc-4", true),
    ];

    expect(selectedDeletableIds(results)).toEqual(["doc-1", "doc-3", "doc-4"]);
  });

  it("9. con una selección explícita conserva ese orden y descarta ajenos", () => {
    const results = [
      searchResult("doc-1", true),
      searchResult("doc-2", false),
      searchResult("doc-3"),
      searchResult("doc-4", true),
    ];

    expect(selectedDeletableIds(results, ["doc-4", "doc-2", "doc-3"])).toEqual([
      "doc-4",
      "doc-3",
    ]);
    expect(selectedDeletableIds(results, ["doc-2"])).toEqual([]);
  });

  it("10. deduplica ids repetidos de la selección sin reordenar", () => {
    const results = [searchResult("doc-1"), searchResult("doc-2", true)];

    expect(selectedDeletableIds(results, ["doc-2", "doc-1", "doc-2"])).toEqual([
      "doc-2",
      "doc-1",
    ]);
  });
});
