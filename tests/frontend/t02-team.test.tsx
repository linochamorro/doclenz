import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type { UserResponse } from "../../frontend/src/shared/api/v1-planned-types";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

function member(id: string, role: string): UserResponse {
  return {
    id,
    role,
    username: id,
    display_name: id,
    email: null,
    is_active: true,
    preferred_language: "es",
    preferred_theme: "light",
  };
}

const mocks = vi.hoisted(() => ({
  users: [] as UserResponse[],
  create: vi.fn(),
  update: vi.fn(),
  remove: vi.fn(),
  authUser: null as { id: string; role: string } | null,
}));

vi.mock("../../frontend/src/shared/api/hooks", () => ({
  useUsers: () => ({ data: mocks.users, isPending: false, isError: false }),
  useCreateUser: () => ({ mutateAsync: mocks.create, isPending: false }),
  useUpdateUser: () => ({ mutateAsync: mocks.update, isPending: false }),
  useDeleteUser: () => ({ mutateAsync: mocks.remove, isPending: false }),
}));

vi.mock("../../frontend/src/features/auth/AuthProvider", () => ({
  useAuth: () => ({
    user: mocks.authUser,
    isAuthenticated: mocks.authUser !== null,
    isLoading: false,
    login: vi.fn(),
    logout: vi.fn(),
  }),
}));

import { TeamView } from "../../frontend/src/features/team/TeamView";

function renderTeam() {
  return render(
    <I18nProvider>
      <TeamView />
    </I18nProvider>,
  );
}

describe("F04-T02 · equipo", () => {
  beforeEach(() => {
    window.localStorage.setItem("doclenz.locale", "es");
    mocks.create.mockReset();
    mocks.update.mockReset();
    mocks.remove.mockReset();
    mocks.authUser = { id: "u-admin", role: "admin" };
    mocks.users = [member("u1", "user"), member("u2", "user"), member("u3", "user")];
  });

  it("muestra el contador 3 de 4 y deshabilita Añadir usuario al llegar a 4", () => {
    const first = renderTeam();
    expect(screen.getByText("3 de 4 activos")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Añadir usuario" })).toBeEnabled();
    first.unmount();

    mocks.users = [
      member("u1", "user"),
      member("u2", "user"),
      member("u3", "user"),
      member("u4", "user"),
    ];
    renderTeam();
    expect(screen.getByText("4 de 4 activos")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Añadir usuario" })).toBeDisabled();
  });

  it("solo muestra controles de gestión al administrador", () => {
    const first = renderTeam();
    expect(screen.getByRole("button", { name: "Añadir usuario" })).toBeInTheDocument();
    expect(screen.getAllByRole("combobox", { name: "Rol" }).length).toBeGreaterThan(0);
    first.unmount();

    mocks.authUser = { id: "u-user", role: "user" };
    renderTeam();
    expect(screen.queryByRole("button", { name: "Añadir usuario" })).not.toBeInTheDocument();
    expect(
      screen.getByText("Solo el administrador puede gestionar el equipo."),
    ).toBeInTheDocument();
    expect(screen.queryByRole("combobox", { name: "Rol" })).not.toBeInTheDocument();
  });
});
