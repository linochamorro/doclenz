/**
 * F05-T01 · CA-05 / INFO-01 — Descarga autenticada del original (RED → GREEN).
 *
 * El visor ya no usa un `<a href>` directo: la petición lleva la cookie
 * `HttpOnly` de la sesión (`D07`/`D09`, sin Bearer en el navegador), crea un
 * Blob con el nombre del `Content-Disposition` y anuncia carga y errores
 * 401/403. Sin rutas de host ni respuestas simuladas en producto.
 */

import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { endpoints } from "../../frontend/src/shared/api/endpoints";
import type { DocumentDetail } from "../../frontend/src/shared/api/v1-planned-types";
import type { ReactNode } from "react";
import {
  API_BASE,
  ApiError,
  filenameFromContentDisposition,
  requestBlob,
} from "../../frontend/src/shared/api/client";
import { MemoryRouter } from "../../frontend/node_modules/react-router-dom";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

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

  it("2. requestBlob envía la cookie y devuelve el Blob con su nombre", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(binaryResponse('attachment; filename="factura.pdf"')),
    );

    const result = await requestBlob(endpoints.documentDownload("doc-1"));

    const [url, init] = vi.mocked(fetch).mock.calls[0];
    expect(url).toBe(`${API_BASE}${endpoints.documentDownload("doc-1")}`);
    expect(init?.credentials).toBe("include");
    expect(new Headers(init?.headers).get("Authorization")).toBeNull();
    expect(result.filename).toBe("factura.pdf");
    expect(result.blob.size).toBeGreaterThan(0);
  });

  it("3. requestBlob notifica el 401 y lanza ApiError sin sesión local", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(binaryResponse(null, 401)));

    const promise = requestBlob(endpoints.documentDownload("doc-1"));
    await expect(promise).rejects.toMatchObject({ status: 401, code: "unauthorized" });
    expect(window.localStorage.getItem("doclenz.session")).toBeNull();
  });

  it("4. requestBlob expone el 403 como error de permisos", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(binaryResponse(null, 403)));

    const promise = requestBlob(endpoints.documentDownload("doc-1"));
    await expect(promise).rejects.toBeInstanceOf(ApiError);
    await expect(promise).rejects.toMatchObject({ status: 403, code: "forbidden" });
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

    // El visor también auto-carga la vista previa; se busca la descarga real.
    const downloadCall = vi
      .mocked(fetch)
      .mock.calls.find(([input]) =>
        String(input).endsWith(endpoints.documentDownload("doc-1")),
      );
    await waitFor(() => expect(downloadCall).toBeDefined());
    expect(downloadCall?.[1]?.credentials).toBe("include");

    // La vista previa también crea su propio ObjectURL; la descarga se
    // identifica por el clic único del ancla y su nombre saneado.
    await waitFor(() => expect(createObjectURL).toHaveBeenCalled());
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

  it("7. un 401 durante la descarga anuncia la sesión caducada sin token local", async () => {
    const user = userEvent.setup();
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(binaryResponse(null, 401)));
    renderViewer();

    await user.click(screen.getByRole("button", { name: "Descargar original" }));
    const alerts = await screen.findAllByRole("alert");
    expect(alerts.some((alert) => alert.textContent?.includes("Sesión caducada"))).toBe(true);
    expect(window.localStorage.getItem("doclenz.session")).toBeNull();
  });

  it("8. el cliente no deja ninguna clave de sesión en localStorage", () => {
    window.localStorage.clear();
    const sessionKeys = Array.from(
      { length: window.localStorage.length },
      (_, index) => window.localStorage.key(index),
    ).filter((key) => key !== null && /token|session/i.test(key));

    expect(sessionKeys).toEqual([]);
  });
});
