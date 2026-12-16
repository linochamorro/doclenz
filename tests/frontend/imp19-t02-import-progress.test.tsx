/**
 * IMP19-T02 · Designer — `CA-02` progreso intermedio real y `100 %` antes de
 * navegar en el flujo compartido del modal «Importar carpeta».
 *
 * `useImportFolder` está simulado para controlar los eventos de progreso; el
 * consumo del stream NDJSON real se cubre en `imp19-t02-import-stream.test.tsx`.
 *
 * Datos 100 % sintéticos. Sin red real ni rutas del host.
 */

import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type {
  BatchProgress,
  ImportFolderSummary,
} from "../../frontend/src/shared/api/v1-planned-types";

const navigateMock = vi.hoisted(() => vi.fn());
const mocks = vi.hoisted(() => ({ importFolder: vi.fn() }));

vi.mock(import("../../frontend/node_modules/react-router-dom"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("react-router-dom")>();
  return {
    ...actual,
    useNavigate: () => navigateMock,
  };
});

vi.mock(import("../../frontend/src/shared/api/hooks"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    useProfiles: () => ({
      data: { items: [{ id: "boleta", name: "Boleta" }], total: 1 },
      isPending: false,
      isError: false,
    }),
    useImportFolder: () => ({ mutateAsync: mocks.importFolder, isPending: false }),
    useImportBatchSequential: () => ({ mutateAsync: vi.fn(), isPending: false }),
    usePickFolder: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useFolderPreview: () => ({ mutateAsync: vi.fn(), isPending: false }),
  };
});

import { ApiError } from "../../frontend/src/shared/api/client";
import { useFolderImportWorkflow } from "../../frontend/src/features/library/importWorkflow";

const STORAGE_KEY = "doclenz.importReviewBatch";

const summary: ImportFolderSummary = {
  imported: 2,
  total_found: 2,
  imported_documents: ["d1", "d2"],
  skipped: [],
  failed: [],
  imported_items: [],
};

async function flushMicrotasks(): Promise<void> {
  for (let index = 0; index < 30; index += 1) {
    await Promise.resolve();
  }
}

let rafCallbacks: FrameRequestCallback[] = [];

function runAnimationFrames(): void {
  const pending = rafCallbacks;
  rafCallbacks = [];
  pending.forEach((callback) => callback(0));
}

beforeEach(() => {
  vi.clearAllMocks();
  window.localStorage.setItem("doclenz.locale", "es");
  sessionStorage.clear();
  rafCallbacks = [];
  vi.stubGlobal("requestAnimationFrame", (callback: FrameRequestCallback) => {
    rafCallbacks.push(callback);
    return rafCallbacks.length;
  });
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("IMP19-T02 · CA-02 · progreso del modal de carpeta", () => {
  it("1. avanza 0 → 1 → 2, fija el 100 % antes de guardar y navegar", async () => {
    let release!: () => void;
    const gate = new Promise<void>((resolve) => {
      release = resolve;
    });
    mocks.importFolder.mockImplementation(
      async (variables: { onProgress?: (progress: BatchProgress) => void }) => {
        variables.onProgress?.({ processed: 0, total: 2, currentName: "uno.pdf" });
        await gate;
        variables.onProgress?.({ processed: 1, total: 2, currentName: "dos.pdf" });
        variables.onProgress?.({ processed: 2, total: 2, currentName: "" });
        return summary;
      },
    );

    const { result } = renderHook(() => useFolderImportWorkflow());

    let pending!: Promise<void>;
    act(() => {
      pending = result.current.importManual({
        folder_path: "lotes/sintetico",
        recursive: false,
      });
    });
    await act(async () => {
      await flushMicrotasks();
    });

    expect(result.current.importState).toEqual({
      kind: "loading",
      progress: { processed: 0, total: 2, currentName: "uno.pdf" },
    });

    await act(async () => {
      release();
      await flushMicrotasks();
    });

    // El 100 % está pintado; la navegación espera al frame de pintura.
    expect(result.current.importState).toEqual({
      kind: "loading",
      progress: { processed: 2, total: 2, currentName: "" },
    });
    expect(navigateMock).not.toHaveBeenCalled();
    expect(sessionStorage.getItem(STORAGE_KEY)).toBeNull();

    act(() => {
      runAnimationFrames();
    });
    await act(async () => {
      await pending;
      await flushMicrotasks();
    });

    expect(navigateMock).toHaveBeenCalledWith("/import-review");
    expect(result.current.importState).toEqual({ kind: "success", summary });
    expect(sessionStorage.getItem(STORAGE_KEY)).toContain("d2");
  });

  it("2. envía el perfil por defecto y `as_draft` junto con el callback de progreso", async () => {
    mocks.importFolder.mockResolvedValue(summary);
    const { result } = renderHook(() => useFolderImportWorkflow());

    await act(async () => {
      await result.current.importManual({
        folder_path: "lotes/sintetico",
        recursive: true,
      });
    });

    const variables = mocks.importFolder.mock.calls[0][0] as Record<string, unknown>;
    expect(variables).toMatchObject({
      folder_path: "lotes/sintetico",
      recursive: true,
      profile_id: "boleta",
      as_draft: true,
    });
    expect(typeof variables.onProgress).toBe("function");
  });

  it("4. una parada temprana conserva el avance parcial y no fuerza el 100 %", async () => {
    mocks.importFolder.mockImplementation(
      async (variables: { onProgress?: (progress: BatchProgress) => void }) => {
        variables.onProgress?.({ processed: 0, total: 4, currentName: "uno.pdf" });
        variables.onProgress?.({ processed: 2, total: 4, currentName: "" });
        return {
          ...summary,
          imported: 2,
          total_found: 4,
          imported_documents: ["d1", "d2"],
          failed: [
            { name: "tres.pdf", reason: "QUOTA_EXCEEDED" },
            { name: "cuatro.pdf", reason: "QUOTA_EXCEEDED" },
          ],
        };
      },
    );
    const { result } = renderHook(() => useFolderImportWorkflow());

    let pending!: Promise<void>;
    act(() => {
      pending = result.current.importManual({
        folder_path: "lotes/sintetico",
        recursive: false,
      });
    });
    await act(async () => {
      await flushMicrotasks();
    });

    expect(result.current.importState).toEqual({
      kind: "loading",
      progress: { processed: 2, total: 4, currentName: "" },
    });
    expect(navigateMock).not.toHaveBeenCalled();

    act(() => {
      runAnimationFrames();
    });
    await act(async () => {
      await pending;
      await flushMicrotasks();
    });
    expect(navigateMock).toHaveBeenCalledWith("/import-review");
  });

  it("3. un error del backend se traduce a su clave i18n sin navegar", async () => {
    mocks.importFolder.mockRejectedValue(new ApiError(404, "FOLDER_NOT_FOUND"));
    const { result } = renderHook(() => useFolderImportWorkflow());

    await act(async () => {
      await result.current.importManual({
        folder_path: "lotes/inexistente",
        recursive: false,
      });
    });

    expect(result.current.importState).toEqual({
      kind: "error",
      messageKey: "library.importFolder.error.folderNotFound",
    });
    expect(navigateMock).not.toHaveBeenCalled();
  });
});
