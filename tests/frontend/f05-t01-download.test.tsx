/**
 * F05-T01 · CA-05 / INFO-01 — Descarga autenticada del original (RED → GREEN).
 *
 * El visor ya no usa un `<a href>` directo: la petición lleva el Bearer de la
 * sesión, crea un Blob con el nombre del `Content-Disposition` y anuncia carga
 * y errores 401/403. Sin rutas de host ni respuestas simuladas en producto.
 */

import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { endpoints } from "../../frontend/src/shared/api/endpoints";
import type { DocumentDetail } from "../../frontend/src/shared/api/v1-planned-types";
import type { ReactNode } from "react";
import {
  ApiError,
  clearSession,
  filenameFromContentDisposition,
  readAccessToken,
  requestBlob,
  writeSession,
} from "../../frontend/src/shared/api/client";
import { MemoryRouter } from "../../frontend/node_modules/react-router-dom";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

const SESSION = {
  access_token: "tok_test_download",
  token_type: "Bearer",
  expires_in: 3600,
};

const documentDetail: DocumentDetail = {
  id: "doc-1",
  title: "Factura de prueba",
  profile_id: "p1",
  document_date: "2026-01-15",
  status: "ready",
  page_count: 1,
  uploaded_by: "u-admin",
  created_at: "2026-01-15T10:00:00Z",
  pages: [{ page_number: 1, text: "Contenido", image_url: null }],
  fields: [],
};

const docMocks = vi.hoisted(() => ({
  remove: vi.fn(),
  update: vi.fn(),
}));

vi.mock("../../frontend/src/shared/api/hooks", () => ({
  useDocument: () => ({ data: documentDetail, isPending: false, isError: false }),
  useUpdateDocumentFields: () => ({ mutateAsync: docMocks.update, isPending: false }),
  useDeleteDocument: () => ({ mutateAsync: docMocks.remove, isPending: false }),
  useUpdateReceipt: () => ({ mutateAsync: vi.fn(), isPending: false }),
}));

vi.mock("../../frontend/src/features/auth/AuthProvider", () => ({
  useAuth: () => ({
    user: { id: "u-admin", role: "admin" },
    isAuthenticated: true,
    isLoading: false,
    login: vi.fn(),
    logout: vi.fn(),
  }),
}));

import { DocumentView } from "../../frontend/src/features/viewer/DocumentView";

function binaryResponse(disposition: string | null, status = 200): Response {
  const headers = new Headers();
  if (disposition) {
    headers.set("Content-Disposition", disposition);
  }
  headers.set("Content-Type", "application/pdf");
  return {
    ok: status >= 200 && status < 300,
    status,
    statusText: String(status),
    headers,
    blob: async () => new Blob(["contenido"], { type: "application/pdf" }),
  } as Response;
}

function wrap(node: ReactNode) {
  return (
    <QueryProvider>
      <MemoryRouter initialEntries={["/"]}>
        <I18nProvider>{node}</I18nProvider>
      </MemoryRouter>
    </QueryProvider>
  );
}

function renderViewer() {
  return render(wrap(<DocumentView documentId="doc-1" />));
}

describe("F05-T01 · INFO-01 · descarga autenticada", () => {
  let createObjectURL: ReturnType<typeof vi.fn>;
  let revokeObjectURL: ReturnType<typeof vi.fn>;
  let clickSpy: ReturnType<typeof vi.spyOn>;

  beforeEach(() => {
    window.localStorage.clear();
    writeSession(SESSION);
    docMocks.remove.mockReset();
    docMocks.update.mockReset();
    window.localStorage.setItem("doclenz.locale", "es");

    createObjectURL = vi.fn(() => "blob:doclenz-fake");
    revokeObjectURL = vi.fn();
    Object.defineProperty(URL, "createObjectURL", { configurable: true, value: createObjectURL });
    Object.defineProperty(URL, "revokeObjectURL", { configurable: true, value: revokeObjectURL });
    clickSpy = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => undefined);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  it("1. extrae el nombre UTF-8 del Content-Disposition y sanea separadores", () => {
    expect(
      filenameFromContentDisposition(
        'attachment; filename="fallback.pdf"; filename*=UTF-8\'\'factura%20enero.pdf',
      ),
    ).toBe("factura enero.pdf");
    expect(filenameFromContentDisposition('attachment; filename="nota.txt"')).toBe("nota.txt");
    expect(filenameFromContentDisposition(null)).toBeNull();
    expect(filenameFromContentDisposition('attachment; filename="..%2Fsecreto.pdf"')).not.toContain("/");
  });

  it("2. requestBlob envía el Bearer y devuelve el Blob con su nombre", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(binaryResponse('attachment; filename="factura.pdf"')),
    );

    const result = await requestBlob(endpoints.documentDownload("doc-1"));

    const [url, init] = vi.mocked(fetch).mock.calls[0];
    expect(url).toBe("/api/v1/documents/doc-1/download");
    expect(new Headers(init?.headers).get("Authorization")).toBe("Bearer tok_test_download");
    expect(result.filename).toBe("factura.pdf");
    expect(result.blob.size).toBeGreaterThan(0);
  });

  it("3. requestBlob limpia la sesión ante 401 y lanza ApiError", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(binaryResponse(null, 401)));

    const promise = requestBlob(endpoints.documentDownload("doc-1"));
    await expect(promise).rejects.toMatchObject({ status: 401, code: "unauthorized" });
    expect(readAccessToken()).toBeNull();
  });

  it("4. requestBlob expone el 403 sin borrar la sesión", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(binaryResponse(null, 403)));

    const promise = requestBlob(endpoints.documentDownload("doc-1"));
    await expect(promise).rejects.toBeInstanceOf(ApiError);
    await expect(promise).rejects.toMatchObject({ status: 403, code: "forbidden" });
    expect(readAccessToken()).toBe("tok_test_download");
  });

  it("5. el botón del visor descarga con fetch autenticado y el nombre correcto", async () => {
    const user = userEvent.setup();
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        binaryResponse('attachment; filename="factura.pdf"; filename*=UTF-8\'\'factura%20enero.pdf'),
      ),
    );
    renderViewer();

    const button = screen.getByRole("button", { name: "Descargar original" });
    expect(screen.queryByRole("link", { name: "Descargar original" })).not.toBeInTheDocument();
    await user.click(button);

    await waitFor(() => expect(fetch).toHaveBeenCalledTimes(1));
    const [url, init] = vi.mocked(fetch).mock.calls[0];
    expect(url).toBe("/api/v1/documents/doc-1/download");
    expect(new Headers(init?.headers).get("Authorization")).toBe("Bearer tok_test_download");

    await waitFor(() => expect(createObjectURL).toHaveBeenCalledTimes(1));
    expect(clickSpy).toHaveBeenCalledTimes(1);
    const anchor = clickSpy.mock.instances[0] as HTMLAnchorElement;
    expect(anchor.download).toBe("factura enero.pdf");
    expect(revokeObjectURL).toHaveBeenCalledWith("blob:doclenz-fake");
    expect(button).toHaveTextContent("Descargar original");
  });

  it("6. muestra carga y un error i18n ante el 403 sin disparar descarga", async () => {
    const user = userEvent.setup();
    let resolveFetch: ((response: Response) => void) | undefined;
    const pending = new Promise<Response>((resolve) => {
      resolveFetch = resolve;
    });
    vi.stubGlobal("fetch", vi.fn().mockReturnValue(pending));

    renderViewer();

    const button = screen.getByRole("button", { name: "Descargar original" });
    await user.click(button);
    expect(await screen.findByRole("button", { name: "Descargando…" })).toBeDisabled();

    resolveFetch?.(binaryResponse(null, 403));
    expect(
      await screen.findByText("No tienes permiso para descargar este documento."),
    ).toBeInTheDocument();
    expect(createObjectURL).not.toHaveBeenCalled();
    expect(clickSpy).not.toHaveBeenCalled();
    expect(await screen.findByRole("button", { name: "Descargar original" })).toBeEnabled();
  });

  it("7. un 401 durante la descarga limpia la sesión", async () => {
    const user = userEvent.setup();
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(binaryResponse(null, 401)));
    renderViewer();

    await user.click(screen.getByRole("button", { name: "Descargar original" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Sesión caducada");
    expect(readAccessToken()).toBeNull();
  });

  it("8. limpia la sesión explícitamente en el helper compartido", () => {
    clearSession();
    expect(readAccessToken()).toBeNull();
  });
});
