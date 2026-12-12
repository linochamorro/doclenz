/**
 * IMP18-T02 · Designer — `CA-01` pestañas del visor, `CA-02` modal de carpeta
 * sin scroll y `CA-04` contador de comprobantes en Biblioteca.
 *
 * RED → GREEN con datos 100 % sintéticos y rutas compuestas en ejecución
 * (P4 = 0). No usa el host ni toca `temporary/`.
 *
 * - `CA-01`: `.viewer-tabs`/`.viewer-zoom` no se comprimen (`flex-shrink: 0`,
 *   `min-height: 2.5rem`), los botones de pestaña se centran y solo el
 *   contenedor de imagen recibe `flex: 1 1 auto; min-height: 0; overflow: auto`.
 *   Se comprueba además que a 300 % las pestañas y el zoom siguen presentes.
 * - `CA-02`: `.import-folder-layout` es una grilla de 2 columnas en escritorio
 *   y 1 columna en móvil, con el modal a `min(760px, 94vw)`.
 * - `CA-04`: contador junto a «Filtrar por tipo» en sus tres estados, con
 *   `aria-live="polite"`, actualizado al filtrar, cambiar tamaño y refrescar.
 */

import { readFileSync } from "node:fs";
import { join } from "node:path";
import type { ReactNode } from "react";

import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { MemoryRouter } from "../../frontend/node_modules/react-router-dom";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

interface AnyRecord {
  [key: string]: unknown;
}

const mocks = vi.hoisted(() => ({
  detail: null as AnyRecord | null,
  items: [] as AnyRecord[],
  pages: [] as number[],
  requestBlob: vi.fn(),
  updateFields: vi.fn(),
  deleteDocument: vi.fn(),
}));

vi.mock(import("../../frontend/src/shared/api/hooks"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    useDocument: () => ({ data: mocks.detail, isPending: false, isError: false }),
    useUpdateDocumentFields: () => ({ mutateAsync: mocks.updateFields, isPending: false }),
    useDeleteDocument: () => ({ mutateAsync: mocks.deleteDocument, isPending: false }),
    useDocuments: (args: {
      page: number;
      page_size: number;
      profile_id: string | null;
    }) => {
      mocks.pages.push(args.page);
      const pageSize = Math.max(1, Number(args.page_size) || 10);
      const filtered = args.profile_id
        ? mocks.items.filter((item) => item.profile_id === args.profile_id)
        : mocks.items;
      const start = (args.page - 1) * pageSize;
      return {
        data: {
          items: filtered.slice(start, start + pageSize),
          total: filtered.length,
          page: args.page,
          page_size: pageSize,
        },
        isPending: false,
        isError: false,
      };
    },
    useQuota: () => ({
      data: { used_mb: 0, quota_mb: 512, usage_ratio: 0, blocked: false },
      isPending: false,
      isError: false,
    }),
    useProfiles: () => ({ data: { items: [{ id: "p1", name: "General" }] } }),
    useUploadDocument: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useImportFolder: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useImportBatch: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useImportBatchSequential: () => ({ mutateAsync: vi.fn(), isPending: false }),
    usePickFolder: () => ({
      mutateAsync: async () => ({ supported: false, cancelled: false, folder_path: null }),
      isPending: false,
    }),
    useFolderPreview: () => ({
      mutateAsync: async () => ({
        folder_name: "",
        supported_count: 0,
        ignored_count: 0,
        files: [],
        issues: [],
      }),
      isPending: false,
    }),
    useExportReceiptsXlsx: () => ({
      mutateAsync: vi.fn(),
      isPending: false,
      isError: false,
      error: null,
    }),
  };
});

vi.mock(import("../../frontend/src/features/auth/AuthProvider"), async (importOriginal) => {
  const actual = await importOriginal<
    typeof import("../../frontend/src/features/auth/AuthProvider")
  >();
  return {
    ...actual,
    useAuth: () => ({
      user: { id: "u-admin", role: "admin" },
      isAuthenticated: true,
      isLoading: false,
      login: vi.fn(),
      logout: vi.fn(),
    }),
  };
});

vi.mock("../../frontend/src/shared/api/client", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/client")>();
  return {
    ...actual,
    requestBlob: mocks.requestBlob,
  };
});

import { ImportFolderDialog } from "../../frontend/src/features/library/components/ImportFolderDialog";
import { LibraryView } from "../../frontend/src/features/library/LibraryView";
import { DocumentView } from "../../frontend/src/features/viewer/DocumentView";

function readStyles(): string {
  return readFileSync(join(process.cwd(), "src", "styles.css"), "utf8");
}

function ruleFor(css: string, selector: string): string {
  const start = css.indexOf(`${selector} {`);
  expect(start).toBeGreaterThanOrEqual(0);
  const end = css.indexOf("}", start);
  return css.slice(start, end + 1);
}

/** Extrae el bloque `@media` indicado contando llaves anidadas. */
function mediaBlock(css: string, query: string, needle: string): string {
  let start = css.indexOf(query);
  expect(start).toBeGreaterThanOrEqual(0);
  while (start !== -1) {
    let depth = 0;
    for (let index = css.indexOf("{", start); index < css.length; index += 1) {
      if (css[index] === "{") {
        depth += 1;
      } else if (css[index] === "}") {
        depth -= 1;
        if (depth === 0) {
          const block = css.slice(start, index + 1);
          if (block.includes(needle)) {
            return block;
          }
          start = css.indexOf(query, index);
          break;
        }
      }
    }
    if (start === -1) {
      break;
    }
  }
  throw new Error(`Bloque sin cerrar o sin «${needle}»: ${query}`);
}

function makeDetail(): AnyRecord {
  return {
    id: "doc-1",
    title: "Boleta sintética",
    profile_id: "boleta",
    document_date: "2026-01-15",
    status: "ready",
    page_count: 1,
    uploaded_by: "u-admin",
    created_at: "2026-01-15T10:00:00Z",
    review_status: "confirmed",
    pages: [{ page_number: 1, text: "Página sintética.", image_url: null }],
    chunks: [],
    fields: [{ name: "total", value: "100", page: 1, confidence: 0.9 }],
    receipt: null,
  };
}

function makeDocument(index: number, type: "boleta" | "factura"): AnyRecord {
  return {
    id: `doc-${type}-${index}`,
    title: `${type.toUpperCase()}-${index}`,
    profile_id: type,
    document_date: "2026-01-15",
    status: "ready",
    uploaded_by: "u-admin",
    created_at: "2026-01-15T10:00:00Z",
    receipt: null,
  };
}

function wrap(node: ReactNode): ReactNode {
  return (
    <QueryProvider retry={0}>
      <I18nProvider>
        <MemoryRouter>{node}</MemoryRouter>
      </I18nProvider>
    </QueryProvider>
  );
}

function renderViewer() {
  return render(wrap(<DocumentView documentId="doc-1" />));
}

function renderLibrary() {
  return render(wrap(<LibraryView />));
}

function counter(): HTMLElement {
  return screen.getByTestId("library-counter");
}

beforeEach(() => {
  vi.clearAllMocks();
  window.localStorage.setItem("doclenz.locale", "es");
  mocks.detail = makeDetail();
  mocks.items = [];
  mocks.pages.length = 0;
  mocks.requestBlob.mockResolvedValue({
    blob: new Blob(["preview-sintetica"], { type: "image/png" }),
  });
  Object.defineProperty(URL, "createObjectURL", {
    configurable: true,
    writable: true,
    value: () => "blob:doclenz-imp18-preview",
  });
  Object.defineProperty(URL, "revokeObjectURL", {
    configurable: true,
    writable: true,
    value: () => undefined,
  });
  mocks.updateFields.mockResolvedValue(undefined);
  mocks.deleteDocument.mockReset();
  mocks.deleteDocument.mockImplementation(async (id: string) => {
    mocks.items = mocks.items.filter((item) => item.id !== id);
  });
});

describe("IMP18-T02 · CA-01 — pestañas y zoom nunca se comprimen", () => {
  it("1. declara flex-shrink 0 y min-height 2.5rem en pestañas y zoom", () => {
    const css = readStyles();

    const tabs = ruleFor(css, ".viewer-tabs");
    expect(tabs).toMatch(/flex-shrink:\s*0/);
    expect(tabs).toMatch(/min-height:\s*2\.5rem/);

    const zoom = ruleFor(css, ".viewer-zoom");
    expect(zoom).toMatch(/flex-shrink:\s*0/);
    expect(zoom).toMatch(/min-height:\s*2\.5rem/);
  });

  it("2. centra los botones de pestaña con inline-flex y line-height 1.2", () => {
    const css = readStyles();
    const tabButton = ruleFor(css, '.viewer-tabs [role="tab"]');

    expect(tabButton).toMatch(/display:\s*inline-flex/);
    expect(tabButton).toMatch(/align-items:\s*center/);
    expect(tabButton).toMatch(/justify-content:\s*center/);
    expect(tabButton).toMatch(/line-height:\s*1\.2/);
  });

  it("3. solo el contenedor de imagen absorbe el espacio con scroll interno", () => {
    const css = readStyles();
    const desktop = mediaBlock(
      css,
      "@media (min-width: 768px) {",
      ".viewer-pages .image-container",
    );

    expect(desktop).toMatch(
      /\.viewer-pages \.image-container,\s*\n\s*\.viewer-pages \.ocr-panel \{[^}]*flex:\s*1 1 auto/,
    );
    expect(desktop).toMatch(
      /\.viewer-pages \.image-container,\s*\n\s*\.viewer-pages \.ocr-panel \{[^}]*min-height:\s*0/,
    );
    expect(desktop).toMatch(
      /\.viewer-pages \.image-container,\s*\n\s*\.viewer-pages \.ocr-panel \{[^}]*overflow:\s*auto/,
    );
    // Las pestañas y el zoom no deben declarar `flex: 1 1 auto` (se encogerían).
    expect(ruleFor(css, ".viewer-tabs")).not.toMatch(/flex:\s*1 1 auto/);
    expect(ruleFor(css, ".viewer-zoom")).not.toMatch(/flex:\s*1 1 auto/);
  });

  it("4. a 100, 125, 200 y 300 % las pestañas y el zoom siguen presentes", async () => {
    const user = userEvent.setup();
    renderViewer();
    await screen.findByRole("img", { name: "Vista previa del comprobante" });

    const assertShellVisible = () => {
      expect(screen.getByRole("tab", { name: "Imagen" })).toBeVisible();
      expect(screen.getByRole("tab", { name: "Texto OCR" })).toBeVisible();
      expect(screen.getByTestId("viewer-zoom-controls")).toBeVisible();
      expect(screen.getByTestId("viewer-image-container")).toBeVisible();
    };

    expect(screen.getByTestId("viewer-zoom-level")).toHaveTextContent("100 %");
    assertShellVisible();

    let current = 100;
    for (const expected of [125, 200, 300]) {
      while (current < expected) {
        await user.click(screen.getByTestId("viewer-zoom-in"));
        current += 25;
      }
      expect(screen.getByTestId("viewer-zoom-level")).toHaveTextContent(`${expected} %`);
      assertShellVisible();
    }
  });

  it("5. conserva el zoom 50–300 y el arrastre (drag-to-pan)", () => {
    const source = readFileSync(
      join(process.cwd(), "src", "features", "viewer", "DocumentView.tsx"),
      "utf8",
    );

    expect(source).toMatch(/const ZOOM_MIN = 50/);
    expect(source).toMatch(/const ZOOM_MAX = 300/);
    expect(source).toMatch(/handlePanStart/);
    expect(source).toMatch(/data-can-pan/);
  });
});

describe("IMP18-T02 · CA-02 — modal «Importar carpeta» en 2 columnas", () => {
  it("6. usa width: min(760px, 94vw) y compacta el alto útil", () => {
    const css = readStyles();
    const dialog = ruleFor(css, ".import-folder-dialog");

    expect(dialog).toMatch(/width:\s*min\(760px, 94vw\)/);
    expect(dialog).toMatch(/max-width:\s*calc\(100vw - 32px\)/);
    expect(dialog).toMatch(/max-height:\s*calc\(100vh - 32px\)/);
    expect(dialog).toContain("overflow-y: auto");
    expect(dialog).not.toMatch(/max-width:\s*680px/);
  });

  it("7. declara la grilla de 2 columnas solo en escritorio (1 en móvil)", () => {
    const css = readStyles();
    const layout = ruleFor(css, ".import-folder-layout");
    expect(layout).toMatch(/display:\s*grid/);
    expect(layout).not.toMatch(/grid-template-columns:\s*repeat\(2/);

    const desktop = mediaBlock(
      css,
      "@media (min-width: 768px) {",
      ".import-folder-layout {",
    );
    expect(desktop).toMatch(
      /\.import-folder-layout \{[^}]*grid-template-columns:\s*minmax\(0, 1fr\) minmax\(0, 1\.2fr\)/,
    );
  });

  it("8. agrupa límites y selección/progreso en columnas y conserva estados", () => {
    render(
      wrap(
        <ImportFolderDialog
          state={{
            kind: "loading",
            progress: { total: 3, processed: 1, currentName: "sintetico-2.pdf" },
          }}
          onImport={vi.fn()}
          onImportBatch={vi.fn()}
          onClose={vi.fn()}
        />,
      ),
    );

    const dialog = screen.getByRole("dialog", { name: "Importar carpeta" });
    expect(dialog).toHaveClass("dialog", "import-folder-dialog");

    const layout = dialog.querySelector(".import-folder-layout");
    expect(layout).not.toBeNull();
    const columns = layout?.querySelectorAll(".import-folder-column") ?? [];
    expect(columns).toHaveLength(2);
    expect(columns[0].querySelector(".import-limits")).not.toBeNull();
    expect(columns[1].querySelector(".import-origin")).not.toBeNull();
    expect(columns[1].querySelector(".import-progress")).not.toBeNull();
    expect(columns[1].querySelector(".import-folder-selection, .import-native-preview")).toBeNull();

    expect(within(dialog).getAllByText("Importando…")).toHaveLength(2);
    expect(screen.getByTestId("import-progress")).toBeInTheDocument();
    expect(within(dialog).getByRole("button", { name: "Importando…" })).toBeDisabled();
    expect(within(dialog).getByRole("button", { name: "Cancelar" })).toBeDisabled();

    // Las acciones ocupan el ancho completo, fuera de la grilla de contenido.
    const actions = dialog.querySelector(".form-actions");
    expect(actions).not.toBeNull();
    expect(layout?.contains(actions ?? null)).toBe(false);
    expect(dialog.querySelector("form > .form-actions")).not.toBeNull();
  });
});

describe("IMP18-T02 · CA-04 — contador de comprobantes en Biblioteca", () => {
  it("9. muestra el total cuando todos caben y usa singular con 1", () => {
    mocks.items = [1, 2, 3].map((index) => makeDocument(index, "boleta"));
    const plural = renderLibrary();

    expect(counter()).toHaveTextContent("Mostrando 3 comprobantes");
    expect(counter()).toHaveAttribute("aria-live", "polite");
    plural.unmount();

    mocks.items = [makeDocument(1, "boleta")];
    renderLibrary();
    expect(counter()).toHaveTextContent("Mostrando 1 comprobante");
  });

  it("10. muestra «Mostrando {shown} de {total}» y reacciona a filtro y tamaño", async () => {
    const user = userEvent.setup();
    mocks.items = [
      ...Array.from({ length: 15 }, (_value, index) => makeDocument(index + 1, "boleta")),
      ...Array.from({ length: 10 }, (_value, index) => makeDocument(index + 1, "factura")),
    ];
    renderLibrary();

    expect(counter()).toHaveTextContent("Mostrando 10 de 25");

    await user.click(screen.getByRole("button", { name: "Boletas" }));
    expect(counter()).toHaveTextContent("Mostrando 10 de 15");

    await user.click(screen.getByRole("button", { name: "Facturas" }));
    expect(counter()).toHaveTextContent("Mostrando 10 comprobantes");

    await user.click(screen.getByRole("button", { name: "Todos" }));
    expect(counter()).toHaveTextContent("Mostrando 10 de 25");

    await user.selectOptions(screen.getByTestId("library-view-size"), "25");
    expect(counter()).toHaveTextContent("Mostrando 25 comprobantes");
  });

  it("11. se actualiza al refrescar o borrar (el total viene de la consulta)", () => {
    mocks.items = [1, 2, 3, 4].map((index) => makeDocument(index, "boleta"));
    const view = renderLibrary();
    expect(counter()).toHaveTextContent("Mostrando 4 comprobantes");

    mocks.items = [makeDocument(1, "boleta"), makeDocument(2, "boleta")];
    view.rerender(wrap(<LibraryView />));
    expect(counter()).toHaveTextContent("Mostrando 2 comprobantes");
  });

  it("12. en inglés mantiene los tres estados y aria-live", () => {
    window.localStorage.setItem("doclenz.locale", "en");
    mocks.items = [1, 2, 3].map((index) => makeDocument(index, "boleta"));
    const view = renderLibrary();
    expect(counter()).toHaveTextContent("Showing 3 receipts");
    expect(counter()).toHaveAttribute("aria-live", "polite");

    mocks.items = [makeDocument(1, "boleta")];
    view.rerender(wrap(<LibraryView />));
    expect(counter()).toHaveTextContent("Showing 1 receipt");

    mocks.items = Array.from({ length: 25 }, (_value, index) =>
      makeDocument(index + 1, "boleta"),
    );
    view.rerender(wrap(<LibraryView />));
    expect(counter()).toHaveTextContent("Showing 10 of 25");
  });

  it("13. al borrar la única fila de la última página vuelve a la página válida", async () => {
    const user = userEvent.setup();
    mocks.items = Array.from({ length: 11 }, (_value, index) =>
      makeDocument(index + 1, "boleta"),
    );
    const view = renderLibrary();

    expect(counter()).toHaveTextContent("Mostrando 10 de 11");
    expect(screen.getAllByTestId("library-row-select")).toHaveLength(10);

    await user.click(screen.getByRole("button", { name: "Siguiente" }));
    expect(counter()).toHaveTextContent("Mostrando 1 de 11");
    expect(screen.getAllByTestId("library-row-select")).toHaveLength(1);

    await user.click(screen.getByRole("button", { name: "Eliminar comprobante" }));
    const dialog = screen.getByRole("alertdialog");
    await user.click(within(dialog).getByRole("button", { name: "Eliminar" }));
    await waitFor(() => expect(mocks.deleteDocument).toHaveBeenCalledTimes(1));

    // La invalidación de la consulta provoca un render con total = 10.
    view.rerender(wrap(<LibraryView />));

    await waitFor(() => expect(mocks.pages.at(-1)).toBe(1));
    await waitFor(() =>
      expect(screen.getAllByTestId("library-row-select")).toHaveLength(10),
    );
    expect(counter()).toHaveTextContent("Mostrando 10 comprobantes");
    expect(
      screen.queryByRole("navigation", { name: "Paginación de comprobantes" }),
    ).not.toBeInTheDocument();
  });
});
