import { render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { App } from "../../frontend/src/App";

vi.mock("../../frontend/src/features/auth/AuthProvider", () => ({
  AuthProvider: ({ children }: { children: ReactNode }) => children,
  useAuth: () => ({
    user: {
      id: "u-1",
      username: "luis",
      display_name: "Luis Usuario",
      role: "user",
      email: null,
      is_active: true,
      preferred_language: "es",
      preferred_theme: "light",
    },
    isAuthenticated: true,
    isLoading: false,
    login: vi.fn(),
    logout: vi.fn(),
  }),
}));

vi.mock("../../frontend/src/shared/api/hooks", () => ({
  useReceiptsSummary: () => ({
    data: {
      total_count: 0,
      boleta_count: 0,
      factura_count: 0,
      totals_by_currency: [],
      recent: [],
    },
    isPending: false,
    isError: false,
  }),
}));

describe("App", () => {
  beforeEach(() => {
    window.localStorage.setItem("doclenz.locale", "es");
  });

  it("monta el shell con la marca DocLenz y el proveedor de consultas", () => {
    render(<App />);

    expect(screen.getByText("DocLenz")).toBeInTheDocument();
    expect(screen.getByRole("navigation", { name: /navegación/i })).toBeInTheDocument();
    expect(screen.getByRole("contentinfo", { name: /pie de página/i })).toBeInTheDocument();
  });
});
