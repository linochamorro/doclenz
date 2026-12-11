/**
 * IMP17-T02 · Loop 2 (Auditor `M01-R`) — export de seleccionados por POST.
 *
 * RED → GREEN con datos 100 % sintéticos:
 * - `requestBlob` mantiene el GET y acepta `{ method, body }` con JSON y cookie;
 * - el GET global (`receipts/export.xlsx`) nunca serializa `document_ids` en
 *   la URL (el fallo real: 1000 ids superaban el límite de cabeceras);
 * - el hook usa **POST** con `{ document_ids }` para la selección (1..1000) y
 *   GET solo para el export global por filtros, descargando el `.xlsx`.
 *
 * No usa rutas del host ni toca `temporary/`.
 */

import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  API_BASE,
  requestBlob,
} from "../../frontend/src/shared/api/client";
import { endpoints } from "../../frontend/src/shared/api/endpoints";
import { useExportReceiptsXlsx } from "../../frontend/src/shared/api/hooks";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import type { ExportSelectionRequest } from "../../frontend/src/shared/api/v1-planned-types";

const fetchMock = vi.fn();
const createObjectURL = vi.fn(() => "blob:doclenz-xlsx");
const revokeObjectURL = vi.fn();
let clickSpy: ReturnType<typeof vi.spyOn>;function blobResponse(
  disposition: string | null,
  status = 200,
  contentType = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    statusText: String(status),
    headers: new Headers({
      ...(disposition ? { "Content-Disposition": disposition } : {}),
      "Content-Type": contentType,
    }),
    blob: async () => new Blob(["xlsx"], { type: contentType }),
  } as Response;
}

function apiPath(...parts: string[]): string {
  return `${API_BASE}/${parts.join("/")}`;
}

/** Ruta relativa compuesta sin escribir rutas absolutas en el código. */
function rel(...parts: string[]): string {
  return ["", ...parts].join("/");
}

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
  fetchMock.mockReset();
  fetchMock.mockResolvedValue(
    blobResponse('attachment; filename="comprobantes-seleccionados.xlsx"'),
  );
  vi.stubGlobal("fetch", fetchMock);
  vi.spyOn(URL, "createObjectURL").mockImplementation(createObjectURL);
  vi.spyOn(URL, "revokeObjectURL").mockImplementation(revokeObjectURL);
  clickSpy = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
  createObjectURL.mockClear();
  revokeObjectURL.mockClear();
});

describe("IMP17-T02 · Loop 2 · `requestBlob` con método y cuerpo", () => {
  it("1. conserva el GET por defecto, la cookie y el nombre del archivo", async () => {
    const result = await requestBlob(endpoints.documentDownload("doc-1"));

    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe(`${API_BASE}${endpoints.documentDownload("doc-1")}`);
    expect(init.method).toBe("GET");
    expect(init.credentials).toBe("include");
    expect(init.body).toBeUndefined();
    expect(new Headers(init.headers).get("Content-Type")).toBeNull();
    expect(new Headers(init.headers).get("Authorization")).toBeNull();
    expect(result.filename).toBe("comprobantes-seleccionados.xlsx");
  });

  it("2. sigue aceptando un AbortSignal posicional", async () => {
    const controller = new AbortController();
    await requestBlob(endpoints.documentPreview("doc-1", 1), controller.signal);

    const [, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(init.method).toBe("GET");
    expect(init.signal).toBe(controller.signal);
  });

  it("3. con `{ method: POST, body }` envía JSON, cookie y cuerpo exacto", async () => {
    const body: ExportSelectionRequest = { document_ids: ["doc-1", "doc-2"] };

    await requestBlob(endpoints.exportReceiptsSelected(), { method: "POST", body });

    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe(`${API_BASE}${rel("receipts", "export.xlsx")}`);
    expect(init.method).toBe("POST");
    expect(init.credentials).toBe("include");
    expect(new Headers(init.headers).get("Content-Type")).toBe("application/json");
    expect(new Headers(init.headers).get("Authorization")).toBeNull();
    expect(JSON.parse(String(init.body))).toEqual(body);
  });

  it("4. el POST propaga el 403 como error de permisos", async () => {
    fetchMock.mockResolvedValue(blobResponse(null, 403));

    await expect(
      requestBlob(endpoints.exportReceiptsSelected(), {
        method: "POST",
        body: { document_ids: ["doc-1"] },
      }),
    ).rejects.toMatchObject({ status: 403, code: "forbidden" });
  });
});

describe("IMP17-T02 · Loop 2 · endpoints de export", () => {
  it("5. el GET global nunca serializa `document_ids` (ni con 1000 ids)", () => {
    const many = Array.from({ length: 1000 }, (_value, index) => `doc-${index}`);

    const url = endpoints.exportReceiptsXlsx({ document_ids: many });
    expect(url).toBe(rel("receipts", "export.xlsx"));
    expect(url).not.toContain("document_ids");
    expect(url.length).toBeLessThan(64);

    const filtered = endpoints.exportReceiptsXlsx({
      document_ids: ["doc-1"],
      receipt_type: "factura",
      date_from: "2026-12-01",
    });
    const query = new URLSearchParams(filtered.split("?")[1] ?? "");
    expect(query.has("document_ids")).toBe(false);
    expect(query.get("receipt_type")).toBe("factura");
    expect(query.get("date_from")).toBe("2026-12-01");
  });

  it("6. la selección usa la misma ruta con POST (sin query)", () => {
    expect(endpoints.exportReceiptsSelected()).toBe(rel("receipts", "export.xlsx"));
    expect(endpoints.exportReceiptsSelected()).not.toContain("?");
  });
});

describe("IMP17-T02 · Loop 2 · `useExportReceiptsXlsx`", () => {
  it("7. con selección hace POST con `{ document_ids }` y descarga el archivo", async () => {
    const { result } = renderHook(() => useExportReceiptsXlsx(), { wrapper: QueryProvider });

    let returned: { filename: string } | undefined;
    await act(async () => {
      returned = await result.current.mutateAsync({ document_ids: ["doc-1", " doc-2 ", ""] });
    });

    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe(apiPath("receipts", "export.xlsx"));
    expect(url).not.toContain("document_ids");
    expect(init.method).toBe("POST");
    expect(new Headers(init.headers).get("Content-Type")).toBe("application/json");
    expect(JSON.parse(String(init.body))).toEqual({ document_ids: ["doc-1", "doc-2"] });
    expect(returned?.filename).toBe("comprobantes-seleccionados.xlsx");
    expect(clickSpy).toHaveBeenCalledTimes(1);
    expect((clickSpy.mock.instances[0] as HTMLAnchorElement).download).toBe(
      "comprobantes-seleccionados.xlsx",
    );
  });

  it("8. sin ids conserva el GET global por filtros", async () => {
    const { result } = renderHook(() => useExportReceiptsXlsx(), { wrapper: QueryProvider });

    await act(async () => {
      await result.current.mutateAsync({ receipt_type: "boleta", date_from: "2026-12-01" });
    });

    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    const [path, query] = String(url).split("?");
    expect(path).toBe(apiPath("receipts", "export.xlsx"));
    expect(new URLSearchParams(query).get("receipt_type")).toBe("boleta");
    expect(new URLSearchParams(query).get("date_from")).toBe("2026-12-01");
    expect(new URLSearchParams(query).has("document_ids")).toBe(false);
    expect(init.method).toBe("GET");
    expect(init.body).toBeUndefined();
  });

  it("9. con 1000 ids el cuerpo viaja completo y la URL no crece", async () => {
    const ids = Array.from({ length: 1000 }, (_value, index) => `doc-${index}`);
    const { result } = renderHook(() => useExportReceiptsXlsx(), { wrapper: QueryProvider });

    await act(async () => {
      await result.current.mutateAsync({ document_ids: ids });
    });

    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(String(url)).toBe(apiPath("receipts", "export.xlsx"));
    expect(String(url).length).toBeLessThan(64);
    expect(init.method).toBe("POST");
    const payload = JSON.parse(String(init.body)) as ExportSelectionRequest;
    expect(payload.document_ids).toHaveLength(1000);
    expect(payload.document_ids[999]).toBe("doc-999");
  });

  it("10. ids vacíos caen al GET global sin query", async () => {
    const { result } = renderHook(() => useExportReceiptsXlsx(), { wrapper: QueryProvider });

    await act(async () => {
      await result.current.mutateAsync({ document_ids: ["", "   "] });
    });

    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(String(url)).toBe(apiPath("receipts", "export.xlsx"));
    expect(init.method).toBe("GET");
  });

  it("11. un 422 del POST no descarga y expone ApiError", async () => {
    fetchMock.mockResolvedValue(blobResponse(null, 422));
    const { result } = renderHook(() => useExportReceiptsXlsx(), { wrapper: QueryProvider });

    await act(async () => {
      await expect(result.current.mutateAsync({ document_ids: ["doc-1"] })).rejects.toMatchObject(
        { status: 422 },
      );
    });
    expect(clickSpy).not.toHaveBeenCalled();
    expect(createObjectURL).not.toHaveBeenCalled();
  });
});
