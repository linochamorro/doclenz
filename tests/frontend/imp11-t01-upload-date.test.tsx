/**
 * IMP11-T01 · Designer — CA-03 fecha de carga visible en Visor y Biblioteca.
 *
 * Contrato observable:
 * - visor: `<time dateTime>` con `Cargado el YYYY-MM-DD HH:MM` (ES) /
 *   `Uploaded on YYYY-MM-DD HH:MM` (EN), tolerando la ausencia del dato;
 * - biblioteca: columna `Fecha de carga`/`Uploaded` distinta de la fecha de
 *   emisión, valor formateado desde `document.created_at` y tabla envuelta en
 *   `.table-scroll` para no desbordar a 360 px;
 * - i18n ES/EN con claves presentes en ambos diccionarios.
 *
 * Datos 100 % sintéticos; solo se sustituyen hooks HTTP, auth y blobs.
 */

import { render, screen, within } from "@testing-library/react";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { MemoryRouter, Route, Routes } from "../../frontend/node_modules/react-router-dom";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { en, es } from "../../frontend/src/shared/i18n/dictionaries";
import type { TranslationKey } from "../../frontend/src/shared/i18n/dictionaries";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { formatUploadedAt } from "../../frontend/src/shared/ui/timestamp";

interface AnyRecord {
  [key: string]: unknown;
}

/**
 * Formato local independiente para las pruebas de integración: usa el mismo
 * contrato (`YYYY-MM-DD HH:MM`, hora local del entorno) sin depender de UTC ni
 * de la implementación bajo prueba.
 */
function localStamp(iso: string): string {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).formatToParts(new Date(iso));
  const get = (type: Intl.DateTimeFormatPartTypes) =>
    parts.find((part) => part.type === type)?.value ?? "";
  return `${get("year")}-${get("month")}-${get("day")} ${get("hour")}:${get("minute")}`;
}

const mocks = vi.hoisted(() => ({
  details: {} as Record<string, AnyRecord | null>,
  documents: [] as AnyRecord[],
  requestBlob: vi.fn(),
  updateFields: vi.fn(),
  updateReceipt: vi.fn(),
  reextract: vi.fn(),
  deleteDocument: vi.fn(),
}));

vi.mock(import("../../frontend/src/shared/api/hooks"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    useDocument: (id: string) => ({
      data: mocks.details[id] ?? null,
      isPending: false,
      isError: false,
    }),
    useDocuments: () => ({
      data: {
        items: mocks.documents,
        total: mocks.documents.length,
        page: 1,
        page_size: 10,
      },
      isPending: false,
      isError: false,
    }),
    useQuota: () => ({
      data: {
        used_bytes: 1024,
        quota_bytes: 1024 * 1024 * 1024,
        used_mb: 10,
        quota_mb: 1024,
        usage_ratio: 0.01,
        alert_threshold: 0.85,
        blocked: false,
      },
      isPending: false,
      isError: false,
    }),
    useUpdateDocumentFields: () => ({ mutateAsync: mocks.updateFields, isPending: false }),
    useUpdateReceipt: () => ({ mutateAsync: mocks.updateReceipt, isPending: false }),
    useReextractReceipt: () => ({ mutateAsync: mocks.reextract, isPending: false }),
    useDeleteDocument: () => ({ mutateAsync: mocks.deleteDocument, isPending: false }),
    useUploadDocument: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useImportFolder: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useImportBatchSequential: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useProfiles: () => ({
      data: { items: [{ id: "boleta", name: "Boleta" }], total: 1 },
      isPending: false,
      isError: false,
    }),
    useExportReceiptsXlsx: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useCheckDuplicates: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useConfirmBatch: () => ({ mutateAsync: vi.fn(), isPending: false }),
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

vi.mock("../../frontend/src/shared/api/client", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/client")>();
  return {
    ...actual,
    request: vi.fn(),
    requestBlob: mocks.requestBlob,
  };
});

import { LibraryView } from "../../frontend/src/features/library/LibraryView";
import { DocumentView } from "../../frontend/src/features/viewer/DocumentView";

const PREVIEW_ALT_ES = "Vista previa del comprobante";
const DOC_PATH = ["", "documents", "doc-1"].join("/");

function makeReceipt(overrides: AnyRecord = {}): AnyRecord {
  return {
    id: "r-1",
    receipt_type: "boleta",
    series: "B001",
    correlative: "000123",
    receipt_number: "B001-000123",
    issue_date: "2026-01-15",
    issue_time: "10:30",
    due_date: null,
    currency: "PEN",
    payment_method: "Contado",
    issuer_ruc: "20123456789",
    issuer_name: "Empresa Sintética S.A.C.",
    issuer_address: "Av. Sintética 123",
    customer_doc_type: "DNI",
    customer_doc_number: "12345678",
    customer_name: "Cliente Sintético",
    customer_address: "Jr. Sintético 456",
    subtotal: "84.75",
    tax_igv: "15.25",
    discount_amount: "0.00",
    other_charges: "0.00",
    total_amount: "100.00",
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

function makeDetail(overrides: AnyRecord = {}): AnyRecord {
  return {
    id: "doc-1",
    title: "Boleta sintética",
    profile_id: "boleta",
    document_date: "2026-01-15",
    status: "ready",
    page_count: 1,
    uploaded_by: "u-admin",
    created_at: "2026-01-15T10:00:00Z",
    review_status: "draft",
    pages: [{ page_number: 1, text: "Página uno sintética.", image_url: null }],
    chunks: [],
    fields: [{ name: "total", value: "100", page: 1, confidence: 0.9 }],
    receipt: makeReceipt(),
    ...overrides,
  };
}

function makeLibraryDocument(overrides: AnyRecord = {}): AnyRecord {
  return {
    id: "doc-1",
    title: "B001-000123",
    profile_id: "boleta",
    document_date: "2026-01-15",
    status: "ready",
    page_count: 1,
    uploaded_by: "u-admin",
    created_at: "2026-11-10T10:05:00Z",
    review_status: "confirmed",
    receipt: makeReceipt(),
    ...overrides,
  };
}

function renderViewer(initialEntry: string = DOC_PATH) {
  return render(
    <QueryProvider retry={0}>
      <I18nProvider>
        <MemoryRouter initialEntries={[initialEntry]}>
          <Routes>
            <Route path="/documents/:id" element={<DocumentView documentId="doc-1" />} />
          </Routes>
        </MemoryRouter>
      </I18nProvider>
    </QueryProvider>,
  );
}

function renderLibrary(node: ReactNode = <LibraryView />) {
  return render(
    <QueryProvider retry={0}>
      <I18nProvider>
        <MemoryRouter initialEntries={["/library"]}>
          <Routes>
            <Route path="/library" element={node} />
          </Routes>
        </MemoryRouter>
      </I18nProvider>
    </QueryProvider>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  window.localStorage.setItem("doclenz.locale", "es");
  sessionStorage.clear();
  mocks.details = {};
  mocks.documents = [];
  mocks.requestBlob.mockReset();
  mocks.requestBlob.mockResolvedValue({
    blob: new Blob(["preview-sintetica"], { type: "image/png" }),
  });
  Object.defineProperty(URL, "createObjectURL", {
    configurable: true,
    writable: true,
    value: () => "blob:doclenz-imp11-date",
  });
  Object.defineProperty(URL, "revokeObjectURL", {
    configurable: true,
    writable: true,
    value: () => undefined,
  });
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("IMP11-T01 · CA-03 — formatUploadedAt interpreta el instante", () => {
  it("9. ISO con Z se convierte a la zona solicitada", () => {
    expect(formatUploadedAt("2026-12-04T05:13:33Z", "America/Lima")).toBe(
      "2026-12-04 00:13",
    );
  });

  it("10. ISO sin zona se interpreta como UTC", () => {
    expect(formatUploadedAt("2026-12-04T05:13:33", "America/Lima")).toBe(
      "2026-12-04 00:13",
    );
  });

  it("11. ISO con offset conserva el instante correcto", () => {
    expect(formatUploadedAt("2026-12-04T00:13:33-05:00", "America/Lima")).toBe(
      "2026-12-04 00:13",
    );
  });

  it("12. sin timeZone usa la zona local del navegador", () => {
    expect(formatUploadedAt("2026-12-04T05:13:33Z")).toBe(
      localStamp("2026-12-04T05:13:33Z"),
    );
  });

  it("13. valor inválido o vacío devuelve null", () => {
    expect(formatUploadedAt("no-es-fecha")).toBeNull();
    expect(formatUploadedAt("")).toBeNull();
    expect(formatUploadedAt("2026-13-40T99:99:99Z")).toBeNull();
    expect(formatUploadedAt(null)).toBeNull();
    expect(formatUploadedAt(undefined)).toBeNull();
  });
});

describe("IMP11-T01 · CA-03 — fecha de carga en el visor", () => {
  it("1. muestra Cargado el YYYY-MM-DD HH:MM en un <time dateTime> (ES)", async () => {
    mocks.details["doc-1"] = makeDetail();
    renderViewer();
    await screen.findByRole("img", { name: PREVIEW_ALT_ES });

    const expected = localStamp("2026-01-15T10:00:00Z");
    const uploaded = await screen.findByTestId("viewer-uploaded-at");
    expect(uploaded).toHaveTextContent(`Cargado el ${expected}`);
    const time = within(uploaded).getByText(`Cargado el ${expected}`);
    expect(time.tagName).toBe("TIME");
    expect(time).toHaveAttribute("dateTime", "2026-01-15T10:00:00Z");
  });

  it("2. paridad EN: Uploaded on YYYY-MM-DD HH:MM", async () => {
    window.localStorage.setItem("doclenz.locale", "en");
    mocks.details["doc-1"] = makeDetail();
    renderViewer();
    await screen.findByRole("img", { name: "Receipt preview" });

    const expected = localStamp("2026-01-15T10:00:00Z");
    const uploaded = await screen.findByTestId("viewer-uploaded-at");
    expect(uploaded).toHaveTextContent(`Uploaded on ${expected}`);
    expect(within(uploaded).getByText(`Uploaded on ${expected}`).tagName).toBe("TIME");
  });

  it("3. tolera la ausencia de created_at sin renderizar un valor falso", async () => {
    mocks.details["doc-1"] = makeDetail({ created_at: "" });
    renderViewer();
    await screen.findByRole("img", { name: PREVIEW_ALT_ES });

    expect(screen.queryByTestId("viewer-uploaded-at")).not.toBeInTheDocument();
  });

  it("3b. un created_at inválido tampoco renderiza la línea", async () => {
    mocks.details["doc-1"] = makeDetail({ created_at: "no-es-fecha" });
    renderViewer();
    await screen.findByRole("img", { name: PREVIEW_ALT_ES });

    expect(screen.queryByTestId("viewer-uploaded-at")).not.toBeInTheDocument();
  });
});

describe("IMP11-T01 · CA-03 — fecha de carga en la Biblioteca", () => {
  it("4. agrega la columna Fecha de carga distinta de la fecha de emisión (ES)", async () => {
    mocks.documents = [makeLibraryDocument()];
    renderLibrary();

    expect(
      await screen.findByRole("columnheader", { name: "Fecha de carga" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("columnheader", { name: "Fecha de emisión" })).toBeInTheDocument();

    const row = screen.getByRole("row", { name: /B001-000123/ });
    const expectedUpload = localStamp("2026-11-10T10:05:00Z");
    expect(within(row).getByText(expectedUpload)).toBeInTheDocument();
    expect(within(row).getByText("2026-01-15")).toBeInTheDocument();
    expect(within(row).queryByText(expectedUpload)).not.toBe(
      within(row).getByText("2026-01-15"),
    );
  });

  it("5. paridad EN: columna Uploaded e Issue date", async () => {
    window.localStorage.setItem("doclenz.locale", "en");
    mocks.documents = [makeLibraryDocument()];
    renderLibrary();

    expect(await screen.findByRole("columnheader", { name: "Uploaded" })).toBeInTheDocument();
    expect(screen.getByRole("columnheader", { name: "Issue date" })).toBeInTheDocument();
    const row = screen.getByRole("row", { name: /B001-000123/ });
    expect(within(row).getByText(localStamp("2026-11-10T10:05:00Z"))).toBeInTheDocument();
  });

  it("6. sin created_at muestra — y no rompe la tabla", async () => {
    mocks.documents = [makeLibraryDocument({ created_at: "" })];
    renderLibrary();

    const row = await screen.findByRole("row", { name: /B001-000123/ });
    expect(within(row).getByText("—")).toBeInTheDocument();
  });

  it("7. la tabla vive en .table-scroll y la celda no parte la fecha", async () => {
    mocks.documents = [makeLibraryDocument()];
    renderLibrary();
    const table = await screen.findByRole("table");
    expect(table.closest(".table-scroll")).not.toBeNull();

    const css = readFileSync(join(process.cwd(), "src", "styles.css"), "utf8");
    expect(css).toMatch(/\.table-scroll\s*\{[^}]*overflow-x:[^;}]*auto/);
    expect(css).toMatch(/\.cell-timestamp\s*\{[^}]*white-space:\s*nowrap/);
  });
});

describe("IMP11-T01 · CA-03 — claves i18n nuevas", () => {
  it("8. ES/EN comparten las claves y no están vacías", () => {
    const keys: TranslationKey[] = [
      "viewer.uploadedAt",
      "library.table.uploaded",
      "library.table.date",
    ];
    expect(Object.keys(es).sort()).toEqual(Object.keys(en).sort());
    for (const key of keys) {
      expect(es[key].trim()).not.toBe("");
      expect(en[key].trim()).not.toBe("");
    }
    expect(es["viewer.uploadedAt"]).toBe("Cargado el {date}");
    expect(en["viewer.uploadedAt"]).toBe("Uploaded on {date}");
    expect(es["library.table.uploaded"]).toBe("Fecha de carga");
    expect(en["library.table.uploaded"]).toBe("Uploaded");
  });
});
