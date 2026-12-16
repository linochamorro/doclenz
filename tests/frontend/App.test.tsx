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
