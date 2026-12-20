/**
 * IMP25-T01 · Designer — CA-03: aviso de actualización aplicada en
 * `sessionStorage` y recarga automática única al confirmar el 100 %.
 *
 * RED → GREEN con datos 100 % sintéticos: guardado + recarga inyectada única
 * en `applied` inmediato y en polling que confirma la versión objetivo, sin
 * recarga ni aviso en error/timeout, banner restaurado tras recarga simulada
 * consumiendo el aviso una sola vez, `.zip` nuevo limpia el estado, ES/EN y
 * helpers tolerantes a errores/SSR. No usa rutas del host ni toca `temporary/`.
 */

import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "../../frontend/src/shared/api/client";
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
  current_version: "1.0.6",
  target_version: "1.0.7",
  file_count: 12,
  total_bytes: 2048,
  sha256_verified: true,
  is_same_version: false,
  is_downgrade: false,
};

const applied = {
  status: "applied" as const,
  previous_version: "1.0.6",
  target_version: "1.0.7",
  backup_created: true,
  restart_required: false,
};

const restarting = {
  status: "restarting" as const,
  previous_version: "1.0.6",
  target_version: "1.0.7",
  backup_created: true,
  restart_required: true,
};

const mocks = vi.hoisted(() => ({
  status: {
    current_version: "1.0.6",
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
  UPDATE_APPLIED_NOTICE_KEY,
  UPDATE_HEALTH_POLL_INTERVAL_MS,
  UPDATE_HEALTH_POLL_MAX_ATTEMPTS,
  clearUpdateAppliedNotice,
  consumeUpdateAppliedNotice,
  saveUpdateAppliedNotice,
} from "../../frontend/src/features/settings/components/SystemTab";

function wrap(node: ReactNode) {
  return render(
    <I18nProvider>
      <ThemeProvider>{node}</ThemeProvider>
    </I18nProvider>,
  );
}

function renderSystem() {
  return wrap(<SystemTab reload={reloadSpy} />);
}

function zipFile(name = "doclenz-update-v1.0.7.zip") {
  return new File(["zip-sintetico"], name, { type: "application/zip" });
}

async function flushMicrotasks(rounds = 8) {
  await act(async () => {
    for (let index = 0; index < rounds; index += 1) {
      await Promise.resolve();
    }
  });
}

async function chooseFile(file = zipFile()) {
  fireEvent.change(screen.getByTestId("settings-update-file"), {
    target: { files: [file] },
  });
  await screen.findByTestId("update-inspect-card");
  return file;
}

async function confirmApply() {
  fireEvent.click(screen.getByRole("button", { name: "Aplicar actualización" }));
  const dialog = screen.getByRole("dialog", { name: "Confirmar actualización del sistema" });
  fireEvent.click(within(dialog).getByRole("button", { name: "Sí, aplicar actualización" }));
}

async function tickPoll() {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(UPDATE_HEALTH_POLL_INTERVAL_MS);
  });
  await flushMicrotasks();
}

beforeEach(() => {
  sessionStorage.clear();
  window.localStorage.setItem("doclenz.locale", "es");
  window.localStorage.setItem("doclenz.theme", "light");
  reloadSpy.mockReset();
  mocks.status = { current_version: "1.0.6", update_supported: true, last_update_status: null };
  mocks.refetchStatus.mockReset();
  mocks.refetchStatus.mockImplementation(async () => {
    mocks.status = {
      current_version: "1.0.7",
      update_supported: true,
      last_update_status: "applied",
    };
    return { data: mocks.status };
  });
  mocks.inspectUpdate.mockReset();
  mocks.inspectUpdate.mockResolvedValue(inspection);
  mocks.applyUpdate.mockReset();
  mocks.applyUpdate.mockResolvedValue(applied);
  healthFetch.mockReset();
  healthFetch.mockResolvedValue({ ok: true, status: 200 });
  vi.stubGlobal("fetch", healthFetch);
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("IMP25-T01 · CA-03 · aviso y recarga automática tras actualizar", () => {
  it("1. applied inmediato: guarda el aviso, muestra 100 %/banner y recarga una sola vez", async () => {
    renderSystem();
    await chooseFile();

    await confirmApply();
    const banner = await screen.findByTestId("update-applied");
    expect(banner).toHaveTextContent("Actualización aplicada. Nueva versión: v1.0.7.");
    expect(screen.getByTestId("update-progress-label")).toHaveTextContent(
      "Actualización completada (100 %).",
    );
    await waitFor(() => expect(reloadSpy).toHaveBeenCalledTimes(1));
    expect(sessionStorage.getItem(UPDATE_APPLIED_NOTICE_KEY)).toBe("1.0.7");
    await flushMicrotasks();
    expect(reloadSpy).toHaveBeenCalledTimes(1);
    expect(screen.getByRole("button", { name: "Aplicar actualización" })).toBeDisabled();
  });

  it("2. polling: no recarga al 40/45–90 %; al confirmar la versión objetivo guarda y recarga una vez", async () => {
    mocks.applyUpdate.mockResolvedValue(restarting);
    healthFetch
      .mockRejectedValueOnce(new Error("reiniciando"))
      .mockResolvedValueOnce({ ok: true, status: 200 });
    renderSystem();
    await chooseFile();

    vi.useFakeTimers();
    await confirmApply();
    await flushMicrotasks();
    expect(screen.getByTestId("update-restarting")).toBeInTheDocument();
    expect(reloadSpy).not.toHaveBeenCalled();
    expect(sessionStorage.getItem(UPDATE_APPLIED_NOTICE_KEY)).toBeNull();

    await tickPoll();
    expect(screen.getByTestId("update-restarting")).toHaveTextContent(
      "Esperando reconexión del servidor… (45 %)",
    );
    expect(reloadSpy).not.toHaveBeenCalled();
    expect(sessionStorage.getItem(UPDATE_APPLIED_NOTICE_KEY)).toBeNull();

    await tickPoll();
    expect(screen.getByTestId("update-progress-label")).toHaveTextContent(
      "Actualización completada (100 %).",
    );
    expect(screen.getByTestId("update-applied")).toHaveTextContent(
      "Actualización aplicada. Nueva versión: v1.0.7.",
    );
    expect(reloadSpy).toHaveBeenCalledTimes(1);
    expect(sessionStorage.getItem(UPDATE_APPLIED_NOTICE_KEY)).toBe("1.0.7");
    await flushMicrotasks();
    expect(reloadSpy).toHaveBeenCalledTimes(1);
  });

  it("3. error al aplicar: no guarda aviso ni recarga", async () => {
    mocks.applyUpdate.mockRejectedValue(new ApiError(422, "UPDATE_HASH_MISMATCH"));
    renderSystem();
    await chooseFile();

    await confirmApply();
    const alert = await screen.findByTestId("update-apply-error");
    expect(alert).toHaveAttribute("role", "alert");
    expect(reloadSpy).not.toHaveBeenCalled();
    expect(sessionStorage.getItem(UPDATE_APPLIED_NOTICE_KEY)).toBeNull();
    expect(screen.queryByTestId("update-applied")).not.toBeInTheDocument();
  });

  it("4. timeout de reconexión: no guarda aviso ni recarga", async () => {
    mocks.applyUpdate.mockResolvedValue(restarting);
    healthFetch.mockRejectedValue(new Error("sin respuesta"));
    renderSystem();
    await chooseFile();

    vi.useFakeTimers();
    await confirmApply();
    await flushMicrotasks();
    for (let attempt = 0; attempt < UPDATE_HEALTH_POLL_MAX_ATTEMPTS; attempt += 1) {
      await tickPoll();
    }

    expect(screen.getByTestId("update-apply-error")).toHaveTextContent(
      "DocLenz no volvió a responder a tiempo. Verifica el estado del servicio y recarga la página.",
    );
    expect(reloadSpy).not.toHaveBeenCalled();
    expect(sessionStorage.getItem(UPDATE_APPLIED_NOTICE_KEY)).toBeNull();
    expect(screen.queryByTestId("update-applied")).not.toBeInTheDocument();
  });

  it("5. tras recarga simulada consume el aviso una sola vez, restaura el banner y deshabilita Aplicar", async () => {
    saveUpdateAppliedNotice("1.0.7");
    expect(sessionStorage.getItem(UPDATE_APPLIED_NOTICE_KEY)).toBe("1.0.7");

    const first = renderSystem();
    const banner = await screen.findByTestId("update-applied");
    expect(banner).toHaveTextContent("Actualización aplicada. Nueva versión: v1.0.7.");
    expect(banner).toHaveAttribute("role", "status");
    expect(screen.getByRole("button", { name: "Aplicar actualización" })).toBeDisabled();
    expect(sessionStorage.getItem(UPDATE_APPLIED_NOTICE_KEY)).toBeNull();
    expect(reloadSpy).not.toHaveBeenCalled();
    first.unmount();

    const second = renderSystem();
    await flushMicrotasks();
    expect(screen.queryByTestId("update-applied")).not.toBeInTheDocument();
    expect(sessionStorage.getItem(UPDATE_APPLIED_NOTICE_KEY)).toBeNull();
    expect(reloadSpy).not.toHaveBeenCalled();
    second.unmount();
  });

  it("5b. aviso vacío o corrupto se consume/elimina sin banner ni recarga", async () => {
    sessionStorage.setItem(UPDATE_APPLIED_NOTICE_KEY, "   ");
    const first = renderSystem();
    await flushMicrotasks();
    expect(screen.queryByTestId("update-applied")).not.toBeInTheDocument();
    expect(sessionStorage.getItem(UPDATE_APPLIED_NOTICE_KEY)).toBeNull();
    expect(reloadSpy).not.toHaveBeenCalled();
    first.unmount();

    sessionStorage.setItem(UPDATE_APPLIED_NOTICE_KEY, "{corrupto");
    renderSystem();
    await flushMicrotasks();
    expect(screen.queryByTestId("update-applied")).not.toBeInTheDocument();
    expect(sessionStorage.getItem(UPDATE_APPLIED_NOTICE_KEY)).toBeNull();
    expect(reloadSpy).not.toHaveBeenCalled();
  });

  it("6. un .zip nuevo tras restaurar el aviso limpia el banner y rehabilita Aplicar", async () => {
    saveUpdateAppliedNotice("1.0.7");
    renderSystem();
    await screen.findByTestId("update-applied");
    expect(screen.getByRole("button", { name: "Aplicar actualización" })).toBeDisabled();

    mocks.inspectUpdate.mockResolvedValueOnce({
      ...inspection,
      current_version: "1.0.7",
      target_version: "1.0.8",
    });
    await chooseFile(zipFile("doclenz-update-v1.0.8.zip"));
    await waitFor(() =>
      expect(screen.getByRole("button", { name: "Aplicar actualización" })).toBeEnabled(),
    );
    expect(screen.queryByTestId("update-applied")).not.toBeInTheDocument();
    expect(sessionStorage.getItem(UPDATE_APPLIED_NOTICE_KEY)).toBeNull();
  });

  it("7. ES/EN: el banner restaurado usa el texto traducido de versión aplicada", async () => {
    window.localStorage.setItem("doclenz.locale", "en");
    saveUpdateAppliedNotice("1.0.7");
    renderSystem();
    const banner = await screen.findByTestId("update-applied");
    expect(banner).toHaveTextContent("Update applied. New version: v1.0.7.");
    expect(sessionStorage.getItem(UPDATE_APPLIED_NOTICE_KEY)).toBeNull();
  });

  it("8. helpers tolerantes a SSR y errores de storage", () => {
    vi.stubGlobal("sessionStorage", undefined);
    expect(() => saveUpdateAppliedNotice("1.0.7")).not.toThrow();
    expect(consumeUpdateAppliedNotice()).toBeNull();
    expect(() => clearUpdateAppliedNotice()).not.toThrow();

    let mode: "write" | "read" | "remove" = "write";
    vi.stubGlobal("sessionStorage", {
      getItem: () => {
        if (mode === "read") {
          throw new Error("denegado");
        }
        return mode === "remove" ? "1.0.7" : null;
      },
      setItem: () => {
        if (mode === "write") {
          throw new Error("cuota");
        }
      },
      removeItem: () => {
        if (mode === "remove") {
          throw new Error("denegado");
        }
      },
    });
    expect(() => saveUpdateAppliedNotice("1.0.7")).not.toThrow();
    mode = "read";
    expect(consumeUpdateAppliedNotice()).toBeNull();
    mode = "remove";
    expect(consumeUpdateAppliedNotice()).toBe("1.0.7");
    expect(() => clearUpdateAppliedNotice()).not.toThrow();
  });
});
