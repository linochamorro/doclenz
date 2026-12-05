/**
 * IMP12-T02 · Pase B — CA-02 selector nativo con fallback (RED → GREEN).
 *
 * Contrato observable del diálogo «Importar carpeta»:
 * - si el picker nativo está soportado, NO se abre el input `webkitdirectory`;
 *   se muestra el preview de DocLenz (nombre + soportados/ignorados) sin rutas;
 * - si no está soportado (o falla), el gesto cae al input actual una sola vez;
 * - cancelar no cambia nada;
 * - «Incluir subcarpetas» recalcula el preview nativo;
 * - los errores usan códigos estables, nunca rutas ni `str(exc)`.
 *
 * Datos 100 % sintéticos.
 */

import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import {
  ImportFolderDialog,
  type NativeFolderPickResult,
  type NativeFolderPreviewResult,
} from "../../frontend/src/features/library/components/ImportFolderDialog";

const NATIVE_PATH = ["Sintetica", "Lote-Diciembre"].join(String.fromCharCode(92));

function renderDialog(options: {
  pick?: () => Promise<NativeFolderPickResult>;
  preview?: (payload: { folder_path: string; recursive: boolean }) =>
    Promise<NativeFolderPreviewResult>;
  onImport?: (payload: { folder_path: string; recursive: boolean }) => void;
  state?: Parameters<typeof ImportFolderDialog>[0]["state"];
} = {}) {
  const onImport = options.onImport ?? vi.fn();
  const onImportBatch = vi.fn();
  render(
    <I18nProvider>
      <ImportFolderDialog
        state={options.state ?? { kind: "idle" }}
        onImport={onImport}
        onImportBatch={onImportBatch}
        onClose={vi.fn()}
        onPickNativeFolder={options.pick}
        onPreviewNativeFolder={options.preview}
      />
    </I18nProvider>,
  );
  return { onImport, onImportBatch };
}

function previewReady(overrides: Partial<Extract<NativeFolderPreviewResult, { kind: "ready" }>> = {}) {
  return {
    kind: "ready" as const,
    folderName: "Lote-Diciembre",
    supportedCount: 2,
    ignoredCount: 1,
    issues: [{ name: "notas.txt", reason: "UNSUPPORTED_EXTENSION" }],
    ...overrides,
  };
}

let inputClick: ReturnType<typeof vi.spyOn>;

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
  inputClick = vi.spyOn(HTMLInputElement.prototype, "click").mockImplementation(() => undefined);
});

afterEach(() => {
  inputClick.mockRestore();
});

describe("IMP12-T02 · CA-02 · picker nativo soportado", () => {
  it("1. usa preview de DocLenz, no abre el input y no muestra la ruta", async () => {
    const user = userEvent.setup();
    const pick = vi.fn().mockResolvedValue({ kind: "picked", folderPath: NATIVE_PATH });
    const preview = vi.fn().mockResolvedValue(previewReady());
    const { onImport } = renderDialog({ pick, preview });

    await user.click(screen.getByTestId("import-folder-select"));

    await waitFor(() => expect(screen.getByTestId("import-native-preview")).toBeInTheDocument());
    expect(pick).toHaveBeenCalledTimes(1);
    expect(preview).toHaveBeenCalledWith({ folder_path: NATIVE_PATH, recursive: false });
    expect(inputClick).not.toHaveBeenCalled();

    expect(screen.getByTestId("import-native-preview-name")).toHaveTextContent(
      "Carpeta: Lote-Diciembre",
    );
    expect(screen.getByTestId("import-native-preview-supported")).toHaveTextContent(
      "Archivos soportados: 2",
    );
    expect(screen.getByTestId("import-native-preview-ignored")).toHaveTextContent(
      "Archivos ignorados: 1",
    );
    expect(screen.getByText("Formato de archivo no admitido.")).toBeInTheDocument();
    expect(document.body.textContent).not.toContain(NATIVE_PATH);
    expect(screen.getByText(/Carpeta elegida desde el sistema/)).toBeInTheDocument();
    expect(screen.getByTestId("import-folder-picker")).toHaveAttribute(
      "data-picker-source",
      "native",
    );

    await user.click(screen.getByRole("button", { name: "Importar" }));
    expect(onImport).toHaveBeenCalledWith({ folder_path: NATIVE_PATH, recursive: false });
  });

  it("2. «Incluir subcarpetas» recalcula el preview con la ruta ya elegida", async () => {
    const user = userEvent.setup();
    const pick = vi.fn().mockResolvedValue({ kind: "picked", folderPath: NATIVE_PATH });
    const preview = vi
      .fn()
      .mockResolvedValueOnce(previewReady())
      .mockResolvedValueOnce(previewReady({ supportedCount: 4, ignoredCount: 2 }));
    renderDialog({ pick, preview });

    await user.click(screen.getByTestId("import-folder-select"));
    await waitFor(() => expect(screen.getByTestId("import-native-preview")).toBeInTheDocument());

    await user.click(screen.getByRole("checkbox", { name: "Incluir subcarpetas (recursivo)" }));

    await waitFor(() => expect(preview).toHaveBeenCalledTimes(2));
    expect(preview).toHaveBeenLastCalledWith({ folder_path: NATIVE_PATH, recursive: true });
    expect(screen.getByTestId("import-native-preview-supported")).toHaveTextContent(
      "Archivos soportados: 4",
    );
    expect(pick).toHaveBeenCalledTimes(1);
  });
});

describe("IMP12-T02 · CA-02 · fallback y cancelación", () => {
  it("3. `supported: false` cae al input una sola vez y no muestra preview", async () => {
    const user = userEvent.setup();
    const pick = vi.fn().mockResolvedValue({ kind: "unsupported" });
    const preview = vi.fn();
    renderDialog({ pick, preview });

    await user.click(screen.getByTestId("import-folder-select"));

    await waitFor(() => expect(inputClick).toHaveBeenCalledTimes(1));
    expect(preview).not.toHaveBeenCalled();
    expect(screen.queryByTestId("import-native-preview")).toBeNull();
    expect(screen.getByTestId("import-folder-picker")).toHaveAttribute(
      "data-picker-source",
      "input",
    );
  });

  it("4. cancelar no cambia nada (ni input ni preview)", async () => {
    const user = userEvent.setup();
    const pick = vi.fn().mockResolvedValue({ kind: "cancelled" });
    const preview = vi.fn();
    renderDialog({ pick, preview });

    await user.click(screen.getByTestId("import-folder-select"));

    await waitFor(() => expect(pick).toHaveBeenCalledTimes(1));
    expect(inputClick).not.toHaveBeenCalled();
    expect(preview).not.toHaveBeenCalled();
    expect(screen.queryByTestId("import-native-preview")).toBeNull();
    expect(screen.queryByTestId("import-native-error")).toBeNull();
    expect(screen.getByTestId("import-folder-picker")).toHaveAttribute(
      "data-picker-source",
      "none",
    );
  });

  it("5. un fallo del picker cae al input sin exponer detalles internos", async () => {
    const user = userEvent.setup();
    const pick = vi.fn().mockResolvedValue({ kind: "error" });
    renderDialog({ pick, preview: vi.fn() });

    await user.click(screen.getByTestId("import-folder-select"));

    await waitFor(() => expect(inputClick).toHaveBeenCalledTimes(1));
    expect(screen.queryByTestId("import-native-error")).toBeNull();
    expect(document.body.textContent).not.toMatch(/traceback|Exception|Traceback/i);
  });

  it("6. un fallo del preview usa un mensaje estable y no revela la ruta", async () => {
    const user = userEvent.setup();
    const pick = vi.fn().mockResolvedValue({ kind: "picked", folderPath: NATIVE_PATH });
    const preview = vi.fn().mockResolvedValue({
      kind: "error",
      messageKey: "library.importFolder.error.folderNotFound",
    });
    renderDialog({ pick, preview });

    await user.click(screen.getByTestId("import-folder-select"));

    const alert = await screen.findByTestId("import-native-error");
    expect(alert).toHaveTextContent("No se encontró la carpeta indicada.");
    expect(document.body.textContent).not.toContain(NATIVE_PATH);
    expect(screen.queryByTestId("import-native-preview")).toBeNull();
    // Con preview fallido no se puede importar por ruta nativa todavía.
    expect(screen.getByRole("button", { name: "Importar" })).toBeDisabled();
  });

  it("7. el input sigue disponible para la ruta manual (regresión)", () => {
    renderDialog();
    fireEvent.click(screen.getByTestId("import-folder-select"));
    // Sin callbacks nativos, el botón conserva el gesto del input de carpeta.
    expect(inputClick).toHaveBeenCalledTimes(1);
    expect(screen.getByTestId("import-folder-input")).toHaveAttribute("webkitdirectory");
    expect(screen.getByRole("checkbox", { name: "Incluir subcarpetas (recursivo)" })).toBeInTheDocument();
    expect(screen.getByText("Límites del lote")).toBeInTheDocument();
  });
});
