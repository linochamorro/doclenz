/**
 * IMP8-T01 · CA-01 — accesos rápidos reales en Inicio.
 *
 * Cubre:
 * 1. «Subir comprobante» abre el `<input type="file">` oculto en el mismo clic
 *    y, al elegir un archivo, ejecuta la subida real (`as_draft`) mostrando el
 *    progreso vivo en Inicio.
 * 2. Un formato no admitido muestra el error accesible sin llamar a la API.
 * 3. «Importar carpeta» abre el modal en Inicio sin navegar a Biblioteca.
 * 4. «Buscar» navega a `/search?focus=query` y deja el foco en `#search-query`.
 *
 * 100 % datos sintéticos. Sin red real.
 */

import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  MemoryRouter,
  Route,
  Routes,
  useLocation,
} from "../../frontend/node_modules/react-router-dom";

const requestWithProgressMock = vi.hoisted(() => vi.fn());

const mocks = vi.hoisted(() => ({
  summary: {
    total_count: 0,
    boleta_count: 0,
    factura_count: 0,
    totals_by_currency: [],
    recent: [],
  },
  quota: { used_mb: 0, quota_mb: 512, usage_ratio: 0, blocked: false },
  profiles: { items: [{ id: "boleta", name: "Boleta" }], total: 1 },
}));

vi.mock(import("../../frontend/src/shared/api/client"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/client")>();
  return {
    ...actual,
    requestWithProgress: requestWithProgressMock,
  };
});

vi.mock(import("../../frontend/src/shared/api/hooks"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    useReceiptsSummary: () => ({
      data: mocks.summary,
      isPending: false,
      isError: false,
    }),
    useQuota: () => ({ data: mocks.quota, isPending: false, isError: false }),
    useProfiles: () => ({ data: mocks.profiles, isPending: false, isError: false }),
  };
});

vi.mock(
  import("../../frontend/src/features/auth/AuthProvider"),
  async (importOriginal) => {
    const actual =
      await importOriginal<typeof import("../../frontend/src/features/auth/AuthProvider")>();
    return {
      ...actual,
      useAuth: () => ({
        user: { id: "u-admin", role: "admin" },
        isAuthenticated: true,
        isLoading: false,
      }),
    };
  },
);

import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { HomeView } from "../../frontend/src/features/home/HomeView";
import { SearchView } from "../../frontend/src/features/search/SearchView";

function LocationProbe() {
  const location = useLocation();
  return (
    <div data-testid="location">{`${location.pathname}${location.search}`}</div>
  );
}

function renderHome() {
  return render(
    <QueryProvider>
      <MemoryRouter initialEntries={["/"]}>
        <I18nProvider>
          <LocationProbe />
          <Routes>
            <Route path="/" element={<HomeView />} />
            <Route path="/search" element={<SearchView />} />
          </Routes>
        </I18nProvider>
      </MemoryRouter>
    </QueryProvider>,
  );
}

function makeFile(name: string, type = "application/pdf"): File {
  return new File([new Uint8Array(4)], name, { type });
}

beforeEach(() => {
  vi.clearAllMocks();
  window.localStorage.setItem("doclenz.locale", "es");
  mocks.quota = { used_mb: 0, quota_mb: 512, usage_ratio: 0, blocked: false };
  mocks.profiles = { items: [{ id: "boleta", name: "Boleta" }], total: 1 };
  requestWithProgressMock.mockImplementation(() => new Promise(() => {}));
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("IMP8-T01 · CA-01 · accesos rápidos reales en Inicio", () => {
  it("1. «Subir comprobante» abre el input oculto y sube el archivo con progreso vivo", async () => {
    const user = userEvent.setup();
    const clickSpy = vi.spyOn(HTMLInputElement.prototype, "click");
    renderHome();

    const quick = screen.getByRole("region", { name: /accesos rápidos/i });
    await user.click(within(quick).getByRole("button", { name: "Subir comprobante" }));

    // El selector nativo se abre dentro del mismo gesto de clic.
    const input = screen.getByTestId("home-upload-input") as HTMLInputElement;
    expect(input).toHaveAttribute("type", "file");
    expect(input).toHaveAttribute("accept", ".pdf,.png,.jpg,.jpeg,.webp");
    expect(clickSpy.mock.contexts).toContain(input);

    const file = makeFile("factura-sintetica.pdf");
    fireEvent.change(input, { target: { files: [file] } });

    await waitFor(() => expect(requestWithProgressMock).toHaveBeenCalledTimes(1));
    const [, , form] = requestWithProgressMock.mock.calls[0] as [string, string, FormData];
    expect(form).toBeInstanceOf(FormData);
    // `CA-01`: la carga individual nace como borrador y clasifica en automático.
    expect(form.get("review_status")).toBe("draft");
    expect(form.get("profile_id")).toBe("auto");
    expect(form.get("file")).toBe(file);

    // El progreso se pinta en Inicio: barra accesible y una única etiqueta viva.
    const progress = await screen.findByRole("progressbar");
    expect(progress).toHaveAttribute("aria-valuenow", "0");
    expect(progress).toHaveAttribute("aria-valuemin", "0");
    expect(progress).toHaveAttribute("aria-valuemax", "100");
    expect(screen.getByText("Subiendo factura-sintetica.pdf: 0 %…")).toBeInTheDocument();
    expect(screen.getByTestId("location")).toHaveTextContent("/");
  });

  it("2. un formato no permitido muestra un error accesible sin llamar a la API", async () => {
    renderHome();
    const input = screen.getByTestId("home-upload-input");
    fireEvent.change(input, { target: { files: [makeFile("nota.docx", "application/msword")] } });

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Formato de archivo no permitido.",
    );
    expect(requestWithProgressMock).not.toHaveBeenCalled();
  });

  it("3. «Importar carpeta» abre el modal en Inicio sin navegar a Biblioteca", async () => {
    const user = userEvent.setup();
    renderHome();

    const quick = screen.getByRole("region", { name: /accesos rápidos/i });
    await user.click(within(quick).getByRole("button", { name: "Importar carpeta" }));

    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).getByRole("heading", { name: "Importar carpeta" })).toBeInTheDocument();
    // `IMP9-T02-A01`: la descripción ya nombra los dos orígenes; el título se
    // mantiene («Importar carpeta») y su renombrado queda diferido a `P-05b`.
    const description = within(dialog).getByText(/comprobantes sueltos/);
    expect(description).toHaveTextContent("carpeta local");
    // IMP9-T01: ambos orígenes conviven; la carpeta conserva su nota local.
    expect(within(dialog).getByTestId("import-folder-input")).toHaveAttribute(
      "webkitdirectory",
    );
    expect(within(dialog).getByTestId("import-files-input")).toHaveAttribute(
      "accept",
      ".pdf,.png,.jpg,.jpeg,.webp",
    );
    expect(
      within(dialog).getByText(
        "El navegador pedirá confirmación local para acceder a la carpeta.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByTestId("location")).toHaveTextContent("/");
  });

  it("4. «Buscar» navega a /search?focus=query y enfoca el buscador", async () => {
    const user = userEvent.setup();
    renderHome();

    const quick = screen.getByRole("region", { name: /accesos rápidos/i });
    await user.click(within(quick).getByRole("link", { name: "Buscar" }));

    await waitFor(() =>
      expect(screen.getByTestId("location")).toHaveTextContent("/search?focus=query"),
    );
    const searchInput = screen.getByLabelText("Texto de búsqueda");
    await waitFor(() => expect(document.activeElement).toBe(searchInput));
  });

  it("5. una visita normal a /search no roba el foco", async () => {
    render(
      <QueryProvider>
        <MemoryRouter initialEntries={["/search"]}>
          <I18nProvider>
            <SearchView />
          </I18nProvider>
        </MemoryRouter>
      </QueryProvider>,
    );

    const searchInput = screen.getByLabelText("Texto de búsqueda");
    expect(document.activeElement).not.toBe(searchInput);
  });

  it("7. una subida en curso deshabilita «Importar carpeta» y evita la acción competidora", async () => {
    renderHome();
    const quick = screen.getByRole("region", { name: /accesos rápidos/i });
    const uploadButton = within(quick).getByRole("button", { name: "Subir comprobante" });
    const importButton = within(quick).getByRole("button", { name: "Importar carpeta" });
    expect(uploadButton).toBeEnabled();
    expect(importButton).toBeEnabled();

    const input = screen.getByTestId("home-upload-input");
    fireEvent.change(input, { target: { files: [makeFile("factura-sintetica.pdf")] } });

    await waitFor(() => expect(requestWithProgressMock).toHaveBeenCalledTimes(1));
    await waitFor(() => expect(importButton).toBeDisabled());
    expect(uploadButton).toBeDisabled();
    expect(uploadButton).toHaveAttribute("aria-busy", "true");

    // La acción deshabilitada no abre el modal ni compite con la navegación.
    fireEvent.click(importButton);
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(screen.getByTestId("location")).toHaveTextContent("/");
  });

  it("8. con el modal de importación abierto, «Subir comprobante» queda deshabilitado", async () => {
    const user = userEvent.setup();
    renderHome();
    const quick = screen.getByRole("region", { name: /accesos rápidos/i });

    await user.click(within(quick).getByRole("button", { name: "Importar carpeta" }));
    await screen.findByRole("dialog");

    const uploadButton = within(quick).getByRole("button", { name: "Subir comprobante" });
    expect(uploadButton).toBeDisabled();
    expect(uploadButton).toHaveAttribute("aria-busy", "true");
    // Reabrir el modal mientras está abierto tampoco reinicia el flujo.
    expect(within(quick).getByRole("button", { name: "Importar carpeta" })).toBeDisabled();
    expect(screen.getByTestId("location")).toHaveTextContent("/");
  });
});

describe("IMP8-T01 · CA-01 · modal de carpeta compartido", () => {
  it("6. cerrar el modal de Inicio no navega y deja la vista intacta", async () => {
    const user = userEvent.setup();
    renderHome();
    const quick = screen.getByRole("region", { name: /accesos rápidos/i });
    await user.click(within(quick).getByRole("button", { name: "Importar carpeta" }));

    const dialog = await screen.findByRole("dialog");
    await user.click(within(dialog).getByRole("button", { name: "Cancelar" }));

    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    expect(screen.getByTestId("location")).toHaveTextContent("/");
  });
});
