/**
 * IMP8-T01 · CA-04 — modal «Importar carpeta» exclusivo para carpetas.
 *
 * Se retira «Seleccionar archivos» y su input (`import-files-input`), sin
 * perder la nota de permiso, el checkbox recursivo, los límites, el resumen
 * de la carpeta ni la ruta manual plegable.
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

function makeFile(name: string, relativePath: string, size = 1024): File {
  const file = new File([new Uint8Array(4)], name, { type: "application/pdf" });
  Object.defineProperty(file, "size", { configurable: true, value: size });
  Object.defineProperty(file, "webkitRelativePath", { configurable: true, value: relativePath });
  return file;
}

afterEach(() => {
  window.localStorage.clear();
});

describe("IMP8-T01 · CA-04 · ImportFolderDialog · solo carpetas", () => {
  it("1. no existe «Seleccionar archivos» ni `import-files-input`", () => {
    renderDialog();

    expect(
      screen.queryByRole("button", { name: "Seleccionar archivos" }),
    ).not.toBeInTheDocument();
    expect(screen.queryByTestId("import-files-input")).toBeNull();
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

  it("4. en inglés mantiene solo el origen carpeta con su nota", () => {
    window.localStorage.setItem("doclenz.locale", "en");
    renderDialog();

    expect(screen.getByRole("button", { name: "Select folder" })).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Select files" }),
    ).not.toBeInTheDocument();
    expect(
      screen.getByText("Your browser will ask for local confirmation to access the folder."),
    ).toBeInTheDocument();
  });
});
