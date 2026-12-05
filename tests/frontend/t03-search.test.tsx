import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter } from "../../frontend/node_modules/react-router-dom";

import type {
  Profile,
  QueryResponse,
  SearchRequest,
  SearchResult,
} from "../../frontend/src/shared/api/v1-planned-types";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

const mocks = vi.hoisted(() => ({
  searchCalls: [] as SearchRequest[],
  searchData: {
    items: [] as SearchResult[],
    total: 0,
    page: 1,
    page_size: 20,
  },
  searchPending: false,
  searchError: false,
  profiles: [] as Profile[],
  answer: undefined as QueryResponse | undefined,
}));

vi.mock("../../frontend/src/shared/api/hooks", () => ({
  usePickFolder: () => ({ mutateAsync: async () => ({ supported: false, cancelled: false, folder_path: null }), isPending: false }),
  useFolderPreview: () => ({ mutateAsync: async () => ({ folder_name: "", supported_count: 0, ignored_count: 0, files: [], issues: [] }), isPending: false }),
  useBulkUpdateReceipts: () => ({ mutateAsync: async () => ({ updated_ids: [], forbidden_ids: [], not_found_ids: [] }), isPending: false }),
  useSearch: (req: SearchRequest) => {
    mocks.searchCalls.push(req);
    return {
      data: { ...mocks.searchData, page: req.page },
      isPending: mocks.searchPending,
      isError: mocks.searchError,
    };
  },
  useProfiles: () => ({
    data: { items: mocks.profiles, total: mocks.profiles.length },
    isPending: false,
    isError: false,
  }),
  useQueryAnswer: () => ({
    mutateAsync: vi.fn(),
    data: mocks.answer,
    isPending: false,
    isError: false,
  }),
  // IMP6-T02 (CA-05): la búsqueda expone la exportación con filtros activos.
  useExportReceiptsXlsx: () => ({
    mutateAsync: vi.fn(),
    isPending: false,
    isError: false,
    error: null,
  }),
}));

import { SearchView } from "../../frontend/src/features/search/SearchView";

function makeResult(index: number): SearchResult {
  return {
    document_id: `doc-${index}`,
    title: `Factura ${index}`,
    page: 2,
    snippet: "Total emitido por Suiza Labs",
    score: 0.9,
    citation: `[Factura ${index}, pág. 2, frag. 3]`,
    // IMP5-T02 (`A05`): el enlace usa el chunk_index real del DTO.
    chunk_index: 3,
  } as SearchResult;
}

function renderSearch() {
  return render(
    <MemoryRouter initialEntries={["/search"]}>
      <I18nProvider>
        <SearchView />
      </I18nProvider>
    </MemoryRouter>,
  );
}

function lastRequest(): SearchRequest {
  return mocks.searchCalls[mocks.searchCalls.length - 1];
}

describe("F04-T03 · CA-06 — búsqueda híbrida", () => {
  beforeEach(() => {
    window.localStorage.setItem("doclenz.locale", "es");
    mocks.searchCalls = [];
    mocks.searchData = {
      items: [makeResult(1), makeResult(2)],
      total: 9,
      page: 1,
      page_size: 2,
    };
    mocks.searchPending = false;
    mocks.searchError = false;
    mocks.profiles = [
      {
        id: "p1",
        name: "Factura",
        description: null,
        rules: [],
        created_at: "2026-01-01T00:00:00Z",
        updated_at: "2026-01-01T00:00:00Z",
      },
    ];
    mocks.answer = undefined;
  });

  it("combina todos los filtros y envía el SearchRequest correcto", async () => {
    const user = userEvent.setup();
    renderSearch();

    await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "factura");
    await user.selectOptions(
      screen.getByRole("combobox", { name: "Tipo de comprobante" }),
      "factura",
    );
    fireEvent.change(screen.getByLabelText("Fecha desde"), { target: { value: "2026-01-01" } });
    fireEvent.change(screen.getByLabelText("Fecha hasta"), { target: { value: "2026-01-31" } });
    fireEvent.change(screen.getByLabelText("Monto mínimo"), { target: { value: "10" } });
    fireEvent.change(screen.getByLabelText("Monto máximo"), { target: { value: "200" } });
    await user.type(screen.getByRole("textbox", { name: "Frase exacta" }), "Suiza Labs");
    await user.selectOptions(screen.getByRole("combobox", { name: "Modo" }), "lexical");
    await user.click(screen.getByRole("button", { name: "Buscar" }));

    expect(lastRequest()).toMatchObject({
      query: "factura",
      // IMP5-T03 (`B07`): el tipo de comprobante sustituye al selector legacy.
      profile_id: "factura",
      date_from: "2026-01-01",
      date_to: "2026-01-31",
      amount_min: "10",
      amount_max: "200",
      phrase: "Suiza Labs",
      mode: "lexical",
      page: 1,
      page_size: 2,
    });
    // IMP6-T02 (CA-04): «Fecha exacta» sale de la UI y del request.
    expect(lastRequest()).not.toHaveProperty("date_eq");
  });

  it("extrae la frase entre comillas de la consulta hacia el campo phrase", async () => {
    const user = userEvent.setup();
    renderSearch();

    await user.type(
      screen.getByRole("textbox", { name: "Texto de búsqueda" }),
      '"Suiza Labs" contrato',
    );
    await user.click(screen.getByRole("button", { name: "Buscar" }));

    expect(lastRequest().phrase).toBe("Suiza Labs");
    expect(lastRequest().query).toBe("contrato");
  });

  it("muestra toda la paginación con resumen y salta a la última página", async () => {
    const user = userEvent.setup();
    renderSearch();

    // IMP6-T03 (A01): la búsqueda se ejecuta tras un envío válido.
    await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "factura");
    await user.click(screen.getByRole("button", { name: "Buscar" }));

    expect(screen.getByText("1–2 de 9")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Primera" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Anterior" })).toBeDisabled();

    await user.click(screen.getByRole("button", { name: "Última" }));
    expect(screen.getByText("9–9 de 9")).toBeInTheDocument();
    expect(lastRequest().page).toBe(5);
    expect(screen.getByRole("button", { name: "Siguiente" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Última" })).toBeDisabled();

    await user.click(screen.getByRole("button", { name: "Primera" }));
    expect(lastRequest().page).toBe(1);
  });

  it("navega por cita al visor con page y chunk", async () => {
    const user = userEvent.setup();
    mocks.searchData = { items: [makeResult(1)], total: 1, page: 1, page_size: 20 };
    renderSearch();

    await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "factura");
    await user.click(screen.getByRole("button", { name: "Buscar" }));

    const documentId = "doc-1";
    const link = screen.getByRole("link", { name: /Factura 1/ });
    expect(link).toHaveAttribute("href", `/documents/${documentId}?page=2&chunk=3`);
  });

  it("muestra estados vacío, carga y error", async () => {
    const user = userEvent.setup();
    async function submit() {
      await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "factura");
      await user.click(screen.getByRole("button", { name: "Buscar" }));
    }

    mocks.searchPending = true;
    const loading = renderSearch();
    await submit();
    expect(screen.getByRole("status")).toHaveTextContent("Cargando…");
    loading.unmount();

    mocks.searchPending = false;
    mocks.searchError = true;
    const failed = renderSearch();
    await submit();
    expect(screen.getByRole("alert")).toHaveTextContent("No se pudo completar la operación");
    failed.unmount();

    mocks.searchError = false;
    mocks.searchData = { items: [], total: 0, page: 1, page_size: 20 };
    renderSearch();
    await submit();
    expect(screen.getByText("Sin coincidencias")).toBeInTheDocument();
  });
});
