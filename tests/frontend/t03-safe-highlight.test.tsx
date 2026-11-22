import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import {
  SafeHighlight,
  termsFromQuery,
} from "../../frontend/src/features/search/components/SafeHighlight";

describe("F04-T03 · CA-06/CA-07 — resaltado seguro", () => {
  it("resalta coincidencias con mark y renderiza contenido hostil como texto literal", () => {
    const hostile = '<script>alert("x")</script> onerror=1 &amp; Suiza Labs';
    const { container } = render(<SafeHighlight text={hostile} terms={["Suiza Labs"]} />);

    expect(container.querySelector("script")).toBeNull();
    expect(container.querySelector("[onerror]")).toBeNull();
    expect(container.innerHTML).not.toContain("<script");
    expect(container.textContent).toContain('<script>alert("x")</script>');
    expect(container.textContent).toContain("onerror=1");
    expect(container.textContent).toContain("&amp;");

    const marks = container.querySelectorAll("mark");
    expect(marks).toHaveLength(1);
    expect(marks[0].textContent).toBe("Suiza Labs");
  });

  it("trata caracteres especiales de regex y entidades como texto, sin HTML crudo", () => {
    const text = "a.b (x) &amp; Total [100] Suiza";
    const { container } = render(
      <SafeHighlight text={text} terms={["a.b", "(x)", "[100]"]} />,
    );

    expect(container.querySelectorAll("mark")).toHaveLength(3);
    expect(container.textContent).toBe(text);
    expect(container.innerHTML).not.toContain("script");
  });

  it("extrae términos y frases entre comillas de la consulta", () => {
    expect(termsFromQuery('factura "Suiza Labs" 2026')).toEqual([
      "Suiza Labs",
      "factura",
      "2026",
    ]);
  });
});
