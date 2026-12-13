/**
 * IMP-T03 · CA-07 / CA-08 — Biblioteca de comprobantes, importación traducida,
 * visor con ficha editable + ítems, búsqueda/consulta/Evals adaptados y
 * calidad visual (Dirección A, 0 gradientes, WCAG AA, paridad ES/EN).
 *
 * RED → GREEN → REFACTOR. Sin muletas: se comprueba el DOM renderizado, el
 * payload enviado a los hooks y el contenido real de los diccionarios/fuentes.
 * Las expresiones regulares se construyen en tiempo de ejecución (P4 = 0).
 */

import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "../../frontend/src/shared/api/client";
import { reasonTranslationKey } from "../../frontend/src/features/library/importFolder";
import { en, es, type TranslationKey } from "../../frontend/src/shared/i18n/dictionaries";
import { MemoryRouter } from "../../frontend/node_modules/react-router-dom";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

interface AnyRecord {
  [key: string]: unknown;
}

const rx = (pattern: string): RegExp => new RegExp(pattern, "i");

const receiptFactura: AnyRecord = {
  id: "r1",
  receipt_type: "factura",
  series: "F001",
  correlative: "00012345",
  receipt_number: "F001-00012345",
  issue_date: "2026-11-20",
  issue_time: "10:35",
  due_date: "2026-11-30",
  currency: "PEN",
  payment_method: "Contado",
  issuer_ruc: "20123456789",
  issuer_name: "Proveedor S.A.C.",
  issuer_address: "Av. Principal 123, Lima",
  customer_doc_type: "RUC",
  customer_doc_number: "20987654321",
  customer_name: "Cliente S.A.C.",
  customer_address: "Jr. Secundario 456",
  subtotal: "100.00",
  tax_igv: "18.00",
  discount_amount: "0.00",
  other_charges: "0.00",
  total_amount: "118.00",
  extraction_confidence: 0.86,
  validation_warnings_json: ["TOTAL_MISMATCH", "INVALID_RUC_CHECK_DIGIT"],
  is_manually_edited: false,
  items: [
    {
      line_number: 1,
      quantity: "2",
      unit: "UND",
      description: "Lápices",
      unit_price: "10.00",
      line_total: "20.00",
    },
  ],
};

const receiptBoleta: AnyRecord = {
  ...receiptFactura,
  id: "r2",
  receipt_type: "boleta",
  receipt_number: "B002-00000007",
  issuer_name: "Bodega Ñandú",
  total_amount: "59.90",
  currency: "USD",
  validation_warnings_json: [],
};

const docFactura: AnyRecord = {
  id: "doc-1",
  title: "Factura F001-00012345 — Proveedor S.A.C.",
  profile_id: "factura",
  document_date: "2026-11-20",
  status: "ready",
  page_count: 1,
  uploaded_by: "u-admin",
  created_at: "2026-11-20T10:35:00Z",
  receipt: receiptFactura,
};

const docBoleta: AnyRecord = {
  ...docFactura,
  id: "doc-2",
  title: "Boleta B002-00000007 — Bodega Ñandú",
  profile_id: "boleta",
  uploaded_by: "u-user",
  receipt: receiptBoleta,
};

const mocks = vi.hoisted(() => ({
  docs: { items: [] as AnyRecord[], total: 0, page: 1, page_size: 10 },
  /** IMP5-T03 (`M07`): el filtro viaja al servidor vía `profile_id`. */
  listDocuments: (params?: { profile_id?: string | null }) => {
    const all = mocks.docs;
    if (!params?.profile_id) {
      return all;
    }
    const items = all.items.filter(
      (item) => (item.profile_id ?? item.receipt?.receipt_type) === params.profile_id,
    );
    return { ...all, items, total: items.length };
  },
  upload: vi.fn(),
  remove: vi.fn(),
  updateReceipt: vi.fn(),
  reextractReceipt: vi.fn(),
  importMock: vi.fn(),
  role: "admin" as "admin" | "user" | null,
  userId: "u-admin",
  detail: null as AnyRecord | null,
  searchCalls: [] as AnyRecord[],
  searchData: { items: [] as AnyRecord[], total: 0, page: 1, page_size: 20 },
  evalsRuns: [] as AnyRecord[],
  evalsDetail: null as AnyRecord | null,
}));

/** `UNREADABLE_RECEIPT` ahora navega a `/unreadable-review` con el `File` en
 * memoria en lugar de mostrar una alerta en la Biblioteca. */
const storeMock = vi.hoisted(() => vi.fn((file: File) => `key-${file.name}`));
const navigateMock = vi.hoisted(() => vi.fn());

vi.mock(import("../../frontend/src/shared/api/client"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/client")>();
  return { ...actual, storeUnreadableFile: storeMock };
});

vi.mock(import("../../frontend/node_modules/react-router-dom"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("react-router-dom")>();
  return { ...actual, useNavigate: () => navigateMock };
});

vi.mock("../../frontend/src/shared/api/hooks", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    useDocuments: (params?: { profile_id?: string | null }) => ({
      data: mocks.listDocuments(params),
      isPending: false,
      isError: false,
    }),
    useQuota: () => ({
      data: { used_mb: 10, quota_mb: 512, usage_ratio: 0.02, blocked: false },
      isPending: false,
      isError: false,
    }),
    useProfiles: () => ({
      data: {
        items: [
          { id: "boleta", name: "Boleta" },
          { id: "factura", name: "Factura" },
        ],
        total: 2,
      },
    }),
    useUploadDocument: () => ({ mutateAsync: mocks.upload, isPending: false }),
    useImportFolder: () => ({ mutateAsync: mocks.importMock, isPending: false }),
    useDeleteDocument: () => ({ mutateAsync: mocks.remove, isPending: false }),
    useDocument: () => ({ data: mocks.detail, isPending: false, isError: false }),
    useUpdateDocumentFields: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useUpdateReceipt: () => ({ mutateAsync: mocks.updateReceipt, isPending: false }),
    useReextractReceipt: () => ({ mutateAsync: mocks.reextractReceipt, isPending: false }),
    useSearch: (req: AnyRecord) => {
      mocks.searchCalls.push(req);
      return {
        data: { ...mocks.searchData, page: req.page },
        isPending: false,
        isError: false,
      };
    },
    useQueryAnswer: () => ({
      mutateAsync: vi.fn(),
      data: undefined,
      isPending: false,
      isError: false,
    }),
    useEvalsRuns: () => ({
      data: { items: mocks.evalsRuns, total: mocks.evalsRuns.length },
      isPending: false,
      isError: false,
    }),
    useEvalsRun: () => ({ data: mocks.evalsDetail, isPending: false, isError: false }),
    useCreateEvalsRun: () => ({ mutateAsync: vi.fn(), isPending: false }),
  };
});

vi.mock("../../frontend/src/features/auth/AuthProvider", () => ({
  useAuth: () => ({
    user: mocks.role
      ? { id: mocks.userId, role: mocks.role, display_name: "Ana Admin" }
      : null,
    isAuthenticated: mocks.role !== null,
    isLoading: false,
    login: vi.fn(),
    logout: vi.fn(),
  }),
}));

import { LibraryView } from "../../frontend/src/features/library/LibraryView";
import { EvalsView } from "../../frontend/src/features/evals/EvalsView";
import { SearchView } from "../../frontend/src/features/search/SearchView";
import { DocumentView } from "../../frontend/src/features/viewer/DocumentView";

function wrap(node: React.ReactNode) {
  return (
    <QueryProvider>
      <MemoryRouter initialEntries={["/"]}>
        <I18nProvider>{node}</I18nProvider>
      </MemoryRouter>
    </QueryProvider>
  );
}

function renderLibrary() {
  return render(wrap(<LibraryView />));
}

function renderViewer() {
  return render(wrap(<DocumentView documentId="doc-1" />));
}

async function uploadFile(name = "factura.pdf") {
  const input = document.querySelector('input[type="file"]') as HTMLInputElement;
  expect(input).not.toBeNull();
  const file = new File(["%PDF-1.4"], name, { type: "application/pdf" });
  fireEvent.change(input, { target: { files: [file] } });
  await waitFor(() => expect(mocks.upload).toHaveBeenCalledTimes(1));
}

describe("IMP-T03 · CA-07 · biblioteca, importación y visor de comprobantes", () => {
  beforeEach(() => {
    window.localStorage.setItem("doclenz.locale", "es");
    mocks.role = "admin";
    mocks.userId = "u-admin";
    mocks.docs = { items: [], total: 0, page: 1, page_size: 10 };
    mocks.upload.mockReset();
    mocks.upload.mockResolvedValue(docFactura);
    mocks.remove.mockReset();
    mocks.updateReceipt.mockReset();
    mocks.updateReceipt.mockResolvedValue(receiptFactura);
    mocks.reextractReceipt.mockReset();
    mocks.reextractReceipt.mockResolvedValue(docFactura);
    mocks.importMock.mockReset();
    mocks.detail = {
      ...docFactura,
      title: "Factura F001-00012345 — Proveedor S.A.C.",
      pages: [{ page_number: 1, text: "Factura electrónica\n\nTotal 118.00", image_url: null }],
      fields: [],
      receipt: { ...receiptFactura, items: [...receiptFactura.items] },
    };
  });

  /* ------------------------------- Biblioteca -------------------------------- */

  it("1. no expone selector de perfil en la subida y restringe accept a PDF/imágenes", () => {
    renderLibrary();
    expect(screen.queryByLabelText("Perfil documental")).not.toBeInTheDocument();
    const input = document.querySelector('input[type="file"]') as HTMLInputElement;
    expect(input.getAttribute("accept")).toMatch(rx("application/pdf"));
    expect(input.getAttribute("accept")).toMatch(rx("image/"));
  });

  it("2. filtra la biblioteca por Todos / Boletas / Facturas", async () => {
    mocks.docs = {
      items: [docFactura, docBoleta],
      total: 2,
      page: 1,
      page_size: 10,
    };
    const user = userEvent.setup();
    renderLibrary();

    expect(await screen.findByText("Factura")).toBeInTheDocument();
    expect(screen.getByText("Boleta")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Boletas" }));
    expect(screen.getByText("Boleta")).toBeInTheDocument();
    expect(screen.queryByText("Factura")).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Facturas" }));
    expect(screen.getByText("Factura")).toBeInTheDocument();
    expect(screen.queryByText("Boleta")).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Todos" }));
    expect(screen.getByText("Factura")).toBeInTheDocument();
    expect(screen.getByText("Boleta")).toBeInTheDocument();
  });

  it("3. muestra badge, serie-número, emisor+RUC, fecha y moneda+total por comprobante", async () => {
    mocks.docs = { items: [docFactura], total: 1, page: 1, page_size: 10 };
    renderLibrary();

    expect(await screen.findByText("Factura")).toBeInTheDocument();
    expect(screen.getByText("F001-00012345")).toBeInTheDocument();
    expect(screen.getByText("Proveedor S.A.C.")).toBeInTheDocument();
    expect(screen.getByText("20123456789")).toBeInTheDocument();
    expect(screen.getByText("20-11-2026")).toBeInTheDocument();
    expect(screen.getByText(rx("PEN"))).toBeInTheDocument();
    expect(screen.getByText(rx("118\\.00"))).toBeInTheDocument();
  });

  it("4. muestra borrado solo para admin o documento propio (RBAC)", async () => {
    mocks.docs = { items: [docFactura, docBoleta], total: 2, page: 1, page_size: 10 };
    const admin = renderLibrary();
    const adminDeletes = await screen.findAllByRole("button", { name: rx("eliminar") });
    expect(adminDeletes).toHaveLength(2);
    admin.unmount();

    mocks.role = "user";
    mocks.userId = "u-user";
    const userView = renderLibrary();
    const userDeletes = await screen.findAllByRole("button", { name: rx("eliminar") });
    expect(userDeletes).toHaveLength(1);
    userView.unmount();

    mocks.role = null;
    const anonymous = renderLibrary();
    expect(await screen.findByText("Factura")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: rx("eliminar") })).not.toBeInTheDocument();
  });

  it("5. traduce NOT_A_RECEIPT con aviso claro en ES", async () => {
    mocks.upload.mockRejectedValue(new ApiError(422, "NOT_A_RECEIPT"));
    renderLibrary();
    await uploadFile("carta.pdf");

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("no corresponde a una boleta ni a una factura");
  });

  it("6. UNREADABLE_RECEIPT: navega a /unreadable-review con el File en memoria", async () => {
    mocks.upload.mockRejectedValue(new ApiError(422, "UNREADABLE_RECEIPT"));
    renderLibrary();
    await uploadFile("borrosa.png");

    await waitFor(() => expect(storeMock).toHaveBeenCalledTimes(1));
    expect(storeMock).toHaveBeenCalledWith(expect.any(File));
    await waitFor(() =>
      expect(navigateMock).toHaveBeenCalledWith(
        expect.stringMatching(/^\/unreadable-review\?file=/),
      ),
    );
    // No se muestra una alerta de rechazo en la Biblioteca: se navega a la
    // vista de revisión de archivo ilegible.
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("7. traduce UNSUPPORTED_MEDIA_TYPE indicando solo PDF/imágenes", async () => {
    mocks.upload.mockRejectedValue(new ApiError(415, "UNSUPPORTED_MEDIA_TYPE"));
    renderLibrary();
    await uploadFile("nota.txt");

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(rx("solo se aceptan archivos pdf e imágenes"));
  });

  it("8. mantiene paridad ES/EN de los tres avisos de rechazo", () => {
    const codes = ["NOT_A_RECEIPT", "UNREADABLE_RECEIPT", "UNSUPPORTED_MEDIA_TYPE"];
    for (const code of codes) {
      const key = `receipt.error.${code}` as TranslationKey;
      expect(es[key]).toBeTruthy();
      expect(en[key]).toBeTruthy();
      expect(es[key].trim()).not.toBe("");
      expect(en[key].trim()).not.toBe("");
    }
    expect(es["receipt.error.UNREADABLE_RECEIPT"]).toMatch(rx("calidad"));
    expect(en["receipt.error.UNREADABLE_RECEIPT"]).toMatch(rx("quality"));
  });

  /* --------------------------- Importar carpeta ------------------------------ */

  it("9. traduce NOT_A_RECEIPT y UNREADABLE_RECEIPT en el resumen de importación", async () => {
    mocks.importMock.mockResolvedValue({
      imported: 1,
      total_found: 3,
      imported_documents: ["ok.pdf"],
      skipped: [{ name: "carta.pdf", reason: "NOT_A_RECEIPT" }],
      failed: [{ name: "borrosa.png", reason: "UNREADABLE_RECEIPT" }],
    });
    renderLibrary();
    await userEvent.setup().click(screen.getByRole("button", { name: "Importar carpeta" }));
    const dialog = screen.getByRole("dialog");
    fireEvent.change(within(dialog).getByLabelText("Ruta de la carpeta"), {
      target: { value: "Datos/2026" },
    });
    await userEvent.setup().click(within(dialog).getByRole("button", { name: "Importar" }));

    const summary = await screen.findByTestId("import-folder-summary");
    await waitFor(() => {
      expect(within(summary).getByText(rx("no corresponde a una boleta ni a una factura"))).toBeInTheDocument();
    });
    expect(within(summary).getByText(rx("mayor calidad"))).toBeInTheDocument();
  });

  it("10. todo código de motivo del resumen tiene traducción ES/EN dedicada", () => {
    const codes = [
      "NOT_A_RECEIPT",
      "UNREADABLE_RECEIPT",
      "UNSUPPORTED_MEDIA_TYPE",
      "FILE_TOO_LARGE",
      "QUOTA_EXCEEDED",
      "OCR_FAILED",
    ];
    const unknownEs = es["library.importFolder.reason.UNKNOWN"];
    for (const code of codes) {
      const key = reasonTranslationKey(code);
      expect(es[key]).toBeTruthy();
      expect(en[key]).toBeTruthy();
      expect(es[key]).not.toBe(unknownEs);
    }
  });

  /* --------------------------------- Visor ----------------------------------- */

  it("11. renderiza la ficha Datos del comprobante con cabecera, emisor, cliente y montos", async () => {
    renderViewer();
    // En modo confirmado (read), se muestra el título de la sección
    expect(await screen.findByText(rx("datos del comprobante|Datos del comprobante"))).toBeInTheDocument();

    const labels = [
      rx("tipo de comprobante"),
      rx("serie"),
      rx("correlativo"),
      rx("fecha de emisión"),
      rx("hora"),
      rx("vencimiento"),
      rx("moneda"),
      rx("forma de pago"),
      rx("ruc del emisor"),
      rx("razón social del emisor"),
      rx("dirección del emisor"),
      rx("tipo de documento del cliente"),
      rx("número de documento del cliente"),
      rx("nombre del cliente"),
      rx("dirección del cliente"),
      rx("subtotal"),
      rx("igv"),
      rx("descuentos"),
      rx("otros cargos"),
      rx("total"),
    ];
    for (const label of labels) {
      expect(screen.getAllByText(label).length).toBeGreaterThan(0);
    }
  });

  it("12. muestra las alertas de validación del comprobante de forma visible", async () => {
    renderViewer();
    // La región de alertas puede tener nombre "alertas de validación" o similar
    const region = await screen.findByRole("region", { name: rx("alertas de validación|validation warnings") });
    expect(within(region).getByText(rx("el total no coincide"))).toBeInTheDocument();
    expect(within(region).getByText(rx("dígito verificador del ruc"))).toBeInTheDocument();
  });

  it("13. tabla de ítems editable: cambia cantidad, añade fila y elimina fila", async () => {
    const user = userEvent.setup();
    renderViewer();
    const table = await screen.findByRole("table", { name: rx("ítems del comprobante|receipt line items") });

    const quantity = within(table).getByLabelText("Cantidad 1");
    await user.clear(quantity);
    await user.type(quantity, "5");
    expect(quantity).toHaveValue("5");

    await user.click(screen.getByRole("button", { name: rx("añadir ítem|add line item") }));
    await waitFor(() => {
      expect(within(screen.getByRole("table", { name: rx("ítems del comprobante|receipt line items") })).getAllByRole("row")).toHaveLength(3);
    });

    await user.click(within(screen.getByRole("table", { name: rx("ítems del comprobante|receipt line items") })).getByRole("button", { name: rx("eliminar fila 2|remove row 2") }));
    await waitFor(() => {
      expect(within(screen.getByRole("table", { name: rx("ítems del comprobante|receipt line items") })).getAllByRole("row")).toHaveLength(2);
    });
  });

  it("14. guarda la ficha completa vía useUpdateReceipt", async () => {
    const user = userEvent.setup();
    renderViewer();

    const issuer = await screen.findByLabelText(rx("razón social del emisor"));
    await user.clear(issuer);
    await user.type(issuer, "Proveedor Editado S.A.C.");
    await user.click(screen.getByRole("button", { name: rx("Guardar|Save") }));

    await waitFor(() => expect(mocks.updateReceipt).toHaveBeenCalledTimes(1));
    const payload = mocks.updateReceipt.mock.calls[0][0] as AnyRecord;
    expect(payload.receipt_type).toBe("factura");
    expect(payload.issuer_name).toBe("Proveedor Editado S.A.C.");
    expect(Array.isArray(payload.items)).toBe(true);
    expect(payload.items[0]).toMatchObject({ line_number: 1, description: "Lápices" });
  });

  it("15. conserva el valor editado tras volver a montar (equivalente a F5)", async () => {
    const user = userEvent.setup();
    const first = renderViewer();
    const issuer = await screen.findByLabelText(rx("razón social del emisor"));
    await user.clear(issuer);
    await user.type(issuer, "Persistido S.A.C.");
    await user.click(screen.getByRole("button", { name: rx("Guardar|Save") }));
    await waitFor(() => expect(mocks.updateReceipt).toHaveBeenCalledTimes(1));
    first.unmount();

    mocks.detail = {
      ...(mocks.detail as AnyRecord),
      receipt: { ...receiptFactura, issuer_name: "Persistido S.A.C." },
    };
    renderViewer();
    expect(await screen.findByLabelText(rx("razón social del emisor"))).toHaveValue("Persistido S.A.C.");
  });
});

describe("IMP-T03 · CA-08 · búsqueda, Evals y calidad visual", () => {
  beforeEach(() => {
    window.localStorage.setItem("doclenz.locale", "es");
    mocks.role = "admin";
    mocks.searchCalls = [];
    mocks.searchData = { items: [], total: 0, page: 1, page_size: 20 };
    mocks.evalsRuns = [
      { id: "run-1", status: "completed", created_at: "2026-11-23T10:00:00Z" },
    ];
    mocks.evalsDetail = {
      id: "run-1",
      status: "completed",
      created_at: "2026-11-23T10:00:00Z",
      summary: {
        ocr_cer: 0.01,
        ocr_wer: 0.02,
        extraction_accuracy: 0.9,
        recall_at_k: 0.8,
        mrr: 0.7,
        citation_accuracy: 0.95,
      },
    };
  });

  it("16. búsqueda ofrece Todos/Boleta/Factura, rango de fechas y de montos", async () => {
    render(wrap(<SearchView />));
    const typeFilter = await screen.findByRole("combobox", { name: rx("tipo de comprobante") });
    expect(within(typeFilter).getByRole("option", { name: rx("todos") })).toBeInTheDocument();
    expect(within(typeFilter).getByRole("option", { name: "Boleta" })).toBeInTheDocument();
    expect(within(typeFilter).getByRole("option", { name: "Factura" })).toBeInTheDocument();
    expect(screen.getByLabelText("Fecha desde")).toBeInTheDocument();
    expect(screen.getByLabelText("Fecha hasta")).toBeInTheDocument();
    expect(screen.getByLabelText("Monto mínimo")).toBeInTheDocument();
    expect(screen.getByLabelText("Monto máximo")).toBeInTheDocument();
    expect(screen.queryByLabelText("Fecha exacta")).not.toBeInTheDocument();
    const query = screen.getByRole("textbox", { name: "Texto de búsqueda" });
    expect(query.getAttribute("placeholder")).toMatch(rx("ruc|razón social|serie|producto"));
  });

  it("17. envía el tipo de comprobante elegido como filtro de la petición", async () => {
    const user = userEvent.setup();
    render(wrap(<SearchView />));
    await user.selectOptions(
      await screen.findByRole("combobox", { name: rx("tipo de comprobante") }),
      "boleta",
    );
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    await waitFor(() => expect(mocks.searchCalls.length).toBeGreaterThan(0));
    const last = mocks.searchCalls[mocks.searchCalls.length - 1];
    expect(last.profile_id).toBe("boleta");
  });

  it("18. Evals explica qué revisa con un lenguaje claro (clasificación/rechazo y datos/búsqueda)", async () => {
    render(wrap(<EvalsView />));
    const panel = await screen.findByRole("region", { name: rx("qué revisa evals") });
    expect(
      within(panel).getByText(rx("clasificación automática de boletas y facturas")),
    ).toBeInTheDocument();
    expect(
      within(panel).getByText(rx("rechazo de archivos que no son comprobantes")),
    ).toBeInTheDocument();
    expect(
      within(panel).getByText(rx("datos e ítems extraídos de cada comprobante")),
    ).toBeInTheDocument();
    expect(within(panel).getByText(rx("búsqueda y citas verificables"))).toBeInTheDocument();
  });

  it("19. mantiene la paridad ES/EN de todas las claves nuevas y sin valores vacíos", () => {
    const spanishKeys = Object.keys(es).sort();
    expect(spanishKeys).toEqual(Object.keys(en).sort());
    const newPrefixes = ["receipt.error.", "receiptField.", "receiptWarning.", "receiptItem.", "search.filter.receipt", "evals.intro.", "evals.checks."];
    const newKeys = spanishKeys.filter((key) => newPrefixes.some((prefix) => key.startsWith(prefix)));
    expect(newKeys.length).toBeGreaterThanOrEqual(30);
    for (const key of newKeys) {
      const typed = key as TranslationKey;
      expect(es[typed].trim()).not.toBe("");
      expect(en[typed].trim()).not.toBe("");
      expect(es[typed]).not.toBe(en[typed]);
    }
  });

  it("20. las fuentes nuevas no usan gradientes y respetan tokens semánticos", () => {
    const root = join(process.cwd(), "src");
    const files = [
      "features/receipts/receiptModel.ts",
      "features/library/LibraryView.tsx",
      "features/library/components/ReceiptDeleteButton.tsx",
      "features/viewer/ReceiptEditor.tsx",
      "features/search/components/SearchFilters.tsx",
      "features/evals/EvalsView.tsx",
    ];
    for (const file of files) {
      const source = readFileSync(join(root, file), "utf8");
      expect(source).not.toMatch(rx("linear-gradient|radial-gradient"));
      expect(source).not.toMatch(new RegExp("[#][0-9a-fA-F]{6}"));
    }
  });
});
