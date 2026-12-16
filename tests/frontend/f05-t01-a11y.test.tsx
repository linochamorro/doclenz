/**
 * F05-T01 · CA-06 — A11y diferida de F04 (RED → GREEN → REFACTOR).
 *
 * Cubre el *focus trap* de TODOS los diálogos `aria-modal` del producto y la
 * inercia de la sidebar móvil cerrada. Sin muletas: se comprueba el orden real
 * de foco con teclado y el atributo `inert` del DOM.
 */

import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState, type ReactNode } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { App } from "../../frontend/src/App";
import { ImportFolderDialog } from "../../frontend/src/features/library/components/ImportFolderDialog";
import { SystemTab } from "../../frontend/src/features/settings/components/SystemTab";
import { DocumentView } from "../../frontend/src/features/viewer/DocumentView";
import { MemoryRouter } from "../../frontend/node_modules/react-router-dom";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import type {
  DocumentDetail,
  Profile,
  SystemSettings,
} from "../../frontend/src/shared/api/v1-planned-types";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

const documentDetail: DocumentDetail = {
  id: "doc-1",
  title: "Factura de prueba",
  profile_id: "p1",
  document_date: "2026-01-15",
  status: "ready",
  page_count: 1,
  uploaded_by: "u-admin",
  created_at: "2026-01-15T10:00:00Z",
  pages: [{ page_number: 1, text: "Párrafo uno.", image_url: null }],
  fields: [{ name: "total", value: "100", page: 1, confidence: 0.9 }],
};

const settings: SystemSettings = {
  storage_path: "data/documents",
  quota_mb: 1024,
  llm_enabled: false,
  llm_provider: null,
};

const profile: Profile = {
  id: "p1",
  name: "General",
  description: null,
  rules: [],
};

const mocks = vi.hoisted(() => ({
  role: "admin" as "admin" | "user" | null,
  removeDoc: vi.fn(),
  updateFields: vi.fn(),
  backup: vi.fn(),
  deleteProfile: vi.fn(),
  profiles: [] as Profile[],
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
  useDocument: () => ({ data: documentDetail, isPending: false, isError: false }),
  useUpdateDocumentFields: () => ({ mutateAsync: mocks.updateFields, isPending: false }),
  useDeleteDocument: () => ({ mutateAsync: mocks.removeDoc, isPending: false }),
  useUpdateReceipt: () => ({ mutateAsync: vi.fn(), isPending: false }),
  // `IMP8-T01` (`CA-01`): Inicio consume los flujos compartidos de Biblioteca.
  useUploadDocument: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useImportFolder: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useImportBatchSequential: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useSystemSettings: () => ({ data: settings, isPending: false, isError: false }),
  useQuota: () => ({
    data: { used_mb: 10, quota_mb: 1024, usage_ratio: 0.01, blocked: false },
    isPending: false,
    isError: false,
  }),
  useUpdateSystemSettings: () => ({ mutateAsync: vi.fn(), isPending: false }),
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
  useProfiles: () => ({
    data: { items: mocks.profiles },
    isPending: false,
    isError: false,
  }),
  useCreateProfile: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useUpdateProfile: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useDeleteProfile: () => ({ mutateAsync: mocks.deleteProfile, isPending: false }),
}));

vi.mock("../../frontend/src/features/auth/AuthProvider", () => ({
  AuthProvider: ({ children }: { children: ReactNode }) => children,
  useAuth: () => ({
    user: mocks.role ? { id: "u-admin", role: mocks.role } : null,
    isAuthenticated: mocks.role !== null,
    isLoading: false,
    login: vi.fn(),
    logout: vi.fn(),
  }),
}));

function wrap(node: ReactNode) {
  return (
    <QueryProvider>
      <MemoryRouter initialEntries={["/"]}>
        <I18nProvider>{node}</I18nProvider>
      </MemoryRouter>
    </QueryProvider>
  );
}

/** Simula el breakpoint móvil (`max-width: 767px`) sin depender del CSS. */
function mockViewport(mobile: boolean) {
  Object.defineProperty(window, "matchMedia", {
    configurable: true,
    writable: true,
    value: (query: string) => ({
      matches: mobile && query.includes("max-width"),
      media: query,
      onchange: null,
      addEventListener: () => undefined,
      removeEventListener: () => undefined,
      addListener: () => undefined,
      removeListener: () => undefined,
      dispatchEvent: () => false,
    }),
  });
}

function ImportHarness() {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button type="button" onClick={() => setOpen(true)}>
        Abrir importación
      </button>
      {open ? (
        <ImportFolderDialog
          profiles={[profile]}
          defaultProfileId="p1"
          state={{ kind: "idle" }}
          onImport={() => undefined}
          onClose={() => setOpen(false)}
        />
      ) : null}
    </>
  );
}

describe("F05-T01 · CA-06 · focus trap y sidebar inerte", () => {
  beforeEach(() => {
    window.localStorage.setItem("doclenz.locale", "es");
    mocks.role = "admin";
    mocks.profiles = [profile];
    mocks.removeDoc.mockReset();
    mocks.updateFields.mockReset();
    mocks.backup.mockReset();
    mocks.deleteProfile.mockReset();
    mockViewport(false);
  });

  it("1. el alertdialog de borrado atrapa Tab/Shift+Tab, cierra con Escape y devuelve el foco", async () => {
    const user = userEvent.setup();
    render(wrap(<DocumentView documentId="doc-1" />));

    const trigger = screen.getByRole("button", { name: "Eliminar" });
    trigger.focus();
    await user.click(trigger);

    const dialog = screen.getByRole("alertdialog");
    expect(dialog).toHaveAttribute("aria-modal", "true");
    expect(dialog).toHaveFocus();

    const [remove, cancel] = within(dialog).getAllByRole("button");
    await user.keyboard("{Tab}");
    expect(remove).toHaveFocus();
    await user.keyboard("{Tab}");
    expect(cancel).toHaveFocus();
    await user.keyboard("{Tab}");
    expect(remove).toHaveFocus();
    await user.keyboard("{Shift>}{Tab}{/Shift}");
    expect(cancel).toHaveFocus();

    await user.keyboard("{Escape}");
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    expect(trigger).toHaveFocus();
  });

  it("2. el diálogo de respaldo confina el foco y lo restaura al disparador", async () => {
    const user = userEvent.setup();
    render(wrap(<SystemTab />));

    const trigger = screen.getByRole("button", { name: "Crear respaldo" });
    trigger.focus();
    await user.click(trigger);

    const dialog = screen.getByRole("dialog");
    expect(dialog).toHaveAttribute("aria-modal", "true");
    const confirm = within(dialog).getByRole("button", { name: "Confirmar" });
    const cancel = within(dialog).getByRole("button", { name: "Cancelar" });
    expect(confirm).toHaveFocus();

    await user.keyboard("{Tab}");
    expect(cancel).toHaveFocus();
    await user.keyboard("{Tab}");
    expect(confirm).toHaveFocus();

    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(trigger).toHaveFocus();
  });

  it("3. el modal «Importar carpeta» devuelve el foco a quien lo abrió", async () => {
    const user = userEvent.setup();
    render(wrap(<ImportHarness />));

    const trigger = screen.getByRole("button", { name: "Abrir importación" });
    trigger.focus();
    await user.click(trigger);

    const dialog = screen.getByRole("dialog");
    expect(dialog).toHaveAttribute("aria-modal", "true");
    // IMP6-T02 (CA-02): el foco inicial pasa al selector nativo de carpetas.
    expect(screen.getByRole("button", { name: "Seleccionar carpeta" })).toHaveFocus();

    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(trigger).toHaveFocus();
  });

  it("4. la sidebar móvil cerrada es inerte y deja de serlo al abrirse; escritorio nunca inerte", async () => {
    const user = userEvent.setup();
    mockViewport(true);
    const mobile = render(<App />);
    expect(document.getElementById("app-sidebar")).toHaveAttribute("inert");

    await user.click(screen.getByRole("button", { name: /abrir menú/i }));
    expect(document.getElementById("app-sidebar")).not.toHaveAttribute("inert");
    mobile.unmount();

    mockViewport(false);
    render(<App />);
    expect(document.getElementById("app-sidebar")).not.toHaveAttribute("inert");
  });
});
