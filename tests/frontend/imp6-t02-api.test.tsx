/**
 * IMP6-T02 · Fase Developer — capa API/tipos/hooks de importación por lote
 * (`POST /api/v1/documents/import-batch`) y exportación Excel
 * (`GET /api/v1/receipts/export.xlsx`). Datos 100 % sintéticos.
 *
 * RED → GREEN: estas pruebas fijan URL/método, `FormData` (`files` múltiples +
 * `as_draft=true`), filtro recursivo en cliente, progreso, descarga/Blob/nombre
 * y errores tipados antes de que exista la implementación.
 */

import { act, renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "../../frontend/src/shared/api/client";
import { endpoints } from "../../frontend/src/shared/api/endpoints";
import {
  useExportReceiptsXlsx,
  useImportBatch,
  useSearch,
} from "../../frontend/src/shared/api/hooks";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import type { ImportBatchSummary } from "../../frontend/src/shared/api/v1-planned-types";

/* ----------------------------- XHR simulado ---------------------------------- */

interface XhrPlan {
  status?: number;
  body?: unknown;
  progress?: Array<{ loaded: number; total: number }>;
}

let xhrPlan: XhrPlan = {};
let lastXhr: FakeXhr | null = null;

class FakeXhr {
  upload: {
    onprogress: ((event: ProgressEvent) => void) | null;
    onload: (() => void) | null;
  } = { onprogress: null, onload: null };
  onload: (() => void) | null = null;
  onerror: (() => void) | null = null;
  status = 0;
  responseText = "";
  withCredentials = false;
  method = "";
  url = "";
  body: FormData | null = null;

  open(method: string, url: string): void {
    this.method = method;
    this.url = url;
  }

  send(body?: Document | XMLHttpRequestBodyInit | null): void {
    this.body = body as FormData;
    lastXhr = this;
    const plan = xhrPlan;
    queueMicrotask(() => {
      for (const step of plan.progress ?? []) {
        this.upload.onprogress?.({
          lengthComputable: true,
          loaded: step.loaded,
          total: step.total,
        } as ProgressEvent);
      }
      this.upload.onload?.();
      this.status = plan.status ?? 200;
      this.responseText = plan.body === undefined ? "{}" : JSON.stringify(plan.body);
      this.onload?.();
    });
  }
}

/* ------------------------------ Utilidades ----------------------------------- */

function fileWithPath(name: string, relativePath: string): File {
  const file = new File(["contenido-sintetico"], name, { type: "application/pdf" });
  Object.defineProperty(file, "webkitRelativePath", {
    configurable: true,
    value: relativePath,
  });
  return file;
}

function sentFiles(body: FormData | null): File[] {
  if (body === null) {
    return [];
  }
  return body.getAll("files").filter((entry): entry is File => entry instanceof File);
}

const batchSummary: ImportBatchSummary = {
  imported: 2,
  total_found: 3,
  imported_documents: ["doc-1", "doc-2"],
  skipped: [{ name: "notas.txt", reason: "UNSUPPORTED_EXTENSION" }],
  failed: [],
  imported_items: [
    {
      document_id: "doc-1",
      name: "boleta.pdf",
      receipt_type: "boleta",
      receipt_number: "B001-00000001",
      validation_warnings: [],
    },
  ],
  batch_id: "batch-1",
  document_ids: ["doc-1", "doc-2"],
};

function blobResponse(disposition: string | null, status = 200): Response {
  const headers = new Headers();
  if (disposition) {
    headers.set("Content-Disposition", disposition);
  }
  headers.set(
    "Content-Type",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  );
  return {
    ok: status >= 200 && status < 300,
    status,
    statusText: String(status),
    headers,
    blob: async () => new Blob(["xlsx-sintetico"], { type: "application/vnd.ms-excel" }),
  } as Response;
}

const apiBase = "/api/v1";

/** Compone la ruta relativa con el mismo formato que `endpoints`. */
function rel(...parts: string[]): string {
  return `/${parts.join("/")}`;
}

function apiPath(...parts: string[]): string {
  return `${apiBase}${rel(...parts)}`;
}

let clickSpy: ReturnType<typeof vi.spyOn>;
let createObjectURL: ReturnType<typeof vi.fn>;
let revokeObjectURL: ReturnType<typeof vi.fn>;

beforeEach(() => {
  window.localStorage.clear();
  xhrPlan = {};
  lastXhr = null;
  vi.stubGlobal("XMLHttpRequest", FakeXhr);

  createObjectURL = vi.fn(() => "blob:doclenz-xlsx");
  revokeObjectURL = vi.fn();
  Object.defineProperty(URL, "createObjectURL", {
    configurable: true,
    value: createObjectURL,
  });
  Object.defineProperty(URL, "revokeObjectURL", {
    configurable: true,
    value: revokeObjectURL,
  });
  clickSpy = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => undefined);
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

/* -------------------------------- Endpoints ----------------------------------- */

describe("IMP6-T02 — endpoints de lote y exportación", () => {
  it("1. expone la ruta relativa del lote de importación", () => {
    expect(endpoints.importBatch()).toBe(rel("documents", "import-batch"));
  });

  it("2. exportReceiptsXlsx sin filtros no añade query", () => {
    expect(endpoints.exportReceiptsXlsx()).toBe(rel("receipts", "export.xlsx"));
  });

  it("3. exportReceiptsXlsx omite filtros vacíos y el comodín 'all'", () => {
    const url = endpoints.exportReceiptsXlsx({
      receipt_type: "all",
      date_from: "",
      date_to: null,
      amount_min: undefined,
      amount_max: "",
      q: "   ",
    });
    expect(url).toBe(rel("receipts", "export.xlsx"));
  });

  it("4. exportReceiptsXlsx serializa solo los filtros activos", () => {
    const url = endpoints.exportReceiptsXlsx({
      receipt_type: "factura",
      date_from: "2026-01-01",
      date_to: "2026-01-31",
      amount_min: 0,
      amount_max: "999.99",
      q: "Nexo S.A.C.",
    });
    const [path, query] = url.split("?");
    expect(path).toBe(rel("receipts", "export.xlsx"));
    const params = new URLSearchParams(query);
    expect(params.get("receipt_type")).toBe("factura");
    expect(params.get("date_from")).toBe("2026-01-01");
    expect(params.get("date_to")).toBe("2026-01-31");
    expect(params.get("amount_min")).toBe("0");
    expect(params.get("amount_max")).toBe("999.99");
    expect(params.get("q")).toBe("Nexo S.A.C.");
  });
});

/* ------------------------------ useImportBatch -------------------------------- */

describe("IMP6-T02 — useImportBatch", () => {
  it("5. sube varios archivos como FormData con as_draft=true y cookie de sesión", async () => {
    xhrPlan = { body: batchSummary };
    const { result } = renderHook(() => useImportBatch(), { wrapper: QueryProvider });

    let returned: ImportBatchSummary | undefined;
    await act(async () => {
      returned = await result.current.mutateAsync({
        files: [fileWithPath("uno.pdf", "Carpeta/uno.pdf"), fileWithPath("dos.pdf", "Carpeta/dos.pdf")],
      });
    });

    expect(returned?.batch_id).toBe("batch-1");
    expect(returned?.imported).toBe(2);
    expect(lastXhr?.method).toBe("POST");
    expect(lastXhr?.url).toBe(apiPath("documents", "import-batch"));
    expect(lastXhr?.withCredentials).toBe(true);
    const body = lastXhr?.body;
    expect(body).toBeInstanceOf(FormData);
    expect(sentFiles(body ?? null).map((file) => file.name)).toEqual(["uno.pdf", "dos.pdf"]);
    expect(body?.getAll("files")).toHaveLength(2);
    expect(body?.get("as_draft")).toBe("true");
    // El backend rechaza campos multipart desconocidos (`INVALID_FORM_FIELD`).
    expect(body?.has("recursive")).toBe(false);
    expect(window.localStorage.getItem("doclenz.session")).toBeNull();
  });

  it("6. con recursive apagado descarta archivos de subcarpetas", async () => {
    xhrPlan = { body: batchSummary };
    const { result } = renderHook(() => useImportBatch(), { wrapper: QueryProvider });

    await act(async () => {
      await result.current.mutateAsync({
        files: [
          fileWithPath("raiz.pdf", "Carpeta/raiz.pdf"),
          fileWithPath("sub.pdf", "Carpeta/Sub/sub.pdf"),
          fileWithPath("suelto.pdf", ""),
        ],
        recursive: false,
      });
    });

    expect(sentFiles(lastXhr?.body ?? null).map((file) => file.name)).toEqual([
      "raiz.pdf",
      "suelto.pdf",
    ]);
  });

  it("7. con recursive encendido incluye hasta 5 niveles y descarta el sexto", async () => {
    xhrPlan = { body: batchSummary };
    const { result } = renderHook(() => useImportBatch(), { wrapper: QueryProvider });

    await act(async () => {
      await result.current.mutateAsync({
        files: [
          fileWithPath("raiz.pdf", "Carpeta/raiz.pdf"),
          fileWithPath("n1.pdf", "Carpeta/A/n1.pdf"),
          fileWithPath("n5.pdf", "Carpeta/A/B/C/D/E/n5.pdf"),
          fileWithPath("n6.pdf", "Carpeta/A/B/C/D/E/F/n6.pdf"),
        ],
        recursive: true,
      });
    });

    expect(sentFiles(lastXhr?.body ?? null).map((file) => file.name)).toEqual([
      "raiz.pdf",
      "n1.pdf",
      "n5.pdf",
    ]);
  });

  it("8. reenvía el progreso de subida y procesamiento", async () => {
    xhrPlan = { body: batchSummary, progress: [{ loaded: 1, total: 2 }] };
    const onProgress = vi.fn();
    const { result } = renderHook(() => useImportBatch(), { wrapper: QueryProvider });

    await act(async () => {
      await result.current.mutateAsync({
        files: [fileWithPath("uno.pdf", "Carpeta/uno.pdf")],
        onProgress,
      });
    });

    expect(onProgress).toHaveBeenCalledWith({ phase: "uploading", percent: 50 });
    expect(onProgress).toHaveBeenCalledWith({ phase: "processing", percent: 100 });
  });

  it("9. expone errores tipados ApiError con el status del backend", async () => {
    xhrPlan = { status: 422, body: { detail: { code: "NO_FILES" } } };
    const { result } = renderHook(() => useImportBatch(), { wrapper: QueryProvider });

    await act(async () => {
      await expect(result.current.mutateAsync({ files: [] })).rejects.toBeInstanceOf(ApiError);
    });
    await waitFor(() => expect(result.current.isError).toBe(true));
    expect(result.current.error).toMatchObject({ status: 422 });
  });
});

/* --------------------------- useExportReceiptsXlsx ---------------------------- */

describe("IMP6-T02 — useExportReceiptsXlsx", () => {
  it("10. descarga el .xlsx con fetch autenticado y el nombre del backend", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        blobResponse('attachment; filename="doclenz-comprobantes-2026-12-01.xlsx"'),
      ),
    );
    const { result } = renderHook(() => useExportReceiptsXlsx(), { wrapper: QueryProvider });

    let returned: { filename: string } | undefined;
    await act(async () => {
      returned = await result.current.mutateAsync({
        receipt_type: "boleta",
        date_from: "2026-12-01",
        amount_min: "10.00",
      });
    });

    const call = vi.mocked(fetch).mock.calls[0];
    const url = String(call[0]);
    const [path, query] = url.split("?");
    expect(path).toBe(apiPath("receipts", "export.xlsx"));
    expect(new URLSearchParams(query).get("receipt_type")).toBe("boleta");
    expect(new URLSearchParams(query).get("date_from")).toBe("2026-12-01");
    expect(new URLSearchParams(query).get("amount_min")).toBe("10.00");
    expect(new URLSearchParams(query).has("q")).toBe(false);
    expect(call[1]?.credentials).toBe("include");
    expect(new Headers(call[1]?.headers).get("Authorization")).toBeNull();

    expect(returned?.filename).toBe("doclenz-comprobantes-2026-12-01.xlsx");
    expect(clickSpy).toHaveBeenCalledTimes(1);
    const anchor = clickSpy.mock.instances[0] as HTMLAnchorElement;
    expect(anchor.download).toBe("doclenz-comprobantes-2026-12-01.xlsx");
    expect(revokeObjectURL).toHaveBeenCalledWith("blob:doclenz-xlsx");
  });

  it("11. sin respuesta de nombre usa doclenz-comprobantes-YYYY-MM-DD.xlsx", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(blobResponse(null)));
    const now = new Date();
    const expected = `doclenz-comprobantes-${now.getFullYear()}-${String(
      now.getMonth() + 1,
    ).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}.xlsx`;
    const { result } = renderHook(() => useExportReceiptsXlsx(), { wrapper: QueryProvider });

    let returned: { filename: string } | undefined;
    await act(async () => {
      returned = await result.current.mutateAsync(undefined);
    });

    expect(String(vi.mocked(fetch).mock.calls[0][0])).toBe(apiPath("receipts", "export.xlsx"));
    expect(returned?.filename).toBe(expected);
    expect((clickSpy.mock.instances[0] as HTMLAnchorElement).download).toBe(expected);
  });

  it("12. mantiene isPending durante la descarga", async () => {
    let resolveFetch: ((response: Response) => void) | undefined;
    const pending = new Promise<Response>((resolve) => {
      resolveFetch = resolve;
    });
    vi.stubGlobal("fetch", vi.fn().mockReturnValue(pending));
    const { result } = renderHook(() => useExportReceiptsXlsx(), { wrapper: QueryProvider });

    let request: Promise<unknown> | undefined;
    act(() => {
      request = result.current.mutateAsync({});
    });
    await waitFor(() => expect(result.current.isPending).toBe(true));

    await act(async () => {
      resolveFetch?.(blobResponse('attachment; filename="filtrado.xlsx"'));
      await request;
    });
    await waitFor(() => expect(result.current.isPending).toBe(false));
  });

  it("13. un 422 no dispara descarga y expone ApiError", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(blobResponse(null, 422)));
    const { result } = renderHook(() => useExportReceiptsXlsx(), { wrapper: QueryProvider });

    await act(async () => {
      await expect(result.current.mutateAsync({ amount_min: "-1" })).rejects.toMatchObject({
        status: 422,
      });
    });
    expect(clickSpy).not.toHaveBeenCalled();
    expect(createObjectURL).not.toHaveBeenCalled();
  });
});

/* ------------------------- Búsqueda: rango de montos -------------------------- */

describe("IMP6-T02 — rango de montos en la búsqueda", () => {
  it("14. useSearch reenvía amount_min/amount_max al backend", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        status: 200,
        statusText: "200",
        json: async () => ({ items: [], total: 0, page: 1, page_size: 20 }),
        headers: new Headers(),
      } as Response),
    );
    const { result } = renderHook(
      () =>
        useSearch({
          query: "",
          mode: "hybrid",
          page: 1,
          page_size: 20,
          amount_min: "10.00",
          amount_max: 99.5,
        }),
      { wrapper: QueryProvider },
    );
    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    const call = vi.mocked(fetch).mock.calls[0];
    const body = JSON.parse(String(call[1]?.body)) as Record<string, unknown>;
    expect(body.amount_min).toBe("10.00");
    expect(body.amount_max).toBe(99.5);
    expect(body).not.toHaveProperty("receipt_type");
  });
});
