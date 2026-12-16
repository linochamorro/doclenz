/**
 * F04-T03 · CA-06 — Perfiles (retirados en IMP5-T03 · `B07`).
 *
 * La administración libre de «Perfiles» salió del producto: el catálogo fijo
 * boleta/factura lo gestiona el backend. Se conserva la guardia de regresión
 * de la ruta legacy y del selector duplicado.
 */

import { render, screen, within } from "@testing-library/react";
import type { ReactNode } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { App } from "../../frontend/src/App";
import { SearchFilters, emptyFilters } from "../../frontend/src/features/search/components/SearchFilters";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

vi.mock("../../frontend/src/features/auth/AuthProvider", () => ({
  AuthProvider: ({ children }: { children: ReactNode }) => children,
  useAuth: () => ({
    user: {
      id: "u-admin",
      username: "ana",
      display_name: "Ana Admin",
      role: "admin",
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
  useDocuments: () => ({
    data: { items: [], total: 0, page: 1, page_size: 10 },
    isPending: false,
    isError: false,
  }),
  useQuota: () => ({
    data: { used_mb: 0, quota_mb: 512, usage_ratio: 0, blocked: false },
    isPending: false,
    isError: false,
  }),
  useProfiles: () => ({
    data: { items: [{ id: "factura", name: "Factura" }], total: 1 },
    isPending: false,
    isError: false,
  }),
  useUploadDocument: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useImportFolder: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useImportBatch: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useImportBatchSequential: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useExportReceiptsXlsx: () => ({
    mutateAsync: vi.fn(),
    isPending: false,
    isError: false,
    error: null,
  }),
}));

describe("F04-T03 · CA-06 — Perfiles retirados del producto", () => {
  beforeEach(() => {
    window.localStorage.setItem("doclenz.locale", "es");
  });

  it("no ofrece «Perfiles» en el menú y /profiles redirige a la Biblioteca", () => {
    window.history.pushState({}, "", "/profiles");
    render(<App />);

    expect(screen.getByRole("heading", { name: "Biblioteca" })).toBeInTheDocument();
    const navigation = screen.getByRole("navigation", { name: /navegación/i });
    expect(within(navigation).queryByText("Perfiles")).not.toBeInTheDocument();
  });

  it("los filtros de búsqueda no ofrecen el selector legacy de perfil", () => {
    render(
      <I18nProvider>
        <SearchFilters
          query=""
          filters={emptyFilters()}
          onQueryChange={() => undefined}
          onFiltersChange={() => undefined}
          onSubmit={() => undefined}
        />
      </I18nProvider>,
    );

    expect(screen.getByRole("combobox", { name: "Tipo de comprobante" })).toBeInTheDocument();
    expect(screen.queryByRole("combobox", { name: "Perfil" })).not.toBeInTheDocument();
  });
});
