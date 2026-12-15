/**
 * IMP5-T03 · Ajuste final (`B08` + contrato de respaldo).
 *
 * - `B08`: la paginación de Biblioteca expone un `aria-label` propio
 *   («Paginación de comprobantes» / «Receipt pagination»), no «Comprobante».
 * - Contrato: `BackupResponse` de `v1-planned-types` es el schema real y
 *   `SystemTab` renderiza `backup_id`/`integrity_verified` sin cast local.
 *
 * Datos 100 % sintéticos; solo se mockean los hooks de API y la sesión.
 */

import { readFileSync } from "node:fs";
import { join } from "node:path";
import type { ReactNode } from "react";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "../../frontend/node_modules/react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type {
  BackupResponse,
  SystemSettings,
} from "../../frontend/src/shared/api/v1-planned-types";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

const settings: SystemSettings = {
  storage_path: "data/documents",
  quota_mb: 1024,
  llm_enabled: false,
  llm_provider: null,
};

const backupResult = {
  backup_id: "bkp-9",
  artifact_name: "doclenz-backup-bkp-9.zip",
  size_bytes: 4096,
  sha256: "0123456789abcdef0123456789abcdef",
  objects_checked: 12,
  integrity_verified: true,
  retained: true,
} satisfies BackupResponse;

const documents = Array.from({ length: 10 }, (_value, index) => ({
  id: `doc-${index + 1}`,
  title: `doc-${index + 1}.pdf`,
  profile_id: "boleta",
  document_date: "2026-11-10",
  status: "done",
  page_count: 1,
  uploaded_by: "u1",
  created_at: "2026-11-10T10:00:00Z",
  receipt: {
    id: `receipt-${index + 1}`,
    receipt_type: "boleta",
    receipt_number: `B001-0000000${index + 1}`,
    issuer_name: "Emisor Sintético",
    issue_date: "2026-11-10",
    total_amount: "25.90",
    currency: "PEN",
    validation_warnings_json: [],
  },
}));

const mocks = vi.hoisted(() => ({
  docs: { items: [] as unknown[], total: 0, page: 1, page_size: 10 },
  settings: undefined as SystemSettings | undefined,
  backup: vi.fn(),
  updateSettings: vi.fn(),
}));

vi.mock("../../frontend/src/shared/api/hooks", async (importOriginal) => {
  const actual =
    await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    usePickFolder: () => ({ mutateAsync: async () => ({ supported: false, cancelled: false, folder_path: null }), isPending: false }),
    useFolderPreview: () => ({ mutateAsync: async () => ({ folder_name: "", supported_count: 0, ignored_count: 0, files: [], issues: [] }), isPending: false }),
    useBulkUpdateReceipts: () => ({ mutateAsync: async () => ({ updated_ids: [], forbidden_ids: [], not_found_ids: [] }), isPending: false }),
    useDocuments: () => ({
      data: mocks.docs,
      isPending: false,
      isError: false,
    }),
    useQuota: () => ({
      data: { used_mb: 0, quota_mb: 512, usage_ratio: 0, blocked: false },
      isPending: false,
      isError: false,
    }),
    useProfiles: () => ({
      data: { items: [{ id: "boleta", name: "Boleta" }], total: 1 },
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
    useDeleteDocument: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useSystemSettings: () => ({
      data: mocks.settings,
      isPending: false,
      isError: false,
    }),
    useUpdateSystemSettings: () => ({
      mutateAsync: mocks.updateSettings,
      isPending: false,
    }),
    useBackup: () => ({ mutateAsync: mocks.backup, isPending: false }),
    useBackups: () => ({
      data: { backups: [] },
      isPending: false,
      isError: false,
      refetch: vi.fn(),
    }),
    useDownloadBackup: () => ({ mutateAsync: vi.fn(), isPending: false, variables: undefined }),
    useRestoreBackup: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useDeleteBackup: () => ({ mutateAsync: vi.fn(), isPending: false, variables: undefined }),
    useUpdateStatus: () => ({
      data: { current_version: "1.0.0", update_supported: true, last_update_status: null },
      isPending: false,
      isError: false,
      refetch: vi.fn(),
    }),
    useInspectUpdate: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useApplyUpdate: () => ({ mutateAsync: vi.fn(), isPending: false }),
  };
});

vi.mock("../../frontend/src/features/auth/AuthProvider", () => ({
  useAuth: () => ({ user: { id: "u1", role: "admin" } }),
}));

import { LibraryView } from "../../frontend/src/features/library/LibraryView";
import { SystemTab } from "../../frontend/src/features/settings/components/SystemTab";

function wrap(node: ReactNode) {
  return (
    <MemoryRouter>
      <I18nProvider>{node}</I18nProvider>
    </MemoryRouter>
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  window.localStorage.setItem("doclenz.locale", "es");
  mocks.docs = { items: documents, total: 25, page: 1, page_size: 10 };
  mocks.settings = settings;
  mocks.backup.mockResolvedValue(backupResult);
});

describe("IMP5-T03 · B08 · paginación accesible de Biblioteca", () => {
  it("1. usa «Paginación de comprobantes» y no «Comprobante» (ES)", () => {
    const view = render(wrap(<LibraryView />));
    expect(
      screen.getByRole("navigation", { name: "Paginación de comprobantes" }),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("navigation", { name: "Comprobante" }),
    ).not.toBeInTheDocument();
    view.unmount();
  });

  it("2. mantiene la etiqueta en inglés", () => {
    window.localStorage.setItem("doclenz.locale", "en");
    render(wrap(<LibraryView />));
    expect(
      screen.getByRole("navigation", { name: "Receipt pagination" }),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("navigation", { name: "Receipt" }),
    ).not.toBeInTheDocument();
  });
});

describe("IMP5-T03 · contrato de respaldo (`BackupResponse`)", () => {
  it("3. SystemTab renderiza backup_id e integridad desde el tipo real", async () => {
    const user = userEvent.setup();
    expect(backupResult.backup_id).toBe("bkp-9");
    expect(backupResult.integrity_verified).toBe(true);

    render(wrap(<SystemTab />));
    await user.click(screen.getByRole("button", { name: "Crear respaldo" }));
    await user.click(screen.getByRole("button", { name: "Confirmar" }));

    await waitFor(() => expect(mocks.backup).toHaveBeenCalledWith({}));
    expect(await screen.findByText(/bkp-9/)).toBeInTheDocument();
    expect(screen.getByText(/Integridad verificada: Sí/)).toBeInTheDocument();
    expect(screen.queryByText(/undefined/)).not.toBeInTheDocument();
  });

  it("4. SystemTab usa el tipo compartido y ya no tiene el cast local", () => {
    const source = readFileSync(
      join(process.cwd(), "src", "features", "settings", "components", "SystemTab.tsx"),
      "utf8",
    );
    expect(source).toMatch(/BackupResponse/);
    expect(source).not.toMatch(/as unknown as/);
    expect(source).not.toMatch(/components\["schemas"\]\["BackupResponse"\]/);
  });
});
