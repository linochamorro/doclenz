/**
 * IMP23-T02 · Designer — `CA-02`: corrida de Evals con
 * `503 OCR_MODEL_UNAVAILABLE`.
 *
 * RED → GREEN con datos sintéticos: la alerta muestra el mensaje accionable
 * ES/EN del motor OCR y conserva el genérico para el resto de fallos.
 */

import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "../../frontend/src/shared/api/client";
import type { EvalsMetrics, EvalsRun } from "../../frontend/src/shared/api/v1-planned-types";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

const metrics: EvalsMetrics = {
  ocr_cer: 0.0312,
  ocr_wer: 0.084,
  extraction_accuracy: 0.921,
  recall_at_k: 0.87,
  mrr: 0.64,
  citation_accuracy: 0.95,
};

function makeRun(id: string): EvalsRun {
  return {
    id,
    status: "completed",
    created_at: "2026-11-21T10:00:00Z",
    started_at: null,
    finished_at: null,
    summary: metrics,
  };
}

const mocks = vi.hoisted(() => ({
  runs: [] as EvalsRun[],
  detail: null as EvalsRun | null,
  create: vi.fn(),
  authUser: null as { id: string; role: string } | null,
}));

vi.mock("../../frontend/src/shared/api/hooks", () => ({
  useEvalsRuns: () => ({
    data: { items: mocks.runs, total: mocks.runs.length },
    isPending: false,
    isError: false,
  }),
  useEvalsRun: () => ({ data: mocks.detail, isPending: false, isError: false }),
  useCreateEvalsRun: () => ({ mutateAsync: mocks.create, isPending: false }),
}));

vi.mock("../../frontend/src/features/auth/AuthProvider", () => ({
  useAuth: () => ({
    user: mocks.authUser,
    isAuthenticated: mocks.authUser !== null,
    isLoading: false,
    login: vi.fn(),
    logout: vi.fn(),
  }),
}));

import { EvalsView } from "../../frontend/src/features/evals/EvalsView";

const OCR_ES =
  "El motor OCR local no está disponible. Reinstala o actualiza DocLenz para aprovisionar los modelos.";
const OCR_EN =
  "The local OCR engine is unavailable. Reinstall or update DocLenz to provision the required models.";
const GENERIC_ES = "No se pudo ejecutar la corrida.";
const GENERIC_EN = "The run could not be executed.";

function renderEvals() {
  return render(
    <I18nProvider>
      <EvalsView />
    </I18nProvider>,
  );
}

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
  mocks.runs = [makeRun("run-1")];
  mocks.detail = makeRun("run-1");
  mocks.create.mockReset();
  mocks.authUser = { id: "u-admin", role: "admin" };
});

describe("IMP23-T02 · CA-02 · Evals con OCR_MODEL_UNAVAILABLE", () => {
  it("1. 503 OCR_MODEL_UNAVAILABLE muestra el mensaje específico ES en la alerta", async () => {
    const user = userEvent.setup();
    mocks.create.mockRejectedValue(new ApiError(503, "OCR_MODEL_UNAVAILABLE"));
    renderEvals();

    await user.click(screen.getByRole("button", { name: "Ejecutar corrida" }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(OCR_ES);
    expect(alert).not.toHaveTextContent(GENERIC_ES);
  });

  it("2. 503 OCR_MODEL_UNAVAILABLE muestra el mensaje específico EN", async () => {
    window.localStorage.setItem("doclenz.locale", "en");
    const user = userEvent.setup();
    mocks.create.mockRejectedValue(new ApiError(503, "OCR_MODEL_UNAVAILABLE"));
    renderEvals();

    await user.click(screen.getByRole("button", { name: "Run evals" }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(OCR_EN);
    expect(alert).not.toHaveTextContent(GENERIC_EN);
  });

  it("3. otros errores conservan el mensaje genérico de la corrida", async () => {
    const user = userEvent.setup();
    mocks.create.mockRejectedValue(new ApiError(500, "Internal Server Error"));
    renderEvals();

    await user.click(screen.getByRole("button", { name: "Ejecutar corrida" }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(GENERIC_ES);
    expect(alert).not.toHaveTextContent(OCR_ES);
  });
});
