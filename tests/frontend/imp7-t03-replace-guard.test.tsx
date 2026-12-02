/**
 * IMP7-T03 · Loop 2 — guardas de «Reemplazar anterior» (hallazgos `A02`, `A05`,
 * `A06` y `A11` del Auditor independiente).
 *
 * Cubre: un objetivo de reemplazo reservado por otra fila queda bloqueado con
 * motivo propio y nunca se envían dos pares al mismo confirmado; el motivo
 * distingue permiso, objetivo tomado y duplicado solo intra-lote; pluralización
 * ES singular/plural; y `INVALID_REPLACE_PAIR` se muestra con mensaje
 * accionable en vez del genérico. Datos 100 % sintéticos.
 */

import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { MemoryRouter, Route, Routes } from "../../frontend/node_modules/react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "../../frontend/src/shared/api/client";
import { en, es, type TranslationKey } from "../../frontend/src/shared/i18n/dictionaries";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";

const requestMock = vi.hoisted(() => vi.fn());
const requestBlobMock = vi.hoisted(() => vi.fn());

vi.mock(import("../../frontend/src/shared/api/client"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/client")>();
  return {
    ...actual,
    request: requestMock,
    requestBlob: requestBlobMock,
  };
});

const mocks = vi.hoisted(() => ({
  checkDuplicates: vi.fn(),
  confirmBatch: vi.fn(),
  deleteDocument: vi.fn(),
  uploadDocument: vi.fn(),
}));

vi.mock("../../frontend/src/features/auth/AuthProvider", () => ({
  useAuth: () => ({ user: { id: "u1", role: "admin" } }),
}));

vi.mock("../../frontend/src/shared/api/hooks", () => ({
  keys: {
    me: ["auth", "me"],
    documents: ["documents"],
    document: (id: string) => ["documents", "detail", id],
    profiles: ["profiles"],
    receiptsSummary: ["receipts", "summary"],
    systemSettings: ["settings", "system"],
    quota: ["settings", "quota"],
    searchAll: ["search"],
  },
  useDocument: () => ({ data: null, isPending: false, isError: true }),
  useUpdateDocumentFields: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useUpdateReceipt: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useReextractReceipt: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useDeleteDocument: () => ({ mutateAsync: mocks.deleteDocument, isPending: false }),
  useUploadDocument: () => ({ mutateAsync: mocks.uploadDocument, isPending: false }),
  useDocuments: () => ({
    data: { items: [], total: 0, page: 1, page_size: 10 },
    isPending: false,
    isError: false,
  }),
  useQuota: () => ({
    data: { used_mb: 0, quota_mb: 512, usage_ratio: 0, blocked: false },
    isPending: false,
    isError: false,
  }),
  useProfiles: () => ({ data: { items: [], total: 0 }, isPending: false, isError: false }),
  useImportFolder: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useImportBatchSequential: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useCheckDuplicates: () => ({ mutateAsync: mocks.checkDuplicates, isPending: false }),
  useConfirmBatch: () => ({ mutateAsync: mocks.confirmBatch, isPending: false }),
  useExportReceiptsXlsx: () => ({ mutateAsync: vi.fn(), isPending: false, isError: false }),
}));

import { ImportReviewView } from "../../frontend/src/features/library/ImportReviewView";

const STORAGE_KEY = "doclenz.importReviewBatch";

function withProviders(node: ReactNode) {
  return render(
    <QueryProvider retry={0}>
      <I18nProvider>
        <MemoryRouter initialEntries={["/import-review"]}>
          <Routes>
            <Route path="*" element={node} />
          </Routes>
        </MemoryRouter>
      </I18nProvider>
    </QueryProvider>,
  );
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

function duplicateItem(
  documentId: string,
  options: {
    matches?: Array<Record<string, unknown>>;
    batchDuplicateIds?: string[];
  } = {},
) {
  return {
    document_id: documentId,
    receipt_type: "factura" as const,
    series: "F001",
    correlative: "00000123",
    matches: options.matches ?? [],
    batch_duplicate_ids: options.batchDuplicateIds ?? [],
  };
}

function confirmedMatch(canReplace = true) {
  return {
    document_id: "confirmed-9",
    receipt_number: "F001-00000123",
    issuer_name: "Nexo S.A.C.",
    issue_date: "2026-12-01",
    total_amount: "118.00",
    can_replace: canReplace,
  };
}

function rowOf(name: string): HTMLElement {
  const article = screen.getByText(name).closest("article");
  expect(article).not.toBeNull();
  return article as HTMLElement;
}

function replaceButtonOf(name: string): HTMLButtonElement {
  return within(rowOf(name)).getByRole("button", {
    name: "Reemplazar anterior",
  }) as HTMLButtonElement;
}

function keepButtonOf(name: string): HTMLButtonElement {
  return within(rowOf(name)).getByRole("button", {
    name: "Cargar nuevamente",
  }) as HTMLButtonElement;
}

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
  sessionStorage.removeItem(STORAGE_KEY);
  mocks.deleteDocument.mockReset();
  mocks.deleteDocument.mockResolvedValue(undefined);
  mocks.uploadDocument.mockReset();
  mocks.checkDuplicates.mockReset();
  mocks.checkDuplicates.mockResolvedValue({ items: [] });
  mocks.confirmBatch.mockReset();
  mocks.confirmBatch.mockResolvedValue({ confirmed: 1, document_ids: ["draft-1"] });

  requestMock.mockReset();
  requestMock.mockImplementation((method: string, path: string) => {
    const match = /^\/documents\/([^/?]+)$/.exec(path);
    if (method === "GET" && match) {
      return Promise.resolve({
        id: match[1],
        title: `${match[1]}.pdf`,
        original_filename: `${match[1]}.pdf`,
        mime_type: "application/pdf",
        detected_format: "pdf",
        size_bytes: 128,
        ocr_status: "done",
        profile_id: "factura",
        uploaded_by: "u1",
        can_delete: true,
        chunks: [],
        pages: [],
        fields: [],
        receipt: {
          receipt_type: "factura",
          series: "F001",
          correlative: "00000123",
          receipt_number: "F001-00000123",
          issuer_name: "Nexo Sintético S.A.C.",
          issue_date: "2026-12-01",
          total_amount: "118.00",
          validation_warnings_json: [],
        },
      });
    }
    return Promise.reject(new Error(`ruta inesperada: ${method} ${path}`));
  });
  requestBlobMock.mockReset();
  requestBlobMock.mockResolvedValue({
    blob: new Blob(["miniatura-sintetica"], { type: "image/png" }),
    filename: null,
    contentType: "image/png",
  });
  Object.defineProperty(URL, "createObjectURL", {
    configurable: true,
    writable: true,
    value: vi.fn(() => "blob:imp7-t03-loop2"),
  });
  Object.defineProperty(URL, "revokeObjectURL", {
    configurable: true,
    writable: true,
    value: vi.fn(),
  });
});

describe("IMP7-T03 · Loop 2 · A02 · objetivo de reemplazo reservado", () => {
  it("bloquea la segunda fila y envía un solo par al mismo confirmado", async () => {
    const user = userEvent.setup();
    storeBatch(["draft-1", "draft-2"]);
    mocks.checkDuplicates.mockResolvedValue({
      items: [
        duplicateItem("draft-1", {
          matches: [confirmedMatch()],
          batchDuplicateIds: ["draft-2"],
        }),
        duplicateItem("draft-2", {
          matches: [confirmedMatch()],
          batchDuplicateIds: ["draft-1"],
        }),
      ],
    });

    withProviders(<ImportReviewView />);
    await waitFor(() => expect(screen.getAllByTestId("import-duplicate-badge")).toHaveLength(2));

    await user.click(replaceButtonOf("factura.pdf"));
    expect(replaceButtonOf("factura.pdf")).toHaveAttribute("aria-pressed", "true");

    // La otra fila apunta al mismo `replace_document_id`: queda bloqueada.
    const otherReplace = replaceButtonOf("factura-copia.pdf");
    expect(otherReplace).toBeDisabled();
    expect(
      within(rowOf("factura-copia.pdf")).getByText(/Otra fila ya reemplaza ese comprobante/),
    ).toBeInTheDocument();

    // Alternar la reserva libera la otra fila y bloquea la primera.
    await user.click(replaceButtonOf("factura.pdf"));
    expect(replaceButtonOf("factura-copia.pdf")).toBeEnabled();
    await user.click(replaceButtonOf("factura-copia.pdf"));
    expect(replaceButtonOf("factura.pdf")).toBeDisabled();

    await user.click(keepButtonOf("factura.pdf"));
    const save = screen.getByRole("button", { name: "Guardar lote" });
    await waitFor(() => expect(save).toBeEnabled());
    await user.click(save);

    await waitFor(() => expect(mocks.confirmBatch).toHaveBeenCalledTimes(1));
    expect(mocks.confirmBatch.mock.calls[0][0]).toMatchObject({
      document_ids: expect.arrayContaining(["draft-1", "draft-2"]),
      replace_pairs: [
        { document_id: "draft-2", replace_document_id: "confirmed-9" },
      ],
    });
  });
});

describe("IMP7-T03 · Loop 2 · A05 · motivo del reemplazo bloqueado", () => {
  it("usa el motivo intra-lote cuando no existe un confirmado que reemplazar", async () => {
    storeBatch(["draft-1", "draft-2"]);
    mocks.checkDuplicates.mockResolvedValue({
      items: [
        duplicateItem("draft-1", { batchDuplicateIds: ["draft-2"] }),
        duplicateItem("draft-2", { batchDuplicateIds: ["draft-1"] }),
      ],
    });

    withProviders(<ImportReviewView />);
    await waitFor(() => expect(screen.getAllByTestId("import-duplicate-badge")).toHaveLength(2));

    const replace = replaceButtonOf("factura.pdf");
    expect(replace).toBeDisabled();
    expect(
      screen.getAllByText(
        "Reemplazar anterior solo aplica a comprobantes ya existentes en la biblioteca.",
      ),
    ).toHaveLength(2);
    expect(
      screen.queryByText("Sin permiso para reemplazar un comprobante de otro usuario."),
    ).not.toBeInTheDocument();
  });

  it("conserva el motivo de permisos cuando hay un confirmado sin `can_replace`", async () => {
    storeBatch(["draft-1"]);
    mocks.checkDuplicates.mockResolvedValue({
      items: [duplicateItem("draft-1", { matches: [confirmedMatch(false)] })],
    });

    withProviders(<ImportReviewView />);
    await waitFor(() => expect(screen.getByTestId("import-duplicate-badge")).toBeInTheDocument());

    expect(replaceButtonOf("factura.pdf")).toBeDisabled();
    expect(
      screen.getByText("Sin permiso para reemplazar un comprobante de otro usuario."),
    ).toBeInTheDocument();
    expect(
      screen.queryByText(
        "Reemplazar anterior solo aplica a comprobantes ya existentes en la biblioteca.",
      ),
    ).not.toBeInTheDocument();
  });
});

describe("IMP7-T03 · Loop 2 · A06 · pluralización ES", () => {
  it("usa el singular con un solo duplicado pendiente", async () => {
    storeBatch(["draft-1"]);
    mocks.checkDuplicates.mockResolvedValue({
      items: [duplicateItem("draft-1", { matches: [confirmedMatch()] })],
    });

    withProviders(<ImportReviewView />);
    await waitFor(() =>
      expect(screen.getByTestId("import-save-blocked")).toHaveTextContent(
        "Queda 1 duplicado sin resolver",
      ),
    );
    expect(screen.getByTestId("import-save-blocked")).not.toHaveTextContent(
      "Quedan 1 duplicados",
    );
  });
});

describe("IMP7-T03 · Loop 2 · A11 · error específico del guardado", () => {
  it("muestra un mensaje accionable cuando el backend rechaza el par", async () => {
    const user = userEvent.setup();
    storeBatch(["draft-1"]);
    mocks.checkDuplicates.mockResolvedValue({
      items: [duplicateItem("draft-1", { matches: [confirmedMatch()] })],
    });
    mocks.confirmBatch.mockRejectedValue(
      new ApiError(422, "INVALID_REPLACE_PAIR", "invalid replace pair"),
    );

    withProviders(<ImportReviewView />);
    await waitFor(() => expect(screen.getByTestId("import-duplicate-badge")).toBeInTheDocument());

    await user.click(replaceButtonOf("factura.pdf"));
    await user.click(screen.getByRole("button", { name: "Guardar lote" }));

    await waitFor(() =>
      expect(screen.getByRole("alert")).toHaveTextContent(
        "El reemplazo no es válido: el comprobante anterior ya no coincide o lo usa otra fila. Revisa los duplicados y vuelve a intentarlo.",
      ),
    );
    expect(screen.queryByText("No se pudo guardar el lote. Inténtalo de nuevo.")).not.toBeInTheDocument();
  });
});

describe("IMP7-T03 · Loop 2 · i18n de las claves nuevas", () => {
  it("están completas y difieren entre ES y EN", () => {
    const keys: TranslationKey[] = [
      "view.importReview.duplicates.replaceBlocked",
      "view.importReview.duplicates.replaceBlockedBatchOnly",
      "view.importReview.duplicates.replaceBlockedTaken",
      "view.importReview.duplicates.saveBlockedOne",
      "view.importReview.duplicates.saveBlockedOther",
      "view.importReview.error.invalidReplacePair",
    ];
    for (const key of keys) {
      expect(es[key].trim()).not.toBe("");
      expect(en[key].trim()).not.toBe("");
      expect(es[key]).not.toBe(en[key]);
    }
    expect(Object.keys(es).sort()).toEqual(Object.keys(en).sort());
  });
});
