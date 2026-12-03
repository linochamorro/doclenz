/**
 * IMP8-T01 · CA-04 → IMP9-T01 — modal «Importar» con dos orígenes.
 *
 * `IMP9-T01` restaura «Seleccionar archivos» junto a «Seleccionar carpeta»:
 * la carpeta conserva su nota de confirmación del navegador y su checkbox de
 * subcarpetas, y los archivos sueltos muestran su propio resumen sin el falso
 * error «no es una carpeta». Se conservan límites, progreso y ruta manual.
 */

import { fireEvent, render, screen } from "@testing-library/react";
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

afterEach(() => {
  window.localStorage.clear();
});

describe("IMP9-T01 · ImportFolderDialog · dos orígenes", () => {
  it("1. existen «Seleccionar archivos» y «Seleccionar carpeta» con sus inputs", () => {
    renderDialog();

    expect(screen.getByRole("button", { name: "Seleccionar archivos" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Seleccionar carpeta" })).toBeInTheDocument();

    const filesInput = screen.getByTestId("import-files-input");
    expect(filesInput).toHaveAttribute("multiple");
    expect(filesInput).toHaveAttribute("accept", ".pdf,.png,.jpg,.jpeg,.webp");
    expect(filesInput).not.toHaveAttribute("webkitdirectory");

    const folderInput = screen.getByTestId("import-folder-input");
    expect(folderInput).toHaveAttribute("webkitdirectory");
    expect(folderInput).toHaveAttribute("multiple");
  });

  it("2. conserva carpeta, nota de permiso, recursivo, límites y ruta manual", () => {
    renderDialog();

    expect(screen.getByRole("button", { name: "Seleccionar carpeta" })).toBeInTheDocument();
    expect(screen.getByTestId("import-folder-input")).toHaveAttribute("webkitdirectory");
    expect(screen.getByTestId("import-folder-input")).toHaveAttribute("multiple");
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
  });

  it("3. la selección de carpeta resume soportados/ignorados y el nombre", () => {
    renderDialog();

    const input = screen.getByTestId("import-folder-input");
    Object.defineProperty(input, "files", {
      configurable: true,
      value: [
        makeFile("uno.pdf", "Datos/uno.pdf"),
        makeFile("dos.png", "Datos/dos.png"),
        makeFile("notas.txt", "Datos/notas.txt"),
      ],
    });
    fireEvent.change(input);

    expect(screen.getByText("Carpeta: Datos")).toBeInTheDocument();
    expect(screen.getByText("Archivos soportados: 2")).toBeInTheDocument();
    expect(screen.getByText("Archivos ignorados: 1")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Importar" })).toBeEnabled();
  });

  it("4. la selección de archivos sueltos no muestra el error de carpeta ni el checkbox", () => {
    renderDialog();

    const input = screen.getByTestId("import-files-input");
    Object.defineProperty(input, "files", {
      configurable: true,
      value: [
        makeFile("uno.pdf"),
        makeFile("dos.png"),
        makeFile("notas.txt"),
      ],
    });
    fireEvent.change(input);

    expect(screen.getByRole("group", { name: "Archivos seleccionados" })).toBeInTheDocument();
    expect(screen.getByText("Archivos soportados: 2")).toBeInTheDocument();
    expect(screen.getByText("Archivos ignorados: 1")).toBeInTheDocument();
    expect(
      screen.queryByText("La selección no corresponde a una carpeta válida."),
    ).toBeNull();
    expect(screen.queryByLabelText("Incluir subcarpetas (recursivo)")).toBeNull();
    expect(screen.getByRole("button", { name: "Importar" })).toBeEnabled();
  });

  it("5. en inglés mantiene ambos orígenes, la nota y la pista", () => {
    window.localStorage.setItem("doclenz.locale", "en");
    renderDialog();

    expect(screen.getByRole("button", { name: "Select files" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Select folder" })).toBeInTheDocument();
    expect(
      screen.getByText("Your browser will ask for local confirmation to access the folder."),
    ).toBeInTheDocument();
    expect(screen.getByText("Skips the browser confirmation")).toBeInTheDocument();
  });
});
