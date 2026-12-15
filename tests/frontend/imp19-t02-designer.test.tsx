/**
 * IMP19-T02 · Designer — `CA-01` (Login sin «SUNAT»), `CA-03` (fechas
 * `DD-MM-AAAA` / `DD-MM-AAAA HH:MM`) y `CA-05` (selector de respaldo con fecha
 * y hora) bajo TDD RED → GREEN.
 *
 * Datos 100 % sintéticos. No usa rutas del host ni toca `temporary/`.
 */

import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { en, es, type TranslationKey } from "../../frontend/src/shared/i18n/dictionaries";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { ThemeProvider } from "../../frontend/src/shared/theme/ThemeProvider";
import type {
  SearchResult,
  SystemSettings,
} from "../../frontend/src/shared/api/v1-planned-types";

const mocks = vi.hoisted(() => ({
  updateReceipt: vi.fn(),
  reextractReceipt: vi.fn(),
  checkDuplicates: vi.fn(),
  confirmBatch: vi.fn(),
  authUser: { id: "u-admin", role: "admin" } as Record<string, unknown> | null,
  settings: undefined as SystemSettings | undefined,
  backups: [] as Array<{ filename: string; created_at: string; size_bytes: number }>,
}));

vi.mock(import("../../frontend/src/shared/api/hooks"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    useUpdateReceipt: () => ({ mutateAsync: mocks.updateReceipt, isPending: false }),
    useReextractReceipt: () => ({ mutateAsync: mocks.reextractReceipt, isPending: false }),
    useCheckDuplicates: () => ({ mutateAsync: mocks.checkDuplicates, isPending: false }),
    useConfirmBatch: () => ({ mutateAsync: mocks.confirmBatch, isPending: false }),
    useSystemSettings: () => ({
      data: mocks.settings,
      isPending: false,
      isError: false,
    }),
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
      data: { backups: mocks.backups },
      isPending: false,
      isError: false,
      refetch: vi.fn(),
    }),
    useDownloadBackup: () => ({ mutateAsync: vi.fn(), isPending: false, variables: undefined }),
    useRestoreBackup: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useDeleteBackup: () => ({ mutateAsync: vi.fn(), isPending: false, variables: undefined }),
    useUpdateStatus: () => ({
      data: { current_version: "1.0.0", update_supported: true, last_update_status: null },
      isPending: false,
      isError: false,
      refetch: vi.fn(),
    }),
    useInspectUpdate: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useApplyUpdate: () => ({ mutateAsync: vi.fn(), isPending: false }),
  };
});

vi.mock(import("../../frontend/src/features/auth/AuthProvider"), async (importOriginal) => {
  const actual = await importOriginal<
    typeof import("../../frontend/src/features/auth/AuthProvider")
  >();
  return {
    ...actual,
    useAuth: () => ({
      user: mocks.authUser,
      isAuthenticated: mocks.authUser !== null,
      isLoading: false,
      login: vi.fn(),
      logout: vi.fn(),
    }),
  };
});

import { LoginView } from "../../frontend/src/features/auth/LoginView";
import { ReceiptEditor } from "../../frontend/src/features/viewer/ReceiptEditor";
import { ResultCard } from "../../frontend/src/features/search/components/ResultCard";
import { SelectionQueue } from "../../frontend/src/features/search/components/SelectionQueue";
import { SystemTab } from "../../frontend/src/features/settings/components/SystemTab";
import { formatDateDMY, parseDateDMYToISO } from "../../frontend/src/shared/ui/dates";
import { formatUploadedAt } from "../../frontend/src/shared/ui/timestamp";

const settings: SystemSettings = {
  storage_path: "data/documents",
  quota_mb: 1024,
  llm_enabled: false,
  llm_provider: null,
};

const backups = [
  {
    filename: "doclenz-backup-20261212-01.zip",
    created_at: "2026-12-12T17:45:00+00:00",
    size_bytes: 52638515,
  },
  {
    filename: "doclenz-backup-0123456789abcdef0123456789abcdef.zip",
    created_at: "2026-12-01T08:05:00+00:00",
    size_bytes: 2048,
  },
];

/** Fecha+hora local desde un ISO, en el nuevo contrato `DD-MM-AAAA HH:MM`. */
function localStampDmy(iso: string): string {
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
  return `${get("day")}-${get("month")}-${get("year")} ${get("hour")}:${get("minute")}`;
}

function makeReceipt(overrides: Record<string, unknown> = {}) {
  return {
    receipt_type: "factura",
    series: "F001",
    correlative: "00000123",
    receipt_number: "F001-00000123",
    issue_date: "2026-05-22",
    issue_time: "10:35",
    due_date: "2026-06-30",
    currency: "PEN",
    payment_method: "Contado",
    issuer_ruc: "20123456789",
    issuer_name: "Nexo Sintético S.A.C.",
    issuer_address: "Av. Sintética 123",
    customer_doc_type: "RUC",
    customer_doc_number: "20987654321",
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

function renderEditor(mode: "edit" | "read" = "edit") {
  return render(
    <I18nProvider>
      <ReceiptEditor
        documentId="doc-1"
        source={{ receipt: makeReceipt() }}
        mode={mode}
        showActions={mode === "edit"}
      />
    </I18nProvider>,
  );
}

function issueDateInput(): HTMLInputElement {
  return screen.getByLabelText("Fecha de emisión") as HTMLInputElement;
}

function dueDateInput(): HTMLInputElement {
  return screen.getByLabelText("Vencimiento") as HTMLInputElement;
}

function structuredResult(issueDate = "2026-01-15"): SearchResult {
  return {
    document_id: "doc-1",
    title: "Boleta sintética",
    snippet: "",
    page: 1,
    citation: "Boleta sintética",
    receipt: {
      receipt_type: "boleta",
      series: "B001",
      correlative: "000123",
      receipt_number: "B001-000123",
      issuer_name: "Empresa Sintética S.A.C.",
      issuer_ruc: "20123456789",
      issue_date: issueDate,
      currency: "PEN",
      subtotal: "84.75",
      tax_igv: "15.25",
      total_amount: "100.00",
    },
  } as unknown as SearchResult;
}

function renderSystem(locale: "es" | "en" = "es") {
  window.localStorage.setItem("doclenz.locale", locale);
  return render(
    <I18nProvider>
      <ThemeProvider>
        <SystemTab />
      </ThemeProvider>
    </I18nProvider>,
  );
}

function optionFor(options: HTMLElement[], filename: string): HTMLOptionElement {
  const option = options.find(
    (candidate) => (candidate as HTMLOptionElement).value === filename,
  );
  expect(option, `opción ${filename}`).toBeDefined();
  return option as HTMLOptionElement;
}

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
  mocks.authUser = { id: "u-admin", role: "admin" };
  mocks.checkDuplicates.mockReset();
  mocks.checkDuplicates.mockResolvedValue({ items: [] });
  mocks.confirmBatch.mockReset();
  mocks.confirmBatch.mockResolvedValue({ confirmed: 1, document_ids: ["doc-1"] });
  mocks.updateReceipt.mockReset();
  mocks.updateReceipt.mockResolvedValue(makeReceipt());
  mocks.reextractReceipt.mockReset();
  mocks.settings = settings;
  mocks.backups = backups;
});

describe("IMP19-T02 · CA-01 · Login sin «SUNAT»", () => {
  it("1. el eyebrow ES/EN es el nuevo copy y ningún texto visible menciona SUNAT", () => {
    expect(es["auth.hero.eyebrow"]).toBe("COMPROBANTES · BOLETAS Y FACTURAS");
    expect(en["auth.hero.eyebrow"]).toBe("RECEIPTS · INVOICES & SALES RECEIPTS");
    const sunat = new RegExp("sunat", "i");
    expect(es["auth.hero.eyebrow"]).not.toMatch(sunat);
    expect(en["auth.hero.eyebrow"]).not.toMatch(sunat);

    mocks.authUser = null;
    const spanish = render(
      <I18nProvider>
        <LoginView />
      </I18nProvider>,
    );
    expect(screen.getByText("COMPROBANTES · BOLETAS Y FACTURAS")).toBeInTheDocument();
    expect(screen.queryByText(sunat)).not.toBeInTheDocument();
    spanish.unmount();

    window.localStorage.setItem("doclenz.locale", "en");
    render(
      <I18nProvider>
        <LoginView />
      </I18nProvider>,
    );
    expect(screen.getByText("RECEIPTS · INVOICES & SALES RECEIPTS")).toBeInTheDocument();
    expect(screen.queryByText(sunat)).not.toBeInTheDocument();
  });
});

describe("IMP19-T02 · CA-03 · utilidad de fechas DD-MM-AAAA", () => {
  it("2. formatDateDMY formatea ISO válido y rechaza vacíos o días inexistentes", () => {
    expect(formatDateDMY("2026-10-20")).toBe("20-10-2026");
    expect(formatDateDMY("2026-01-05")).toBe("05-01-2026");
    // Defensa: un instante ISO completo conserva solo su fecha.
    expect(formatDateDMY("2026-10-20T23:59:00Z")).toBe("20-10-2026");
    expect(formatDateDMY("")).toBeNull();
    expect(formatDateDMY("   ")).toBeNull();
    expect(formatDateDMY(null)).toBeNull();
    expect(formatDateDMY(undefined)).toBeNull();
    expect(formatDateDMY("2026-02-30")).toBeNull();
    expect(formatDateDMY("20-10-2026")).toBeNull();
    expect(formatDateDMY("texto")).toBeNull();
  });

  it('3. parseDateDMYToISO valida calendario estricto; vacío → "" e inválido → null', () => {
    expect(parseDateDMYToISO("20-10-2026")).toBe("2026-10-20");
    expect(parseDateDMYToISO("29-02-2024")).toBe("2024-02-29");
    expect(parseDateDMYToISO("")).toBe("");
    expect(parseDateDMYToISO("   ")).toBe("");
    expect(parseDateDMYToISO(null)).toBe("");
    expect(parseDateDMYToISO(undefined)).toBe("");

    for (const invalid of [
      "30-02-2026",
      "32-01-2026",
      "29-02-2026",
      "2026-10-20",
      "20/10/2026",
      "1-2-2026",
      "20-13-2026",
      "texto",
    ]) {
      expect(parseDateDMYToISO(invalid), `debería rechazar ${invalid}`).toBeNull();
    }
  });

  it("4. formatUploadedAt pasa a DD-MM-AAAA HH:MM (hora local o zona explícita)", () => {
    expect(formatUploadedAt("2026-12-04T05:13:33Z", "America/Lima")).toBe(
      "04-12-2026 00:13",
    );
    expect(formatUploadedAt("2026-12-04T00:13:33-05:00", "America/Lima")).toBe(
      "04-12-2026 00:13",
    );
    expect(formatUploadedAt("2026-12-04T05:13:33Z")).toBe(
      localStampDmy("2026-12-04T05:13:33Z"),
    );
    expect(formatUploadedAt("no-es-fecha")).toBeNull();
    expect(formatUploadedAt("")).toBeNull();
  });
});

describe("IMP19-T02 · CA-03 · Visor con fecha visible y editable DD-MM-AAAA", () => {
  it("5. la lectura muestra emisión y vencimiento en DD-MM-AAAA", () => {
    renderEditor("read");
    expect(screen.getByText("22-05-2026")).toBeInTheDocument();
    expect(screen.getByText("30-06-2026")).toBeInTheDocument();
    expect(screen.queryByText("2026-05-22")).not.toBeInTheDocument();
  });

  it("6. la edición precarga DD-MM-AAAA con placeholder completo y sin type=date", () => {
    renderEditor("edit");
    for (const input of [issueDateInput(), dueDateInput()]) {
      expect(input).toHaveAttribute("type", "text");
      expect(input).toHaveAttribute("placeholder", "DD-MM-AAAA");
      expect(input).toHaveClass("receipt-date-input");
    }
    expect(issueDateInput()).toHaveValue("22-05-2026");
    expect(dueDateInput()).toHaveValue("30-06-2026");
    expect(document.querySelector('input[type="date"]')).toBeNull();
  });

  it("7. rechaza 30-02-2026, 32-01-2026, ISO y texto con mensaje ES y sin PATCH", async () => {
    const user = userEvent.setup();
    renderEditor("edit");
    const issue = issueDateInput();

    for (const invalid of ["30-02-2026", "32-01-2026", "2026-05-22", "texto"]) {
      await user.clear(issue);
      await user.type(issue, invalid);
      await user.click(screen.getByRole("button", { name: "Guardar" }));
      expect(mocks.updateReceipt, `debería rechazar ${invalid}`).not.toHaveBeenCalled();
      expect(issue).toHaveAttribute("aria-invalid", "true");
      expect(screen.getByRole("alert")).toHaveTextContent("Usa el formato DD-MM-AAAA");
    }
  });

  it("8. una fecha válida se convierte a ISO antes del PATCH y el vencimiento vacío → null", async () => {
    const user = userEvent.setup();
    renderEditor("edit");

    await user.click(screen.getByRole("button", { name: "Guardar" }));
    await waitFor(() => expect(mocks.updateReceipt).toHaveBeenCalledTimes(1));
    expect(mocks.updateReceipt.mock.calls[0][0]).toMatchObject({
      issue_date: "2026-05-22",
      due_date: "2026-06-30",
    });

    mocks.updateReceipt.mockClear();
    const due = dueDateInput();
    await user.clear(due);
    await user.click(screen.getByRole("button", { name: "Guardar" }));
    await waitFor(() => expect(mocks.updateReceipt).toHaveBeenCalledTimes(1));
    expect(mocks.updateReceipt.mock.calls[0][0]).toMatchObject({
      issue_date: "2026-05-22",
      due_date: null,
    });
  });

  it("9. paridad EN del placeholder y del mensaje DD-MM-YYYY", async () => {
    window.localStorage.setItem("doclenz.locale", "en");
    const user = userEvent.setup();
    renderEditor("edit");

    const issue = screen.getByLabelText("Issue date") as HTMLInputElement;
    expect(issue).toHaveAttribute("placeholder", "DD-MM-YYYY");
    expect(issue).toHaveValue("22-05-2026");

    await user.clear(issue);
    await user.type(issue, "30-02-2026");
    await user.click(screen.getByRole("button", { name: "Save" }));
    expect(mocks.updateReceipt).not.toHaveBeenCalled();
    expect(screen.getByRole("alert")).toHaveTextContent("Use DD-MM-YYYY format");
  });
});

describe("IMP19-T02 · CA-03 · fechas en Búsqueda", () => {
  it("10. ResultCard y SelectionQueue muestran la fecha de emisión en DD-MM-AAAA", () => {
    render(
      <I18nProvider>
        <ol>
          <ResultCard result={structuredResult()} terms={[]} />
        </ol>
        <SelectionQueue
          results={[structuredResult()]}
          index={0}
          onPrev={vi.fn()}
          onNext={vi.fn()}
          onClose={vi.fn()}
          onGoTo={vi.fn()}
        />
      </I18nProvider>,
    );

    expect(screen.getAllByText("15-01-2026").length).toBeGreaterThanOrEqual(2);
    expect(screen.queryByText("2026-01-15")).not.toBeInTheDocument();
  });

  it("11. las claves del formato están en ES/EN y son distintas", () => {
    const keys: TranslationKey[] = [
      "receiptField.datePlaceholder",
      "viewer.receipt.dateInvalid",
      "library.importFolder.progress.live",
    ];
    for (const key of keys) {
      expect(es[key].trim()).not.toBe("");
      expect(en[key].trim()).not.toBe("");
      expect(es[key]).not.toBe(en[key]);
    }
    expect(es["receiptField.datePlaceholder"]).toBe("DD-MM-AAAA");
    expect(en["receiptField.datePlaceholder"]).toBe("DD-MM-YYYY");
    expect(es["viewer.receipt.dateInvalid"]).toContain("DD-MM-AAAA");
    expect(en["viewer.receipt.dateInvalid"]).toContain("DD-MM-YYYY");
    expect(es["library.importFolder.progress.live"]).toContain(
      "Importando archivo {current} de {total} ({percent} %)",
    );
    expect(en["library.importFolder.progress.live"]).toContain(
      "Importing file {current} of {total} ({percent} %)",
    );
  });
});

describe("IMP19-T02 · CA-05 · selector de respaldo con fecha y hora", () => {
  it("12. cada opción muestra archivo · DD-MM-AAAA HH:MM · tamaño (ES)", () => {
    renderSystem("es");
    const select = screen.getByLabelText("Respaldo local") as HTMLSelectElement;
    const options = within(select).getAllByRole("option");

    const daily = optionFor(options, backups[0].filename);
    expect(daily.textContent).toBe(
      `${backups[0].filename} · ${localStampDmy(backups[0].created_at)} · 50,2 MB`,
    );

    const legacy = optionFor(options, backups[1].filename);
    expect(legacy.textContent).toBe(
      `${backups[1].filename} · ${localStampDmy(backups[1].created_at)} · 2 KB`,
    );
    // El valor enviado al restore sigue siendo el nombre del archivo.
    expect(daily).toHaveValue(backups[0].filename);
  });

  it("13. paridad EN: mismo orden archivo · fecha · tamaño", () => {
    renderSystem("en");
    const select = screen.getByLabelText("Local backup") as HTMLSelectElement;
    const options = within(select).getAllByRole("option");
    expect(optionFor(options, backups[0].filename).textContent).toBe(
      `${backups[0].filename} · ${localStampDmy(backups[0].created_at)} · 50.2 MB`,
    );
  });
});
