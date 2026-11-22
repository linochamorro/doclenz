import { readFileSync, readdirSync, statSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

const sourceRoot = join(process.cwd(), "src");
const forbidden = new RegExp(["linear", "radial"].map((kind) => `${kind}-gradient`).join("|"), "i");

function collectFiles(directory: string): string[] {
  return readdirSync(directory).flatMap((entry) => {
    const fullPath = join(directory, entry);
    if (statSync(fullPath).isDirectory()) {
      return collectFiles(fullPath);
    }
    return /\.(?:css|tsx)$/.test(entry) ? [fullPath] : [];
  });
}

describe("restricción visual de cero gradientes", () => {
  it("no usa gradientes en hojas de estilo ni componentes TSX", () => {
    const files = collectFiles(sourceRoot);
    expect(files.length).toBeGreaterThan(0);

    for (const file of files) {
      expect(readFileSync(file, "utf8")).not.toMatch(forbidden);
    }
  });
});
