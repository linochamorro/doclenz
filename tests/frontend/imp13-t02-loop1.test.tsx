/**
 * `IMP13-T02` · Loop 1 · H-01 — la cita navega por el Router (SPA).
 *
 * RED → GREEN: `CitationLink` usa `Link`, conserva el `href` real, llama
 * `onOpen` en un clic primario sin modificadores y respeta ctrl/meta-click.
 */

import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes, useLocation } from "../../frontend/node_modules/react-router-dom";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { CitationLink } from "../../frontend/src/features/search/components/CitationLink";

function LocationProbe() {
  const location = useLocation();
  return <div data-testid="location">{location.pathname}</div>;
}

const DOC_PATH = ["", "documents", "doc-1"].join("/");

function renderAtSearch(onOpen: () => void) {
  return render(
    <I18nProvider>
      <MemoryRouter initialEntries={["/search"]}>
        <Routes>
          <Route
            path="/search"
            element={
              <div>
                <CitationLink
                  documentId="doc-1"
                  title="Factura F001-00000123"
                  page={2}
                  chunkIndex={3}
                  citation="[Factura, pág. 2, frag. 3]"
                  onOpen={onOpen}
                />
                <LocationProbe />
              </div>
            }
          />
          <Route
            path="/documents/:id"
            element={
              <div>
                <div data-testid="document-route">Documento</div>
                <LocationProbe />
              </div>
            }
          />
        </Routes>
      </MemoryRouter>
    </I18nProvider>,
  );
}

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
});

describe("IMP13-T02 · Loop 1 · H-01 · CitationLink SPA", () => {
  it("1. conserva el href real y navega por el Router llamando onOpen", async () => {
    const user = userEvent.setup();
    const onOpen = vi.fn();
    renderAtSearch(onOpen);

    const link = screen.getByRole("link");
    expect(link).toHaveAttribute("href", `${DOC_PATH}?page=2&chunk=3`);

    await user.click(link);

    expect(screen.getByTestId("location")).toHaveTextContent(DOC_PATH);
    expect(screen.getByTestId("document-route")).toBeInTheDocument();
    expect(onOpen).toHaveBeenCalledTimes(1);
  });

  it("2. ctrl/meta-click no marca la restauración ni cambia de ruta", () => {
    const onOpen = vi.fn();
    renderAtSearch(onOpen);
    const link = screen.getByRole("link");

    fireEvent.click(link, { ctrlKey: true });
    expect(onOpen).not.toHaveBeenCalled();
    expect(screen.getByTestId("location")).toHaveTextContent("/search");

    fireEvent.click(link, { metaKey: true });
    expect(onOpen).not.toHaveBeenCalled();
    expect(screen.getByTestId("location")).toHaveTextContent("/search");
  });
});
