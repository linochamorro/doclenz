/**
 * `IMP13-T02` · Pase B · `CA-03` — Respaldo y Recuperación en Configuración.
 *
 * RED → GREEN: lista real de respaldos con descarga, creación con refresco,
 * restauración por nombre o por archivo, confirmación obligatoria, estados de
 * éxito/error y RBAC (solo `admin` ve Recuperación). Datos 100 % sintéticos.
 */

import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "../../frontend/src/shared/api/client";
import type { components } from "../../frontend/src/shared/api/schema";
import type { SystemSettings } from "../../frontend/src/shared/api/v1-planned-types";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { en, es } from "../../frontend/src/shared/i18n/dictionaries";
import { ThemeProvider } from "../../frontend/src/shared/theme/ThemeProvider";

type Artifact = components["schemas"]["BackupArtifact"];

const settings: SystemSettings = {
  storage_path: "data/documents",
  quota_mb: 1024,
  llm_enabled: false,
  llm_provider: null,
};

const backupResult: components["schemas"]["BackupResponse"] = {
  backup_id: "bkp-1",
  artifact_name: "doclenz-backup-0123456789abcdef0123456789abcdef.zip",
  size_bytes: 2048,
  sha256: "0123456789abcdef0123456789abcdef",
  objects_checked: 8,
  integrity_verified: true,
  retained: true,
};

const artifacts: Artifact[] = [
  {
    filename: "doclenz-backup-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.zip",
    created_at: "2026-12-06T10:00:00+00:00",
    size_bytes: 2048,
  },
  {
    filename: "doclenz-backup-bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb.zip",
    created_at: "2026-12-05T09:30:00+00:00",
    size_bytes: 1536,
  },
];

const restoreResult: components["schemas"]["RestoreResponse"] = {
  restored_documents: 3,
  restored_receipts: 4,
  pre_restore_backup: "doclenz-backup-preventivo.zip",
};

const mocks = vi.hoisted(() => ({
  role: "admin" as "admin" | "user",
  backup: vi.fn(),
  backupsData: [] as Artifact[],
  backupsPending: false,
  backupsError: false,
  refetchBackups: vi.fn(),
  download: vi.fn(),
  downloadPending: false,
  downloadVariables: undefined as string | undefined,
  restore: vi.fn(),
  restorePending: false,
}));

vi.mock("../../frontend/src/shared/api/hooks", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    useSystemSettings: () => ({ data: settings, isPending: false, isError: false }),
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
    useUpdateSystemSettings: () => ({ mutateAsync: vi.fn(), isPending: false }),
    // IMP16-T01 (CA-03): la ruta se cambia por picker; estas pruebas no lo usan.
    usePickFolder: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useBackup: () => ({ mutateAsync: mocks.backup, isPending: false }),
    useBackups: () => ({
      data: { backups: mocks.backupsData },
      isPending: mocks.backupsPending,
      isError: mocks.backupsError,
      refetch: mocks.refetchBackups,
    }),
    useDownloadBackup: () => ({
      mutateAsync: mocks.download,
      isPending: mocks.downloadPending,
      variables: mocks.downloadVariables,
    }),
    useRestoreBackup: () => ({
      mutateAsync: mocks.restore,
      isPending: mocks.restorePending,
    }),
    // IMP20-T02: nuevos hooks de borrado y actualización (no ejercitados aquí).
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

vi.mock("../../frontend/src/features/auth/AuthProvider", async (importOriginal) => {
  const actual = await importOriginal<
    typeof import("../../frontend/src/features/auth/AuthProvider")
  >();
  return {
    ...actual,
    useAuth: () => ({
      user: { id: mocks.role === "admin" ? "u-admin" : "u-user", role: mocks.role },
      isAuthenticated: true,
      isLoading: false,
      login: vi.fn(),
      logout: vi.fn(),
    }),
  };
});

import {
  SystemTab,
  formatFileSize,
  restoreErrorKey,
} from "../../frontend/src/features/settings/components/SystemTab";

function wrap(node: ReactNode) {
  return render(
    <I18nProvider>
      <ThemeProvider>{node}</ThemeProvider>
    </I18nProvider>,
  );
}

beforeEach(() => {
  sessionStorage.clear();
  window.localStorage.setItem("doclenz.locale", "es");
  mocks.role = "admin";
  mocks.backup.mockReset();
  mocks.backup.mockResolvedValue(backupResult);
  mocks.backupsData = artifacts;
  mocks.backupsPending = false;
  mocks.backupsError = false;
  mocks.refetchBackups.mockReset();
  mocks.refetchBackups.mockResolvedValue({ data: { backups: artifacts } });
  mocks.download.mockReset();
  mocks.download.mockResolvedValue({ filename: artifacts[0].filename });
  mocks.downloadPending = false;
  mocks.downloadVariables = undefined;
  mocks.restore.mockReset();
  mocks.restore.mockResolvedValue(restoreResult);
  mocks.restorePending = false;
});

describe("IMP13-T02 · CA-03 · Respaldo", () => {
  it("1. lista respaldos reales con nombre, fecha, tamaño y botón de descarga", async () => {
    const user = userEvent.setup();
    wrap(<SystemTab />);

    expect(screen.getByText("data/documents/.backups/", { selector: "code" })).toBeInTheDocument();
    const list = screen.getByTestId("settings-backups");
    expect(within(list).getByText(artifacts[0].filename)).toBeInTheDocument();
    expect(within(list).getByText(/06-12-2026/)).toBeInTheDocument();
    expect(within(list).getByText(/2 KB/)).toBeInTheDocument();

    const download = within(list).getByRole("button", {
      name: `Descargar ${artifacts[0].filename}`,
    });
    await user.click(download);

    expect(mocks.download).toHaveBeenCalledWith(artifacts[0].filename);
    expect(
      await screen.findByText(`Respaldo descargado: ${artifacts[0].filename}`),
    ).toBeInTheDocument();
  });

  it("2. crear respaldo conserva la confirmación y refresca la lista", async () => {
    const user = userEvent.setup();
    wrap(<SystemTab />);

    await user.click(screen.getByRole("button", { name: "Crear respaldo" }));
    expect(mocks.backup).not.toHaveBeenCalled();
    await user.click(screen.getByRole("button", { name: "Confirmar" }));

    await waitFor(() => expect(mocks.backup).toHaveBeenCalledTimes(1));
    expect(mocks.refetchBackups).toHaveBeenCalled();
    expect(await screen.findByText(/Respaldo bkp-1 creado/)).toBeInTheDocument();
  });

  it("3. estados vacío y error de la lista son explícitos", () => {
    mocks.backupsData = [];
    const empty = wrap(<SystemTab />);
    expect(screen.getByText("Todavía no hay respaldos disponibles.")).toBeInTheDocument();
    empty.unmount();

    mocks.backupsError = true;
    wrap(<SystemTab />);
    expect(screen.getByRole("alert")).toHaveTextContent(
      "No se pudieron cargar los respaldos.",
    );
  });

  it("4. formatea tamaños de archivo de forma legible en ES y EN", () => {
    expect(formatFileSize(512, "es")).toBe("512 B");
    expect(formatFileSize(2048, "es")).toBe("2 KB");
    expect(formatFileSize(1536, "es")).toBe("1,5 KB");
    expect(formatFileSize(1536, "en")).toBe("1.5 KB");
    expect(formatFileSize(1024 * 1024, "es")).toBe("1 MB");
    expect(formatFileSize(-1, "es")).toBe("—");
  });
});

describe("IMP13-T02 · CA-03 · Recuperación", () => {
  it("5. restaurar por nombre exige confirmación explícita y muestra el resultado", async () => {
    const user = userEvent.setup();
    wrap(<SystemTab />);

    await user.selectOptions(
      screen.getByRole("combobox", { name: "Respaldo local" }),
      artifacts[0].filename,
    );
    expect(
      screen.getByTestId("restore-selected"),
    ).toHaveTextContent(`${artifacts[0].filename} (2 KB)`);

    await user.click(screen.getByRole("button", { name: "Restaurar" }));
    expect(mocks.restore).not.toHaveBeenCalled();
    const dialog = screen.getByRole("dialog", {
      name: "Advertencia: sobrescribir la base de datos",
    });
    expect(dialog).toHaveTextContent(/respaldo preventivo/i);
    // IMP14-T02 (`CA-03`): la advertencia es explícita y menciona las
    // configuraciones locales que sí se conservan.
    expect(dialog).toHaveTextContent(/sobrescribirá por completo la base de datos/i);
    expect(dialog).toHaveTextContent(/configuraciones locales/i);

    await user.click(
      within(dialog).getByRole("button", { name: "Sí, sobrescribir y restaurar" }),
    );

    await waitFor(() =>
      expect(mocks.restore).toHaveBeenCalledWith({ backupName: artifacts[0].filename }),
    );
    expect(mocks.refetchBackups).toHaveBeenCalled();
    expect(await screen.findByText(/3 documentos y 4 comprobantes/)).toBeInTheDocument();
    expect(screen.getByText(/doclenz-backup-preventivo\.zip/)).toBeInTheDocument();
    expect(screen.getByText(/Los datos de DocLenz cambiaron/)).toBeInTheDocument();
  });

  it("5b. el respaldo preventivo interno conservado no se muestra como descargable", async () => {
    const user = userEvent.setup();
    mocks.restore.mockResolvedValue({
      ...restoreResult,
      pre_restore_backup: ".pre-restore-abc123.zip",
    });
    wrap(<SystemTab />);

    await user.selectOptions(
      screen.getByRole("combobox", { name: "Respaldo local" }),
      artifacts[0].filename,
    );
    await user.click(screen.getByRole("button", { name: "Restaurar" }));
    const dialog = screen.getByRole("dialog", {
      name: "Advertencia: sobrescribir la base de datos",
    });
    await user.click(
      within(dialog).getByRole("button", { name: "Sí, sobrescribir y restaurar" }),
    );

    expect(await screen.findByText(/3 documentos y 4 comprobantes/)).toBeInTheDocument();
    expect(
      screen.getByText(/respaldo preventivo interno se conservó/i),
    ).toBeInTheDocument();
    expect(screen.queryByText(/\.pre-restore-abc123\.zip/)).not.toBeInTheDocument();
  });

  it("6. cancelar la confirmación no restaura y restaurar por archivo envía el File", async () => {
    const user = userEvent.setup();
    wrap(<SystemTab />);

    await user.click(screen.getByRole("radio", { name: "Cargar un archivo .zip" }));
    const file = new File(["zip-sintetico"], "respaldo-sintetico.zip", {
      type: "application/zip",
    });
    await user.upload(screen.getByLabelText("Archivo de respaldo (.zip)"), file);
    expect(screen.getByTestId("restore-selected")).toHaveTextContent(
      "respaldo-sintetico.zip (13 B)",
    );

    await user.click(screen.getByRole("button", { name: "Restaurar" }));
    await user.click(screen.getByRole("button", { name: "Cancelar" }));
    expect(mocks.restore).not.toHaveBeenCalled();

    await user.click(screen.getByRole("button", { name: "Restaurar" }));
    await user.click(
      screen.getByRole("button", { name: "Sí, sobrescribir y restaurar" }),
    );
    await waitFor(() => expect(mocks.restore).toHaveBeenCalledTimes(1));
    const input = mocks.restore.mock.calls[0][0] as { file?: File; backupName?: string };
    expect(input.backupName).toBeUndefined();
    expect(input.file?.name).toBe("respaldo-sintetico.zip");
  });

  it("7. sin elección el botón Restaurar está deshabilitado", () => {
    wrap(<SystemTab />);

    expect(screen.getByRole("button", { name: "Restaurar" })).toBeDisabled();
    expect(
      screen.getByText("Selecciona un respaldo local o carga un archivo .zip."),
    ).toBeInTheDocument();
  });

  it("8. traduce 401/403/409/422 a mensajes estables", async () => {
    expect(restoreErrorKey(new ApiError(401, "unauthorized"))).toBe(
      "settings.system.restore.error.unauthorized",
    );
    expect(restoreErrorKey(new ApiError(403, "forbidden"))).toBe(
      "settings.system.restore.error.forbidden",
    );
    expect(restoreErrorKey(new ApiError(409, "BACKUP_INTEGRITY_FAILED"))).toBe(
      "settings.system.restore.error.integrity",
    );
    expect(restoreErrorKey(new ApiError(422, "RESTORE_INVALID_ZIP"))).toBe(
      "settings.system.restore.error.invalid",
    );
    expect(restoreErrorKey(new Error("boom"))).toBe("settings.system.restore.error");

    const user = userEvent.setup();
    mocks.restore.mockRejectedValue(new ApiError(422, "RESTORE_INVALID_ZIP"));
    wrap(<SystemTab />);

    await user.selectOptions(
      screen.getByRole("combobox", { name: "Respaldo local" }),
      artifacts[0].filename,
    );
    await user.click(screen.getByRole("button", { name: "Restaurar" }));
    await user.click(
      screen.getByRole("button", { name: "Sí, sobrescribir y restaurar" }),
    );

    expect(
      await screen.findByText("El archivo no es un respaldo válido o está dañado."),
    ).toBeInTheDocument();
  });

  it("9. RBAC: un usuario no ve la sección Recuperación", () => {
    mocks.role = "user";
    wrap(<SystemTab />);

    expect(screen.queryByRole("heading", { name: "Recuperación" })).not.toBeInTheDocument();
    expect(screen.queryByTestId("settings-restore-section")).not.toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Respaldo" })).toBeInTheDocument();
  });

  it("10. i18n ES/EN completa para respaldo y recuperación", () => {
    expect(Object.keys(es).sort()).toEqual(Object.keys(en).sort());
    for (const key of [
      "settings.system.backup.location",
      "settings.system.backup.list.title",
      "settings.system.backup.list.empty",
      "settings.system.backup.list.error",
      "settings.system.backup.list.download",
      "settings.system.backup.list.downloadError",
      "settings.system.restore.title",
      "settings.system.restore.source.local",
      "settings.system.restore.source.upload",
      "settings.system.restore.local.label",
      "settings.system.restore.file.label",
      "settings.system.restore.selected",
      "settings.system.restore.none",
      "settings.system.restore.action",
      "settings.system.restore.confirmTitle",
      "settings.system.restore.confirmDescription",
      "settings.system.restore.confirmAction",
      "settings.system.restore.starting",
      "settings.system.restore.success",
      "settings.system.restore.success.cleaned",
      "settings.system.restore.success.preRestoreInternal",
      "settings.system.restore.changed",
      "settings.system.restore.error",
      "settings.system.restore.error.unauthorized",
      "settings.system.restore.error.forbidden",
      "settings.system.restore.error.integrity",
      "settings.system.restore.error.invalid",
    ] as const) {
      expect(es[key].trim()).not.toBe("");
      expect(en[key].trim()).not.toBe("");
    }
  });
});
