import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type { Profile } from "../../frontend/src/shared/api/v1-planned-types";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

const mocks = vi.hoisted(() => ({
  profiles: [] as Profile[],
  pending: false,
  error: false,
  create: vi.fn(),
  update: vi.fn(),
  updateId: "",
  remove: vi.fn(),
  authUser: null as { id: string; role: string } | null,
}));

vi.mock("../../frontend/src/shared/api/hooks", () => ({
  useProfiles: () => ({
    data: { items: mocks.profiles, total: mocks.profiles.length },
    isPending: mocks.pending,
    isError: mocks.error,
  }),
  useCreateProfile: () => ({ mutateAsync: mocks.create, isPending: false }),
  useUpdateProfile: (id: string) => ({
    mutateAsync: (payload: unknown) => {
      mocks.updateId = id;
      return mocks.update(payload);
    },
    isPending: false,
  }),
  useDeleteProfile: () => ({ mutateAsync: mocks.remove, isPending: false }),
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

import { ProfilesView } from "../../frontend/src/features/profiles/ProfilesView";

function makeProfile(): Profile {
  return {
    id: "p1",
    name: "Factura",
    description: "Facturas y comprobantes",
    rules: [
      {
        name: "total",
        label: "Total",
        type: "currency",
        required: true,
        pattern: null,
      },
    ],
    created_at: "2026-01-01T00:00:00Z",
    updated_at: "2026-01-01T00:00:00Z",
  };
}

function renderProfiles() {
  return render(
    <I18nProvider>
      <ProfilesView />
    </I18nProvider>,
  );
}

describe("F04-T03 · CA-06 — perfiles y reglas", () => {
  beforeEach(() => {
    window.localStorage.setItem("doclenz.locale", "es");
    mocks.create.mockReset();
    mocks.update.mockReset();
    mocks.updateId = "";
    mocks.remove.mockReset();
    mocks.profiles = [makeProfile()];
    mocks.pending = false;
    mocks.error = false;
    mocks.authUser = { id: "u-admin", role: "admin" };
  });

  it("bloquea la edición para user: aviso «Solo administración» y controles deshabilitados", () => {
    mocks.authUser = { id: "u-user", role: "user" };
    renderProfiles();

    expect(screen.getByText("Solo administración.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Nuevo perfil" })).toBeDisabled();
    expect(screen.getAllByRole("button", { name: "Editar" })[0]).toBeDisabled();
    expect(screen.getAllByRole("button", { name: "Eliminar" })[0]).toBeDisabled();
  });

  it("abre un diálogo accesible y crea un perfil con esquema de campos tipado", async () => {
    const user = userEvent.setup();
    renderProfiles();

    await user.click(screen.getByRole("button", { name: "Nuevo perfil" }));
    const dialog = screen.getByRole("dialog");
    expect(dialog).toHaveAttribute("aria-modal", "true");
    expect(dialog).toHaveFocus();
    expect(
      screen.getByText(/Las reglas solo se aplican a este perfil/),
    ).toBeInTheDocument();

    const typeSelect = within(dialog).getByRole("combobox", { name: "Tipo" });
    for (const type of [
      "text",
      "date",
      "time",
      "number",
      "currency",
      "identity_doc",
      "boolean",
      "enum",
    ]) {
      expect(within(typeSelect).getByRole("option", { name: type })).toBeInTheDocument();
    }

    await user.type(within(dialog).getByLabelText("Nombre"), "Recibo");
    await user.click(within(dialog).getByRole("button", { name: "Guardar" }));

    expect(mocks.create).toHaveBeenCalledWith(
      expect.objectContaining({ name: "Recibo", rules: expect.any(Array) }),
    );
  });

  it("edita un perfil existente y cierra el diálogo con Escape", async () => {
    const user = userEvent.setup();
    renderProfiles();

    await user.click(screen.getAllByRole("button", { name: "Editar" })[0]);
    const nameInput = screen.getByLabelText("Nombre");
    expect(nameInput).toHaveValue("Factura");

    await user.clear(nameInput);
    await user.type(nameInput, "Factura v2");
    await user.click(screen.getByRole("button", { name: "Guardar" }));
    expect(mocks.updateId).toBe("p1");
    expect(mocks.update).toHaveBeenCalledWith(
      expect.objectContaining({ name: "Factura v2" }),
    );

    await user.click(screen.getByRole("button", { name: "Editar" }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("elimina un perfil tras confirmación accesible", async () => {
    const user = userEvent.setup();
    renderProfiles();

    await user.click(screen.getAllByRole("button", { name: "Eliminar" })[0]);
    const confirm = screen.getByRole("alertdialog");
    expect(confirm).toHaveAttribute("aria-modal", "true");
    await user.click(within(confirm).getByRole("button", { name: "Eliminar" }));

    expect(mocks.remove).toHaveBeenCalledWith("p1");
  });

  it("muestra estados de carga, error y vacío", () => {
    mocks.pending = true;
    const loading = renderProfiles();
    expect(screen.getByRole("status")).toHaveTextContent("Cargando…");
    loading.unmount();

    mocks.pending = false;
    mocks.error = true;
    const failed = renderProfiles();
    expect(screen.getByRole("alert")).toHaveTextContent(
      "No se pudo completar la operación",
    );
    failed.unmount();

    mocks.error = false;
    mocks.profiles = [];
    renderProfiles();
    expect(screen.getByRole("status")).toHaveTextContent("Sin resultados");
  });
});
