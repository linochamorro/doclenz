/**
 * IMP8-T01 · CA-02 — progreso individual vivo y sin texto duplicado.
 *
 * `DropZone` es la única fuente de la etiqueta de estado: una sola etiqueta
 * por fase (`role="status"`), `<progress>` con `aria-valuenow` real, nombre
 * saneado y animación visual durante el OCR (sin gradientes).
 */

import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { DropZone } from "../../frontend/src/features/library/components/DropZone";

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
});

function renderZone(progress: {
  percent: number;
  phase: "uploading" | "processing" | "completed";
  fileName: string;
}) {
  return render(
    <I18nProvider>
      <DropZone usedMb={0} quotaMb={512} progress={progress} onFile={vi.fn()} />
    </I18nProvider>,
  );
}

describe("IMP8-T01 · CA-02 · DropZone · fases y etiqueta única", () => {
  it("1. uploading: «Subiendo {nombre}: {percent} %» con barra 0..35", () => {
    renderZone({ percent: 18, phase: "uploading", fileName: "factura.pdf" });

    const progress = screen.getByRole("progressbar");
    expect(progress).toHaveAttribute("aria-valuenow", "18");
    expect(progress).toHaveAttribute("aria-valuemin", "0");
    expect(progress).toHaveAttribute("aria-valuemax", "100");
    expect(progress).toHaveAttribute("value", "18");
    expect(progress).toHaveAttribute("max", "100");

    // Una sola etiqueta viva por fase.
    const statuses = screen.getAllByRole("status");
    expect(statuses).toHaveLength(1);
    expect(statuses[0]).toHaveTextContent("Subiendo factura.pdf: 18 %");
    expect(statuses[0]).toHaveAttribute("aria-live", "polite");
    // `I01`: la barra tiene nombre accesible propio además del valor.
    expect(progress).toHaveAccessibleName("Progreso de subida");
  });

  it("2. processing: nombre saneado, porcentaje, una sola etiqueta y animación activa", () => {
    renderZone({
      percent: 43,
      phase: "processing",
      // Ruta relativa de ejemplo: solo se muestra el nombre del archivo.
      fileName: "carpeta/sintetica/factura.pdf",
    });

    const progress = screen.getByRole("progressbar");
    expect(progress).toHaveAttribute("aria-valuenow", "43");

    const statuses = screen.getAllByRole("status");
    expect(statuses).toHaveLength(1);
    expect(statuses[0]).toHaveTextContent(
      "Procesando OCR y extrayendo datos… 43 %: factura.pdf",
    );
    expect(statuses[0]).not.toHaveTextContent("carpeta/sintetica");

    const meter = progress.closest(".upload-progress");
    expect(meter).not.toBeNull();
    expect(meter).toHaveClass("upload-progress-processing");
  });

  it("2b. processing sin nombre usa la variante processingNoName", () => {
    renderZone({ percent: 57, phase: "processing", fileName: "" });

    const statuses = screen.getAllByRole("status");
    expect(statuses).toHaveLength(1);
    expect(statuses[0].textContent).toBe(
      "Procesando OCR y extrayendo datos… 57 %",
    );
  });

  it("3. completed: «Completado: {nombre} (100 %)» con el nombre saneado", () => {
    renderZone({
      percent: 100,
      phase: "completed",
      // Ruta relativa de ejemplo: solo se muestra el nombre del archivo.
      fileName: "carpeta/sintetica/factura.pdf",
    });

    const progress = screen.getByRole("progressbar");
    expect(progress).toHaveAttribute("aria-valuenow", "100");

    const statuses = screen.getAllByRole("status");
    expect(statuses).toHaveLength(1);
    expect(statuses[0]).toHaveTextContent("Completado: factura.pdf (100 %)");
    expect(statuses[0]).not.toHaveTextContent("ruta");
  });

  it("4. sin progreso no se pinta ni la barra ni la etiqueta de estado", () => {
    render(
      <I18nProvider>
        <DropZone usedMb={0} quotaMb={512} progress={null} onFile={vi.fn()} />
      </I18nProvider>,
    );

    expect(screen.queryByRole("progressbar")).toBeNull();
    expect(screen.queryByRole("status")).toBeNull();
  });
});
