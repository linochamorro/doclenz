/**
 * `IMP20-T02` · `CA-01` — Eliminar respaldo desde Configuración.
 *
 * RED → GREEN: botón «Eliminar» por fila (solo `admin`), estilo destructivo
 * accesible, diálogo de confirmación con el `filename` exacto (focus trap y
 * Escape), DELETE + refresco + limpieza de `selectedBackup`, estados de éxito,
 * error estable y deshabilitado mientras borra.
 *
 * Datos 100 % sintéticos. No usa rutas del host ni toca `temporary/`.
 */

import { readFileSync } from "node:fs";
import { join } from "node:path";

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

const artifacts: Artifact[] = [
  {
    filename: "doclenz-backup-20261214-01.zip",
    created_at: "2026-12-14T10:00:00+00:00",
    size_bytes: 2048,
  },
  {
    filename: "doclenz-backup-20261213-01.zip",
    created_at: "2026-12-13T09:30:00+00:00",
    size_bytes: 1536,
  },
];

const mocks = vi.hoisted(() => ({
  role: "admin" as "admin" | "user",
  backupsData: [] as Artifact[],
  refetchBackups: vi.fn(),
  deleteBackup: vi.fn(),
  inspectUpdate: vi.fn(),
  applyUpdate: vi.fn(),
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
    usePickFolder: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useBackup: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useBackups: () => ({
      data: { backups: mocks.backupsData },
      isPending: false,
      isError: false,
      refetch: mocks.refetchBackups,
    }),
    useDownloadBackup: () => ({ mutateAsync: vi.fn(), isPending: false, variables: undefined }),
    useRestoreBackup: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useDeleteBackup: () => ({
      mutateAsync: mocks.deleteBackup,
      isPending: false,
      variables: undefined,
    }),
    useUpdateStatus: () => ({
      data: { current_version: "1.0.0", update_supported: true, last_update_status: null },
      isPending: false,
      isError: false,
      refetch: vi.fn(),
    }),
    useInspectUpdate: () => ({ mutateAsync: mocks.inspectUpdate, isPending: false }),
    useApplyUpdate: () => ({ mutateAsync: mocks.applyUpdate, isPending: false }),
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
  deleteBackupErrorKey,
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
  mocks.backupsData = artifacts;
  mocks.refetchBackups.mockReset();
  mocks.refetchBackups.mockResolvedValue({ data: { backups: artifacts } });
  mocks.deleteBackup.mockReset();
  mocks.deleteBackup.mockResolvedValue(undefined);
  mocks.inspectUpdate.mockReset();
  mocks.applyUpdate.mockReset();
});

describe("IMP20-T02 · CA-01 · Eliminar respaldo", () => {
  it("1. cada fila muestra Descargar y Eliminar destructivo accesible en un grupo de acciones", () => {
    wrap(<SystemTab />);

    const list = screen.getByTestId("settings-backups");
    const rows = within(list).getAllByRole("listitem");
    expect(rows).toHaveLength(2);

    for (const artifact of artifacts) {
      const row = rows.find((item) => within(item).queryByText(artifact.filename) !== null);
      expect(row).toBeDefined();
      const download = within(row!).getByRole("button", {
        name: `Descargar ${artifact.filename}`,
      });
      const remove = within(row!).getByRole("button", {
        name: `Eliminar ${artifact.filename}`,
      });
      expect(download).toHaveAttribute("type", "button");
      expect(remove).toHaveAttribute("type", "button");
      expect(remove.className).toContain("button-danger");
      expect(remove.className).toContain("button-compact");
      expect(remove).toHaveTextContent("Eliminar");
      const actions = remove.closest(".backup-actions");
      expect(actions).not.toBeNull();
      expect(actions?.contains(download)).toBe(true);
    }
  });

  it("2. Eliminar abre un diálogo accesible con el filename exacto; Escape y Cancelar no borran", async () => {
    const user = userEvent.setup();
    wrap(<SystemTab />);

    const remove = screen.getByRole("button", {
      name: `Eliminar ${artifacts[0].filename}`,
    });
    await user.click(remove);

    const dialog = screen.getByRole("dialog", { name: "Eliminar respaldo" });
    expect(dialog).toHaveAttribute("aria-modal", "true");
    expect(dialog).toHaveAttribute("data-testid", "settings-delete-backup-dialog");
    expect(within(dialog).getByText(artifacts[0].filename)).toBeInTheDocument();
    expect(dialog).toHaveTextContent(/no se puede deshacer/i);
    expect(dialog.contains(document.activeElement)).toBe(true);

    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog", { name: "Eliminar respaldo" })).not.toBeInTheDocument();
    expect(mocks.deleteBackup).not.toHaveBeenCalled();

    await user.click(remove);
    await user.click(
      within(screen.getByRole("dialog", { name: "Eliminar respaldo" })).getByRole("button", {
        name: "Cancelar",
      }),
    );
    expect(screen.queryByRole("dialog", { name: "Eliminar respaldo" })).not.toBeInTheDocument();
    expect(mocks.deleteBackup).not.toHaveBeenCalled();
    // El diálogo de borrado es distinto del de «Crear respaldo».
    expect(screen.queryByRole("dialog", { name: "Confirmar respaldo" })).not.toBeInTheDocument();
  });

  it("3. confirmar invoca DELETE, refresca la lista, limpia selectedBackup y anuncia éxito", async () => {
    const user = userEvent.setup();
    wrap(<SystemTab />);

    const select = screen.getByRole("combobox", { name: "Respaldo local" });
    await user.selectOptions(select, artifacts[0].filename);
    expect((select as HTMLSelectElement).value).toBe(artifacts[0].filename);

    await user.click(
      screen.getByRole("button", { name: `Eliminar ${artifacts[0].filename}` }),
    );
    const dialog = screen.getByRole("dialog", { name: "Eliminar respaldo" });
    await user.click(within(dialog).getByRole("button", { name: "Sí, eliminar respaldo" }));

    await waitFor(() => expect(mocks.deleteBackup).toHaveBeenCalledTimes(1));
    expect(mocks.deleteBackup).toHaveBeenCalledWith(artifacts[0].filename);
    await waitFor(() => expect(mocks.refetchBackups).toHaveBeenCalled());
    await waitFor(() =>
      expect(screen.queryByRole("dialog", { name: "Eliminar respaldo" })).not.toBeInTheDocument(),
    );
    expect((select as HTMLSelectElement).value).toBe("");
    const success = await screen.findByText(`Respaldo eliminado: ${artifacts[0].filename}`);
    expect(success).toHaveAttribute("role", "status");
  });

  it("4. eliminar otro respaldo conserva la selección vigente", async () => {
    const user = userEvent.setup();
    wrap(<SystemTab />);

    const select = screen.getByRole("combobox", { name: "Respaldo local" });
    await user.selectOptions(select, artifacts[0].filename);

    await user.click(
      screen.getByRole("button", { name: `Eliminar ${artifacts[1].filename}` }),
    );
    await user.click(
      within(screen.getByRole("dialog", { name: "Eliminar respaldo" })).getByRole("button", {
        name: "Sí, eliminar respaldo",
      }),
    );

    await waitFor(() => expect(mocks.deleteBackup).toHaveBeenCalledWith(artifacts[1].filename));
    expect((select as HTMLSelectElement).value).toBe(artifacts[0].filename);
  });

  it("5. deshabilita los botones de borrado mientras la petición está en curso", async () => {
    const user = userEvent.setup();
    let resolveDelete: (() => void) | null = null;
    mocks.deleteBackup.mockImplementation(
      () =>
        new Promise<void>((resolve) => {
          resolveDelete = resolve;
        }),
    );
    wrap(<SystemTab />);

    await user.click(
      screen.getByRole("button", { name: `Eliminar ${artifacts[0].filename}` }),
    );
    const dialog = screen.getByRole("dialog", { name: "Eliminar respaldo" });
    await user.click(within(dialog).getByRole("button", { name: "Sí, eliminar respaldo" }));

    const busyConfirm = within(dialog).getByRole("button", { name: "Eliminando…" });
    expect(busyConfirm).toBeDisabled();
    expect(
      screen.getByRole("button", { name: `Eliminar ${artifacts[1].filename}` }),
    ).toBeDisabled();
    expect(dialog).toBeInTheDocument();

    resolveDelete?.();
    await waitFor(() =>
      expect(screen.queryByRole("dialog", { name: "Eliminar respaldo" })).not.toBeInTheDocument(),
    );
    expect(
      screen.getByRole("button", { name: `Eliminar ${artifacts[1].filename}` }),
    ).toBeEnabled();
  });

  it("6. traduce códigos estables y ante un error cierra el diálogo con alert", async () => {
    expect(deleteBackupErrorKey(new ApiError(422, "INVALID_BACKUP_NAME"))).toBe(
      "settings.system.backup.list.deleteError.invalid",
    );
    expect(deleteBackupErrorKey(new ApiError(404, "BACKUP_NOT_FOUND"))).toBe(
      "settings.system.backup.list.deleteError.notFound",
    );
    expect(deleteBackupErrorKey(new ApiError(403, "forbidden"))).toBe(
      "settings.system.backup.list.deleteError.forbidden",
    );
    expect(deleteBackupErrorKey(new ApiError(401, "unauthorized"))).toBe(
      "settings.system.backup.list.deleteError.unauthorized",
    );
    expect(deleteBackupErrorKey(new ApiError(500, "BACKUP_DELETE_FAILED"))).toBe(
      "settings.system.backup.list.deleteError",
    );
    expect(deleteBackupErrorKey(new Error("detalle interno sintetico"))).toBe(
      "settings.system.backup.list.deleteError",
    );

    const user = userEvent.setup();
    mocks.deleteBackup.mockRejectedValue(new ApiError(404, "BACKUP_NOT_FOUND"));
    wrap(<SystemTab />);

    const select = screen.getByRole("combobox", { name: "Respaldo local" });
    await user.selectOptions(select, artifacts[0].filename);
    await user.click(
      screen.getByRole("button", { name: `Eliminar ${artifacts[0].filename}` }),
    );
    await user.click(
      within(screen.getByRole("dialog", { name: "Eliminar respaldo" })).getByRole("button", {
        name: "Sí, eliminar respaldo",
      }),
    );

    const alert = await screen.findByText("El respaldo ya no existe.");
    expect(alert).toHaveAttribute("role", "alert");
    expect(screen.queryByText(/detalle interno sintetico/)).not.toBeInTheDocument();
    await waitFor(() =>
      expect(screen.queryByRole("dialog", { name: "Eliminar respaldo" })).not.toBeInTheDocument(),
    );
    expect((select as HTMLSelectElement).value).toBe(artifacts[0].filename);
  });

  it("7. un usuario sin permisos no ve Eliminar ni la sección de actualización", () => {
    mocks.role = "user";
    wrap(<SystemTab />);

    const list = screen.getByTestId("settings-backups");
    expect(within(list).getByRole("button", { name: `Descargar ${artifacts[0].filename}` })).toBeInTheDocument();
    expect(within(list).queryByRole("button", { name: /^Eliminar / })).not.toBeInTheDocument();
    expect(screen.queryByTestId("settings-update-section")).not.toBeInTheDocument();
  });

  it("8. en inglés el borrado usa claves traducidas", async () => {
    window.localStorage.setItem("doclenz.locale", "en");
    const user = userEvent.setup();
    wrap(<SystemTab />);

    const remove = screen.getByRole("button", { name: `Delete ${artifacts[0].filename}` });
    expect(remove).toHaveTextContent("Delete");
    await user.click(remove);
    const dialog = screen.getByRole("dialog", { name: "Delete backup" });
    expect(dialog).toHaveTextContent(artifacts[0].filename);
    await user.click(within(dialog).getByRole("button", { name: "Yes, delete backup" }));
    expect(
      await screen.findByText(`Backup deleted: ${artifacts[0].filename}`),
    ).toBeInTheDocument();
  });

  it("9. CSS: acciones con salto de línea en 360 px, contraste destructivo ≥ 3:1 y cero gradientes", () => {
    const css = readFileSync(join(process.cwd(), "src", "styles.css"), "utf8");
    const actionsRule = css.match(/\.backup-actions\s*\{([\s\S]*?)\n\}/);
    expect(actionsRule, "bloque .backup-actions presente").not.toBeNull();
    expect(actionsRule![1]).toMatch(/flex-wrap:\s*wrap/);
    expect(actionsRule![1]).toMatch(/min-width:\s*0/);
    const rowRule = css.match(/\.backup-row\s*\{([\s\S]*?)\n\}/);
    expect(rowRule?.[1]).toMatch(/flex-wrap:\s*wrap/);
    expect(css).not.toMatch(/linear-gradient|radial-gradient/i);

    const tokens = (selector: string, source: string) => {
      const escaped = selector.replace(/[[\]"=]/g, (char) => `\\${char}`);
      const match = source.match(new RegExp(`${escaped}\\s*\\{([\\s\\S]*?)\\n\\}`));
      expect(match, `bloque ${selector}`).not.toBeNull();
      const found: Record<string, string> = {};
      for (const token of match![1].matchAll(/--([a-z0-9-]+):\s*(#[0-9a-fA-F]{3,8})\s*;/g)) {
        found[token[1]] = token[2];
      }
      return found;
    };
    const channel = (value: number) => {
      const normalized = value / 255;
      return normalized <= 0.03928
        ? normalized / 12.92
        : ((normalized + 0.055) / 1.055) ** 2.4;
    };
    const luminance = (hex: string) => {
      const [r, g, b] = [0, 2, 4].map((offset) =>
        channel(parseInt(hex.replace("#", "").slice(offset, offset + 2), 16)),
      );
      return 0.2126 * r + 0.7152 * g + 0.0722 * b;
    };
    const ratio = (foreground: string, background: string) => {
      const [lighter, darker] = [luminance(foreground), luminance(background)].sort(
        (a, b) => b - a,
      );
      return (lighter + 0.05) / (darker + 0.05);
    };
    const light = tokens(":root", css);
    const dark = tokens('[data-theme="dark"]', css);
    expect(ratio(light["color-destructive"], light["color-surface"])).toBeGreaterThanOrEqual(3);
    expect(ratio(dark["color-destructive"], dark["color-surface"])).toBeGreaterThanOrEqual(3);
    const dangerRules = Array.from(css.matchAll(/\.button-danger\s*\{([\s\S]*?)\n\}/g)).map(
      (match) => match[1],
    );
    expect(dangerRules.some((rule) => rule.includes("var(--color-destructive)"))).toBe(true);
  });

  it("10. i18n ES/EN completa para el borrado de respaldos", () => {
    expect(Object.keys(es).sort()).toEqual(Object.keys(en).sort());
    for (const key of [
      "settings.system.backup.list.delete",
      "settings.system.backup.list.deleting",
      "settings.system.backup.list.deleteAria",
      "settings.system.backup.list.deleteDialogTitle",
      "settings.system.backup.list.deleteDialogDescription",
      "settings.system.backup.list.deleteConfirmAction",
      "settings.system.backup.list.deleted",
      "settings.system.backup.list.deleteError",
      "settings.system.backup.list.deleteError.invalid",
      "settings.system.backup.list.deleteError.notFound",
      "settings.system.backup.list.deleteError.forbidden",
      "settings.system.backup.list.deleteError.unauthorized",
    ] as const) {
      expect(es[key].trim()).not.toBe("");
      expect(en[key].trim()).not.toBe("");
    }
  });
});
