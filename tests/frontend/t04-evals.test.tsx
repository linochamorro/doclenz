import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type {
  EvalsMetrics,
  EvalsRun,
} from "../../frontend/src/shared/api/v1-planned-types";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

const metrics: EvalsMetrics = {
  ocr_cer: 0.0312,
  ocr_wer: 0.084,
  extraction_accuracy: 0.921,
  recall_at_k: 0.87,
  mrr: 0.64,
  citation_accuracy: 0.95,
};

function makeRun(id: string, summary: EvalsMetrics | null): EvalsRun {
  return {
    id,
    status: "completed",
    created_at: "2026-11-21T10:00:00Z",
    started_at: null,
    finished_at: null,
    summary,
  };
}

const mocks = vi.hoisted(() => ({
  runs: [] as EvalsRun[],
  detail: null as EvalsRun | null,
  lastDetailId: "",
  listPending: false,
  listError: false,
  detailPending: false,
  create: vi.fn(),
  authUser: null as { id: string; role: string } | null,
}));

vi.mock("../../frontend/src/shared/api/hooks", () => ({
  useEvalsRuns: () => ({
    data: { items: mocks.runs, total: mocks.runs.length },
    isPending: mocks.listPending,
    isError: mocks.listError,
  }),
  useEvalsRun: (id: string) => {
    mocks.lastDetailId = id;
    return { data: mocks.detail, isPending: mocks.detailPending, isError: false };
  },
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

function renderEvals() {
  return render(
    <I18nProvider>
      <EvalsView />
    </I18nProvider>,
  );
}

describe("F04-T04 · CA-08 — panel de Evals", () => {
  beforeEach(() => {
    window.localStorage.setItem("doclenz.locale", "es");
    mocks.runs = [makeRun("run-1", metrics)];
    mocks.detail = makeRun("run-1", metrics);
    mocks.lastDetailId = "";
    mocks.listPending = false;
    mocks.listError = false;
    mocks.detailPending = false;
    mocks.create.mockReset();
    mocks.authUser = { id: "u-admin", role: "admin" };
  });

  it("muestra los cuatro grupos de métricas con sus valores y la tabla de historial", () => {
    renderEvals();

    expect(screen.getByRole("heading", { name: "OCR" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Extracción" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Recuperación" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Citas" })).toBeInTheDocument();

    expect(screen.getByText("3.1 %")).toBeInTheDocument(); // CER
    expect(screen.getByText("8.4 %")).toBeInTheDocument(); // WER
    expect(screen.getByText("92.1 %")).toBeInTheDocument(); // precisión/recall
    expect(screen.getByText("87.0 %")).toBeInTheDocument(); // Recall@K
    expect(screen.getByText("64.0 %")).toBeInTheDocument(); // MRR
    expect(screen.getByText("95.0 %")).toBeInTheDocument(); // grounding

    expect(screen.getByRole("columnheader", { name: "ID" })).toBeInTheDocument();
    expect(screen.getByRole("columnheader", { name: "Estado" })).toBeInTheDocument();
  });

  it("muestra el estado vacío cuando no hay corridas", () => {
    mocks.runs = [];
    renderEvals();

    expect(screen.getByText("Todavía no hay corridas.")).toBeInTheDocument();
    expect(screen.getByRole("status")).toBeInTheDocument();
  });

  it("muestra el estado de carga", () => {
    mocks.listPending = true;
    renderEvals();

    expect(screen.getByRole("status")).toHaveTextContent("Cargando…");
  });

  it("muestra el estado de error", () => {
    mocks.listError = true;
    renderEvals();

    expect(screen.getByRole("alert")).toHaveTextContent("No se pudo completar la operación");
  });

  it("permite ejecutar una corrida solo al administrador", async () => {
    const user = userEvent.setup();
    renderEvals();

    await user.click(screen.getByRole("button", { name: "Ejecutar corrida" }));
    expect(mocks.create).toHaveBeenCalledTimes(1);
  });

  it("muestra aviso de solo lectura y oculta la ejecución al usuario", () => {
    mocks.authUser = { id: "u-user", role: "user" };
    renderEvals();

    expect(screen.queryByRole("button", { name: "Ejecutar corrida" })).not.toBeInTheDocument();
    expect(
      screen.getByText(/Solo puedes ver los resultados/),
    ).toBeInTheDocument();
    // El historial y las métricas siguen visibles para el usuario.
    expect(screen.getByRole("heading", { name: "OCR" })).toBeInTheDocument();
  });

  it("carga el detalle de la corrida seleccionada", async () => {
    const user = userEvent.setup();
    mocks.runs = [makeRun("run-1", metrics), makeRun("run-2", metrics)];
    mocks.detail = makeRun("run-2", metrics);
    renderEvals();

    expect(mocks.lastDetailId).toBe("run-1");
    await user.click(screen.getByRole("button", { name: "run-2" }));
    expect(mocks.lastDetailId).toBe("run-2");
  });
});
