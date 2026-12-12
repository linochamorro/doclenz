/**
 * IMP17-T02 · Designer — `CA-03` modal de carpeta ancho y `CA-04` visor sticky.
 *
 * RED → GREEN con datos 100 % sintéticos:
 * - el modal «Importar carpeta» usa `width: min(680px, 92vw)` en escritorio y
 *   compacta límites/resumen/progreso/botones, conservando picker y fallback;
 * - la columna izquierda del Visor es `position: sticky` solo en escritorio
 *   (≥768 px) con scroll interno y sin sticky en móvil.
 *
 * No usa rutas del host ni toca `temporary/`.
 */

import { readFileSync } from "node:fs";
import { join } from "node:path";

import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it } from "vitest";

import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { ImportFolderDialog } from "../../frontend/src/features/library/components/ImportFolderDialog";

function readStyles(): string {
  return readFileSync(join(process.cwd(), "src", "styles.css"), "utf8");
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

function ruleFor(css: string, selector: string): string {
  // Busca la regla en su propia línea para no capturar selectores compuestos
  // como `.import-folder-column .import-summary { ... }`.
  let start = css.indexOf(`\n${selector} {`);
  if (start === -1) {
    start = css.indexOf(`${selector} {`);
  } else {
    start += 1;
  }
  expect(start).toBeGreaterThanOrEqual(0);
  const end = css.indexOf("}", start);
  return css.slice(start, end + 1);
}

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
});

describe("IMP17-T02 · CA-03 · modal «Importar carpeta» más ancho y compacto", () => {
  it("1. declara width: min(760px, 94vw) sin el tope de 680 px (IMP18-T02)", () => {
    const css = readStyles();
    const rule = ruleFor(css, ".import-folder-dialog");

    expect(rule).toMatch(/width: min\(760px, 94vw\)/);
    expect(rule).toMatch(/max-width: calc\(100vw - 32px\)/);
    expect(rule).toMatch(/max-height: calc\(100vh - 32px\)/);
    expect(rule).toMatch(/overflow-y: auto/);
    expect(rule).not.toMatch(/max-width: 680px/);
    expect(rule).not.toMatch(/max-height: min\(90vh, 760px\)/);
  });

  it("2. compacta límites, resumen y acciones para caber sin scroll en escritorio", () => {
    const css = readStyles();

    expect(ruleFor(css, ".import-folder-dialog > p")).toMatch(/margin: 0 0 10px/);
    expect(ruleFor(css, ".import-limits")).toMatch(/margin: 0 0 12px/);
    expect(ruleFor(css, ".import-limits")).toMatch(/padding: 10px 12px/);
    expect(ruleFor(css, ".import-origin")).toMatch(/gap: 8px/);
    expect(ruleFor(css, ".import-folder-selection")).toMatch(/margin: 0 0 10px/);
    expect(ruleFor(css, ".import-summary")).toMatch(/grid-template-columns: repeat\(2, minmax\(0, 1fr\)\)/);
    expect(ruleFor(css, ".import-summary")).toMatch(/gap: 4px 16px/);
  });

  it("3. mantiene picker nativo, fallback y botones del flujo", () => {
    render(
      <I18nProvider>
        <ImportFolderDialog
          state={{ kind: "idle" }}
          onImport={() => {}}
          onClose={() => {}}
        />
      </I18nProvider>,
    );

    const dialog = screen.getByRole("dialog", { name: "Importar carpeta" });
    expect(dialog).toHaveClass("import-folder-dialog");
    expect(screen.getByTestId("import-folder-picker")).toHaveAttribute(
      "data-picker-source",
      "none",
    );
    expect(screen.getByTestId("import-folder-select")).toBeInTheDocument();
    expect(screen.getByTestId("import-folder-input")).toHaveAttribute("webkitdirectory");
    expect(screen.getByRole("button", { name: "Importar" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Cancelar" })).toBeInTheDocument();
  });
});

describe("IMP17-T02 · CA-04 · imagen del Visor fija en escritorio", () => {
  it("4. en ≥768 px la columna izquierda es sticky con scroll interno", () => {
    const desktop = mediaBlock(readStyles(), "@media (min-width: 768px) {", ".viewer-pages {");
    const start = desktop.indexOf(".viewer-pages {");
    expect(start).toBeGreaterThanOrEqual(0);
    const end = desktop.indexOf("}", start);
    const rule = desktop.slice(start, end + 1);

    expect(rule).toMatch(/position: sticky/);
    // 1 rem de aire + 64 px del topbar sticky (si no, tapa pestañas y zoom).
    expect(rule).toMatch(/top: calc\(64px \+ 1rem\)/);
    expect(rule).toMatch(/align-self: start/);
    expect(rule).toMatch(/max-height: calc\(100vh - 6rem\)/);
    expect(rule).toMatch(/display: flex/);
    expect(rule).toMatch(/overflow: hidden/);

    // El visor de imagen conserva su propio scroll interno dentro de la columna.
    expect(desktop).toMatch(
      /\.viewer-pages \.image-container,\s*\n\s*\.viewer-pages \.ocr-panel \{[^}]*overflow: auto/,
    );
  });

  it("5. en móvil (regla base) la columna no es sticky", () => {
    const css = readStyles();
    const base = ruleFor(css, ".viewer-pages");

    expect(base).not.toMatch(/position: sticky/);
    expect(base).not.toMatch(/max-height: calc\(100vh - 6rem\)/);
  });

  it("6. mantiene el zoom 50–300 y el arrastre del visor", () => {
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
