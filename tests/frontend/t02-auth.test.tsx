import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "../../frontend/src/shared/api/client";
import type { LoginRequest } from "../../frontend/src/shared/api/v1-planned-types";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

const mocks = vi.hoisted(() => ({
  login: vi.fn<(credentials: LoginRequest) => Promise<void>>(),
  logout: vi.fn<() => Promise<void>>(),
}));

vi.mock("../../frontend/src/features/auth/AuthProvider", () => ({
  useAuth: () => ({
    user: null,
    isAuthenticated: false,
    isLoading: false,
    login: mocks.login,
    logout: mocks.logout,
  }),
}));

import { LoginView } from "../../frontend/src/features/auth/LoginView";

function renderLogin() {
  return render(
    <I18nProvider>
      <LoginView />
    </I18nProvider>,
  );
}

describe("F04-T02 · autenticación", () => {
  beforeEach(() => {
    window.localStorage.setItem("doclenz.locale", "es");
    mocks.login.mockReset();
    mocks.logout.mockReset();
  });

  it("envía credenciales y muestra el error i18n cuando falla el login", async () => {
    mocks.login.mockRejectedValueOnce(new ApiError(401, "invalid_credentials", "bad credentials"));
    const user = userEvent.setup();
    renderLogin();

    await user.type(screen.getByLabelText("Usuario"), "admin");
    await user.type(screen.getByLabelText("Contraseña"), "secreto");
    await user.click(screen.getByRole("button", { name: "Entrar" }));

    await waitFor(() => {
      expect(mocks.login).toHaveBeenCalledWith({ username: "admin", password: "secreto" });
    });
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Usuario o contraseña incorrectos.",
    );
  });

  it("deshabilita el botón y muestra estado de carga durante el envío", async () => {
    let finish: (() => void) | undefined;
    mocks.login.mockImplementationOnce(
      () =>
        new Promise<void>((resolve) => {
          finish = resolve;
        }),
    );
    const user = userEvent.setup();
    renderLogin();

    await user.type(screen.getByLabelText("Usuario"), "admin");
    await user.type(screen.getByLabelText("Contraseña"), "secreto");
    await user.click(screen.getByRole("button", { name: "Entrar" }));

    const busyButton = await screen.findByRole("button", { name: "Entrando…" });
    expect(busyButton).toBeDisabled();

    finish?.();
    await waitFor(() => {
      expect(screen.getByRole("button", { name: "Entrar" })).toBeEnabled();
    });
  });
});
