/**
 * IMP12-T02 · Designer — Pase A (RED → GREEN).
 *
 * Contrato observable cubierto:
 * - CA-03: «Revisar»/«Review» sustituye a «Ver completo»; «Aceptar y guardar
 *   todo el lote»/«Accept & save all» aparece arriba y abajo con la misma
 *   acción y el mismo bloqueo por duplicados; «Guardar lote» desaparece;
 *   «← Volver a Biblioteca» visible y remarcado arriba/abajo, y el visor
 *   conserva el regreso al lote.
 * - CA-06: `ResultCard`/`CitationLink` ya no muestran «Puntuación: …».
 *
 * Datos 100 % sintéticos; solo se sustituyen hooks HTTP, auth y blobs.
 */

import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import {
  MemoryRouter,
  Route,
  Routes,
  useLocation,
} from "../../frontend/node_modules/react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

interface AnyRecord {
  [key: string]: unknown;
}

const STORAGE_KEY = "doclenz.importReviewBatch";
const DOC_PATH = ["", "documents", "doc-1"].join("/");

const mocks = vi.hoisted(() => ({
  request: vi.fn(),
  requestBlob: vi.fn(),
  checkDuplicates: vi.fn(),
  confirmBatch: vi.fn(),
  deleteDocument: vi.fn(),
  uploadDocument: vi.fn(),
  updateFields: vi.fn(),
  updateReceipt: vi.fn(),
  reextract: vi.fn(),
  details: {} as Record<string, AnyRecord>,
}));

vi.mock(import("../../frontend/src/shared/api/hooks"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    useDocument: (id: string) => ({
      data: mocks.details[id] ?? null,
      isPending: false,
      isError: mocks.details[id] === undefined,
    }),
    useUpdateDocumentFields: () => ({ mutateAsync: mocks.updateFields, isPending: false }),
    useUpdateReceipt: () => ({ mutateAsync: mocks.updateReceipt, isPending: false }),
    useReextractReceipt: () => ({ mutateAsync: mocks.reextract, isPending: false }),
    useDeleteDocument: () => ({ mutateAsync: mocks.deleteDocument, isPending: false }),
    useUploadDocument: () => ({ mutateAsync: mocks.uploadDocument, isPending: false }),
    useCheckDuplicates: () => ({ mutateAsync: mocks.checkDuplicates, isPending: false }),
    useConfirmBatch: () => ({ mutateAsync: mocks.confirmBatch, isPending: false }),
  };
});

vi.mock(import("../../frontend/src/features/auth/AuthProvider"), async (importOriginal) => {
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

vi.mock(import("../../frontend/src/shared/api/client"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/client")>();
  return {
    ...actual,
    request: mocks.request,
    requestBlob: mocks.requestBlob,
  };
});

import { ImportReviewView } from "../../frontend/src/features/library/ImportReviewView";
import { CitationLink } from "../../frontend/src/features/search/components/CitationLink";
import { ResultCard } from "../../frontend/src/features/search/components/ResultCard";
import type { SearchResult } from "../../frontend/src/shared/api/v1-planned-types";
import { DocumentView } from "../../frontend/src/features/viewer/DocumentView";
import {
  clearSearchState,
  markSearchRestore,
} from "../../frontend/src/features/search/searchState";

function LocationProbe() {
  const location = useLocation();
  return <div data-testid="location">{location.pathname}</div>;
}

function renderAt(node: ReactNode, initialEntries: string[] = ["/import-review"]) {
  return render(
    <QueryProvider retry={0}>
      <I18nProvider>
        <MemoryRouter initialEntries={initialEntries}>
          <Routes>
            <Route
              path="*"
              element={
                <>
                  {node}
                  <LocationProbe />
                </>
              }
            />
          </Routes>
        </MemoryRouter>
      </I18nProvider>
    </QueryProvider>,
  );
}

function makeReceipt(overrides: AnyRecord = {}): AnyRecord {
  return {
    id: "r-1",
    receipt_type: "factura",
    series: "F001",
    correlative: "00000123",
    receipt_number: "F001-00000123",
    issue_date: "2026-12-01",
    issue_time: "10:30",
    due_date: null,
    currency: "PEN",
    payment_method: "Contado",
    issuer_ruc: "20123456789",
    issuer_name: "Nexo Sintético S.A.C.",
    issuer_address: "Av. Sintética 123",
    customer_doc_type: "DNI",
    customer_doc_number: "12345678",
    customer_name: "Cliente Sintético",
    customer_address: "Jr. Sintético 456",
    subtotal: "100.00",
    tax_igv: "18.00",
    discount_amount: "0.00",
    other_charges: "0.00",
    total_amount: "118.00",
    validation_warnings_json: [],
    is_manually_edited: false,
    items: [
      {
        line_number: 1,
        quantity: "1",
        unit: "UND",
        description: "Producto sintético",
        unit_price: "100.00",
        line_total: "100.00",
      },
    ],
    ...overrides,
  };
}

function makeDetail(id: string, overrides: AnyRecord = {}): AnyRecord {
  return {
    id,
    title: `${id}.pdf`,
    original_filename: `${id}.pdf`,
    mime_type: "application/pdf",
    document_date: "2026-12-01",
    status: "ready",
    page_count: 1,
    uploaded_by: "u-admin",
    created_at: "2026-12-01T10:00:00Z",
    review_status: "draft",
    pages: [{ page_number: 1, text: "Página sintética.", image_url: null }],
    chunks: [],
    fields: [],
    receipt: makeReceipt({ is_manually_edited: overrides.is_manually_edited === true }),
    ...overrides,
  };
}

function storeBatch(documentIds: string[]) {
  sessionStorage.setItem(
    STORAGE_KEY,
    JSON.stringify({
      imported: documentIds.length,
      total_found: documentIds.length,
      imported_documents: documentIds,
      imported_items: documentIds.map((documentId) => ({
        document_id: documentId,
        name: documentId === "draft-1" ? "factura.pdf" : "factura-copia.pdf",
        receipt_type: "factura",
        receipt_number: "F001-00000123",
        validation_warnings: [],
      })),
      skipped: [],
      failed: [],
    }),
  );
}

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
  sessionStorage.removeItem(STORAGE_KEY);
  clearSearchState();
  mocks.details = {};
  for (const mock of Object.values(mocks)) {
    if (typeof mock === "function" && "mockReset" in mock) {
      (mock as ReturnType<typeof vi.fn>).mockReset();
    }
  }
  mocks.request.mockImplementation((method: string, path: string) => {
    const match = /^\/documents\/(.+)$/.exec(path);
    if (method === "GET" && match) {
      return Promise.resolve(makeDetail(match[1]));
    }
    return Promise.reject(new Error(`ruta inesperada: ${method} ${path}`));
  });
  mocks.requestBlob.mockResolvedValue({
    blob: new Blob(["miniatura-sintetica"], { type: "image/png" }),
    filename: null,
    contentType: "image/png",
  });
  Object.defineProperty(URL, "createObjectURL", {
    configurable: true,
    writable: true,
    value: vi.fn(() => "blob:imp12-t02"),
  });
  Object.defineProperty(URL, "revokeObjectURL", {
    configurable: true,
    writable: true,
    value: vi.fn(),
  });
  mocks.checkDuplicates.mockResolvedValue({ items: [] });
  mocks.confirmBatch.mockResolvedValue({ confirmed: 2, document_ids: ["draft-1", "draft-2"] });
  mocks.deleteDocument.mockResolvedValue(undefined);
  mocks.uploadDocument.mockResolvedValue(makeDetail("draft-1"));
  mocks.updateFields.mockResolvedValue(undefined);
  mocks.updateReceipt.mockResolvedValue(undefined);
  mocks.reextract.mockResolvedValue(makeDetail("doc-1"));
});

function duplicateItem() {
  return {
    document_id: "draft-1",
    matches: [
      {
        document_id: "confirmed-9",
        receipt_number: "F001-00000123",
        issuer_name: "Nexo S.A.C.",
        issue_date: "2026-12-01",
        total_amount: "118.00",
        can_replace: true,
      },
    ],
    batch_duplicate_ids: [],
  };
}

describe("IMP12-T02 · CA-03 · etiquetas nuevas en Revisión de lote", () => {
  it("1. ES: «Revisar» por fila, sin «Ver completo» ni «Guardar lote»", async () => {
    storeBatch(["draft-1"]);
    renderAt(<ImportReviewView />);

    expect(
      await screen.findByRole("button", { name: /Revisar factura\.pdf/ }),
    ).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Ver completo/ })).toBeNull();
    expect(screen.queryByText(/Ver completo/)).toBeNull();
    expect(screen.queryByText("Guardar lote")).toBeNull();
    expect(screen.queryByRole("button", { name: "Guardar lote" })).toBeNull();
  });

  it("2. EN: «Review» y «Accept & save all»; sin «View full» ni «Save batch»", async () => {
    window.localStorage.setItem("doclenz.locale", "en");
    storeBatch(["draft-1"]);
    renderAt(<ImportReviewView />);

    expect(
      await screen.findByRole("button", { name: /Review factura\.pdf/ }),
    ).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /View full/ })).toBeNull();
    const accept = screen.getAllByRole("button", { name: "Accept & save all" });
    expect(accept).toHaveLength(2);
    expect(screen.queryByRole("button", { name: "Save batch" })).toBeNull();
  });
});

describe("IMP12-T02 · CA-03 · aceptar todo el lote arriba y abajo", () => {
  it("3. dos acciones con el mismo handler, distinto `data-testid` y mismo bloqueo", async () => {
    storeBatch(["draft-1", "draft-2"]);
    mocks.checkDuplicates.mockResolvedValue({ items: [duplicateItem()] });
    const user = userEvent.setup();

    renderAt(<ImportReviewView />);
    await screen.findByTestId("import-duplicate-badge");

    const top = screen.getByTestId("import-accept-all-top");
    const bottom = screen.getByTestId("import-accept-all-bottom");
    expect(top).toHaveAccessibleName("Aceptar y guardar todo el lote");
    expect(bottom).toHaveAccessibleName("Aceptar y guardar todo el lote");
    expect(top).toBeDisabled();
    expect(bottom).toBeDisabled();

    await user.click(screen.getByRole("button", { name: "Cargar nuevamente" }));
    await waitFor(() => expect(screen.getByTestId("import-accept-all-top")).toBeEnabled());
    expect(screen.getByTestId("import-accept-all-bottom")).toBeEnabled();

    await user.click(screen.getByTestId("import-accept-all-top"));
    await waitFor(() => expect(mocks.confirmBatch).toHaveBeenCalledTimes(1));
    expect(mocks.confirmBatch.mock.calls[0][0]).toMatchObject({
      document_ids: expect.arrayContaining(["draft-1", "draft-2"]),
    });
  });

  it("4. la acción inferior ejecuta el mismo guardado del lote", async () => {
    storeBatch(["draft-1", "draft-2"]);
    const user = userEvent.setup();

    renderAt(<ImportReviewView />);
    const bottom = await screen.findByTestId("import-accept-all-bottom");
    await waitFor(() => expect(bottom).toBeEnabled());
    await user.click(bottom);

    await waitFor(() => expect(mocks.confirmBatch).toHaveBeenCalledTimes(1));
    expect(mocks.confirmBatch.mock.calls[0][0].document_ids).toEqual(
      expect.arrayContaining(["draft-1", "draft-2"]),
    );
  });

  it("5. el bloqueo por duplicados se anuncia una sola vez y deshabilita ambas acciones", async () => {
    storeBatch(["draft-1", "draft-2"]);
    mocks.checkDuplicates.mockResolvedValue({ items: [duplicateItem()] });

    renderAt(<ImportReviewView />);
    await screen.findByTestId("import-duplicate-badge");

    expect(screen.getByTestId("import-save-blocked")).toHaveTextContent(
      "Queda 1 duplicado sin resolver",
    );
    expect(screen.getByTestId("import-accept-all-top")).toBeDisabled();
    expect(screen.getByTestId("import-accept-all-bottom")).toBeDisabled();
  });
});

describe("IMP12-T02 · CA-03 · regreso visible a Biblioteca y al lote", () => {
  it("6. «← Volver a Biblioteca» visible arriba y abajo, remarcado y navegable", async () => {
    storeBatch(["draft-1"]);
    const user = userEvent.setup();

    renderAt(<ImportReviewView />);
    await screen.findByTestId("import-back-to-library-top");

    const top = screen.getByTestId("import-back-to-library-top");
    const bottom = screen.getByTestId("import-back-to-library-bottom");
    for (const button of [top, bottom]) {
      expect(button).toHaveAccessibleName("← Volver a Biblioteca");
      expect(button).toHaveClass("button-back");
    }

    await user.click(top);
    await waitFor(() => expect(screen.getByTestId("location")).toHaveTextContent("/library"));
  });

  it("7. el visor abierto desde el lote mantiene el regreso contextual al lote", async () => {
    mocks.details["doc-1"] = makeDetail("doc-1");
    renderAt(<DocumentView documentId="doc-1" />, [`${DOC_PATH}?from=import-review`]);

    const header = await screen.findByTestId("viewer-back");
    expect(header).toHaveAccessibleName("← Atrás");
    expect(header).toHaveClass("button-back");

    const panel = screen.getByRole("region", { name: "Datos del comprobante" });
    const footer = within(panel).getByRole("button", {
      name: "← Volver a Revisión de lote",
    });
    expect(footer).toHaveClass("button-back");
  });

  it("8. el visor fuera del lote conserva «← Volver a Biblioteca» en el pie", async () => {
    mocks.details["doc-1"] = makeDetail("doc-1");
    renderAt(<DocumentView documentId="doc-1" />, [DOC_PATH]);

    const header = await screen.findByTestId("viewer-back");
    expect(header).toHaveAccessibleName("← Atrás");

    const panel = screen.getByRole("region", { name: "Datos del comprobante" });
    expect(
      within(panel).getByRole("button", { name: "← Volver a Biblioteca" }),
    ).toHaveClass("button-back");
  });
});

describe("IMP13-T02 · Loop 1 · H-01 · fallback de Atrás con restauración de Búsqueda", () => {
  const filters = {
    receipt_type: "",
    date_from: "",
    date_to: "",
    amount_min: "",
    amount_max: "",
    phrase: "",
    mode: "hybrid" as const,
  };

  it("11. «← Atrás» cae a /search cuando hay una restauración pendiente", async () => {
    markSearchRestore({ query: "total", filters, submitted: { query: "total", filters }, page: 2 });
    const user = userEvent.setup();
    mocks.details["doc-1"] = makeDetail("doc-1", { review_status: "confirmed" });

    renderAt(<DocumentView documentId="doc-1" />, [DOC_PATH]);

    await user.click(await screen.findByTestId("viewer-back"));
    expect(screen.getByTestId("location")).toHaveTextContent("/search");
  });

  it("12. desde el lote el fallback sigue siendo /import-review aunque haya flag", async () => {
    markSearchRestore({ query: "total", filters, submitted: { query: "total", filters }, page: 2 });
    const user = userEvent.setup();
    mocks.details["doc-1"] = makeDetail("doc-1", { review_status: "confirmed" });

    renderAt(<DocumentView documentId="doc-1" />, [`${DOC_PATH}?from=import-review`]);

    await user.click(await screen.findByTestId("viewer-back"));
    expect(screen.getByTestId("location")).toHaveTextContent("/import-review");
  });
});

describe("IMP12-T02 · CA-06 · sin «Puntuación» en resultados", () => {
  it("9. `CitationLink` no renderiza la puntuación aunque reciba `score`", () => {
    render(
      <I18nProvider>
        <CitationLink
          documentId="doc-1"
          title="Factura"
          page={1}
          citation="[Factura, página 1, fragmento 0]"
          chunkIndex={0}
          score={0.9231}
          matchType="hybrid"
        />
      </I18nProvider>,
    );

    expect(screen.getByRole("link")).toBeInTheDocument();
    expect(screen.queryByText(/Puntuación/)).toBeNull();
    expect(screen.queryByText(/Score/)).toBeNull();
    expect(screen.queryByText(/0\.9231/)).toBeNull();
    // El tipo de coincidencia sigue siendo información útil de la cita.
    expect(screen.getByText(/Tipo de coincidencia/)).toBeInTheDocument();
  });

  it("10. `ResultCard` con ficha y sin ficha nunca muestra la puntuación", () => {
    const base: SearchResult = {
      document_id: "doc-1",
      title: "Factura F001-00000123",
      page: 1,
      chunk_index: 0,
      snippet: "Total 118.00",
      score: 0.7777,
      citation: "[Factura, página 1, fragmento 0]",
      can_delete: true,
    };

    const withReceipt = render(
      <I18nProvider>
        <ResultCard
          result={{
            ...base,
            receipt: {
              receipt_type: "factura",
              series: "F001",
              correlative: "00000123",
              receipt_number: "F001-00000123",
              issuer_name: "Nexo Sintético S.A.C.",
              issuer_ruc: "20123456789",
              issue_date: "2026-12-01",
              currency: "PEN",
              subtotal: "100.00",
              tax_igv: "18.00",
              total_amount: "118.00",
              matched_items: [],
            } as NonNullable<SearchResult["receipt"]>,
          }}
          terms={["Total"]}
        />
      </I18nProvider>,
    );
    expect(screen.queryByText(/Puntuación/)).toBeNull();
    expect(screen.queryByText(/0\.7777/)).toBeNull();
    withReceipt.unmount();

    render(
      <I18nProvider>
        <ResultCard result={{ ...base, receipt: null }} terms={["Total"]} />
      </I18nProvider>,
    );
    expect(screen.queryByText(/Puntuación/)).toBeNull();
    expect(screen.queryByText(/Score/)).toBeNull();
    expect(screen.queryByText(/0\.7777/)).toBeNull();
  });
});
