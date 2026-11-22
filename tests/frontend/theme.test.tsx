import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { App } from "../../frontend/src/App";

describe("tema claro y oscuro", () => {
  beforeEach(() => {
    window.localStorage.setItem("doclenz.locale", "es");
  });

  it("aplica data-theme en html al alternar de light a dark y persiste", async () => {
    const user = userEvent.setup();
    window.localStorage.setItem("doclenz.theme", "light");
    render(<App />);

    expect(document.documentElement).toHaveAttribute("data-theme", "light");
    const toggle = screen.getByRole("switch", { name: /tema oscuro/i });
    expect(toggle).toHaveAttribute("aria-checked", "false");

    await user.click(toggle);

    expect(document.documentElement).toHaveAttribute("data-theme", "dark");
    expect(toggle).toHaveAttribute("aria-checked", "true");
    expect(window.localStorage.getItem("doclenz.theme")).toBe("dark");
  });

  it("respeta prefers-color-scheme si no hay preferencia guardada", () => {
    Object.defineProperty(window, "matchMedia", {
      configurable: true,
      value: (query: string) => ({
        matches: query.includes("dark"),
        media: query,
        onchange: null,
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
        addListener: vi.fn(),
        removeListener: vi.fn(),
        dispatchEvent: vi.fn(),
      }),
    });

    render(<App />);

    expect(document.documentElement).toHaveAttribute("data-theme", "dark");
  });
});
