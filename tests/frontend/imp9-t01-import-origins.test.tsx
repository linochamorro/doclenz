/**
 * IMP9-T01 · Designer — dos orígenes de importación conviven en el modal.
 *
 * `IMP8-T01` había dejado el modal exclusivo de carpetas. `IMP9-T01` restaura
 * «Seleccionar archivos» (selección múltiple sin el aviso nativo de carpeta de
 * Chrome) junto a «Seleccionar carpeta», que conserva su nota de confirmación,
 * el checkbox de subcarpetas y la regla de profundidad.
 *
 * Cubre: atributos reales de ambos inputs, pista i18n de archivos, resumen por
 * origen (soportados/ignorados + límites), ausencia del falso error «no es una
 * carpeta» al elegir archivos sueltos, checkbox solo con carpeta, envío por
 * `onImportBatch` y ruta manual por `onImport`. Datos 100 % sintéticos.
 */

import { fireEvent, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { ImportFolderDialog } from "../../frontend/src/features/library/components/ImportFolderDialog";

const FOLDER_LIMITS =
  "Hasta 200 archivos · 50 MB por archivo · 512 MB en total por lote · hasta 5 niveles de subcarpetas";
const FILES_LIMITS = "Hasta 200 archivos · 50 MB por archivo · 512 MB en total por lote";

function makeFile(name: string, relativePath?: string, size = 1024): File {
  const file = new File([new Uint8Array(4)], name, { type: "application/pdf" });
  Object.defineProperty(file, "size", { configurable: true, value: size });
  if (relativePath !== undefined) {
    Object.defineProperty(file, "webkitRelativePath", {
      configurable: true,
      value: relativePath,
    });
  }
  return file;
}

function renderDialog() {
  const onImport = vi.fn();
  const onImportBatch = vi.fn();
  render(
    <I18nProvider>
      <ImportFolderDialog
        state={{ kind: "idle" }}
        onImport={onImport}
        onImportBatch={onImportBatch}
        onClose={vi.fn()}
      />
    </I18nProvider>,
  );
  return { onImport, onImportBatch };
}

function selectFiles(files: File[]) {
  const input = screen.getByTestId("import-files-input");
  Object.defineProperty(input, "files", { configurable: true, value: files });
  fireEvent.change(input);
}

function selectFolder(files: File[]) {
  const input = screen.getByTestId("import-folder-input");
  Object.defineProperty(input, "files", { configurable: true, value: files });
  fireEvent.change(input);
}

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
});

afterEach(() => {
  window.localStorage.clear();
  vi.restoreAllMocks();
});

describe("IMP9-T01 · dos orígenes en ImportFolderDialog", () => {
  it("1. expone «Seleccionar archivos» y «Seleccionar carpeta» con sus atributos reales", () => {
    renderDialog();

    const filesButton = screen.getByRole("button", { name: "Seleccionar archivos" });
    const folderButton = screen.getByRole("button", { name: "Seleccionar carpeta" });
    expect(filesButton).toBeEnabled();
    expect(folderButton).toBeEnabled();

    const filesInput = screen.getByTestId("import-files-input");
    expect(filesInput).toHaveAttribute("type", "file");
    expect(filesInput).toHaveAttribute("multiple");
    expect(filesInput).toHaveAttribute("accept", ".pdf,.png,.jpg,.jpeg,.webp");
    expect(filesInput).not.toHaveAttribute("webkitdirectory");

    const folderInput = screen.getByTestId("import-folder-input");
    expect(folderInput).toHaveAttribute("type", "file");
    expect(folderInput).toHaveAttribute("multiple");
    expect(folderInput).toHaveAttribute("webkitdirectory");
  });

  it("2. la carpeta conserva su nota de confirmación y los archivos anuncian que la evitan", () => {
    renderDialog();

    expect(
      screen.getByText("El navegador pedirá confirmación local para acceder a la carpeta."),
    ).toBeInTheDocument();
    const hint = screen.getByText("Evita la confirmación del navegador");
    expect(hint).toBeInTheDocument();
    // La pista queda asociada al botón de archivos para lectores de pantalla.
    expect(screen.getByRole("button", { name: "Seleccionar archivos" })).toHaveAttribute(
      "aria-describedby",
      hint.id,
    );
  });

  it("3. los archivos sueltos resumen soportados/ignorados sin error de carpeta ni checkbox", async () => {
    const user = userEvent.setup();
    const { onImportBatch, onImport } = renderDialog();

    selectFiles([
      makeFile("uno.pdf"),
      makeFile("dos.png"),
      makeFile("notas.txt"),
    ]);

    const group = screen.getByRole("group", { name: "Archivos seleccionados" });
    expect(within(group).getByText("Archivos seleccionados")).toBeInTheDocument();
    expect(within(group).getByText("Archivos soportados: 2")).toBeInTheDocument();
    expect(within(group).getByText("Archivos ignorados: 1")).toBeInTheDocument();
    expect(
      screen.queryByText("La selección no corresponde a una carpeta válida."),
    ).toBeNull();
    expect(
      screen.getByText(FILES_LIMITS),
    ).toBeInTheDocument();
    expect(screen.queryByLabelText("Incluir subcarpetas (recursivo)")).toBeNull();

    await user.click(screen.getByRole("button", { name: "Importar" }));
    expect(onImportBatch).toHaveBeenCalledTimes(1);
    const payload = onImportBatch.mock.calls[0][0] as { files: File[]; recursive: boolean };
    expect(payload.files.map((file) => file.name)).toEqual(["uno.pdf", "dos.png", "notas.txt"]);
    expect(payload.recursive).toBe(false);
    expect(onImport).not.toHaveBeenCalled();
  });

  it("4. la carpeta resumen nombre, conteos, límites con subcarpetas y el checkbox", () => {
    renderDialog();

    selectFolder([
      makeFile("a.pdf", "Datos/a.pdf"),
      makeFile("b.png", "Datos/b.png"),
      makeFile("c.txt", "Datos/c.txt"),
    ]);

    const group = screen.getByRole("group", { name: "Carpeta seleccionada" });
    expect(within(group).getByText("Carpeta: Datos")).toBeInTheDocument();
    expect(within(group).getByText("Archivos soportados: 2")).toBeInTheDocument();
    expect(within(group).getByText("Archivos ignorados: 1")).toBeInTheDocument();
    expect(screen.getByText(FOLDER_LIMITS)).toBeInTheDocument();
    expect(screen.getByLabelText("Incluir subcarpetas (recursivo)")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Importar" })).toBeEnabled();
  });

  it("5. la ruta manual sigue enviando por `onImport` sin selección previa", async () => {
    const user = userEvent.setup();
    const { onImport, onImportBatch } = renderDialog();

    await user.type(screen.getByLabelText("Ruta de la carpeta"), "lotes/marzo");
    const submit = screen.getByRole("button", { name: "Importar" });
    expect(submit).toBeEnabled();
    await user.click(submit);

    expect(onImport).toHaveBeenCalledWith({ folder_path: "lotes/marzo", recursive: false });
    expect(onImportBatch).not.toHaveBeenCalled();
  });

  it("6. en inglés ambos orígenes, la nota y la pista se traducen completos", () => {
    window.localStorage.setItem("doclenz.locale", "en");
    renderDialog();

    expect(screen.getByRole("button", { name: "Select files" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Select folder" })).toBeInTheDocument();
    expect(
      screen.getByText("Your browser will ask for local confirmation to access the folder."),
    ).toBeInTheDocument();
    expect(screen.getByText("Skips the browser confirmation")).toBeInTheDocument();

    selectFiles([makeFile("one.pdf"), makeFile("two.png"), makeFile("notes.txt")]);
    expect(screen.getByText("Supported files: 2")).toBeInTheDocument();
    expect(screen.getByText("Ignored files: 1")).toBeInTheDocument();
    expect(
      screen.queryByText("The selection is not a valid folder."),
    ).toBeNull();
  });
});
