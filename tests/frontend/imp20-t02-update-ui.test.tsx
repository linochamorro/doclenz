/**
 * `IMP20-T02` · `CA-04` — «Actualización del sistema» en Configuración
 * (solo `admin`, debajo de Recuperación).
 *
 * RED → GREEN: versión actual, selector `.zip` (nunca campo de ruta), inspect
 * multipart, tarjeta de verificación, avisos de misma versión/downgrade,
 * confirmación explícita con respaldo preventivo y datos conservados,
 * `applied`, `restarting` + polling controlado a `/api/v1/health` hasta 200,
 * errores estables, `update_supported === false`, RBAC, EN y 360 px.
 *
 * Datos 100 % sintéticos. No usa rutas del host ni toca `temporary/`.
 */

import { readFileSync } from "node:fs";
import { join } from "node:path";

import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError, API_BASE } from "../../frontend/src/shared/api/client";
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

const inspection = {
  valid: true,
  current_version: "1.0.0",
  target_version: "1.1.0",
  file_count: 12,
  total_bytes: 2048,
  sha256_verified: true,
  is_same_version: false,
  is_downgrade: false,
};

const applied = {
  status: "applied" as const,
  previous_version: "1.0.0",
  target_version: "1.1.0",
  backup_created: true,
  restart_required: false,
};

const restarting = {
  status: "restarting" as const,
  previous_version: "1.0.0",
  target_version: "1.1.0",
  backup_created: true,
  restart_required: true,
};

const mocks = vi.hoisted(() => ({
  role: "admin" as "admin" | "user",
  status: {
    current_version: "1.0.0",
    update_supported: true,
    last_update_status: null as "applied" | "restarting" | "failed" | null,
  },
  statusPending: false,
  statusError: false,
  statusEnabled: true as boolean | undefined,
  refetchStatus: vi.fn(),
  inspectUpdate: vi.fn(),
  applyUpdate: vi.fn(),
  deleteBackup: vi.fn(),
}));

const healthFetch = vi.fn();
const reloadSpy = vi.fn();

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
      data: { backups: [] },
      isPending: false,
      isError: false,
      refetch: vi.fn(),
    }),
    useDownloadBackup: () => ({ mutateAsync: vi.fn(), isPending: false, variables: undefined }),
    useRestoreBackup: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useDeleteBackup: () => ({
      mutateAsync: mocks.deleteBackup,
      isPending: false,
      variables: undefined,
    }),
    useUpdateStatus: (enabled?: boolean) => {
      mocks.statusEnabled = enabled;
      return {
        data: mocks.statusPending || mocks.statusError ? undefined : mocks.status,
        isPending: mocks.statusPending,
        isError: mocks.statusError,
        refetch: mocks.refetchStatus,
      };
    },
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
  sanitizeUpdateFilename,
  updateErrorKey,
  UPDATE_HEALTH_POLL_INTERVAL_MS,
  UPDATE_HEALTH_POLL_MAX_ATTEMPTS,
} from "../../frontend/src/features/settings/components/SystemTab";

function wrap(node: ReactNode) {
  return render(
    <I18nProvider>
      <ThemeProvider>{node}</ThemeProvider>
    </I18nProvider>,
  );
}

function zipFile(name = "doclenz-update-v1.1.0.zip") {
  return new File(["zip-sintetico"], name, { type: "application/zip" });
}

async function chooseFile(file = zipFile()) {
  const input = screen.getByTestId("settings-update-file") as HTMLInputElement;
  fireEvent.change(input, { target: { files: [file] } });
  await screen.findByTestId("update-inspect-card");
  return file;
}

async function openApplyDialog(user: ReturnType<typeof userEvent.setup>) {
  await user.click(screen.getByRole("button", { name: "Aplicar actualización" }));
  return screen.getByRole("dialog", { name: "Confirmar actualización del sistema" });
}

beforeEach(() => {
  sessionStorage.clear();
  window.localStorage.setItem("doclenz.locale", "es");
  reloadSpy.mockReset();
  mocks.role = "admin";
  mocks.status = { current_version: "1.0.0", update_supported: true, last_update_status: null };
  mocks.statusPending = false;
  mocks.statusError = false;
  mocks.statusEnabled = true;
  mocks.refetchStatus.mockReset();
  mocks.refetchStatus.mockImplementation(async () => {
    const next = { ...mocks.status };
    if (next.current_version === "1.0.0") {
      next.current_version = "1.1.0";
    }
    mocks.status = next;
    return { data: next };
  });
  mocks.inspectUpdate.mockReset();
  mocks.inspectUpdate.mockResolvedValue(inspection);
  mocks.applyUpdate.mockReset();
  mocks.applyUpdate.mockResolvedValue(applied);
  mocks.deleteBackup.mockReset();
  healthFetch.mockReset();
  healthFetch.mockResolvedValue({ ok: true, status: 200 });
  vi.stubGlobal("fetch", healthFetch);
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("IMP20-T02 · CA-04 · «Actualización del sistema»", () => {
  it("1. solo admin la ve debajo de Recuperación con versión actual y selector .zip sin campo de ruta", () => {
    wrap(<SystemTab reload={reloadSpy} />);

    const section = screen.getByTestId("settings-update-section");
    expect(within(section).getByRole("heading", { name: "Actualización del sistema" })).toBeInTheDocument();
    expect(within(section).getByText("Versión actual: v1.0.0")).toBeInTheDocument();

    const restore = screen.getByTestId("settings-restore-section");
    expect(
      // El nodo de actualización se renderiza después de Recuperación en el DOM.
      restore.compareDocumentPosition(section) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();

    const picker = within(section).getByRole("button", { name: "Seleccionar archivo .zip" });
    expect(picker).toHaveAttribute("type", "button");
    const input = within(section).getByTestId("settings-update-file");
    expect(input).toHaveAttribute("type", "file");
    expect(input).toHaveAttribute("accept", ".zip,application/zip");
    expect(input).toHaveClass("visually-hidden-file");
    expect(within(section).queryByRole("textbox")).not.toBeInTheDocument();
    expect(section.querySelector('input[type="text"]')).toBeNull();
    expect(
      within(section).getByRole("button", { name: "Aplicar actualización" }),
    ).toBeDisabled();
  });

  it("2. elegir un .zip llama a inspect con el File y pinta la tarjeta con nombre saneado", async () => {
    let resolveInspect: ((value: typeof inspection) => void) | null = null;
    mocks.inspectUpdate.mockImplementation(
      () =>
        new Promise((resolve) => {
          resolveInspect = resolve;
        }),
    );
    wrap(<SystemTab reload={reloadSpy} />);

    const file = zipFile("carpetas/sub/../doclenz-update-v1.1.0.zip");
    const input = screen.getByTestId("settings-update-file");
    fireEvent.change(input, { target: { files: [file] } });

    expect(await screen.findByText("Inspeccionando actualización…")).toHaveAttribute(
      "role",
      "status",
    );
    expect(screen.queryByTestId("update-inspect-card")).not.toBeInTheDocument();
    expect(mocks.inspectUpdate).toHaveBeenCalledWith(file);

    await act(async () => {
      resolveInspect?.(inspection);
    });

    const card = await screen.findByTestId("update-inspect-card");
    expect(within(card).getByText("doclenz-update-v1.1.0.zip")).toBeInTheDocument();
    expect(card).not.toHaveTextContent("carpetas");
    expect(within(card).getByText("v1.0.0 → v1.1.0")).toBeInTheDocument();
    expect(within(card).getByText(/12 archivos/)).toBeInTheDocument();
    expect(within(card).getByText(/2 KB/)).toBeInTheDocument();
    expect(within(card).getByText("Integridad SHA-256 verificada")).toBeInTheDocument();
    expect(screen.queryByTestId("update-same-version-warning")).not.toBeInTheDocument();
    expect(screen.queryByTestId("update-downgrade-warning")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Aplicar actualización" })).toBeEnabled();
  });

  it("2b. sanea nombres con separadores y caracteres de control", () => {
    expect(sanitizeUpdateFilename("carpetas/sub/paquete.zip")).toBe("paquete.zip");
    expect(sanitizeUpdateFilename("..\\..\\paquete.zip")).toBe("paquete.zip");
    expect(sanitizeUpdateFilename("paquete\u0000.zip")).toBe("paquete.zip");
    expect(sanitizeUpdateFilename("   ")).toBe("actualizacion.zip");
  });

  it("3. muestra avisos de misma versión y de versión anterior", async () => {
    mocks.inspectUpdate.mockResolvedValue({
      ...inspection,
      is_same_version: true,
    });
    const first = wrap(<SystemTab reload={reloadSpy} />);
    await chooseFile();
    expect(screen.getByTestId("update-same-version-warning")).toHaveTextContent(/misma versión/i);
    expect(screen.queryByTestId("update-downgrade-warning")).not.toBeInTheDocument();
    first.unmount();

    mocks.inspectUpdate.mockResolvedValue({
      ...inspection,
      target_version: "0.9.0",
      is_downgrade: true,
    });
    wrap(<SystemTab reload={reloadSpy} />);
    await chooseFile(zipFile("doclenz-update-v0.9.0.zip"));
    expect(screen.getByTestId("update-downgrade-warning")).toHaveTextContent(/versión anterior/i);
    expect(screen.queryByTestId("update-same-version-warning")).not.toBeInTheDocument();
  });

  it("4. Aplicar exige confirmación explícita con avisos; Cancelar/Escape no aplican y confirmar envía el File", async () => {
    const user = userEvent.setup();
    wrap(<SystemTab reload={reloadSpy} />);
    const file = await chooseFile();

    let dialog = await openApplyDialog(user);
    expect(dialog).toHaveAttribute("aria-modal", "true");
    expect(dialog).toHaveAttribute("data-testid", "settings-update-confirm-dialog");
    expect(dialog).toHaveTextContent(/respaldo preventivo/i);
    expect(dialog).toHaveTextContent(
      /comprobantes, usuarios y configuraciones locales se conservan intactos/i,
    );
    expect(dialog).toHaveTextContent("v1.0.0 → v1.1.0");
    expect(mocks.applyUpdate).not.toHaveBeenCalled();

    await user.click(within(dialog).getByRole("button", { name: "Cancelar" }));
    expect(
      screen.queryByRole("dialog", { name: "Confirmar actualización del sistema" }),
    ).not.toBeInTheDocument();
    expect(mocks.applyUpdate).not.toHaveBeenCalled();

    dialog = await openApplyDialog(user);
    await user.keyboard("{Escape}");
    expect(
      screen.queryByRole("dialog", { name: "Confirmar actualización del sistema" }),
    ).not.toBeInTheDocument();
    expect(mocks.applyUpdate).not.toHaveBeenCalled();

    dialog = await openApplyDialog(user);
    await user.click(within(dialog).getByRole("button", { name: "Sí, aplicar actualización" }));
    await waitFor(() => expect(mocks.applyUpdate).toHaveBeenCalledTimes(1));
    expect(mocks.applyUpdate).toHaveBeenCalledWith(file);
    await waitFor(() =>
      expect(
        screen.queryByRole("dialog", { name: "Confirmar actualización del sistema" }),
      ).not.toBeInTheDocument(),
    );
  });

  it("5. status applied muestra confirmación inmediata, refresca status y muestra la nueva versión", async () => {
    const user = userEvent.setup();
    wrap(<SystemTab reload={reloadSpy} />);
    await chooseFile();
    const dialog = await openApplyDialog(user);
    await user.click(within(dialog).getByRole("button", { name: "Sí, aplicar actualización" }));

    const success = await screen.findByText("Actualización aplicada. Nueva versión: v1.1.0.");
    expect(success).toHaveAttribute("role", "status");
    await waitFor(() => expect(mocks.refetchStatus).toHaveBeenCalled());
    expect(await screen.findByText("Versión actual: v1.1.0")).toBeInTheDocument();
    expect(healthFetch).not.toHaveBeenCalled();
  });

  it("6. restarting muestra el aviso, hace polling a health hasta 200, refresca status y confirma la versión", async () => {
    mocks.applyUpdate.mockResolvedValue(restarting);
    mocks.refetchStatus.mockImplementation(async () => {
      mocks.status = { current_version: "1.1.0", update_supported: true, last_update_status: "applied" };
      return { data: mocks.status };
    });
    healthFetch
      .mockRejectedValueOnce(new Error("reiniciando"))
      .mockResolvedValueOnce({ ok: true, status: 200 });

    const view = wrap(<SystemTab reload={reloadSpy} />);
    await chooseFile();

    expect(UPDATE_HEALTH_POLL_INTERVAL_MS).toBe(1500);
    expect(UPDATE_HEALTH_POLL_MAX_ATTEMPTS).toBe(60);
    expect(UPDATE_HEALTH_POLL_MAX_ATTEMPTS * UPDATE_HEALTH_POLL_INTERVAL_MS).toBeGreaterThanOrEqual(90000);

    vi.useFakeTimers();
    fireEvent.click(screen.getByRole("button", { name: "Aplicar actualización" }));
    fireEvent.click(screen.getByRole("button", { name: "Sí, aplicar actualización" }));
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
      await Promise.resolve();
    });

    const restartingBlock = screen.getByTestId("update-restarting");
    expect(restartingBlock).toHaveAttribute("role", "status");
    expect(restartingBlock).toHaveAttribute("aria-live", "polite");
    expect(restartingBlock).toHaveTextContent("Aplicando actualización y reiniciando DocLenz…");
    expect(restartingBlock).toHaveTextContent("40 %");
    expect(healthFetch).not.toHaveBeenCalled();
    expect(screen.getByRole("button", { name: "Aplicar actualización" })).toBeDisabled();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();

    await act(async () => {
      await vi.advanceTimersByTimeAsync(UPDATE_HEALTH_POLL_INTERVAL_MS);
    });
    expect(healthFetch).toHaveBeenCalledTimes(1);
    expect(String(healthFetch.mock.calls[0][0])).toBe(`${API_BASE}/health`);
    expect(screen.getByText("Esperando reconexión del servidor… (45 %)")).toBeInTheDocument();
    expect(screen.queryByText("Aplicando actualización y reiniciando DocLenz…")).not.toBeInTheDocument();
    expect(mocks.refetchStatus).not.toHaveBeenCalled();

    await act(async () => {
      await vi.advanceTimersByTimeAsync(UPDATE_HEALTH_POLL_INTERVAL_MS);
    });
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });
    expect(healthFetch).toHaveBeenCalledTimes(2);
    expect(mocks.refetchStatus).toHaveBeenCalled();
    expect(screen.queryByText("Aplicando actualización y reiniciando DocLenz…")).not.toBeInTheDocument();
    expect(screen.getByTestId("update-progress-label")).toHaveTextContent(
      "Actualización completada (100 %).",
    );
    expect(screen.getByText("Versión actual: v1.1.0")).toBeInTheDocument();
    expect(screen.getByText("Actualización aplicada. Nueva versión: v1.1.0.")).toHaveAttribute(
      "role",
      "status",
    );
    view.unmount();
  });

  it("7. restarting limpia el timer al desmontar y no hace polling después", async () => {
    mocks.applyUpdate.mockResolvedValue(restarting);
    const view = wrap(<SystemTab reload={reloadSpy} />);
    await chooseFile();

    vi.useFakeTimers();
    fireEvent.click(screen.getByRole("button", { name: "Aplicar actualización" }));
    fireEvent.click(screen.getByRole("button", { name: "Sí, aplicar actualización" }));
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
      await Promise.resolve();
    });
    expect(screen.getByText("Aplicando actualización y reiniciando DocLenz…")).toBeInTheDocument();

    view.unmount();
    await act(async () => {
      await vi.advanceTimersByTimeAsync(20000);
    });
    expect(healthFetch).not.toHaveBeenCalled();
  });

  it("8. si health nunca responde, corta al máximo controlado y muestra error estable", async () => {
    mocks.applyUpdate.mockResolvedValue(restarting);
    healthFetch.mockRejectedValue(new Error("sin respuesta"));
    const view = wrap(<SystemTab reload={reloadSpy} />);
    await chooseFile();

    vi.useFakeTimers();
    fireEvent.click(screen.getByRole("button", { name: "Aplicar actualización" }));
    fireEvent.click(screen.getByRole("button", { name: "Sí, aplicar actualización" }));
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
      await Promise.resolve();
    });

    for (let attempt = 0; attempt < UPDATE_HEALTH_POLL_MAX_ATTEMPTS; attempt += 1) {
      await act(async () => {
        await vi.advanceTimersByTimeAsync(UPDATE_HEALTH_POLL_INTERVAL_MS);
      });
    }
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });

    expect(healthFetch).toHaveBeenCalledTimes(UPDATE_HEALTH_POLL_MAX_ATTEMPTS);
    expect(
      screen.queryByText("Aplicando actualización y reiniciando DocLenz…"),
    ).not.toBeInTheDocument();
    expect(
      screen.getByText(
        "DocLenz no volvió a responder a tiempo. Verifica el estado del servicio y recarga la página.",
      ),
    ).toHaveAttribute("role", "alert");
    view.unmount();
  });

  it("9. traduce todos los códigos estables de error y muestra alert sin exponer detalles", async () => {
    expect(updateErrorKey(new ApiError(401, "unauthorized"))).toBe(
      "settings.system.update.error.unauthorized",
    );
    expect(updateErrorKey(new ApiError(403, "forbidden"))).toBe(
      "settings.system.update.error.forbidden",
    );
    expect(updateErrorKey(new ApiError(422, "INVALID_UPDATE_ARCHIVE"))).toBe(
      "settings.system.update.error.invalidArchive",
    );
    expect(updateErrorKey(new ApiError(422, "UPDATE_MANIFEST_INVALID"))).toBe(
      "settings.system.update.error.manifestInvalid",
    );
    expect(updateErrorKey(new ApiError(422, "UPDATE_HASH_MISMATCH"))).toBe(
      "settings.system.update.error.hashMismatch",
    );
    expect(updateErrorKey(new ApiError(422, "UPDATE_PROTECTED_PATH"))).toBe(
      "settings.system.update.error.protectedPath",
    );
    expect(updateErrorKey(new ApiError(422, "UPDATE_TOO_LARGE"))).toBe(
      "settings.system.update.error.tooLarge",
    );
    expect(updateErrorKey(new ApiError(422, "UPDATE_CONFIRMATION_REQUIRED"))).toBe(
      "settings.system.update.error.confirmationRequired",
    );
    expect(updateErrorKey(new ApiError(500, "UPDATE_APPLY_FAILED"))).toBe(
      "settings.system.update.error.generic",
    );
    expect(updateErrorKey(new Error("detalle interno sintetico"))).toBe(
      "settings.system.update.error.generic",
    );

    const user = userEvent.setup();
    mocks.inspectUpdate.mockRejectedValue(new ApiError(422, "UPDATE_HASH_MISMATCH"));
    const first = wrap(<SystemTab reload={reloadSpy} />);
    fireEvent.change(screen.getByTestId("settings-update-file"), {
      target: { files: [zipFile()] },
    });
    const alert = await screen.findByText(
      "La verificación SHA-256 de los archivos falló. El paquete pudo ser alterado.",
    );
    expect(alert).toHaveAttribute("role", "alert");
    expect(screen.queryByTestId("update-inspect-card")).not.toBeInTheDocument();
    expect(screen.queryByText(/UPDATE_HASH_MISMATCH/)).not.toBeInTheDocument();
    expect(screen.queryByText(/detalle interno sintetico/)).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Aplicar actualización" })).toBeDisabled();
    first.unmount();

    mocks.inspectUpdate.mockResolvedValue(inspection);
    mocks.applyUpdate.mockRejectedValue(new ApiError(422, "UPDATE_CONFIRMATION_REQUIRED"));
    wrap(<SystemTab reload={reloadSpy} />);
    await chooseFile();
    const dialog = await openApplyDialog(user);
    await user.click(within(dialog).getByRole("button", { name: "Sí, aplicar actualización" }));
    expect(
      await screen.findByText("Debes confirmar explícitamente la actualización antes de aplicarla."),
    ).toHaveAttribute("role", "alert");
  });

  it("10. update_supported === false avisa y deshabilita la carga", async () => {
    mocks.status = { current_version: "1.0.0", update_supported: false, last_update_status: null };
    wrap(<SystemTab reload={reloadSpy} />);

    expect(screen.getByTestId("update-unsupported")).toBeInTheDocument();
    expect(screen.getByText("Versión actual: v1.0.0")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Seleccionar archivo .zip" })).toBeDisabled();
    expect(screen.getByTestId("settings-update-file")).toBeDisabled();
    expect(screen.getByRole("button", { name: "Aplicar actualización" })).toBeDisabled();
    expect(mocks.inspectUpdate).not.toHaveBeenCalled();
  });

  it("11. estados de carga y error del status son explícitos", () => {
    mocks.statusPending = true;
    const loading = wrap(<SystemTab reload={reloadSpy} />);
    const status = screen.getByText("Cargando estado de actualización…");
    expect(status).toHaveAttribute("role", "status");
    expect(screen.getByTestId("settings-update-file")).toBeDisabled();
    loading.unmount();

    mocks.statusPending = false;
    mocks.statusError = true;
    wrap(<SystemTab reload={reloadSpy} />);
    expect(screen.getByText("No se pudo consultar el estado de actualización.")).toHaveAttribute(
      "role",
      "alert",
    );
    expect(screen.getByTestId("settings-update-file")).toBeDisabled();
  });

  it("12. un usuario no ve la sección y no consulta el status", () => {
    mocks.role = "user";
    wrap(<SystemTab reload={reloadSpy} />);

    expect(screen.queryByTestId("settings-update-section")).not.toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Actualización del sistema" })).not.toBeInTheDocument();
    expect(screen.queryByTestId("settings-update-file")).not.toBeInTheDocument();
    expect(mocks.statusEnabled).toBe(false);
  });

  it("13. en inglés se traducen versión, selector, tarjeta, confirmación y resultado", async () => {
    window.localStorage.setItem("doclenz.locale", "en");
    const user = userEvent.setup();
    wrap(<SystemTab reload={reloadSpy} />);

    expect(screen.getByRole("heading", { name: "System update" })).toBeInTheDocument();
    expect(screen.getByText("Current version: v1.0.0")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Select .zip file" })).toBeInTheDocument();

    await chooseFile();
    const card = screen.getByTestId("update-inspect-card");
    expect(within(card).getByText("SHA-256 integrity verified")).toBeInTheDocument();
    expect(within(card).getByText(/12 files/)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Apply update" }));
    const dialog = screen.getByRole("dialog", { name: "Confirm system update" });
    expect(dialog).toHaveTextContent(/preventive backup/i);
    expect(dialog).toHaveTextContent(
      /receipts, users, and local settings are preserved intact/i,
    );
    await user.click(within(dialog).getByRole("button", { name: "Yes, apply update" }));

    expect(
      await screen.findByText("Update applied. New version: v1.1.0."),
    ).toHaveAttribute("role", "status");
    expect(es["settings.system.update.restarting"]).toBe(
      "Aplicando actualización y reiniciando DocLenz…",
    );
    expect(en["settings.system.update.restarting"]).toBe(
      "Applying update and restarting DocLenz…",
    );
  });

  it("14. CSS: estados y acciones de actualización con salto de línea, sin overflow ni gradientes", () => {
    const css = readFileSync(join(process.cwd(), "src", "styles.css"), "utf8");
    for (const selector of [
      ".backup-actions",
      ".settings-update-file-row",
      ".settings-update-actions",
      ".update-inspect-card",
      ".update-inspect-header",
      ".update-inspect-meta",
      ".update-inspect-warning",
    ]) {
      const escaped = selector.replace(/[.[\]]/g, (char) => `\\${char}`);
      const match = css.match(new RegExp(`${escaped}\\s*\\{([\\s\\S]*?)\\n\\}`));
      expect(match, `bloque ${selector} presente`).not.toBeNull();
    }
    const actions = css.match(/\.settings-update-actions\s*\{([\s\S]*?)\n\}/);
    expect(actions![1]).toMatch(/flex-wrap:\s*wrap/);
    const card = css.match(/\.update-inspect-card\s*\{([\s\S]*?)\n\}/);
    expect(card![1]).toMatch(/min-width:\s*0/);
    expect(card![1]).toMatch(/overflow-wrap:\s*anywhere/);
    const fileRow = css.match(/\.settings-update-file-row\s*\{([\s\S]*?)\n\}/);
    expect(fileRow![1]).toMatch(/flex-wrap:\s*wrap/);
    expect(fileRow![1]).toMatch(/min-width:\s*0/);
    expect(css).not.toMatch(/linear-gradient|radial-gradient/i);
  });

  it("15. i18n ES/EN completa para actualización del sistema", () => {
    expect(Object.keys(es).sort()).toEqual(Object.keys(en).sort());
    for (const key of [
      "settings.system.update.title",
      "settings.system.update.description",
      "settings.system.update.currentVersion",
      "settings.system.update.loading",
      "settings.system.update.statusError",
      "settings.system.update.unsupported",
      "settings.system.update.selectFile",
      "settings.system.update.fileLabel",
      "settings.system.update.fileHint",
      "settings.system.update.inspecting",
      "settings.system.update.inspect.version",
      "settings.system.update.inspect.files",
      "settings.system.update.inspect.integrity",
      "settings.system.update.inspect.integrityFailed",
      "settings.system.update.inspect.sameVersion",
      "settings.system.update.inspect.downgrade",
      "settings.system.update.apply",
      "settings.system.update.applying",
      "settings.system.update.confirmTitle",
      "settings.system.update.confirmIntro",
      "settings.system.update.confirmBackup",
      "settings.system.update.confirmPreserved",
      "settings.system.update.confirmQuestion",
      "settings.system.update.confirmAction",
      "settings.system.update.restarting",
      "settings.system.update.restartHint",
      "settings.system.update.applied",
      "settings.system.update.lastFailed",
      "settings.system.update.error.generic",
      "settings.system.update.error.unauthorized",
      "settings.system.update.error.forbidden",
      "settings.system.update.error.invalidArchive",
      "settings.system.update.error.manifestInvalid",
      "settings.system.update.error.hashMismatch",
      "settings.system.update.error.protectedPath",
      "settings.system.update.error.tooLarge",
      "settings.system.update.error.confirmationRequired",
      "settings.system.update.error.invalid",
      "settings.system.update.error.restartTimeout",
    ] as const) {
      expect(es[key].trim()).not.toBe("");
      expect(en[key].trim()).not.toBe("");
    }
  });
});
