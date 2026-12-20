/**
 * `IMP20-T02` · Loop 2 · `L05` — Verificación de versión tras `restarting`.
 *
 * RED → GREEN: un `200` de `/api/v1/health` no basta para declarar aplicada la
 * actualización; tras refrescar `update/status`, solo se detiene el estado
 * `restarting` y se muestra `update-applied` cuando el `current_version`
 * reconsultado coincide con la versión objetivo. Si sigue devolviendo la
 * versión anterior (u otro valor), continúa el polling hasta agotar intentos.
 *
 * Datos 100 % sintéticos. No usa rutas del host ni toca `temporary/`.
 */

import { act, fireEvent, render, screen, within } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { SystemSettings } from "../../frontend/src/shared/api/v1-planned-types";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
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

const restarting = {
  status: "restarting" as const,
  previous_version: "1.0.0",
  target_version: "1.1.0",
  backup_created: true,
  restart_required: true,
};

const mocks = vi.hoisted(() => ({
  status: {
    current_version: "1.0.0",
    update_supported: true,
    last_update_status: null as "applied" | "restarting" | "failed" | null,
  },
  refetchStatus: vi.fn(),
  inspectUpdate: vi.fn(),
  applyUpdate: vi.fn(),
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
    useDeleteBackup: () => ({ mutateAsync: vi.fn(), isPending: false, variables: undefined }),
    useUpdateStatus: () => ({
      data: mocks.status,
      isPending: false,
      isError: false,
      refetch: mocks.refetchStatus,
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
      user: { id: "u-admin", role: "admin" },
      isAuthenticated: true,
      isLoading: false,
      login: vi.fn(),
      logout: vi.fn(),
    }),
  };
});

import {
  SystemTab,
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

async function startRestarting() {
  const view = wrap(<SystemTab reload={reloadSpy} />);
  const file = new File(["zip-sintetico"], "doclenz-update-v1.1.0.zip", {
    type: "application/zip",
  });
  fireEvent.change(screen.getByTestId("settings-update-file"), { target: { files: [file] } });
  await screen.findByTestId("update-inspect-card");

  vi.useFakeTimers();
  fireEvent.click(screen.getByRole("button", { name: "Aplicar actualización" }));
  const dialog = screen.getByRole("dialog", { name: "Confirmar actualización del sistema" });
  fireEvent.click(within(dialog).getByRole("button", { name: "Sí, aplicar actualización" }));
  await act(async () => {
    await Promise.resolve();
    await Promise.resolve();
    await Promise.resolve();
  });
  expect(screen.getByTestId("update-restarting")).toHaveTextContent(
    "Aplicando actualización y reiniciando DocLenz…",
  );
  return { view };
}

async function tickPoll() {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(UPDATE_HEALTH_POLL_INTERVAL_MS);
  });
  await act(async () => {
    await Promise.resolve();
    await Promise.resolve();
    await Promise.resolve();
  });
}

beforeEach(() => {
  sessionStorage.clear();
  window.localStorage.setItem("doclenz.locale", "es");
  reloadSpy.mockReset();
  mocks.status = { current_version: "1.0.0", update_supported: true, last_update_status: null };
  mocks.refetchStatus.mockReset();
  mocks.inspectUpdate.mockReset();
  mocks.inspectUpdate.mockResolvedValue(inspection);
  mocks.applyUpdate.mockReset();
  mocks.applyUpdate.mockResolvedValue(restarting);
  healthFetch.mockReset();
  healthFetch.mockResolvedValue({ ok: true, status: 200 });
  vi.stubGlobal("fetch", healthFetch);
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("IMP20-T02 · Loop 2 · L05 · polling verifica la versión objetivo", () => {
  it("1. health 200 con status viejo NO muestra applied; un tick posterior con versión nueva sí lo muestra", async () => {
    let refetchCount = 0;
    mocks.refetchStatus.mockImplementation(async () => {
      refetchCount += 1;
      if (refetchCount === 1) {
        mocks.status = {
          current_version: "1.0.0",
          update_supported: true,
          last_update_status: "restarting",
        };
        return { data: mocks.status };
      }
      mocks.status = {
        current_version: "1.1.0",
        update_supported: true,
        last_update_status: "applied",
      };
      return { data: mocks.status };
    });

    const { view } = await startRestarting();

    // Primer tick: health 200, pero el status reconsultado sigue en 1.0.0.
    await tickPoll();
    expect(healthFetch).toHaveBeenCalledTimes(1);
    expect(mocks.refetchStatus).toHaveBeenCalledTimes(1);
    expect(screen.getByTestId("update-restarting")).toHaveTextContent(
      "Esperando reconexión del servidor… (45 %)",
    );
    expect(screen.queryByTestId("update-applied")).not.toBeInTheDocument();
    expect(screen.queryByText(/Actualización aplicada/)).not.toBeInTheDocument();
    expect(screen.getByText("Versión actual: v1.0.0")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Aplicar actualización" })).toBeDisabled();

    // Segundo tick: health 200 y status ya devuelve la versión objetivo 1.1.0.
    await tickPoll();
    expect(healthFetch).toHaveBeenCalledTimes(2);
    expect(mocks.refetchStatus).toHaveBeenCalledTimes(2);
    expect(screen.getByTestId("update-restarting")).toHaveAttribute("data-stage", "completed");
    expect(screen.getByTestId("update-progress-label")).toHaveTextContent(
      "Actualización completada (100 %).",
    );
    expect(screen.getByTestId("update-applied")).toHaveTextContent(
      "Actualización aplicada. Nueva versión: v1.1.0.",
    );
    expect(screen.getByTestId("update-applied")).toHaveAttribute("role", "status");
    expect(screen.getByText("Versión actual: v1.1.0")).toBeInTheDocument();
    // `IMP24-T02` (`CA-01`): tras éxito el botón queda deshabilitado para el
    // archivo ya aplicado hasta seleccionar un `.zip` nuevo.
    expect(screen.getByRole("button", { name: "Aplicar actualización" })).toBeDisabled();
    view.unmount();
  });

  it("2. si el status nunca alcanza la versión objetivo, agota los intentos y muestra restartTimeout", async () => {
    mocks.refetchStatus.mockImplementation(async () => {
      mocks.status = {
        current_version: "1.0.0",
        update_supported: true,
        last_update_status: "restarting",
      };
      return { data: mocks.status };
    });

    const { view } = await startRestarting();

    for (let attempt = 0; attempt < UPDATE_HEALTH_POLL_MAX_ATTEMPTS; attempt += 1) {
      await tickPoll();
    }

    expect(healthFetch).toHaveBeenCalledTimes(UPDATE_HEALTH_POLL_MAX_ATTEMPTS);
    expect(mocks.refetchStatus).toHaveBeenCalledTimes(UPDATE_HEALTH_POLL_MAX_ATTEMPTS);
    expect(screen.queryByTestId("update-restarting")).not.toBeInTheDocument();
    expect(screen.queryByTestId("update-applied")).not.toBeInTheDocument();
    expect(
      screen.getByText(
        "DocLenz no volvió a responder a tiempo. Verifica el estado del servicio y recarga la página.",
      ),
    ).toHaveAttribute("role", "alert");
    expect(screen.getByText("Versión actual: v1.0.0")).toBeInTheDocument();
    view.unmount();
  });

  it("3. si el health da 200 pero el status aún no coincide, desmontar limpia el timer y no sigue el polling", async () => {
    mocks.refetchStatus.mockImplementation(async () => {
      mocks.status = {
        current_version: "1.0.0",
        update_supported: true,
        last_update_status: "restarting",
      };
      return { data: mocks.status };
    });

    const { view } = await startRestarting();
    await tickPoll();
    expect(healthFetch).toHaveBeenCalledTimes(1);
    expect(mocks.refetchStatus).toHaveBeenCalledTimes(1);
    expect(screen.getByTestId("update-restarting")).toBeInTheDocument();

    view.unmount();
    await act(async () => {
      await vi.advanceTimersByTimeAsync(UPDATE_HEALTH_POLL_INTERVAL_MS * 10);
    });
    expect(healthFetch).toHaveBeenCalledTimes(1);
    expect(mocks.refetchStatus).toHaveBeenCalledTimes(1);
  });
});
