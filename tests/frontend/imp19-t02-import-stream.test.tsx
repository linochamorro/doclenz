/**
 * IMP19-T02 · Designer — `CA-02` progreso real al importar una carpeta local
 * (`import-folder/stream` NDJSON) bajo TDD RED → GREEN.
 *
 * Cubre el helper de streaming, `useImportFolder` (progreso archivo por
 * archivo, resumen, invalidación, error estable y fallback limpio) y el texto
 * vivo del modal.
 *
 * Datos 100 % sintéticos. Sin red real ni rutas del host.
 */

import { act, render, renderHook, screen } from "@testing-library/react";
import { QueryClient } from "../../frontend/node_modules/@tanstack/react-query";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import type {
  BatchProgress,
  ImportFolderSummary,
} from "../../frontend/src/shared/api/v1-planned-types";

import {
  ApiError,
  onUnauthorized,
  requestNdjsonStream,
} from "../../frontend/src/shared/api/client";
import { endpoints } from "../../frontend/src/shared/api/endpoints";
import { keys, useImportFolder } from "../../frontend/src/shared/api/hooks";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { ImportFolderDialog } from "../../frontend/src/features/library/components/ImportFolderDialog";

const summary: ImportFolderSummary = {
  imported: 2,
  total_found: 2,
  imported_documents: ["d1", "d2"],
  skipped: [],
  failed: [],
  imported_items: [],
};

interface ControllableReader {
  reader: {
    read: () => Promise<{ done: boolean; value?: Uint8Array }>;
    releaseLock: () => void;
    cancel: () => Promise<void>;
  };
  push: (line: string) => void;
  close: () => void;
}

/** Lector NDJSON controlado por la prueba: entrega una línea por `read()`. */
function controllableReader(): ControllableReader {
  const encoder = new TextEncoder();
  const queue: Uint8Array[] = [];
  let closed = false;
  let pending: ((result: { done: boolean; value?: Uint8Array }) => void) | null = null;

  const deliver = () => {
    if (pending === null) {
      return;
    }
    const resolve = pending;
    pending = null;
    if (queue.length > 0) {
      resolve({ done: false, value: queue.shift() as Uint8Array });
    } else if (closed) {
      resolve({ done: true });
    } else {
      pending = resolve;
    }
  };

  return {
    reader: {
      read: () => {
        if (queue.length > 0) {
          return Promise.resolve({ done: false, value: queue.shift() as Uint8Array });
        }
        if (closed) {
          return Promise.resolve({ done: true });
        }
        return new Promise((resolve) => {
          pending = resolve;
        });
      },
      releaseLock: () => undefined,
      cancel: async () => undefined,
    },
    push: (line: string) => {
      queue.push(encoder.encode(`${line}\n`));
      deliver();
    },
    close: () => {
      closed = true;
      deliver();
    },
  };
}

function ndjsonResponse(body: unknown): Response {
  return {
    ok: true,
    status: 200,
    headers: {
      get: (name: string) =>
        name.toLowerCase() === "content-type" ? "application/x-ndjson; charset=utf-8" : null,
    },
    body,
  } as unknown as Response;
}

function jsonResponse(payload: unknown = null): Response {
  return {
    ok: true,
    status: 200,
    headers: {
      get: (name: string) => (name.toLowerCase() === "content-type" ? "application/json" : null),
    },
    body: null,
    json: async () => payload,
  } as unknown as Response;
}

function statusResponse(status: number): Response {
  return {
    ok: false,
    status,
    headers: {
      get: (name: string) => (name.toLowerCase() === "content-type" ? "application/json" : null),
    },
    body: null,
    json: async () => ({ error: { code: `HTTP_${status}` } }),
  } as unknown as Response;
}

function legacySummaryResponse(payload: ImportFolderSummary): Response {
  return {
    ok: true,
    status: 200,
    headers: { get: () => "application/json" },
    json: async () => payload,
  } as unknown as Response;
}

/** Flush de microtareas encadenadas del lector NDJSON. */
async function flushMicrotasks(): Promise<void> {
  for (let index = 0; index < 30; index += 1) {
    await Promise.resolve();
  }
}

function hookWrapper({ children }: { children: React.ReactNode }) {
  return <QueryProvider retry={0}>{children}</QueryProvider>;
}

beforeEach(() => {
  vi.clearAllMocks();
  window.localStorage.setItem("doclenz.locale", "es");
  sessionStorage.clear();
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("IMP19-T02 · CA-02 · helper NDJSON", () => {
  it("1. parsea líneas completas y fragmentos con TextDecoder y devuelve «streamed»", async () => {
    const encoder = new TextEncoder();
    const chunks = [
      '{"type":"progress","processed":0,"total":2,',
      '"current_name":"uno.pdf"}\n{"type":"progress","processed":1,"total":2,"current_name":"dos.pdf"}\n',
      '{"type":"complete","summary":{"imported":2}}\n',
    ];
    let index = 0;
    const reader = {
      read: async () =>
        index < chunks.length
          ? { done: false, value: encoder.encode(chunks[index++]) }
          : { done: true, value: undefined },
      releaseLock: () => undefined,
      cancel: async () => undefined,
    };
    const fetchMock = vi
      .fn()
      .mockResolvedValue(ndjsonResponse({ getReader: () => reader }));
    vi.stubGlobal("fetch", fetchMock);

    const events: Record<string, unknown>[] = [];
    const status = await requestNdjsonStream(endpoints.importFolderStream(), {
      method: "POST",
      body: { folder_path: "lotes/sintetico", recursive: false },
      onMessage: (message) => events.push(message),
    });

    expect(status).toBe("streamed");
    expect(events).toHaveLength(3);
    expect(events[0]).toMatchObject({ type: "progress", processed: 0, total: 2 });
    expect(events[1]).toMatchObject({ processed: 1, current_name: "dos.pdf" });
    expect(events[2]).toMatchObject({ type: "complete" });

    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe(`/api/v1${endpoints.importFolderStream()}`);
    expect(init.method).toBe("POST");
    expect(init.credentials).toBe("include");
    expect(init.headers).toBeInstanceOf(Headers);
    expect((init.headers as Headers).get("Content-Type")).toBe("application/json");
  });

  it("2. un 2xx no NDJSON con resumen JSON válido se entrega como «complete» sin fallback", async () => {
    const onMessage = vi.fn();
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(summary));
    vi.stubGlobal("fetch", fetchMock);

    const status = await requestNdjsonStream(endpoints.importFolderStream(), {
      method: "POST",
      body: {},
      onMessage,
    });

    expect(status).toBe("streamed");
    expect(onMessage).toHaveBeenCalledTimes(1);
    expect(onMessage).toHaveBeenCalledWith({ type: "complete", summary });
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("3. un 2xx no interpretable o sin lector lanza ApiError(502, IMPORT_STREAM_INVALID)", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse({ unexpected: true })));
    await expect(
      requestNdjsonStream(endpoints.importFolderStream(), {
        method: "POST",
        body: {},
        onMessage: vi.fn(),
      }),
    ).rejects.toMatchObject({ status: 502, code: "IMPORT_STREAM_INVALID" });

    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(ndjsonResponse(null)));
    await expect(
      requestNdjsonStream(endpoints.importFolderStream(), {
        method: "POST",
        body: {},
        onMessage: vi.fn(),
      }),
    ).rejects.toMatchObject({ status: 502, code: "IMPORT_STREAM_INVALID" });
  });

  it("4. un fallo del lector a mitad del stream lanza ApiError(502, IMPORT_STREAM_INVALID)", async () => {
    const reader = {
      read: async () => {
        throw new Error("synthetic reader failure");
      },
      releaseLock: () => undefined,
      cancel: async () => undefined,
    };
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(ndjsonResponse({ getReader: () => reader })),
    );

    await expect(
      requestNdjsonStream(endpoints.importFolderStream(), {
        method: "POST",
        body: {},
        onMessage: vi.fn(),
      }),
    ).rejects.toMatchObject({ status: 502, code: "IMPORT_STREAM_INVALID" });
  });

  it("5. 404 y 405 devuelven «unsupported» para conservar el fallback legado", async () => {
    for (const status of [404, 405]) {
      vi.stubGlobal("fetch", vi.fn().mockResolvedValue(statusResponse(status)));
      expect(
        await requestNdjsonStream(endpoints.importFolderStream(), {
          method: "POST",
          body: {},
          onMessage: vi.fn(),
        }),
      ).toBe("unsupported");
    }
  });

  it("6. 401 notifica a la sesión y lanza ApiError(401)", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 401,
        headers: { get: () => "application/json" },
        body: null,
      } as unknown as Response),
    );
    const notified = vi.fn();
    const unsubscribe = onUnauthorized(notified);

    await expect(
      requestNdjsonStream(endpoints.importFolderStream(), {
        method: "POST",
        body: {},
        onMessage: vi.fn(),
      }),
    ).rejects.toMatchObject({ status: 401 });
    expect(notified).toHaveBeenCalledTimes(1);
    unsubscribe();
  });

  it("7. un error de red al abrir el stream lanza ApiError(0) sin permitir un segundo POST", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("fetch failed")));
    await expect(
      requestNdjsonStream(endpoints.importFolderStream(), {
        method: "POST",
        body: {},
        onMessage: vi.fn(),
      }),
    ).rejects.toMatchObject({ status: 0, code: "http_error" });
  });
});

describe("IMP19-T02 · CA-02 · useImportFolder con progreso real", () => {
  it("5. emite ≥2 progresos intermedios, resuelve el resumen e invalida las vistas", async () => {
    const stream = controllableReader();
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(ndjsonResponse({ getReader: () => stream.reader })),
    );
    const invalidateSpy = vi.spyOn(QueryClient.prototype, "invalidateQueries");
    const progress: BatchProgress[] = [];

    const { result } = renderHook(() => useImportFolder(), { wrapper: hookWrapper });

    let pending!: Promise<ImportFolderSummary>;
    act(() => {
      pending = result.current.mutateAsync({
        folder_path: "lotes/sintetico",
        profile_id: "boleta",
        recursive: false,
        as_draft: true,
        onProgress: (event) => progress.push(event),
      });
    });
    await act(async () => {
      await flushMicrotasks();
    });

    stream.push(
      JSON.stringify({ type: "progress", processed: 0, total: 2, current_name: "uno.pdf" }),
    );
    await act(async () => {
      await flushMicrotasks();
    });
    stream.push(
      JSON.stringify({ type: "progress", processed: 1, total: 2, current_name: "dos.pdf" }),
    );
    await act(async () => {
      await flushMicrotasks();
    });
    stream.push(
      JSON.stringify({ type: "progress", processed: 2, total: 2, current_name: "" }),
    );
    stream.push(JSON.stringify({ type: "complete", summary }));
    stream.close();

    let resolved: ImportFolderSummary | undefined;
    await act(async () => {
      resolved = await pending;
      await flushMicrotasks();
    });

    expect(progress).toEqual([
      { processed: 0, total: 2, currentName: "uno.pdf" },
      { processed: 1, total: 2, currentName: "dos.pdf" },
      { processed: 2, total: 2, currentName: "" },
    ]);
    expect(progress.length).toBeGreaterThanOrEqual(3);
    expect(resolved).toEqual(summary);
    for (const key of [keys.documents, keys.receiptsSummary, keys.searchAll, keys.quota]) {
      expect(invalidateSpy).toHaveBeenCalledWith({ queryKey: key });
    }
    invalidateSpy.mockRestore();
  });

  it("6. si el endpoint stream no existe (404) cae limpiamente a import-folder con el mismo cuerpo", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(statusResponse(404))
      .mockResolvedValueOnce(legacySummaryResponse(summary));
    vi.stubGlobal("fetch", fetchMock);

    const { result } = renderHook(() => useImportFolder(), { wrapper: hookWrapper });

    let resolved: ImportFolderSummary | undefined;
    await act(async () => {
      resolved = await result.current.mutateAsync({
        folder_path: "lotes/sintetico",
        profile_id: "boleta",
        recursive: true,
        as_draft: true,
      });
      await flushMicrotasks();
    });

    expect(resolved).toEqual(summary);
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(String(fetchMock.mock.calls[0][0])).toContain(endpoints.importFolderStream());
    expect(String(fetchMock.mock.calls[1][0])).toContain(endpoints.importFolder());
    const [, legacyInit] = fetchMock.mock.calls[1] as [string, RequestInit];
    expect(JSON.parse(String(legacyInit.body))).toEqual({
      folder_path: "lotes/sintetico",
      profile_id: "boleta",
      recursive: true,
      as_draft: true,
    });
  });

  it("6b. un 2xx JSON de resumen resuelve sin re-POST a import-folder", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(summary));
    vi.stubGlobal("fetch", fetchMock);

    const { result } = renderHook(() => useImportFolder(), { wrapper: hookWrapper });

    let resolved: ImportFolderSummary | undefined;
    await act(async () => {
      resolved = await result.current.mutateAsync({
        folder_path: "lotes/sintetico",
        profile_id: "boleta",
        recursive: false,
        as_draft: true,
      });
      await flushMicrotasks();
    });

    expect(resolved).toEqual(summary);
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(String(fetchMock.mock.calls[0][0])).toContain(endpoints.importFolderStream());
  });

  it("6c. un 2xx no interpretable falla con IMPORT_STREAM_INVALID sin re-POST", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ unexpected: true }));
    vi.stubGlobal("fetch", fetchMock);

    const { result } = renderHook(() => useImportFolder(), { wrapper: hookWrapper });

    await act(async () => {
      await expect(
        result.current.mutateAsync({
          folder_path: "lotes/sintetico",
          profile_id: "boleta",
          recursive: false,
          as_draft: true,
        }),
      ).rejects.toMatchObject({ status: 502, code: "IMPORT_STREAM_INVALID" });
      await flushMicrotasks();
    });

    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("6d. un error de red no provoca una segunda importación ciega", async () => {
    const fetchMock = vi.fn().mockRejectedValue(new TypeError("fetch failed"));
    vi.stubGlobal("fetch", fetchMock);

    const { result } = renderHook(() => useImportFolder(), { wrapper: hookWrapper });

    await act(async () => {
      await expect(
        result.current.mutateAsync({
          folder_path: "lotes/sintetico",
          profile_id: "boleta",
          recursive: false,
          as_draft: true,
        }),
      ).rejects.toMatchObject({ status: 0, code: "http_error" });
      await flushMicrotasks();
    });

    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("7. un error estable del stream se propaga como ApiError con su código", async () => {
    const stream = controllableReader();
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(ndjsonResponse({ getReader: () => stream.reader })),
    );

    const { result } = renderHook(() => useImportFolder(), { wrapper: hookWrapper });

    let pending!: Promise<ImportFolderSummary>;
    act(() => {
      pending = result.current.mutateAsync({
        folder_path: "lotes/inexistente",
        profile_id: "boleta",
        recursive: false,
        as_draft: true,
      });
    });
    stream.push(JSON.stringify({ type: "error", code: "FOLDER_NOT_FOUND" }));
    stream.close();

    await act(async () => {
      await expect(pending).rejects.toMatchObject({
        code: "FOLDER_NOT_FOUND",
      } satisfies Partial<ApiError>);
      await flushMicrotasks();
    });
  });
});

describe("IMP19-T02 · CA-02 · modal con barra determinada y texto vivo", () => {
  function renderDialog(progress: BatchProgress, locale: "es" | "en" = "es") {
    window.localStorage.setItem("doclenz.locale", locale);
    return render(
      <I18nProvider>
        <ImportFolderDialog
          state={{ kind: "loading", progress }}
          onImport={vi.fn()}
          onClose={vi.fn()}
        />
      </I18nProvider>,
    );
  }

  it("8. pinta value/max y «Importando archivo X de N (P %) — nombre»", () => {
    renderDialog({ processed: 1, total: 3, currentName: "dos.pdf" });

    const bar = screen.getByTestId("import-progress") as HTMLProgressElement;
    expect(bar).toHaveAttribute("value", "1");
    expect(bar).toHaveAttribute("max", "3");
    expect(bar).toHaveAttribute("aria-valuenow", "1");
    expect(screen.getByTestId("import-progress-text")).toHaveTextContent(
      "Importando archivo 2 de 3 (33 %) — dos.pdf",
    );
  });

  it("9. al 100 % muestra el cierre del lote", () => {
    renderDialog({ processed: 3, total: 3, currentName: "" });
    expect(screen.getByTestId("import-progress-text")).toHaveTextContent(
      "Lote procesado al 100 % (3 archivos).",
    );
  });

  it("10. una parada temprana conserva el avance parcial y muestra el copy ES", () => {
    renderDialog({ processed: 1, total: 3, currentName: "" }, "es");

    const bar = screen.getByTestId("import-progress") as HTMLProgressElement;
    expect(bar).toHaveAttribute("value", "1");
    expect(bar).toHaveAttribute("max", "3");
    const text = screen.getByTestId("import-progress-text");
    expect(text).toHaveTextContent("Proceso detenido: 1 de 3 archivos.");
    expect(text).not.toHaveTextContent("Lote procesado al 100 %");
  });

  it("11. una parada temprana muestra el copy EN", () => {
    renderDialog({ processed: 2, total: 5, currentName: "" }, "en");

    const bar = screen.getByTestId("import-progress") as HTMLProgressElement;
    expect(bar).toHaveAttribute("value", "2");
    expect(bar).toHaveAttribute("max", "5");
    expect(screen.getByTestId("import-progress-text")).toHaveTextContent(
      "Stopped: 2 of 5 files.",
    );
  });
});
