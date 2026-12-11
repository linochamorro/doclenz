/**
 * IMP12-T02 · Pase B — capa API de `CA-02`, `CA-04` y `CA-05`.
 *
 * RED → GREEN: fija rutas, cuerpos y el refresco real de búsquedas antes de
 * implementar `usePickFolder`, `useFolderPreview`, `document_ids` en el export
 * y `useBulkUpdateReceipts`. Datos 100 % sintéticos.
 */

import { act, render, renderHook, screen } from "@testing-library/react";
import { useEffect } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { endpoints } from "../../frontend/src/shared/api/endpoints";
import {
  useBulkUpdateReceipts,
  useFolderPreview,
  usePickFolder,
  useSearch,
} from "../../frontend/src/shared/api/hooks";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import type {
  BulkUpdateRequest,
  BulkUpdateResponse,
  FolderPreviewResponse,
  PickFolderResponse,
} from "../../frontend/src/shared/api/v1-planned-types";

function jsonResponse(payload: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    statusText: String(status),
    headers: new Headers({ "Content-Type": "application/json" }),
    json: async () => payload,
  } as Response;
}

function rel(...parts: string[]): string {
  return `/${parts.join("/")}`;
}

function apiPath(...parts: string[]): string {
  return `/api/v1${rel(...parts)}`;
}

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("IMP12-T02 · Pase B · endpoints", () => {
  it("1. expone pick-folder, preview de carpeta y bulk-update", () => {
    expect(endpoints.systemPickFolder()).toBe(rel("system", "pick-folder"));
    expect(endpoints.folderPreview()).toBe(rel("documents", "import-folder", "preview"));
    expect(endpoints.bulkUpdateReceipts()).toBe(rel("receipts", "bulk-update"));
  });

  it("2. el GET global conserva filtros y nunca serializa `document_ids` (POST los lleva)", () => {
    // `IMP17-T02` Loop 2 (`M01-R`): 1000 ids en la URL superaban el límite de
    // cabeceras; la selección viaja por POST y el GET solo lleva filtros.
    const many = Array.from({ length: 1000 }, (_value, index) => `doc-${index}`);
    const onlySelected = endpoints.exportReceiptsXlsx({ document_ids: many });
    expect(onlySelected).toBe(rel("receipts", "export.xlsx"));
    expect(onlySelected).not.toContain("document_ids");

    const withFilters = endpoints.exportReceiptsXlsx({
      document_ids: ["doc-1"],
      receipt_type: "factura",
      date_from: "2026-12-01",
    });
    const filtered = new URLSearchParams(withFilters.split("?")[1] ?? "");
    expect(filtered.has("document_ids")).toBe(false);
    expect(filtered.get("receipt_type")).toBe("factura");
    expect(filtered.get("date_from")).toBe("2026-12-01");

    expect(endpoints.exportReceiptsXlsx({})).toBe(rel("receipts", "export.xlsx"));
    expect(endpoints.exportReceiptsSelected()).toBe(rel("receipts", "export.xlsx"));
  });
});

describe("IMP12-T02 · Pase B · hooks de picker y preview", () => {
  it("3. `usePickFolder` hace POST y devuelve {supported,cancelled,folder_path}", async () => {
    const payload: PickFolderResponse = {
      supported: true,
      cancelled: false,
      folder_path: "ruta-sintetica",
    };
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(payload));
    vi.stubGlobal("fetch", fetchMock);
    const { result } = renderHook(() => usePickFolder(), { wrapper: QueryProvider });

    let returned: PickFolderResponse | undefined;
    await act(async () => {
      returned = await result.current.mutateAsync();
    });

    const call = fetchMock.mock.calls[0];
    expect(String(call[0])).toBe(apiPath("system", "pick-folder"));
    expect(call[1]?.method).toBe("POST");
    expect(call[1]?.credentials).toBe("include");
    expect(returned).toEqual(payload);
  });

  it("4. `useFolderPreview` envía {folder_path, recursive} sin exponer nada más", async () => {
    const payload: FolderPreviewResponse = {
      folder_name: "Lote-Diciembre",
      supported_count: 3,
      ignored_count: 1,
      files: ["boleta.pdf", "factura.pdf"],
      issues: [{ name: "notas.txt", reason: "UNSUPPORTED_EXTENSION" }],
    };
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(payload));
    vi.stubGlobal("fetch", fetchMock);
    const { result } = renderHook(() => useFolderPreview(), { wrapper: QueryProvider });

    let returned: FolderPreviewResponse | undefined;
    await act(async () => {
      returned = await result.current.mutateAsync({
        folder_path: "ruta-sintetica",
        recursive: true,
      });
    });

    const call = fetchMock.mock.calls[0];
    expect(String(call[0])).toBe(apiPath("documents", "import-folder", "preview"));
    expect(call[1]?.method).toBe("POST");
    expect(JSON.parse(String(call[1]?.body))).toEqual({
      folder_path: "ruta-sintetica",
      recursive: true,
    });
    expect(returned?.folder_name).toBe("Lote-Diciembre");
  });
});

describe("IMP12-T02 · Pase B · edición masiva", () => {
  it("5. `useBulkUpdateReceipts` envía solo el lote y los campos indicados", async () => {
    const payload: BulkUpdateResponse = {
      updated_ids: ["doc-1"],
      forbidden_ids: ["doc-ajeno"],
      not_found_ids: [],
    };
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(payload));
    vi.stubGlobal("fetch", fetchMock);
    const { result } = renderHook(() => useBulkUpdateReceipts(), { wrapper: QueryProvider });

    const request: BulkUpdateRequest = {
      document_ids: ["doc-1", "doc-ajeno"],
      fields: { issuer_name: "Emisor Sintético S.A.C.", currency: "USD" },
    };
    let returned: BulkUpdateResponse | undefined;
    await act(async () => {
      returned = await result.current.mutateAsync(request);
    });

    const call = fetchMock.mock.calls[0];
    expect(String(call[0])).toBe(apiPath("receipts", "bulk-update"));
    expect(call[1]?.method).toBe("POST");
    expect(JSON.parse(String(call[1]?.body))).toEqual(request);
    expect(returned).toEqual(payload);
  });

  it("6. tras aplicar, la búsqueda activa se vuelve a pedir (mismos filtros)", async () => {
    let searchCalls = 0;
    let bulkCalls = 0;
    const searchUrl = apiPath("search");
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes(apiPath("receipts", "bulk-update"))) {
          bulkCalls += 1;
          return jsonResponse({
            updated_ids: ["doc-1"],
            forbidden_ids: [],
            not_found_ids: [],
          });
        }
        if (url.includes(searchUrl)) {
          searchCalls += 1;
          return jsonResponse({
            items: [
              {
                document_id: "doc-1",
                title: searchCalls === 1 ? "Antes" : "Después",
                page: 1,
                chunk_index: 0,
                snippet: "total",
                score: 0.5,
                citation: "[doc, pág. 1]",
              },
            ],
            total: 1,
            page: 1,
            page_size: 20,
          });
        }
        return jsonResponse({}, 404);
      }),
    );

    let runBulk: (() => Promise<void>) | undefined;
    function Harness() {
      const search = useSearch({ query: "total", mode: "hybrid", page: 1, page_size: 20 });
      const bulk = useBulkUpdateReceipts();
      useEffect(() => {
        runBulk = async () => {
          await bulk.mutateAsync({ document_ids: ["doc-1"], fields: { currency: "USD" } });
        };
      }, [bulk]);
      return <output>{search.data?.items[0]?.title ?? "loading"}</output>;
    }

    render(
      <QueryProvider retry={0}>
        <Harness />
      </QueryProvider>,
    );

    await screen.findByText("Antes");

    await act(async () => {
      await runBulk?.();
    });

    // Misma consulta activa (sin cambiar filtros) vuelve a pedirse sola.
    await screen.findByText("Después");
    expect(bulkCalls).toBe(1);
    expect(searchCalls).toBeGreaterThanOrEqual(2);
  });
});
