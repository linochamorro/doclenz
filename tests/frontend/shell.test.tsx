import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it } from "vitest";

import { App } from "../../frontend/src/App";

describe("shell de navegación accesible", () => {
  beforeEach(() => {
    window.localStorage.setItem("doclenz.locale", "es");
  });

  it("ofrece un skip-link y un área principal con id main-content", () => {
    render(<App />);

    const skipLink = screen.getByRole("link", { name: /saltar al contenido/i });
    expect(skipLink).toHaveAttribute("href", "#main-content");
    expect(document.getElementById("main-content")).toBeInTheDocument();
    expect(document.getElementById("main-content")?.tagName.toLowerCase()).toBe("main");
  });

  it("el botón de menú expone aria-expanded y aria-controls y responde al teclado", async () => {
    const user = userEvent.setup();
    render(<App />);

    const menuButton = screen.getByRole("button", { name: /abrir menú/i });
    expect(menuButton).toHaveAttribute("aria-expanded", "false");
    expect(menuButton).toHaveAttribute("aria-controls", "app-sidebar");
    expect(document.getElementById("app-sidebar")).toBeInTheDocument();

    menuButton.focus();
    await user.keyboard("{Enter}");

    expect(menuButton).toHaveAttribute("aria-expanded", "true");
  });

  it("muestra las seis secciones de navegación con sus etiquetas i18n", () => {
    render(<App />);

    const navigation = screen.getByRole("navigation", { name: /navegación/i });
    const labels = Array.from(navigation.querySelectorAll("a")).map((link) => link.textContent?.trim());

    expect(labels).toEqual([
      "Inicio",
      "Biblioteca",
      "Búsqueda",
      "Perfiles",
      "Evals",
      "Configuración",
    ]);
  });
});
