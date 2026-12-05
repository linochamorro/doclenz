/**
 * IMP7-T03 · Loop 1 — Regresión real de `CA-02`.
 *
 * `S57` del Gate E2E midió que, en el instante exacto de `history.pushState`
 * hacia `/import-review`, el DOM todavía mostraba `value="2" max="3"` y
 * «Procesando 3 de 3 (67 %)»: el commit del 100 % quedaba agrupado con
 * `setImportState(success)` + `navigate` y el modal se desmontaba sin pintarlo.
 * La prueba de `IMP7-T02` no lo detectó porque `act()` forzaba el flush
 * síncrono del estado final.
 *
 * Esta prueba no usa `act()` para forzar el commit: deja que React 19 agende
 * el render (`MessageChannel`) y modela el límite de frame con un
 * `requestAnimationFrame` en microtarea, que es el orden medido en el navegador
 * (el frame gana a la tarea de commit). Un `MutationObserver` registra cada
 * muestra de `[data-testid=import-progress]` y se exige que la **última**
 * muestra anterior a `/import-review` ya tenga `value === max` y el texto de
 * 100 %. Con el código defectuoso la última muestra es `value="2"`; con
 * `flushSync` el 100 % se commitea antes de navegar.
 *
 * 100 % datos sintéticos.
 */

import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes, useLocation } from "../../frontend/node_modules/react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type {
  BatchProgress,
  ImportBatchSummary,
} from "../../frontend/src/shared/api/v1-planned-types";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";

const mocks = vi.hoisted(() => ({
  importBatchSequential: vi.fn(),
}));

vi.mock("../../frontend/src/features/auth/AuthProvider", () => ({
  useAuth: () => ({ user: { id: "u1", role: "admin" } }),
}));

vi.mock("../../frontend/src/shared/api/hooks", () => ({
  usePickFolder: () => ({ mutateAsync: async () => ({ supported: false, cancelled: false, folder_path: null }), isPending: false }),
  useFolderPreview: () => ({ mutateAsync: async () => ({ folder_name: "", supported_count: 0, ignored_count: 0, files: [], issues: [] }), isPending: false }),
  useBulkUpdateReceipts: () => ({ mutateAsync: async () => ({ updated_ids: [], forbidden_ids: [], not_found_ids: [] }), isPending: false }),
  keys: {
    me: ["auth", "me"],
    documents: ["documents"],
    document: (id: string) => ["documents", "detail", id],
    profiles: ["profiles"],
    receiptsSummary: ["receipts", "summary"],
    systemSettings: ["settings", "system"],
    quota: ["settings", "quota"],
    searchAll: ["search"],
  },
  useDocuments: () => ({
    data: { items: [], total: 0, page: 1, page_size: 10 },
    isPending: false,
    isError: false,
  }),
  useQuota: () => ({
    data: { used_mb: 0, quota_mb: 512, usage_ratio: 0, blocked: false },
    isPending: false,
    isError: false,
  }),
  useProfiles: () => ({
    data: { items: [{ id: "boleta", name: "Boleta" }], total: 1 },
    isPending: false,
    isError: false,
  }),
  useUploadDocument: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useImportFolder: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useImportBatchSequential: () => ({
    mutateAsync: mocks.importBatchSequential,
    isPending: false,
  }),
  useExportReceiptsXlsx: () => ({
    mutateAsync: vi.fn(),
    isPending: false,
    isError: false,
  }),
}));

import { LibraryView } from "../../frontend/src/features/library/LibraryView";

const STORAGE_KEY = "doclenz.importReviewBatch";

function LocationProbe() {
  const location = useLocation();
  return <div data-testid="location">{location.pathname}</div>;
}

function makeFile(name: string, relativePath = `Datos/${name}`): File {
  const file = new File([new Uint8Array(4)], name, { type: "application/pdf" });
  Object.defineProperty(file, "size", { configurable: true, value: 1024 });
  Object.defineProperty(file, "webkitRelativePath", { configurable: true, value: relativePath });
  return file;
}

function selectFolder(files: File[]) {
  const input = screen.getByTestId("import-folder-input");
  Object.defineProperty(input, "files", { configurable: true, value: files });
  // eslint-disable-next-line testing-library/no-node-access
  input.dispatchEvent(new Event("change", { bubbles: true }));
}

function renderLibrary() {
  return render(
    <QueryProvider retry={0}>
      <I18nProvider>
        <MemoryRouter initialEntries={["/library"]}>
          <Routes>
            <Route
              path="/library"
              element={
                <>
                  <LibraryView />
                  <LocationProbe />
                </>
              }
            />
            <Route
              path="/import-review"
              element={
                <>
                  <div data-testid="review-placeholder" />
                  <LocationProbe />
                </>
              }
            />
          </Routes>
        </MemoryRouter>
      </I18nProvider>
    </QueryProvider>,
  );
}

interface ProgressSample {
  value: string | null;
  max: string | null;
  text: string;
  location: string;
}

const batchSummary: ImportBatchSummary = {
  batch_id: "batch-imp7-t03",
  imported: 2,
  total_found: 3,
  imported_documents: ["d1", "d2"],
  document_ids: ["d1", "d2"],
  skipped: [],
  failed: [{ name: "imagen-borrosa.png", reason: "UNREADABLE_RECEIPT" }],
  imported_items: [],
};

/** Emula el hook real: un tick por archivo con una petición real entre medias. */
function sequentialImport() {
  const total = 3;
  const files = [
    { processed: 0, name: "factura-sunat.pdf" },
    { processed: 1, name: "boleta-sunat.png" },
    { processed: 2, name: "imagen-borrosa.png" },
  ];
  return async (variables: { onProgress?: (progress: BatchProgress) => void }) => {
    variables.onProgress?.({ processed: 0, total, currentName: "" });
    for (const file of files) {
      variables.onProgress?.({ processed: file.processed, total, currentName: file.name });
      // Petición por archivo: macrotarea real para que React commitee el tick.
      await new Promise((resolve) => setTimeout(resolve, 5));
    }
    variables.onProgress?.({ processed: total, total, currentName: "" });
    return batchSummary;
  };
}

let samples: ProgressSample[] = [];
let observer: MutationObserver | null = null;
let navigatedResolve: (() => void) | null = null;
let navigated: Promise<void> = Promise.resolve();

function snapshotProgress() {
  // eslint-disable-next-line testing-library/no-node-access
  const progress = document.querySelector('[data-testid="import-progress"]');
  if (!progress) {
    return;
  }
  // eslint-disable-next-line testing-library/no-node-access
  const text = document.querySelector('[data-testid="import-progress-text"]')?.textContent ?? "";
  // eslint-disable-next-line testing-library/no-node-access
  const location = document.querySelector('[data-testid="location"]')?.textContent ?? "";
  samples.push({
    value: progress.getAttribute("value"),
    max: progress.getAttribute("max"),
    text,
    location,
  });
}

function startObserver() {
  samples = [];
  navigated = new Promise<void>((resolve) => {
    navigatedResolve = resolve;
  });
  observer = new MutationObserver(() => {
    snapshotProgress();
    if (screen.queryByTestId("review-placeholder")) {
      navigatedResolve?.();
    }
  });
  observer.observe(document.body, {
    subtree: true,
    childList: true,
    attributes: true,
    characterData: true,
  });
}

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
  sessionStorage.removeItem(STORAGE_KEY);
  mocks.importBatchSequential.mockReset();
  mocks.importBatchSequential.mockImplementation(sequentialImport());

  // Frame modelado como microtarea: el límite de pintura gana a la tarea de
  // commit de React, que es el orden real medido por `S57`.
  vi.stubGlobal("requestAnimationFrame", (callback: FrameRequestCallback) => {
    queueMicrotask(() => callback(0));
    return 1;
  });
  startObserver();
});

afterEach(() => {
  observer?.disconnect();
  observer = null;
  vi.unstubAllGlobals();
});

describe("IMP7-T03 Loop 1 · CA-02 · el 100 % se commitea antes de navegar", () => {
  it("la última muestra antes de /import-review tiene value === max y texto de 100 %", async () => {
    const user = userEvent.setup();
    const consoleError = vi.spyOn(console, "error").mockImplementation(() => {});
    renderLibrary();

    await screen.findByText("Todavía no hay documentos");
    await user.click(screen.getByRole("button", { name: "Importar carpeta" }));
    selectFolder([makeFile("factura-sunat.pdf"), makeFile("boleta-sunat.png"), makeFile("imagen-borrosa.png")]);
    await user.click(screen.getByRole("button", { name: "Importar" }));

    const timeout = new Promise<never>((_, reject) => {
      setTimeout(() => reject(new Error("la navegación a /import-review no ocurrió")), 3000);
    });
    await Promise.race([navigated, timeout]);

    // La secuencia real archivo por archivo se observó (no es un mock vacío).
    const liveValues = samples
      .filter((sample) => sample.location === "/library")
      .map((sample) => sample.value);
    expect(liveValues).toEqual(expect.arrayContaining(["0", "1", "2"]));

    // Muestras anteriores a la navegación; la última es la que "ve" el usuario
    // justo antes de que el modal desaparezca.
    const beforeNavigation = samples.filter(
      (sample) => !sample.location.startsWith("/import-review"),
    );
    const last = beforeNavigation.at(-1);
    expect(last).toBeDefined();
    expect(last?.max).toBe("3");
    expect(last?.value).toBe(last?.max);
    expect(last?.text).toContain("100 %");
    expect(last?.text).toContain("Lote procesado al 100 % (3 archivos).");

    expect(screen.getByTestId("location")).toHaveTextContent("/import-review");
    expect(sessionStorage.getItem(STORAGE_KEY)).toContain("d2");

    const unexpected = consoleError.mock.calls
      .map((call) => String(call[0] ?? ""))
      .filter((message) => !message.includes("not wrapped in act"));
    expect(unexpected).toEqual([]);
    consoleError.mockRestore();
  });
});
