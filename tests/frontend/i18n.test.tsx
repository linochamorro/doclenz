import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it } from "vitest";

import { App } from "../../frontend/src/App";
import { en, es, type TranslationKey } from "../../frontend/src/shared/i18n/dictionaries";

describe("i18n ES/EN del shell", () => {
  beforeEach(() => {
    window.localStorage.setItem("doclenz.locale", "es");
  });

  it("cambia el texto del shell de ES a EN en vivo", async () => {
    const user = userEvent.setup();
    render(<App />);

    expect(screen.getByRole("link", { name: /Biblioteca/ })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /Inicio/ })).toBeInTheDocument();
    expect(document.documentElement).toHaveAttribute("lang", "es");

    await user.click(screen.getByRole("button", { name: "English" }));

    expect(screen.getByRole("link", { name: /Library/ })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /Home/ })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Biblioteca/ })).not.toBeInTheDocument();
    expect(document.documentElement).toHaveAttribute("lang", "en");
    expect(window.localStorage.getItem("doclenz.locale")).toBe("en");
  });

  it("los diccionarios tipados ES/EN tienen claves idénticas y valores no vacíos", () => {
    const spanishKeys = Object.keys(es).sort();
    const englishKeys = Object.keys(en).sort();

    expect(spanishKeys).toEqual(englishKeys);
    expect(spanishKeys.length).toBeGreaterThan(20);

    for (const key of spanishKeys) {
      const typedKey = key as TranslationKey;
      expect(es[typedKey].trim()).not.toBe("");
      expect(en[typedKey].trim()).not.toBe("");
    }

    expect(es["language.es"]).toBe("Español");
    expect(es["language.en"]).toBe("English");
  });

  it("no deja claves i18n sin resolver ni cadenas rotas en el DOM", () => {
    render(<App />);
    const text = document.body.textContent ?? "";

    expect(text).not.toMatch(/\b(?:nav|view|common|topbar|language|a11y|notice)\.[a-zA-Z]+\b/);
    expect(text).not.toContain("undefined");
    expect(text).toContain("DocLenz");
  });
});
