import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { MAX_UPLOAD_BYTES } from "../../frontend/src/shared/domain/quotas";
import { MemoryRouter } from "../../frontend/node_modules/react-router-dom";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

const mocks = vi.hoisted(() => ({
  docs: { items: [] as unknown[], total: 0, page: 1, page_size: 10 },
  pending: false,
  error: false,
  upload: vi.fn(),
}));

vi.mock("../../frontend/src/shared/api/hooks", () => ({
  usePickFolder: () => ({ mutateAsync: async () => ({ supported: false, cancelled: false, folder_path: null }), isPending: false }),
  useFolderPreview: () => ({ mutateAsync: async () => ({ folder_name: "", supported_count: 0, ignored_count: 0, files: [], issues: [] }), isPending: false }),
  useBulkUpdateReceipts: () => ({ mutateAsync: async () => ({ updated_ids: [], forbidden_ids: [], not_found_ids: [] }), isPending: false }),
  useDocuments: () => ({ data: mocks.docs, isPending: mocks.pending, isError: mocks.error }),
  useQuota: () => ({
    data: { used_mb: 0, quota_mb: 512, usage_ratio: 0, blocked: false },
    isPending: false,
    isError: false,
  }),
  useProfiles: () => ({ data: { items: [{ id: "p1", name: "General" }] } }),
  useUploadDocument: () => ({ mutateAsync: mocks.upload, isPending: false }),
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

vi.mock("../../frontend/src/features/auth/AuthProvider", () => ({
  useAuth: () => ({ user: { id: "u1", role: "admin" } }),
}));

import { LibraryView } from "../../frontend/src/features/library/LibraryView";
import { QuotaBar } from "../../frontend/src/features/library/components/QuotaBar";

function renderLibrary() {
  return render(
    <MemoryRouter>
      <I18nProvider>
        <LibraryView />
      </I18nProvider>
    </MemoryRouter>,
  );
}

describe("F04-T02 · biblioteca y subida", () => {
  beforeEach(() => {
    window.localStorage.setItem("doclenz.locale", "es");
    mocks.upload.mockReset();
    mocks.docs = { items: [], total: 0, page: 1, page_size: 10 };
    mocks.pending = false;
    mocks.error = false;
  });

  it("rechaza en cliente un archivo de más de 50 MB", () => {
    const { container } = renderLibrary();
    const file = new File(["x"], "grande.pdf", { type: "application/pdf" });
    Object.defineProperty(file, "size", { value: MAX_UPLOAD_BYTES + 1 });
    const input = container.querySelector('input[type="file"]');
    expect(input).not.toBeNull();
    fireEvent.change(input as HTMLInputElement, { target: { files: [file] } });

    expect(screen.getByRole("alert")).toHaveTextContent("El archivo supera el límite de 50 MB.");
    expect(mocks.upload).not.toHaveBeenCalled();
  });

  it("la barra de cuota alerta al 85 % y bloquea al 100 %", () => {
    const view = render(
      <I18nProvider>
        <QuotaBar usedMb={435.2} quotaMb={512} />
      </I18nProvider>,
    );
    expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "85");
    expect(screen.getByText(/has alcanzado el 85 % de la cuota/i)).toBeInTheDocument();

    view.rerender(
      <I18nProvider>
        <QuotaBar usedMb={512} quotaMb={512} />
      </I18nProvider>,
    );
    expect(screen.getByText(/cuota agotada/i)).toBeInTheDocument();
    expect(screen.getByRole("progressbar")).toHaveAttribute("data-level", "blocked");
  });

  it("muestra estados vacío, de carga y de error en la biblioteca", () => {
    mocks.pending = true;
    const first = renderLibrary();
    expect(screen.getByRole("status")).toHaveTextContent("Cargando…");
    first.unmount();

    mocks.pending = false;
    mocks.error = true;
    const second = renderLibrary();
    expect(screen.getByRole("alert")).toHaveTextContent("No se pudo completar la operación");
    second.unmount();

    mocks.error = false;
    renderLibrary();
    expect(screen.getByText(/todavía no hay documentos/i)).toBeInTheDocument();
  });
});
