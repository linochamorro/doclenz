/**
 * IMP12-T02 · Designer — CA-01 tokens y contraste verificables (RED → GREEN).
 *
 * Lee `frontend/src/styles.css` y comprueba, sin navegador, que:
 * - los tokens de control (`--color-control-border`, `-hover`) alcanzan
 *   contraste ≥ 3:1 contra la superficie en Claro y Oscuro;
 * - el anillo de foco (`--color-focus-ring`) es visible en ambos temas;
 * - los controles (`button-secondary`, inputs/select/textarea) usan esos
 *   tokens y declaran `:focus-visible` nítido;
 * - el bloque «Límites del lote» tiene fondo tintado, borde completo y acento
 *   lateral, con texto legible ≥ 4.5:1;
 * - no se introducen gradientes.
 *
 * La misma aritmética WCAG se reproduce en
 * `reports/implementation/IMP12/evidence/IMP12-T02-contrast.txt`.
 */

import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

const css = readFileSync(join(process.cwd(), "src", "styles.css"), "utf8");

function block(selector: string): string {
  const escaped = selector.replace(/[[\]"=]/g, (char) => `\\${char}`);
  const match = css.match(new RegExp(`${escaped}\\s*\\{([\\s\\S]*?)\\n\\}`));
  expect(match, `bloque ${selector} presente en styles.css`).not.toBeNull();
  return match![1];
}

function tokens(selector: string): Record<string, string> {
  const found: Record<string, string> = {};
  for (const match of block(selector).matchAll(/--([a-z0-9-]+):\s*(#[0-9a-fA-F]{3,8})\s*;/g)) {
    found[match[1]] = match[2];
  }
  return found;
}

function channel(value: number): number {
  const normalized = value / 255;
  return normalized <= 0.03928
    ? normalized / 12.92
    : ((normalized + 0.055) / 1.055) ** 2.4;
}

function luminance(hex: string): number {
  const clean = hex.replace("#", "");
  const full =
    clean.length === 3
      ? clean
          .split("")
          .map((char) => `${char}${char}`)
          .join("")
      : clean;
  const [r, g, b] = [0, 2, 4].map((offset) => channel(parseInt(full.slice(offset, offset + 2), 16)));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function ratio(foreground: string, background: string): number {
  const [lighter, darker] = [luminance(foreground), luminance(background)].sort((a, b) => b - a);
  return (lighter + 0.05) / (darker + 0.05);
}

const light = tokens(":root");
const dark = tokens('[data-theme="dark"]');

function rule(selectorStart: string, count = 1): string {
  const start = css.indexOf(selectorStart);
  expect(start, `regla ${selectorStart} presente`).toBeGreaterThanOrEqual(0);
  const end = css.indexOf("}", start);
  return css.slice(start, end === -1 ? undefined : end + 1);
}

describe("IMP12-T02 · CA-01 · tokens de control con contraste suficiente", () => {
  it("1. Claro: borde de control ≥ 3:1 y hover ≥ 4.5:1 sobre la superficie blanca", () => {
    expect(light["color-control-border"], "token claro").toBeDefined();
    expect(light["color-control-border-hover"], "token claro hover").toBeDefined();
    expect(ratio(light["color-control-border"], light["color-surface"])).toBeGreaterThanOrEqual(3);
    expect(ratio(light["color-control-border"], light["color-background"])).toBeGreaterThanOrEqual(3);
    expect(
      ratio(light["color-control-border-hover"], light["color-surface"]),
    ).toBeGreaterThanOrEqual(4.5);
  });

  it("2. Oscuro: borde de control ≥ 3:1 y hover ≥ 4.5:1 sobre la superficie", () => {
    expect(dark["color-control-border"], "token oscuro").toBeDefined();
    expect(dark["color-control-border-hover"], "token oscuro hover").toBeDefined();
    expect(ratio(dark["color-control-border"], dark["color-surface"])).toBeGreaterThanOrEqual(3);
    expect(ratio(dark["color-control-border"], dark["color-background"])).toBeGreaterThanOrEqual(3);
    expect(ratio(dark["color-control-border-hover"], dark["color-surface"])).toBeGreaterThanOrEqual(
      4.5,
    );
  });

  it("3. Anillo de foco visible (≥ 3:1) en ambos temas", () => {
    expect(light["color-focus-ring"], "anillo claro").toBeDefined();
    expect(dark["color-focus-ring"], "anillo oscuro").toBeDefined();
    expect(ratio(light["color-focus-ring"], light["color-surface"])).toBeGreaterThanOrEqual(3);
    expect(ratio(dark["color-focus-ring"], dark["color-surface"])).toBeGreaterThanOrEqual(3);
  });

  it("4. El tinte del bloque de límites mantiene texto secundario ≥ 4.5:1", () => {
    expect(light["color-tint"], "tinte claro").toBeDefined();
    expect(dark["color-tint"], "tinte oscuro").toBeDefined();
    expect(ratio(light["color-muted-foreground"], light["color-tint"])).toBeGreaterThanOrEqual(4.5);
    expect(ratio(dark["color-muted-foreground"], dark["color-tint"])).toBeGreaterThanOrEqual(4.5);
    expect(ratio(light["color-foreground"], light["color-tint"])).toBeGreaterThanOrEqual(4.5);
    expect(ratio(dark["color-foreground"], dark["color-tint"])).toBeGreaterThanOrEqual(4.5);
  });

  it("5. El borde decorativo previo ya no se usa como borde de control", () => {
    expect(light["color-control-border"]).not.toBe(light["color-border"]);
    expect(dark["color-control-border"]).not.toBe(dark["color-border"]);
  });
});

describe("IMP12-T02 · CA-01 · reglas CSS de controles y límites", () => {
  it("6. `button-secondary` usa el borde de control y declara hover/focus", () => {
    const button = rule(".button-secondary {");
    expect(button).toContain("border-color: var(--color-control-border)");
    const blockText = css.slice(css.indexOf(".button-secondary {"));
    expect(blockText).toMatch(
      /\.button-secondary:hover:not\(:disabled\)\s*\{[^}]*border-color:\s*var\(--color-control-border-hover\)/,
    );
  });

  it("7. inputs, selects y textareas usan borde de control y `:focus-visible`", () => {
    const field = rule(".field input,");
    expect(field).toContain("var(--color-control-border)");
    expect(css).toMatch(
      /\.field input:focus-visible,[\s\S]*?outline:\s*2px solid var\(--color-focus-ring\)/,
    );
    expect(rule(".items-table input {")).toContain("var(--color-control-border)");
  });

  it("8. el bloque de límites del lote tiene tinte, borde y acento lateral", () => {
    const limits = rule(".import-limits {");
    expect(limits).toContain("background: var(--color-tint)");
    expect(limits).toMatch(/border:\s*1px solid var\(--color-border-strong\)/);
    expect(limits).toMatch(/border-left:\s*4px solid var\(--color-accent\)/);
  });

  it("9. las acciones de regreso se remarcan con acento", () => {
    const back = rule(".button-back {");
    expect(back).toContain("var(--color-accent)");
  });

  it("10. no hay gradientes", () => {
    expect(css).not.toMatch(/linear-gradient|radial-gradient/i);
  });
});
