/**
 * IMP9-T01 → IMP11-T03 · Designer — el modal «Importar carpeta» tiene un único
 * origen: la carpeta (`webkitdirectory`).
 *
 * `IMP11-T03` retira «Seleccionar archivos», su input/pista y toda la lógica de
 * origen `files`: la carga individual de archivos sueltos vive en la DropZone.
 * Estas pruebas documentan el origen único, la nota de confirmación local, los
 * límites con 5 niveles, el recursivo, la ruta manual, la cancelación sin
 * peticiones y el submit real de la carpeta. Datos 100 % sintéticos.
 */

import { fireEvent, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { ImportFolderDialog } from "../../frontend/src/features/library/components/ImportFolderDialog";

const FOLDER_LIMITS =
  "Hasta 200 archivos · 50 MB por archivo · 512 MB en total por lote · hasta 5 niveles de subcarpetas";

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
  const onClose = vi.fn();
  render(
    <I18nProvider>
      <ImportFolderDialog
        state={{ kind: "idle" }}
        onImport={onImport}
        onImportBatch={onImportBatch}
        onClose={onClose}
      />
    </I18nProvider>,
  );
  return { onImport, onImportBatch, onClose };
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

describe("IMP11-T03 · ImportFolderDialog · origen único de carpeta", () => {
  it("1. solo existe «Seleccionar carpeta», sin botón/input/pista de archivos", () => {
    renderDialog();

    expect(screen.getByRole("button", { name: "Seleccionar carpeta" })).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Seleccionar archivos" }),
    ).not.toBeInTheDocument();
    expect(screen.queryByTestId("import-files-input")).not.toBeInTheDocument();
    expect(screen.queryByText("Evita la confirmación del navegador")).not.toBeInTheDocument();
    expect(document.getElementById("import-files-hint")).toBeNull();

    const inputs = document.querySelectorAll('input[type="file"]');
    expect(inputs).toHaveLength(1);
    const folderInput = screen.getByTestId("import-folder-input");
    expect(folderInput).toHaveAttribute("type", "file");
    expect(folderInput).toHaveAttribute("multiple");
    expect(folderInput).toHaveAttribute("webkitdirectory");
  });

  it("2. la nota de confirmación local describe el único origen y está asociada", () => {
    renderDialog();

    const note = screen.getByText(
      "El navegador pedirá confirmación local para acceder a la carpeta.",
    );
    expect(note).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Seleccionar carpeta" })).toHaveAttribute(
      "aria-describedby",
      "import-folder-hint",
    );
    expect(note).toHaveAttribute("id", "import-folder-hint");
  });

  it("3. la selección resume 2 soportados + 1 ignorado, nombre, límites y recursivo", () => {
    renderDialog();

    selectFolder([
      makeFile("uno.pdf", "Datos/uno.pdf"),
      makeFile("dos.png", "Datos/dos.png"),
      makeFile("notas.txt", "Datos/notas.txt"),
    ]);

    const group = screen.getByRole("group", { name: "Carpeta seleccionada" });
    expect(within(group).getByText("Carpeta: Datos")).toBeInTheDocument();
    expect(within(group).getByText("Archivos soportados: 2")).toBeInTheDocument();
    expect(within(group).getByText("Archivos ignorados: 1")).toBeInTheDocument();
    expect(screen.queryByText("Archivos seleccionados")).not.toBeInTheDocument();
    expect(screen.getByText(FOLDER_LIMITS)).toBeInTheDocument();
    expect(screen.getByLabelText("Incluir subcarpetas (recursivo)")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Importar" })).toBeEnabled();
  });

  it("4. el submit de carpeta envía los File por onImportBatch", async () => {
    const user = userEvent.setup();
    const { onImport, onImportBatch } = renderDialog();

    selectFolder([
      makeFile("uno.pdf", "Datos/uno.pdf"),
      makeFile("dos.png", "Datos/dos.png"),
      makeFile("notas.txt", "Datos/notas.txt"),
    ]);
    await user.click(screen.getByRole("button", { name: "Importar" }));

    expect(onImportBatch).toHaveBeenCalledTimes(1);
    const payload = onImportBatch.mock.calls[0][0] as { files: File[]; recursive: boolean };
    expect(payload.files.map((file) => file.name)).toEqual(["uno.pdf", "dos.png", "notas.txt"]);
    expect(payload.recursive).toBe(false);
    expect(onImport).not.toHaveBeenCalled();
  });

  it("5. «Incluir subcarpetas» aplica la regla de hasta 5 niveles", async () => {
    const user = userEvent.setup();
    const { onImportBatch } = renderDialog();

    selectFolder([
      makeFile("a.pdf", "Datos/a.pdf"),
      makeFile("deep.webp", "Datos/l1/l2/l3/l4/l5/deep.webp"),
      makeFile("too-deep.jpg", "Datos/l1/l2/l3/l4/l5/l6/too-deep.jpg"),
    ]);
    expect(screen.getByText("Archivos soportados: 1")).toBeInTheDocument();
    expect(screen.getByText("Archivos ignorados: 2")).toBeInTheDocument();

    await user.click(screen.getByLabelText("Incluir subcarpetas (recursivo)"));
    expect(screen.getByText("Archivos soportados: 2")).toBeInTheDocument();
    expect(screen.getByText("Archivos ignorados: 1")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Importar" }));
    const payload = onImportBatch.mock.calls[0][0] as { files: File[]; recursive: boolean };
    expect(payload.recursive).toBe(true);
    expect(payload.files.map((file) => file.name)).toContain("deep.webp");
  });

  it("6. la ruta manual sigue enviando por `onImport` sin selección previa", async () => {
    const user = userEvent.setup();
    const { onImport, onImportBatch } = renderDialog();

    await user.type(screen.getByLabelText("Ruta de la carpeta"), "lotes/marzo");
    const submit = screen.getByRole("button", { name: "Importar" });
    expect(submit).toBeEnabled();
    await user.click(submit);

    expect(onImport).toHaveBeenCalledWith({ folder_path: "lotes/marzo", recursive: false });
    expect(onImportBatch).not.toHaveBeenCalled();
  });

  it("7. cancelar cierra el diálogo sin lanzar peticiones", async () => {
    const user = userEvent.setup();
    const { onImport, onImportBatch, onClose } = renderDialog();

    await user.click(screen.getByRole("button", { name: "Cancelar" }));

    expect(onClose).toHaveBeenCalledTimes(1);
    expect(onImport).not.toHaveBeenCalled();
    expect(onImportBatch).not.toHaveBeenCalled();
  });

  it("8. inglés: un solo origen, nota completa y sin pista de archivos", () => {
    window.localStorage.setItem("doclenz.locale", "en");
    renderDialog();

    expect(screen.getByRole("button", { name: "Select folder" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Select files" })).not.toBeInTheDocument();
    expect(
      screen.getByText("Your browser will ask for local confirmation to access the folder."),
    ).toBeInTheDocument();
    expect(screen.queryByText("Skips the browser confirmation")).not.toBeInTheDocument();

    selectFolder([
      makeFile("one.pdf", "Data/one.pdf"),
      makeFile("two.png", "Data/two.png"),
      makeFile("notes.txt", "Data/notes.txt"),
    ]);
    expect(screen.getByRole("group", { name: "Selected folder" })).toBeInTheDocument();
    expect(screen.getByText("Folder: Data")).toBeInTheDocument();
    expect(screen.getByText("Supported files: 2")).toBeInTheDocument();
    expect(screen.getByText("Ignored files: 1")).toBeInTheDocument();
  });
});
