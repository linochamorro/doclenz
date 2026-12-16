/**
 * IMP8-T01 · CA-01/CA-02 (lógica) — flujos compartidos de subida individual y
 * de importación de carpeta.
 *
 * Cubre:
 * 1. `useReceiptUpload`: subida real mapeada a `0..35`, avance temporizado
 *    `35..92` durante el OCR, `100/completed` pintado **antes** de navegar y
 *    navegación a `/documents/:id`.
 * 2. `UNREADABLE_RECEIPT`: también completa al 100 % antes de navegar a
 *    `/unreadable-review` (decisión documentada en el reporte) y limpia el
 *    temporizador.
 * 3. Validaciones locales sin llamar a la API (extensión, tamaño y cuota) y
 *    traducción de errores del servidor a claves i18n.
 * 4. `useFolderImportWorkflow`: apertura/cierre, importación manual,
 *    importación secuencial con resumen, `sessionStorage` y navegación.
 *
 * 100 % datos sintéticos. Sin red real.
 */

import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { ProgressHandler } from "../../frontend/src/shared/api/client";
import type {
  BatchProgress,
  ImportFolderSummary,
} from "../../frontend/src/shared/api/v1-planned-types";

const navigateMock = vi.hoisted(() => vi.fn());
const storeUnreadableFileMock = vi.hoisted(() =>
  vi.fn((file: File) => `unreadable-${file.name}`),
);

const mocks = vi.hoisted(() => ({
  uploadDocument: vi.fn(),
  importFolder: vi.fn(),
  importBatchSequential: vi.fn(),
  quota: { used_mb: 0, quota_mb: 512, usage_ratio: 0, blocked: false },
  profiles: { items: [{ id: "boleta", name: "Boleta" }], total: 1 },
}));

vi.mock(import("../../frontend/node_modules/react-router-dom"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("react-router-dom")>();
  return {
    ...actual,
    useNavigate: () => navigateMock,
  };
});

vi.mock(import("../../frontend/src/shared/api/client"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/client")>();
  return {
    ...actual,
    storeUnreadableFile: storeUnreadableFileMock,
  };
});

vi.mock(import("../../frontend/src/shared/api/hooks"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    usePickFolder: () => ({ mutateAsync: async () => ({ supported: false, cancelled: false, folder_path: null }), isPending: false }),
    useFolderPreview: () => ({ mutateAsync: async () => ({ folder_name: "", supported_count: 0, ignored_count: 0, files: [], issues: [] }), isPending: false }),
    useBulkUpdateReceipts: () => ({ mutateAsync: async () => ({ updated_ids: [], forbidden_ids: [], not_found_ids: [] }), isPending: false }),
    useUploadDocument: () => ({ mutateAsync: mocks.uploadDocument, isPending: false }),
    useQuota: () => ({ data: mocks.quota, isPending: false, isError: false }),
    useProfiles: () => ({ data: mocks.profiles, isPending: false, isError: false }),
    useImportFolder: () => ({ mutateAsync: mocks.importFolder, isPending: false }),
    useImportBatchSequential: () => ({
      mutateAsync: mocks.importBatchSequential,
      isPending: false,
    }),
  };
});

import { ApiError } from "../../frontend/src/shared/api/client";
import { useFolderImportWorkflow } from "../../frontend/src/features/library/importWorkflow";
import { useReceiptUpload } from "../../frontend/src/features/library/uploadWorkflow";

const STORAGE_KEY = "doclenz.importReviewBatch";

interface Deferred<T> {
  promise: Promise<T>;
  resolve: (value: T) => void;
  reject: (error: unknown) => void;
}

function deferred<T>(): Deferred<T> {
  let resolve!: (value: T) => void;
  let reject!: (error: unknown) => void;
  const promise = new Promise<T>((res, rej) => {
    resolve = res;
    reject = rej;
  });
  return { promise, resolve, reject };
}

/** Deja correr todas las microtareas encadenadas del flujo async. */
async function flushMicrotasks(): Promise<void> {
  for (let index = 0; index < 20; index += 1) {
    await Promise.resolve();
  }
}

function makeFile(name: string, sizeBytes = 1024, type = "application/pdf"): File {
  const file = new File([new Uint8Array(1)], name, { type });
  Object.defineProperty(file, "size", { configurable: true, value: sizeBytes });
  return file;
}

const summary: ImportFolderSummary = {
  imported: 2,
  total_found: 2,
  imported_documents: ["d1", "d2"],
  skipped: [],
  failed: [],
  imported_items: [],
};

let rafCallbacks: FrameRequestCallback[] = [];

function runAnimationFrames(): void {
  const pending = rafCallbacks;
  rafCallbacks = [];
  pending.forEach((callback) => callback(0));
}

beforeEach(() => {
  vi.resetAllMocks();
  storeUnreadableFileMock.mockImplementation((file: File) => `unreadable-${file.name}`);
  window.localStorage.setItem("doclenz.locale", "es");
  sessionStorage.removeItem(STORAGE_KEY);
  mocks.quota = { used_mb: 0, quota_mb: 512, usage_ratio: 0, blocked: false };
  mocks.profiles = { items: [{ id: "boleta", name: "Boleta" }], total: 1 };

  rafCallbacks = [];
  vi.stubGlobal("requestAnimationFrame", (callback: FrameRequestCallback) => {
    rafCallbacks.push(callback);
    return rafCallbacks.length;
  });
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("IMP8-T01 · useReceiptUpload · CA-02 · progreso por fases", () => {
  it("1. subida 0..35, OCR temporizado 35..92 y 100/completed antes de /documents/:id", async () => {
    vi.useFakeTimers({ toFake: ["setInterval", "clearInterval"] });
    const pending = deferred<{ id: string }>();
    let emit: ProgressHandler | null = null;
    mocks.uploadDocument.mockImplementation((variables: { onProgress?: ProgressHandler }) => {
      emit = variables.onProgress ?? null;
      return pending.promise;
    });

    let navigatedProgress: unknown = null;
    const { result } = renderHook(() => useReceiptUpload());
    // Foto del estado justo en el instante de navegar.
    navigateMock.mockImplementation(() => {
      navigatedProgress = result.current.progress;
    });
    expect(result.current.progress).toBeNull();

    const file = makeFile("factura-sintetica.pdf");
    act(() => {
      void result.current.upload(file);
    });

    // Validación aceptada: se llama al hook de subida con el borrador estándar.
    expect(mocks.uploadDocument).toHaveBeenCalledTimes(1);
    const variables = mocks.uploadDocument.mock.calls[0][0] as {
      file: File;
      profile_id: string;
      title: string;
    };
    expect(variables.file).toBe(file);
    expect(variables.profile_id).toBe("auto");
    expect(variables.title).toBe("factura-sintetica.pdf");
    expect(emit).not.toBeNull();

    // `uploading`: el porcentaje real de XHR se mapea a 0..35 (nunca 100).
    act(() => emit!({ phase: "uploading", percent: 0 }));
    expect(result.current.progress).toEqual({
      percent: 0,
      phase: "uploading",
      fileName: "factura-sintetica.pdf",
    });
    act(() => emit!({ phase: "uploading", percent: 50 }));
    expect(result.current.progress?.percent).toBe(18);
    act(() => emit!({ phase: "uploading", percent: 100 }));
    expect(result.current.progress?.percent).toBe(35);
    expect(result.current.progress?.phase).toBe("uploading");

    // `processing`: arranca en 35 y avanza por temporizador sin pasar de 92.
    act(() => emit!({ phase: "processing", percent: 100 }));
    expect(result.current.progress?.phase).toBe("processing");
    expect(result.current.progress?.percent).toBe(35);

    act(() => {
      vi.advanceTimersByTime(1000);
    });
    const afterTick = result.current.progress?.percent ?? 0;
    expect(afterTick).toBeGreaterThan(35);
    expect(afterTick).toBeLessThanOrEqual(92);

    act(() => {
      vi.advanceTimersByTime(60_000);
    });
    expect(result.current.progress?.percent).toBe(92);

    // El servidor responde: el 100 % se commitea, pero aún no se navega.
    await act(async () => {
      pending.resolve({ id: "doc-1" });
      await flushMicrotasks();
    });
    expect(result.current.progress).toEqual({
      percent: 100,
      phase: "completed",
      fileName: "factura-sintetica.pdf",
    });
    expect(navigateMock).not.toHaveBeenCalled();
    expect(sessionStorage.getItem(STORAGE_KEY)).toBeNull();

    // Un frame de pintura después se navega al visor con el estado limpio.
    act(() => {
      runAnimationFrames();
    });
    await act(async () => {
      await flushMicrotasks();
    });
    expect(navigateMock).toHaveBeenCalledWith(`/documents/${"doc-1"}`);
    expect(navigatedProgress).toEqual({
      percent: 100,
      phase: "completed",
      fileName: "factura-sintetica.pdf",
    });
    expect(result.current.progress).toBeNull();

    // El temporizador quedó limpio: avanzar el reloj no altera el estado.
    act(() => {
      vi.advanceTimersByTime(10_000);
    });
    expect(result.current.progress).toBeNull();
  });

  it("2. UNREADABLE_RECEIPT completa al 100 % y navega a /unreadable-review con el File en memoria", async () => {
    vi.useFakeTimers({ toFake: ["setInterval", "clearInterval"] });
    const pending = deferred<{ id: string }>();
    let emit: ProgressHandler | null = null;
    mocks.uploadDocument.mockImplementation((variables: { onProgress?: ProgressHandler }) => {
      emit = variables.onProgress ?? null;
      return pending.promise;
    });

    const { result, unmount } = renderHook(() => useReceiptUpload());
    const file = makeFile("inlegible.pdf");
    act(() => {
      void result.current.upload(file);
    });

    act(() => {
      emit!({ phase: "uploading", percent: 100 });
      emit!({ phase: "processing", percent: 100 });
    });
    act(() => {
      vi.advanceTimersByTime(1000);
    });
    expect(result.current.progress?.percent).toBeGreaterThan(35);

    await act(async () => {
      pending.reject(new ApiError(422, "UNREADABLE_RECEIPT"));
      await flushMicrotasks();
    });

    // Decisión: el rechazo legible es terminal y también se pinta al 100 %
    // antes de abrir la revisión del archivo ilegible.
    expect(result.current.progress).toEqual({
      percent: 100,
      phase: "completed",
      fileName: "inlegible.pdf",
    });
    expect(storeUnreadableFileMock).not.toHaveBeenCalled();
    expect(navigateMock).not.toHaveBeenCalled();
    expect(result.current.errorKey).toBeNull();

    act(() => {
      runAnimationFrames();
    });
    await act(async () => {
      await flushMicrotasks();
    });
    expect(storeUnreadableFileMock).toHaveBeenCalledWith(file);
    expect(navigateMock).toHaveBeenCalledWith(
      "/unreadable-review?file=unreadable-inlegible.pdf",
    );
    expect(result.current.progress).toBeNull();

    // Desmontar con el temporizador ya limpiado no lanza errores.
    unmount();
    act(() => {
      vi.advanceTimersByTime(10_000);
    });
  });

  it("9. desmontar antes del primer `processing` no arranca temporizador ni actualiza estado", () => {
    vi.useFakeTimers({ toFake: ["setInterval", "clearInterval"] });
    const consoleError = vi.spyOn(console, "error").mockImplementation(() => {});
    const pending = deferred<{ id: string }>();
    let emit: ProgressHandler | null = null;
    mocks.uploadDocument.mockImplementation((variables: { onProgress?: ProgressHandler }) => {
      emit = variables.onProgress ?? null;
      return pending.promise;
    });

    const { result, unmount } = renderHook(() => useReceiptUpload());
    act(() => {
      void result.current.upload(makeFile("factura-sintetica.pdf"));
    });
    act(() => emit!({ phase: "uploading", percent: 100 }));
    expect(result.current.progress?.phase).toBe("uploading");
    expect(vi.getTimerCount()).toBe(0);

    // El usuario navega: el componente se desmonta antes de que el XHR emita
    // el primer `processing`. El callback sigue vivo en el cliente.
    unmount();
    act(() => emit!({ phase: "processing", percent: 100 }));
    act(() => {
      vi.advanceTimersByTime(10_000);
    });

    // Ningún intervalo nuevo late tras el desmontaje y React no avisa de
    // actualizaciones de estado sobre un componente desmontado.
    expect(vi.getTimerCount()).toBe(0);
    expect(consoleError).not.toHaveBeenCalled();
    consoleError.mockRestore();
  });
});

describe("IMP8-T01 · useReceiptUpload · validaciones locales y errores", () => {
  it("3. extensión no admitida: clave estable y ninguna llamada a la API", async () => {
    const { result } = renderHook(() => useReceiptUpload());

    await act(async () => {
      await result.current.upload(makeFile("nota.docx", 1024, "application/msword"));
    });

    expect(result.current.errorKey).toBe("upload.error.extension");
    expect(result.current.progress).toBeNull();
    expect(mocks.uploadDocument).not.toHaveBeenCalled();
  });

  it("4. archivo de más de 50 MB y cuota llena: claves actuales sin llamar a la API", async () => {
    const oversized = renderHook(() => useReceiptUpload());
    await act(async () => {
      await oversized.result.current.upload(makeFile("enorme.pdf", 60 * 1024 * 1024));
    });
    expect(oversized.result.current.errorKey).toBe("upload.error.tooLarge");
    expect(mocks.uploadDocument).not.toHaveBeenCalled();

    oversized.unmount();
    mocks.quota = { used_mb: 512, quota_mb: 512, usage_ratio: 1, blocked: true };
    const fullQuota = renderHook(() => useReceiptUpload());
    await act(async () => {
      await fullQuota.result.current.upload(makeFile("factura.pdf"));
    });
    expect(fullQuota.result.current.errorKey).toBe("upload.error.quotaExceeded");
    expect(mocks.uploadDocument).not.toHaveBeenCalled();
  });

  it("5. error del servidor traducido a i18n (nunca str(exc)) y clearError", async () => {
    mocks.uploadDocument.mockRejectedValue(new ApiError(422, "NOT_A_RECEIPT"));
    const { result } = renderHook(() => useReceiptUpload());

    await act(async () => {
      await result.current.upload(makeFile("constancia.pdf"));
    });

    expect(result.current.errorKey).toBe("receipt.error.NOT_A_RECEIPT");
    expect(result.current.progress).toBeNull();
    expect(navigateMock).not.toHaveBeenCalled();

    act(() => {
      result.current.clearError();
    });
    expect(result.current.errorKey).toBeNull();
  });
});

describe("IMP8-T01 · useFolderImportWorkflow · modal, lote y navegación", () => {
  it("6. abre/cierra el modal e importa una ruta manual con el perfil por defecto", async () => {
    mocks.importFolder.mockResolvedValue(summary);
    const { result } = renderHook(() => useFolderImportWorkflow());

    expect(result.current.importOpen).toBe(false);
    act(() => {
      result.current.openImport();
    });
    expect(result.current.importOpen).toBe(true);
    expect(result.current.importState).toEqual({ kind: "idle" });

    await act(async () => {
      await result.current.importManual({ folder_path: "carpeta-sintetica", recursive: true });
    });

    expect(mocks.importFolder).toHaveBeenCalledWith(
      expect.objectContaining({
        folder_path: "carpeta-sintetica",
        recursive: true,
        profile_id: "boleta",
        as_draft: true,
      }),
    );
    expect(typeof mocks.importFolder.mock.calls[0][0].onProgress).toBe("function");
    expect(result.current.importState).toEqual({ kind: "success", summary });
    expect(JSON.parse(sessionStorage.getItem(STORAGE_KEY) ?? "{}")).toMatchObject({
      imported: 2,
    });
    expect(navigateMock).toHaveBeenCalledWith("/import-review");

    act(() => {
      result.current.closeImport();
    });
    expect(result.current.importOpen).toBe(false);
    expect(result.current.importState).toEqual({ kind: "idle" });
  });

  it("7. importa la selección secuencialmente, conserva el resumen y pinta el 100 % antes de navegar", async () => {
    const pending = deferred<ImportFolderSummary>();
    let emit: ((progress: BatchProgress) => void) | null = null;
    mocks.importBatchSequential.mockImplementation(
      (variables: { onProgress?: (progress: BatchProgress) => void }) => {
        emit = variables.onProgress ?? null;
        return pending.promise;
      },
    );

    const { result } = renderHook(() => useFolderImportWorkflow());
    act(() => {
      result.current.openImport();
    });

    const files = [
      makeFile("uno.pdf"),
      makeFile("dos.png", 1024, "image/png"),
    ];
    act(() => {
      void result.current.importSelection({ files, recursive: false });
    });

    expect(mocks.importBatchSequential).toHaveBeenCalledTimes(1);
    const variables = mocks.importBatchSequential.mock.calls[0][0] as {
      files: File[];
      recursive: boolean;
    };
    expect(variables.files).toEqual(files);
    expect(variables.recursive).toBe(false);

    act(() => {
      emit!({ processed: 0, total: 2, currentName: "uno.pdf" });
    });
    expect(result.current.importState).toEqual({
      kind: "loading",
      progress: { processed: 0, total: 2, currentName: "uno.pdf" },
    });

    // Último tick real y resolución del lote en el mismo acto.
    await act(async () => {
      emit!({ processed: 2, total: 2, currentName: "" });
      pending.resolve(summary);
      await flushMicrotasks();
    });

    // El 100 % sigue visible: la navegación espera al frame.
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
      await flushMicrotasks();
    });
    expect(navigateMock).toHaveBeenCalledWith("/import-review");
    expect(result.current.importState).toEqual({ kind: "success", summary });
    expect(sessionStorage.getItem(STORAGE_KEY)).toContain("d2");
  });

  it("7b. una parada temprana de la selección conserva el avance parcial sin forzar el 100 %", async () => {
    const pending = deferred<ImportFolderSummary>();
    let emit: ((progress: BatchProgress) => void) | null = null;
    mocks.importBatchSequential.mockImplementation(
      (variables: { onProgress?: (progress: BatchProgress) => void }) => {
        emit = variables.onProgress ?? null;
        return pending.promise;
      },
    );
    const { result } = renderHook(() => useFolderImportWorkflow());

    act(() => {
      void result.current.importSelection({
        files: [makeFile("uno.pdf"), makeFile("dos.pdf"), makeFile("tres.pdf")],
        recursive: false,
      });
    });
    await act(async () => {
      emit!({ processed: 1, total: 3, currentName: "" });
      pending.resolve(summary);
      await flushMicrotasks();
    });

    expect(result.current.importState).toEqual({
      kind: "loading",
      progress: { processed: 1, total: 3, currentName: "" },
    });
    expect(navigateMock).not.toHaveBeenCalled();

    act(() => {
      runAnimationFrames();
    });
    await act(async () => {
      await flushMicrotasks();
    });
    expect(navigateMock).toHaveBeenCalledWith("/import-review");
  });

  it("8. error de la petición de importación traducido a su clave i18n", async () => {
    mocks.importFolder.mockRejectedValue(new ApiError(404, "FOLDER_NOT_FOUND"));
    const { result } = renderHook(() => useFolderImportWorkflow());

    await act(async () => {
      await result.current.importManual({ folder_path: "no-existe", recursive: false });
    });

    expect(result.current.importState).toEqual({
      kind: "error",
      messageKey: "library.importFolder.error.folderNotFound",
    });
    expect(navigateMock).not.toHaveBeenCalled();
  });
});
