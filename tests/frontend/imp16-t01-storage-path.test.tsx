/**
 * IMP16-T01 · Designer — `CA-03` «Ruta de almacenamiento» solo con «Cambiar».
 *
 * RED → GREEN con datos 100 % sintéticos:
 * - el campo `#settings-storage-path` es de solo lectura (no editable a mano);
 * - «Cambiar» abre el picker nativo (`usePickFolder`);
 * - `supported:false` muestra un aviso claro y no habilita la escritura;
 * - una carpeta distinta abre un diálogo con ruta actual/nueva y `Cancelar` /
 *   `Confirmar cambio`;
 * - confirmar guarda con `PATCH settings/system` conservando la cuota vigente
 *   y muestra confirmación; un error se explica sin perder el diálogo;
 * - respaldo y recuperación no cambian.
 *
 * No usa rutas reales del host ni toca `temporary/`.
 */

import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type { SystemSettings } from "../../frontend/src/shared/api/v1-planned-types";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { ThemeProvider } from "../../frontend/src/shared/theme/ThemeProvider";

const CURRENT_PATH = ["data", "documents"].join("/");
const NEW_PATH = ["data", "documents-2026"].join("/");

const settings: SystemSettings = {
  storage_path: CURRENT_PATH,
  quota_mb: 1024,
  llm_enabled: false,
  llm_provider: null,
};

const mocks = vi.hoisted(() => ({
  pickFolder: vi.fn(),
  pickPending: false,
  update: vi.fn(),
  updatePending: false,
  settingsData: undefined as SystemSettings | undefined,
}));

vi.mock(import("../../frontend/src/shared/api/hooks"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    useSystemSettings: () => ({ data: mocks.settingsData, isPending: false, isError: false }),
    useQuota: () => ({
      data: {
        used_bytes: 0,
        quota_bytes: 1024 * 1024 * 1024,
        used_mb: 0,
        quota_mb: 1024,
        usage_ratio: 0,
        alert_threshold: 0.85,
        blocked: false,
      },
      isPending: false,
      isError: false,
    }),
    useUpdateSystemSettings: () => ({
      mutateAsync: mocks.update,
      isPending: mocks.updatePending,
    }),
    usePickFolder: () => ({ mutateAsync: mocks.pickFolder, isPending: mocks.pickPending }),
    useBackup: () => ({ mutateAsync: vi.fn(), isPending: false }),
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

vi.mock(import("../../frontend/src/shared/api/client"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/client")>();
  return { ...actual, request: vi.fn() };
});

vi.mock(import("../../frontend/src/features/auth/AuthProvider"), async (importOriginal) => {
  const actual = await importOriginal<
    typeof import("../../frontend/src/features/auth/AuthProvider")
  >();
  return {
    ...actual,
    useAuth: () => ({
      user: { id: "u-admin", role: "admin" },
      isAuthenticated: true,
      isLoading: false,
      login: vi.fn(),
      logout: vi.fn(),
    }),
  };
});

import { SystemTab } from "../../frontend/src/features/settings/components/SystemTab";

function withProviders(node: ReactNode) {
  return (
    <I18nProvider>
      <ThemeProvider>{node}</ThemeProvider>
    </I18nProvider>
  );
}

function renderSystem() {
  return render(withProviders(<SystemTab />));
}

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
  mocks.settingsData = settings;
  mocks.pickFolder.mockReset();
  mocks.pickFolder.mockResolvedValue({ supported: true, cancelled: true, folder_path: null });
  mocks.pickPending = false;
  mocks.update.mockReset();
  mocks.update.mockResolvedValue({ ...settings, storage_path: NEW_PATH });
  mocks.updatePending = false;
});

describe("IMP16-T01 · CA-03 · ruta de almacenamiento", () => {
  it("1. el campo es de solo lectura y ofrece «Cambiar» al costado", () => {
    renderSystem();

    const field = screen.getByLabelText("Ruta de almacenamiento") as HTMLInputElement;
    expect(field).toHaveValue(CURRENT_PATH);
    expect(field).toHaveAttribute("readonly");
    expect(field).toHaveAttribute("aria-readonly", "true");
    expect(field).toHaveClass("input-readonly");
    expect(screen.getByRole("button", { name: "Cambiar" })).toBeEnabled();
  });

  it("2. escribir sobre el campo no altera la ruta configurada", async () => {
    renderSystem();

    const field = screen.getByLabelText("Ruta de almacenamiento") as HTMLInputElement;
    fireEvent.change(field, { target: { value: `${CURRENT_PATH}-mano` } });
    expect(field).toHaveValue(CURRENT_PATH);
  });

  it("3. `supported:false` avisa del entorno headless sin habilitar escritura", async () => {
    const user = userEvent.setup();
    mocks.pickFolder.mockResolvedValue({ supported: false, cancelled: false, folder_path: null });
    renderSystem();

    await user.click(screen.getByRole("button", { name: "Cambiar" }));

    expect(await screen.findByTestId("settings-storage-unsupported")).toHaveTextContent(
      "El selector nativo de carpetas requiere un entorno gráfico local. En modo headless la ruta no puede cambiarse desde aquí.",
    );
    const field = screen.getByLabelText("Ruta de almacenamiento") as HTMLInputElement;
    expect(field).toHaveAttribute("readonly");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(mocks.update).not.toHaveBeenCalled();
  });

  it("4. elegir la misma carpeta no abre confirmación ni guarda", async () => {
    const user = userEvent.setup();
    mocks.pickFolder.mockResolvedValue({
      supported: true,
      cancelled: false,
      folder_path: `${CURRENT_PATH}/`,
    });
    renderSystem();

    await user.click(screen.getByRole("button", { name: "Cambiar" }));

    expect(await screen.findByTestId("settings-storage-same")).toHaveTextContent(
      "La carpeta elegida es la misma que la ruta actual.",
    );
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(mocks.update).not.toHaveBeenCalled();
  });

  it("5. una carpeta distinta pide confirmación con la ruta actual y la nueva", async () => {
    const user = userEvent.setup();
    mocks.pickFolder.mockResolvedValue({
      supported: true,
      cancelled: false,
      folder_path: NEW_PATH,
    });
    renderSystem();

    await user.click(screen.getByRole("button", { name: "Cambiar" }));

    const dialog = await screen.findByRole("dialog", { name: "Cambiar la ruta de almacenamiento" });
    expect(within(dialog).getByText(CURRENT_PATH)).toBeInTheDocument();
    expect(within(dialog).getByText(NEW_PATH)).toBeInTheDocument();
    expect(within(dialog).getByRole("button", { name: "Cancelar" })).toBeInTheDocument();
    expect(within(dialog).getByRole("button", { name: "Confirmar cambio" })).toBeInTheDocument();
    expect(mocks.update).not.toHaveBeenCalled();

    await user.click(within(dialog).getByRole("button", { name: "Cancelar" }));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(mocks.update).not.toHaveBeenCalled();
    expect(screen.getByLabelText("Ruta de almacenamiento")).toHaveValue(CURRENT_PATH);

    // El diálogo atrapa el foco y Escape también cancela sin guardar.
    await user.click(screen.getByRole("button", { name: "Cambiar" }));
    const reopened = await screen.findByRole("dialog", {
      name: "Cambiar la ruta de almacenamiento",
    });
    expect(reopened.contains(document.activeElement)).toBe(true);
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(mocks.update).not.toHaveBeenCalled();
  });

  it("6. confirmar guarda con la cuota vigente y muestra la confirmación", async () => {
    const user = userEvent.setup();
    mocks.pickFolder.mockResolvedValue({
      supported: true,
      cancelled: false,
      folder_path: NEW_PATH,
    });
    renderSystem();

    await user.clear(screen.getByRole("spinbutton", { name: "Cuota (MB)" }));
    await user.type(screen.getByRole("spinbutton", { name: "Cuota (MB)" }), "2048");
    await user.click(screen.getByRole("button", { name: "Cambiar" }));
    const dialog = await screen.findByRole("dialog", { name: "Cambiar la ruta de almacenamiento" });
    await user.click(within(dialog).getByRole("button", { name: "Confirmar cambio" }));

    await waitFor(() => expect(mocks.update).toHaveBeenCalledTimes(1));
    expect(mocks.update).toHaveBeenCalledWith({
      storage_path: NEW_PATH,
      quota_mb: 2048,
    });
    expect(await screen.findByTestId("settings-storage-saved")).toHaveTextContent(
      "Ruta de almacenamiento actualizada.",
    );
    expect(screen.queryByRole("dialog")).toBeNull();
    // Respaldo y recuperación siguen presentes.
    expect(screen.getByRole("heading", { name: "Respaldo" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Recuperación" })).toBeInTheDocument();
  });

  it("7. si guardar falla, explica el error y conserva el diálogo para reintentar", async () => {
    const user = userEvent.setup();
    mocks.pickFolder.mockResolvedValue({
      supported: true,
      cancelled: false,
      folder_path: NEW_PATH,
    });
    mocks.update.mockRejectedValue(new Error("permission"));
    renderSystem();

    await user.click(screen.getByRole("button", { name: "Cambiar" }));
    const dialog = await screen.findByRole("dialog", { name: "Cambiar la ruta de almacenamiento" });
    await user.click(within(dialog).getByRole("button", { name: "Confirmar cambio" }));

    expect(await within(dialog).findByRole("alert")).toHaveTextContent(
      "No se pudo cambiar la ruta de almacenamiento. Verifica que exista, tenga permisos y espacio libre.",
    );
    expect(screen.getByRole("dialog", { name: "Cambiar la ruta de almacenamiento" })).toBeInTheDocument();
    expect(screen.getByLabelText("Ruta de almacenamiento")).toHaveValue(CURRENT_PATH);
  });

  it("8. paridad EN de «Change» y «Confirm change»", async () => {
    const user = userEvent.setup();
    window.localStorage.setItem("doclenz.locale", "en");
    mocks.pickFolder.mockResolvedValue({
      supported: true,
      cancelled: false,
      folder_path: NEW_PATH,
    });
    renderSystem();

    await user.click(screen.getByRole("button", { name: "Change" }));
    const dialog = await screen.findByRole("dialog", { name: "Change the storage path" });
    expect(within(dialog).getByRole("button", { name: "Confirm change" })).toBeInTheDocument();
    expect(within(dialog).getByText(CURRENT_PATH)).toBeInTheDocument();
    expect(within(dialog).getByText(NEW_PATH)).toBeInTheDocument();
  });
});
