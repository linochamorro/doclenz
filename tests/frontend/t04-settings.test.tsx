import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { endpoints } from "../../frontend/src/shared/api/endpoints";
import type { components } from "../../frontend/src/shared/api/schema";
import type { SystemSettings } from "../../frontend/src/shared/api/v1-planned-types";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { en, es } from "../../frontend/src/shared/i18n/dictionaries";
import { ThemeProvider } from "../../frontend/src/shared/theme/ThemeProvider";

const settings: SystemSettings = {
  storage_path: "data/documents",
  quota_mb: 1024,
  llm_enabled: false,
  llm_provider: null,
};

/** IMP5-T03 (`M03`): el contrato real devuelve `backup_id` e integridad. */
const backupResult: components["schemas"]["BackupResponse"] = {
  backup_id: "bkp-1",
  artifact_name: "doclenz-backup-bkp-1.zip",
  size_bytes: 2048,
  sha256: "0123456789abcdef0123456789abcdef",
  objects_checked: 8,
  integrity_verified: true,
  retained: true,
};

const mocks = vi.hoisted(() => ({
  settings: undefined as SystemSettings | undefined,
  listPending: false,
  listError: false,
  update: vi.fn(),
  updatePending: false,
  backup: vi.fn(),
  backupPending: false,
  request: vi.fn(),
  authUser: null as { id: string; role: string } | null,
  usedMb: 0,
  quotaCalls: 0,
}));

vi.mock("../../frontend/src/shared/api/hooks", () => ({
  useSystemSettings: () => ({ data: mocks.settings, isPending: mocks.listPending, isError: mocks.listError }),
  useQuota: () => {
    mocks.quotaCalls += 1;
    return {
      data: {
        used_bytes: mocks.usedMb * 1024 * 1024,
        quota_bytes: 1024 * 1024 * 1024,
        used_mb: mocks.usedMb,
        quota_mb: 1024,
        usage_ratio: mocks.usedMb / 1024,
        alert_threshold: 0.85,
        blocked: mocks.usedMb >= 1024,
      },
      isPending: false,
      isError: false,
    };
  },
  useUpdateSystemSettings: () => ({ mutateAsync: mocks.update, isPending: mocks.updatePending }),
  usePickFolder: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useBackup: () => ({ mutateAsync: mocks.backup, isPending: mocks.backupPending }),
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
}));

vi.mock("../../frontend/src/shared/api/client", () => ({
  request: mocks.request,
}));

vi.mock("../../frontend/src/features/auth/AuthProvider", () => ({
  useAuth: () => ({
    user: mocks.authUser,
    isAuthenticated: mocks.authUser !== null,
    isLoading: false,
    login: vi.fn(),
    logout: vi.fn(),
    updateUser: vi.fn(),
  }),
}));

import { SettingsView } from "../../frontend/src/features/settings/SettingsView";
import { PersonalTab } from "../../frontend/src/features/settings/components/PersonalTab";
import {
  SystemTab,
  quotaStatus,
  validateQuotaInput,
} from "../../frontend/src/features/settings/components/SystemTab";

function withProviders(node: ReactNode) {
  return (
    <I18nProvider>
      <ThemeProvider>{node}</ThemeProvider>
    </I18nProvider>
  );
}

function renderSettings() {
  return render(withProviders(<SettingsView />));
}

function renderSystem(usedMb = 0) {
  mocks.usedMb = usedMb;
  return render(withProviders(<SystemTab />));
}

describe("F04-T04 · CA-08 — configuración Personal vs Sistema", () => {
  beforeEach(() => {
    window.localStorage.setItem("doclenz.locale", "es");
    mocks.settings = settings;
    mocks.listPending = false;
    mocks.listError = false;
    mocks.update.mockReset();
    mocks.updatePending = false;
    mocks.backup.mockReset();
    mocks.backup.mockResolvedValue(backupResult);
    mocks.backupPending = false;
    mocks.request.mockReset();
    mocks.request.mockResolvedValue(undefined);
    mocks.authUser = { id: "u-admin", role: "admin" };
    mocks.usedMb = 0;
    mocks.quotaCalls = 0;
  });

  it("ofrece pestañas accesibles con navegación por flechas para el admin", async () => {
    const user = userEvent.setup();
    renderSettings();

    expect(screen.getByRole("tablist", { name: "Secciones de configuración" })).toBeInTheDocument();
    const personal = screen.getByRole("tab", { name: "Personal" });
    const system = screen.getByRole("tab", { name: "Sistema" });
    expect(personal).toHaveAttribute("aria-selected", "true");
    expect(system).toHaveAttribute("aria-selected", "false");

    personal.focus();
    await user.keyboard("{ArrowRight}");
    expect(system).toHaveAttribute("aria-selected", "true");
    expect(system).toHaveFocus();

    await user.keyboard("{ArrowLeft}");
    expect(personal).toHaveAttribute("aria-selected", "true");
    expect(personal).toHaveFocus();
  });

  it("oculta la pestaña Sistema al usuario y muestra aviso", () => {
    mocks.authUser = { id: "u-user", role: "user" };
    renderSettings();

    expect(screen.getByRole("tab", { name: "Personal" })).toBeInTheDocument();
    expect(screen.queryByRole("tab", { name: "Sistema" })).not.toBeInTheDocument();
    expect(
      screen.getByText("Solo el administrador puede administrar el sistema."),
    ).toBeInTheDocument();
  });

  it("valida la cuota mínima de 512 MB antes de guardar", async () => {
    expect(validateQuotaInput("100")).toBe("settings.system.quota.min");
    expect(validateQuotaInput("512")).toBeNull();

    const user = userEvent.setup();
    renderSystem();

    await user.clear(screen.getByRole("spinbutton", { name: "Cuota (MB)" }));
    await user.type(screen.getByRole("spinbutton", { name: "Cuota (MB)" }), "100");
    await user.click(screen.getByRole("button", { name: "Guardar cambios" }));

    expect(screen.getByText("La cuota mínima es de 512 MB.")).toBeInTheDocument();
    expect(mocks.update).not.toHaveBeenCalled();
  });

  it("calcula alerta al 85 % y bloqueo al 100 % de la cuota", () => {
    expect(quotaStatus(1024, 800)).toMatchObject({ alert: false, blocked: false });
    expect(quotaStatus(1024, 900)).toMatchObject({ alert: true, blocked: false });
    expect(quotaStatus(1024, 1024)).toMatchObject({ blocked: true });

    const alertRender = renderSystem(900);
    expect(screen.getByText("Alerta: has alcanzado el 85 % de la cuota.")).toBeInTheDocument();
    expect(screen.getByText("Se reservan 2 GB libres en el volumen de destino.")).toBeInTheDocument();
    alertRender.unmount();

    renderSystem(1100);
    expect(screen.getByText("Cuota agotada: la subida está deshabilitada.")).toBeInTheDocument();
  });

  it("cambia idioma, tema y contraseña personal con validación", async () => {
    const user = userEvent.setup();
    render(withProviders(<PersonalTab />));

    await user.selectOptions(screen.getByRole("combobox", { name: "Idioma" }), "en");
    expect(document.documentElement.lang).toBe("en");
    expect(screen.getByRole("combobox", { name: "Appearance" })).toBeInTheDocument();

    await user.selectOptions(screen.getByRole("combobox", { name: "Appearance" }), "dark");
    expect(document.documentElement).toHaveAttribute("data-theme", "dark");

    await user.click(screen.getByRole("button", { name: "Change password" }));
    expect(screen.getByText("Enter the current and new password.")).toBeInTheDocument();
    expect(mocks.request).not.toHaveBeenCalled();

    await user.type(screen.getByLabelText("Current password"), "oldpass");
    await user.type(screen.getByLabelText("New password"), "abc123");
    await user.click(screen.getByRole("button", { name: "Change password" }));
    expect(screen.getByText("The new password must be at least 12 characters long.")).toBeInTheDocument();
    expect(mocks.request).not.toHaveBeenCalled();

    await user.clear(screen.getByLabelText("New password"));
    await user.type(screen.getByLabelText("New password"), "newpassword12");
    await user.click(screen.getByRole("button", { name: "Change password" }));

    await waitFor(() => expect(mocks.request).toHaveBeenCalledTimes(1));
    expect(mocks.request).toHaveBeenCalledWith(
      "PATCH",
      endpoints.preferences(),
      { current_password: "oldpass", new_password: "newpassword12" },
    );
    expect(screen.getByText("Password updated.")).toBeInTheDocument();
  });

  it("pide confirmación antes de crear un respaldo y muestra el resultado", async () => {
    const user = userEvent.setup();
    renderSystem();

    await user.click(screen.getByRole("button", { name: "Crear respaldo" }));
    const dialog = screen.getByRole("dialog");
    expect(dialog).toHaveAttribute("aria-modal", "true");
    expect(mocks.backup).not.toHaveBeenCalled();

    await user.click(screen.getByRole("button", { name: "Cancelar" }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(mocks.backup).not.toHaveBeenCalled();

    await user.click(screen.getByRole("button", { name: "Crear respaldo" }));
    await user.click(screen.getByRole("button", { name: "Confirmar" }));
    await waitFor(() => expect(mocks.backup).toHaveBeenCalledTimes(1));
    expect(mocks.backup).toHaveBeenCalledWith({});
    expect(screen.getByText("Respaldo bkp-1 creado. Integridad verificada: Sí.")).toBeInTheDocument();
  });

  it("ya no muestra el panel de Proveedor LLM (CA-02 / IMP13-T02)", () => {
    renderSystem();

    expect(screen.queryByRole("heading", { name: "Proveedor LLM" })).not.toBeInTheDocument();
    expect(screen.queryByText(/La activación requiere autorización/)).not.toBeInTheDocument();
    expect(document.querySelector("#settings-llm-heading")).toBeNull();
    expect(screen.getByRole("heading", { name: "Respaldo" })).toBeInTheDocument();
  });

  it("las claves i18n de Proveedor LLM ya no existen en ES/EN (CA-02)", () => {
    for (const dictionary of [es, en]) {
      const legacy = Object.keys(dictionary).filter((key) =>
        key.startsWith("settings.system.llm."),
      );
      expect(legacy).toEqual([]);
    }
  });
});
