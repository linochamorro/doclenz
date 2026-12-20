/**
 * IMP24-T02 · Designer — CA-01: barra de progreso aproximada durante
 * «Aplicar actualización» en Configuración → Sistema.
 *
 * RED → GREEN con datos 100 % sintéticos: etapas 15 → 40 → 45–90 → 100,
 * `<progress>` determinado con ARIA, `role="status"`/`aria-live="polite"`,
 * 100 % pintado antes del banner de éxito, limpieza en error/timeout, botón
 * deshabilitado tras éxito y rehabilitado con un `.zip` nuevo, ES/EN,
 * Claro/Oscuro, 360 px sin overflow y cero gradientes.
 *
 * No usa rutas del host ni toca `temporary/`.
 */

import { readFileSync } from "node:fs";
import { join } from "node:path";

import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "../../frontend/src/shared/api/client";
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
  current_version: "1.0.4",
  target_version: "1.0.5",
  file_count: 12,
  total_bytes: 2048,
  sha256_verified: true,
  is_same_version: false,
  is_downgrade: false,
};

const applied = {
  status: "applied" as const,
  previous_version: "1.0.4",
  target_version: "1.0.5",
  backup_created: true,
  restart_required: false,
};

const restarting = {
  status: "restarting" as const,
  previous_version: "1.0.4",
  target_version: "1.0.5",
  backup_created: true,
  restart_required: true,
};

const mocks = vi.hoisted(() => ({
  status: {
    current_version: "1.0.4",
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
  updateProgressPercentForAttempt,
} from "../../frontend/src/features/settings/components/SystemTab";

function wrap(node: ReactNode) {
  return render(
    <I18nProvider>
      <ThemeProvider>{node}</ThemeProvider>
    </I18nProvider>,
  );
}

function zipFile(name = "doclenz-update-v1.0.5.zip") {
  return new File(["zip-sintetico"], name, { type: "application/zip" });
}

async function flushMicrotasks(rounds = 6) {
  await act(async () => {
    for (let index = 0; index < rounds; index += 1) {
      await Promise.resolve();
    }
  });
}

async function chooseFile(file = zipFile()) {
  const input = screen.getByTestId("settings-update-file") as HTMLInputElement;
  fireEvent.change(input, { target: { files: [file] } });
  await screen.findByTestId("update-inspect-card");
  return file;
}

async function tickPoll() {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(UPDATE_HEALTH_POLL_INTERVAL_MS);
  });
  await flushMicrotasks();
}

function progressBar() {
  const block = screen.getByTestId("update-restarting");
  return within(block).getByRole("progressbar");
}

beforeEach(() => {
  sessionStorage.clear();
  window.localStorage.setItem("doclenz.locale", "es");
  window.localStorage.setItem("doclenz.theme", "light");
  reloadSpy.mockReset();
  mocks.status = { current_version: "1.0.4", update_supported: true, last_update_status: null };
  mocks.refetchStatus.mockReset();
  mocks.refetchStatus.mockImplementation(async () => {
    mocks.status = {
      current_version: "1.0.5",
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
});

describe("IMP24-T02 · CA-01 · barra de progreso de actualización", () => {
  it("1. helper puro: intentos 1..60 suben de 45 a 90 de forma monótona y acotada", () => {
    expect(updateProgressPercentForAttempt(1)).toBe(45);
    expect(updateProgressPercentForAttempt(UPDATE_HEALTH_POLL_MAX_ATTEMPTS)).toBe(90);
    expect(updateProgressPercentForAttempt(0)).toBe(45);
    expect(updateProgressPercentForAttempt(999)).toBe(90);
    let previous = 45;
    for (let attempt = 1; attempt <= UPDATE_HEALTH_POLL_MAX_ATTEMPTS; attempt += 1) {
      const value = updateProgressPercentForAttempt(attempt);
      expect(value).toBeGreaterThanOrEqual(45);
      expect(value).toBeLessThanOrEqual(90);
      expect(value).toBeGreaterThanOrEqual(previous);
      previous = value;
    }
  });

  it("2. etapas 15 → 40 → 45–90 → 100 con <progress> determinado, ARIA y banner posterior", async () => {
    let resolveApply: ((value: typeof restarting) => void) | null = null;
    mocks.applyUpdate.mockImplementation(
      () =>
        new Promise((resolve) => {
          resolveApply = resolve;
        }),
    );
    healthFetch.mockRejectedValue(new Error("servidor reiniciando"));
    const view = wrap(<SystemTab reload={reloadSpy} />);
    await chooseFile();

    vi.useFakeTimers();
    fireEvent.click(screen.getByRole("button", { name: "Aplicar actualización" }));
    const dialog = screen.getByRole("dialog", { name: "Confirmar actualización del sistema" });
    fireEvent.click(within(dialog).getByRole("button", { name: "Sí, aplicar actualización" }));
    await flushMicrotasks();

    // 15 %: envío en curso antes de recibir respuesta.
    const block = screen.getByTestId("update-restarting");
    expect(block).toHaveAttribute("role", "status");
    expect(block).toHaveAttribute("aria-live", "polite");
    const bar = progressBar();
    expect(bar.tagName.toLowerCase()).toBe("progress");
    expect(bar).toHaveAttribute("value", "15");
    expect(bar).toHaveAttribute("max", "100");
    expect(bar).toHaveAttribute("aria-valuenow", "15");
    expect(bar).toHaveAttribute("aria-valuemin", "0");
    expect(bar).toHaveAttribute("aria-valuemax", "100");
    expect(screen.getByTestId("update-progress-label")).toHaveTextContent(
      "Validando paquete y creando respaldo preventivo…",
    );
    expect(screen.getByTestId("update-progress-percent")).toHaveTextContent("15 %");

    // 40 %: el backend responde restarting.
    await act(async () => {
      resolveApply?.(restarting);
      await Promise.resolve();
      await Promise.resolve();
    });
    expect(screen.getByTestId("update-progress-label")).toHaveTextContent(
      "Aplicando actualización y reiniciando DocLenz…",
    );
    expect(screen.getByTestId("update-progress-percent")).toHaveTextContent("40 %");
    expect(progressBar()).toHaveAttribute("value", "40");
    expect(progressBar()).toHaveAttribute("aria-valuenow", "40");

    // 45–90 %: polling mientras el servidor reinicia.
    await tickPoll();
    expect(screen.getByTestId("update-progress-label")).toHaveTextContent(
      "Esperando reconexión del servidor… (45 %)",
    );
    expect(progressBar()).toHaveAttribute("value", "45");
    expect(progressBar()).toHaveAttribute("aria-valuenow", "45");

    const observed: number[] = [];
    for (let attempt = 0; attempt < 4; attempt += 1) {
      await tickPoll();
      observed.push(Number(progressBar().getAttribute("value")));
    }
    expect(observed.every((value) => value >= 45 && value <= 90)).toBe(true);
    expect(Math.max(...observed)).toBeGreaterThan(45);
    expect(screen.getByTestId("update-progress-label")).toHaveTextContent(
      /Esperando reconexión del servidor… \(\d+ %\)/,
    );

    // 100 %: health 200 + status con la versión objetivo; el banner aparece después.
    healthFetch.mockResolvedValue({ ok: true, status: 200 });
    await tickPoll();

    const completed = screen.getByTestId("update-progress-label");
    expect(completed).toHaveTextContent("Actualización completada (100 %).");
    expect(progressBar()).toHaveAttribute("value", "100");
    expect(progressBar()).toHaveAttribute("aria-valuenow", "100");
    expect(progressBar()).toHaveAttribute("aria-valuemax", "100");
    const banner = screen.getByTestId("update-applied");
    expect(banner).toHaveTextContent("Actualización aplicada. Nueva versión: v1.0.5.");
    expect(banner).toHaveAttribute("role", "status");
    expect(
      completed.compareDocumentPosition(banner) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
    expect(screen.getByRole("button", { name: "Aplicar actualización" })).toBeDisabled();
    view.unmount();
  });

  it("3. status applied inmediato pinta 100 % y muestra éxito; el botón queda deshabilitado", async () => {
    const view = wrap(<SystemTab reload={reloadSpy} />);
    await chooseFile();

    fireEvent.click(screen.getByRole("button", { name: "Aplicar actualización" }));
    const dialog = screen.getByRole("dialog", { name: "Confirmar actualización del sistema" });
    fireEvent.click(within(dialog).getByRole("button", { name: "Sí, aplicar actualización" }));

    await screen.findByTestId("update-applied");
    expect(screen.getByTestId("update-progress-label")).toHaveTextContent(
      "Actualización completada (100 %).",
    );
    expect(progressBar()).toHaveAttribute("value", "100");
    expect(progressBar()).toHaveAttribute("aria-valuenow", "100");
    expect(screen.getByTestId("update-applied")).toHaveTextContent(
      "Actualización aplicada. Nueva versión: v1.0.5.",
    );
    expect(mocks.refetchStatus).toHaveBeenCalled();
    expect(screen.getByRole("button", { name: "Aplicar actualización" })).toBeDisabled();
    view.unmount();
  });

  it("4. tras éxito, elegir otro .zip limpia el progreso y rehabilita «Aplicar actualización»", async () => {
    mocks.inspectUpdate.mockResolvedValueOnce(inspection);
    const view = wrap(<SystemTab reload={reloadSpy} />);
    await chooseFile();

    fireEvent.click(screen.getByRole("button", { name: "Aplicar actualización" }));
    const dialog = screen.getByRole("dialog", { name: "Confirmar actualización del sistema" });
    fireEvent.click(within(dialog).getByRole("button", { name: "Sí, aplicar actualización" }));
    await screen.findByTestId("update-applied");
    expect(screen.getByRole("button", { name: "Aplicar actualización" })).toBeDisabled();

    mocks.inspectUpdate.mockResolvedValueOnce({
      ...inspection,
      current_version: "1.0.5",
      target_version: "1.0.6",
    });
    fireEvent.change(screen.getByTestId("settings-update-file"), {
      target: { files: [zipFile("doclenz-update-v1.0.6.zip")] },
    });
    await screen.findByTestId("update-inspect-card");
    await waitFor(() =>
      expect(screen.getByRole("button", { name: "Aplicar actualización" })).toBeEnabled(),
    );
    expect(screen.queryByTestId("update-restarting")).not.toBeInTheDocument();
    expect(screen.queryByTestId("update-applied")).not.toBeInTheDocument();
    view.unmount();
  });

  it("5. un error al aplicar limpia la barra y muestra el error traducido", async () => {
    mocks.applyUpdate.mockRejectedValue(new ApiError(422, "UPDATE_HASH_MISMATCH"));
    const view = wrap(<SystemTab reload={reloadSpy} />);
    await chooseFile();

    fireEvent.click(screen.getByRole("button", { name: "Aplicar actualización" }));
    const dialog = screen.getByRole("dialog", { name: "Confirmar actualización del sistema" });
    fireEvent.click(within(dialog).getByRole("button", { name: "Sí, aplicar actualización" }));

    const alert = await screen.findByTestId("update-apply-error");
    expect(alert).toHaveAttribute("role", "alert");
    expect(alert).toHaveTextContent(
      "La verificación SHA-256 de los archivos falló. El paquete pudo ser alterado.",
    );
    expect(screen.queryByTestId("update-restarting")).not.toBeInTheDocument();
    expect(screen.queryByRole("progressbar")).not.toBeInTheDocument();
    view.unmount();
  });

  it("6. al agotar el tiempo de reconexión limpia la barra y muestra restartTimeout", async () => {
    mocks.applyUpdate.mockResolvedValue(restarting);
    healthFetch.mockRejectedValue(new Error("sin respuesta"));
    const view = wrap(<SystemTab reload={reloadSpy} />);
    await chooseFile();

    vi.useFakeTimers();
    fireEvent.click(screen.getByRole("button", { name: "Aplicar actualización" }));
    const dialog = screen.getByRole("dialog", { name: "Confirmar actualización del sistema" });
    fireEvent.click(within(dialog).getByRole("button", { name: "Sí, aplicar actualización" }));
    await flushMicrotasks();
    expect(screen.getByTestId("update-restarting")).toBeInTheDocument();

    for (let attempt = 0; attempt < UPDATE_HEALTH_POLL_MAX_ATTEMPTS; attempt += 1) {
      await tickPoll();
    }

    expect(healthFetch).toHaveBeenCalledTimes(UPDATE_HEALTH_POLL_MAX_ATTEMPTS);
    expect(screen.queryByTestId("update-restarting")).not.toBeInTheDocument();
    expect(screen.queryByRole("progressbar")).not.toBeInTheDocument();
    const alert = screen.getByTestId("update-apply-error");
    expect(alert).toHaveAttribute("role", "alert");
    expect(alert).toHaveTextContent(
      "DocLenz no volvió a responder a tiempo. Verifica el estado del servicio y recarga la página.",
    );
    view.unmount();
  });

  it("7. ES/EN: traduce las etapas y conserva la barra en tema oscuro", async () => {
    expect(es["settings.system.update.progress.validating"]).toBe(
      "Validando paquete y creando respaldo preventivo…",
    );
    expect(en["settings.system.update.progress.validating"]).toBe(
      "Validating package and creating preventive backup…",
    );
    expect(es["settings.system.update.progress.waiting"]).toBe(
      "Esperando reconexión del servidor… ({percent} %)",
    );
    expect(en["settings.system.update.progress.waiting"]).toBe(
      "Waiting for server reconnection… ({percent} %)",
    );
    expect(es["settings.system.update.progress.completed"]).toBe(
      "Actualización completada ({percent} %).",
    );
    expect(en["settings.system.update.progress.completed"]).toBe(
      "Update completed ({percent} %).",
    );
    expect(Object.keys(es).sort()).toEqual(Object.keys(en).sort());

    window.localStorage.setItem("doclenz.locale", "en");
    window.localStorage.setItem("doclenz.theme", "dark");
    let resolveApply: ((value: typeof applied) => void) | null = null;
    mocks.applyUpdate.mockImplementation(
      () =>
        new Promise((resolve) => {
          resolveApply = resolve;
        }),
    );
    const view = wrap(<SystemTab reload={reloadSpy} />);
    expect(document.documentElement).toHaveAttribute("data-theme", "dark");
    await chooseFile();

    fireEvent.click(screen.getByRole("button", { name: "Apply update" }));
    const dialog = screen.getByRole("dialog", { name: "Confirm system update" });
    fireEvent.click(within(dialog).getByRole("button", { name: "Yes, apply update" }));
    await flushMicrotasks();

    expect(screen.getByTestId("update-progress-label")).toHaveTextContent(
      "Validating package and creating preventive backup…",
    );
    expect(screen.getByTestId("update-progress-percent")).toHaveTextContent("15 %");

    await act(async () => {
      resolveApply?.(applied);
      await Promise.resolve();
      await Promise.resolve();
    });
    expect(
      await screen.findByText("Update applied. New version: v1.0.5."),
    ).toBeInTheDocument();
    expect(screen.getByTestId("update-progress-label")).toHaveTextContent(
      "Update completed (100 %).",
    );
    expect(screen.getByTestId("update-restarting")).toBeInTheDocument();
    view.unmount();
  });

  it("8. CSS: barra sobria sin gradientes, adaptable a 360 px y con tokens Claro/Oscuro", () => {
    const css = readFileSync(join(process.cwd(), "src", "styles.css"), "utf8");
    expect(css).not.toMatch(/linear-gradient|radial-gradient/i);

    const block = css.match(/\.update-progress\s*\{([\s\S]*?)\n\}/);
    expect(block, "bloque .update-progress").not.toBeNull();
    expect(block![1]).toMatch(/min-width:\s*0/);
    expect(block![1]).toMatch(/max-width:\s*100%/);
    expect(block![1]).toMatch(/overflow-wrap:\s*anywhere/);
    expect(block![1]).toMatch(/background:\s*var\(--color-surface\)|var\(--color-tint\)/);
    expect(block![1]).toMatch(/color:\s*var\(--color-foreground\)/);

    const head = css.match(/\.update-progress-head\s*\{([\s\S]*?)\n\}/);
    expect(head, "bloque .update-progress-head").not.toBeNull();
    expect(head![1]).toMatch(/display:\s*flex/);
    expect(head![1]).toMatch(/flex-wrap:\s*wrap/);
    expect(head![1]).toMatch(/min-width:\s*0/);

    const label = css.match(/\.update-progress-label\s*\{([\s\S]*?)\n\}/);
    expect(label, "bloque .update-progress-label").not.toBeNull();
    expect(label![1]).toMatch(/min-width:\s*0/);
    expect(label![1]).toMatch(/overflow-wrap:\s*anywhere/);

    const bar = css.match(/\.update-progress-bar\s*\{([\s\S]*?)\n\}/);
    expect(bar, "bloque .update-progress-bar").not.toBeNull();
    expect(bar![1]).toMatch(/width:\s*100%/);
    expect(bar![1]).toMatch(/appearance:\s*none/);
    expect(bar![1]).toMatch(/background:\s*var\(--color-muted\)/);

    expect(css).toMatch(/\.update-progress-bar::-webkit-progress-value\s*\{[^}]*var\(--color-accent\)/);
    expect(css).toMatch(/\.update-progress-bar::-moz-progress-bar\s*\{[^}]*var\(--color-accent\)/);
    expect(css).toMatch(/\[data-theme="dark"\]\s*\{/);
  });
});
