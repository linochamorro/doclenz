import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { App } from "../../frontend/src/App";
import { en, es, type TranslationKey } from "../../frontend/src/shared/i18n/dictionaries";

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
  useHealthVersion: () => "1.0.1",
  usePickFolder: () => ({ mutateAsync: async () => ({ supported: false, cancelled: false, folder_path: null }), isPending: false }),
  useFolderPreview: () => ({ mutateAsync: async () => ({ folder_name: "", supported_count: 0, ignored_count: 0, files: [], issues: [] }), isPending: false }),
  useBulkUpdateReceipts: () => ({ mutateAsync: async () => ({ updated_ids: [], forbidden_ids: [], not_found_ids: [] }), isPending: false }),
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
  // `IMP8-T01` (`CA-01`): Inicio consume los flujos compartidos de Biblioteca.
  useUploadDocument: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useQuota: () => ({
    data: { used_mb: 0, quota_mb: 512, usage_ratio: 0, blocked: false },
    isPending: false,
    isError: false,
  }),
  useProfiles: () => ({ data: { items: [], total: 0 }, isPending: false, isError: false }),
  useImportFolder: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useImportBatchSequential: () => ({ mutateAsync: vi.fn(), isPending: false }),
}));

describe("i18n ES/EN del shell", () => {
  beforeEach(() => {
    window.localStorage.setItem("doclenz.locale", "es");
  });

  it("cambia el texto del shell de ES a EN en vivo desde el Footer", async () => {
    const user = userEvent.setup();
    render(<App />);

    expect(screen.getByRole("link", { name: /Biblioteca/ })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /Inicio/ })).toBeInTheDocument();
    expect(document.documentElement).toHaveAttribute("lang", "es");

    const footer = screen.getByRole("contentinfo", { name: /pie de página/i });
    await user.click(within(footer).getByRole("button", { name: "English" }));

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
