/**
 * `IMP13-T02` · `CA-05` — «← Atrás» universal con historial y fallback.
 *
 * RED → GREEN: el componente reutilizable vuelve a la página anterior real si
 * el router tiene historial; si la vista se abrió directo (clave inicial) usa
 * el destino lógico. También permite interceptar el clic para diálogos como
 * «Cambios sin guardar». Datos 100 % sintéticos.
 */

import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Link, MemoryRouter, Route, Routes, useLocation } from "../../frontend/node_modules/react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import {
  BackButton,
  hasBackHistory,
} from "../../frontend/src/shared/ui/BackButton";

function LocationProbe() {
  const location = useLocation();
  return <div data-testid="location">{location.pathname}</div>;
}

function renderHarness(initialEntries: string[], onBack?: () => void) {
  return render(
    <I18nProvider>
      <MemoryRouter initialEntries={initialEntries}>
        <Routes>
          <Route
            path="/home"
            element={
              <div>
                <Link to="/search">Ir a buscar</Link>
                <LocationProbe />
              </div>
            }
          />
          <Route
            path="/search"
            element={
              <div>
                <BackButton fallback="/library" onBack={onBack} testId="under-test" />
                <LocationProbe />
              </div>
            }
          />
          <Route path="/library" element={<div>Biblioteca</div>} />
        </Routes>
      </MemoryRouter>
    </I18nProvider>,
  );
}

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
});

describe("IMP13-T02 · CA-05 · «← Atrás»", () => {
  it("1. con historial vuelve a la página anterior real", async () => {
    const user = userEvent.setup();
    renderHarness(["/home"]);

    await user.click(screen.getByRole("link", { name: "Ir a buscar" }));
    expect(screen.getByTestId("location")).toHaveTextContent("/search");

    await user.click(screen.getByTestId("under-test"));
    expect(screen.getByTestId("location")).toHaveTextContent("/home");
    expect(screen.getByRole("link", { name: "Ir a buscar" })).toBeInTheDocument();
  });

  it("2. abierto directo por URL cae al fallback lógico", async () => {
    const user = userEvent.setup();
    renderHarness(["/search"]);

    expect(screen.getByTestId("under-test")).toHaveAccessibleName("← Atrás");
    await user.click(screen.getByTestId("under-test"));
    expect(screen.getByText("Biblioteca")).toBeInTheDocument();
  });

  it("3. `onBack` intercepta el clic sin navegar (diálogo de cambios)", async () => {
    const user = userEvent.setup();
    const onBack = vi.fn();
    renderHarness(["/search"], onBack);

    await user.click(screen.getByTestId("under-test"));
    expect(onBack).toHaveBeenCalledTimes(1);
    expect(screen.getByTestId("location")).toHaveTextContent("/search");
  });

  it("4. traduce «← Back» en inglés", () => {
    window.localStorage.setItem("doclenz.locale", "en");
    renderHarness(["/search"]);
    expect(screen.getByTestId("under-test")).toHaveAccessibleName("← Back");
  });

  it("5. `hasBackHistory` reconoce clave no inicial e índice del navegador", () => {
    expect(hasBackHistory("default", null)).toBe(false);
    expect(hasBackHistory("default", { idx: 0 })).toBe(false);
    expect(hasBackHistory("default", { idx: 2 })).toBe(true);
    expect(hasBackHistory("abc123", null)).toBe(true);
  });
});
