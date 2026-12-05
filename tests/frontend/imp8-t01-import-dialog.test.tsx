/**
 * IMP8-T01 · CA-04 → IMP11-T03 — modal «Importar carpeta» con un único origen.
 *
 * La carpeta conserva `webkitdirectory`, su nota de confirmación del navegador,
 * el checkbox de subcarpetas, los límites con 5 niveles y la ruta manual.
 * «Seleccionar archivos» ya no existe: los archivos sueltos usan la DropZone.
 */

import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { ImportFolderDialog } from "../../frontend/src/features/library/components/ImportFolderDialog";

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
});

function renderDialog() {
  return render(
    <I18nProvider>
      <ImportFolderDialog
        state={{ kind: "idle" }}
        onImport={vi.fn()}
        onImportBatch={vi.fn()}
        onClose={vi.fn()}
      />
    </I18nProvider>,
  );
}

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

function selectFolder(files: File[]) {
  const input = screen.getByTestId("import-folder-input");
  Object.defineProperty(input, "files", { configurable: true, value: files });
  fireEvent.change(input);
}

afterEach(() => {
  window.localStorage.clear();
});

describe("IMP11-T03 · ImportFolderDialog · origen único de carpeta", () => {
  it("1. solo existe «Seleccionar carpeta» con su input de directorio", () => {
    renderDialog();

    expect(screen.getByRole("button", { name: "Seleccionar carpeta" })).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Seleccionar archivos" }),
    ).not.toBeInTheDocument();
    expect(screen.queryByTestId("import-files-input")).not.toBeInTheDocument();

    const inputs = document.querySelectorAll('input[type="file"]');
    expect(inputs).toHaveLength(1);
    const folderInput = screen.getByTestId("import-folder-input");
    expect(folderInput).toHaveAttribute("webkitdirectory");
    expect(folderInput).toHaveAttribute("multiple");
  });

  it("2. conserva nota de permiso, recursivo, límites con 5 niveles y ruta manual", () => {
    renderDialog();

    expect(
      screen.getByText("El navegador pedirá confirmación local para acceder a la carpeta."),
    ).toBeInTheDocument();
    expect(screen.getByLabelText("Incluir subcarpetas (recursivo)")).toBeInTheDocument();
    expect(
      screen.getByText(
        "Hasta 200 archivos · 50 MB por archivo · 512 MB en total por lote · hasta 5 niveles de subcarpetas",
      ),
    ).toBeInTheDocument();
    expect(screen.getByText("Escribir una ruta manualmente")).toBeInTheDocument();
    expect(screen.getByLabelText("Ruta de la carpeta")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Importar" })).toBeDisabled();
  });

  it("3. la selección de carpeta resume 2 soportados + 1 ignorado y el nombre", () => {
    renderDialog();

    selectFolder([
      makeFile("uno.pdf", "Datos/uno.pdf"),
      makeFile("dos.png", "Datos/dos.png"),
      makeFile("notas.txt", "Datos/notas.txt"),
    ]);

    expect(screen.getByRole("group", { name: "Carpeta seleccionada" })).toBeInTheDocument();
    expect(screen.getByText("Carpeta: Datos")).toBeInTheDocument();
    expect(screen.getByText("Archivos soportados: 2")).toBeInTheDocument();
    expect(screen.getByText("Archivos ignorados: 1")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Importar" })).toBeEnabled();
  });

  it("4. una selección sin jerarquía de carpeta se rechaza", () => {
    renderDialog();
    selectFolder([makeFile("suelto.pdf")]);

    expect(
      screen.getByText("La selección no corresponde a una carpeta válida."),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Importar" })).toBeDisabled();
  });

  it("5. en inglés mantiene el único origen y la nota, sin pista de archivos", async () => {
    const user = userEvent.setup();
    window.localStorage.setItem("doclenz.locale", "en");
    renderDialog();

    expect(screen.getByRole("button", { name: "Select folder" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Select files" })).not.toBeInTheDocument();
    expect(
      screen.getByText("Your browser will ask for local confirmation to access the folder."),
    ).toBeInTheDocument();
    expect(screen.queryByText("Skips the browser confirmation")).not.toBeInTheDocument();

    await user.click(screen.getByText("Enter a path manually"));
    await user.type(screen.getByLabelText("Folder path"), "batches/march");
    expect(screen.getByRole("button", { name: "Import" })).toBeEnabled();
  });
});
