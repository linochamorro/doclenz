/**
 * IMP4-T05-fix · Designer — regresiones de la auditoría adversaria:
 * - FIX-02 (`D05`): «Eliminar» solo si `canDelete`; 403 capturado con aviso y
 *   diálogo cerrado, sin promesa rechazada sin manejar.
 * - FIX-07 (`U01`): validación por campo de montos antes del PATCH.
 * - FIX-05 (`D04`): `user` en `/team` ve vista de solo lectura sin `GET /users`.
 * - FIX-06 (`U04`): mínimo de contraseña 12 en cliente y mensajes ES/EN.
 * Datos 100 % sintéticos; solo se mockea la capa HTTP/hooks.
 */

import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { MemoryRouter } from "../../frontend/node_modules/react-router-dom";
import { ApiError } from "../../frontend/src/shared/api/client";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { en, es } from "../../frontend/src/shared/i18n/dictionaries";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { ThemeProvider } from "../../frontend/src/shared/theme/ThemeProvider";
import type { UserResponse } from "../../frontend/src/shared/api/v1-planned-types";

interface AnyRecord {
  [key: string]: unknown;
}

const mocks = vi.hoisted(() => ({
  detail: null as AnyRecord | null,
  updateReceipt: vi.fn(),
  updateFields: vi.fn(),
  deleteDocument: vi.fn(),
  request: vi.fn(),
  authUser: null as { id: string; role: string } | null,
  users: [] as unknown[],
  usersError: false,
  usersEnabledArgs: [] as (boolean | undefined)[],
}));

vi.mock(import("../../frontend/src/shared/api/hooks"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    useDocument: () => ({ data: mocks.detail, isPending: false, isError: false }),
    useUpdateDocumentFields: () => ({ mutateAsync: mocks.updateFields, isPending: false }),
    useUpdateReceipt: () => ({ mutateAsync: mocks.updateReceipt, isPending: false }),
    useDeleteDocument: () => ({ mutateAsync: mocks.deleteDocument, isPending: false }),
    useUsers: (enabled = true) => {
      mocks.usersEnabledArgs.push(enabled);
      return { data: mocks.users, isPending: false, isError: mocks.usersError };
    },
    useCreateUser: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useUpdateUser: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useDeleteUser: () => ({ mutateAsync: vi.fn(), isPending: false }),
  };
});

vi.mock(import("../../frontend/src/features/auth/AuthProvider"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/features/auth/AuthProvider")>();
  return {
    ...actual,
    useAuth: () => ({
      user: mocks.authUser,
      isAuthenticated: mocks.authUser !== null,
      isLoading: false,
      login: vi.fn(),
      logout: vi.fn(),
      updateUser: vi.fn(),
    }),
  };
});

vi.mock("../../frontend/src/shared/api/client", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/client")>();
  return {
    ...actual,
    request: mocks.request,
  };
});

import { DocumentView } from "../../frontend/src/features/viewer/DocumentView";
import { TeamView } from "../../frontend/src/features/team/TeamView";
import { PersonalTab } from "../../frontend/src/features/settings/components/PersonalTab";

function makeReceiptDetail(overrides: AnyRecord = {}): AnyRecord {
  return {
    id: "doc-draft",
    title: "Boleta sintética",
    profile_id: "boleta",
    document_date: "2026-01-15",
    status: "ready",
    page_count: 1,
    uploaded_by: "u-admin",
    created_at: "2026-01-15T10:00:00Z",
    review_status: "draft",
    pages: [
      { page_number: 1, text: "Texto sintético de la página uno.", image_url: null },
    ],
    fields: [{ name: "total", value: "100", page: 1, confidence: 0.9 }],
    receipt: {
      receipt_type: "boleta",
      series: "B001",
      correlative: "000123",
      receipt_number: "B001-000123",
      issue_date: "2026-01-15",
      issue_time: "10:30",
      due_date: null,
      currency: "PEN",
      payment_method: "Contado",
      issuer_ruc: "20123456789",
      issuer_name: "Empresa Sintética S.A.C.",
      issuer_address: "Av. Sintética 123",
      customer_doc_type: "DNI",
      customer_doc_number: "12345678",
      customer_name: "Cliente Sintético",
      customer_address: "Jr. Sintético 456",
      subtotal: "84.75",
      tax_igv: "15.25",
      discount_amount: "0.00",
      other_charges: "0.00",
      total_amount: "100.00",
      validation_warnings_json: [],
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
      is_manually_edited: false,
    },
    ...overrides,
  };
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

function wrapSettings(node: ReactNode) {
  return (
    <I18nProvider>
      <ThemeProvider>{node}</ThemeProvider>
    </I18nProvider>
  );
}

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

describe("IMP4-T05-fix · FIX-02 (D05) — borrado ajeno", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    window.localStorage.setItem("doclenz.locale", "es");
    mocks.usersEnabledArgs = [];
    mocks.usersError = false;
    mocks.users = [];
    mocks.updateFields.mockResolvedValue(undefined);
    mocks.updateReceipt.mockResolvedValue(undefined);
    mocks.deleteDocument.mockResolvedValue(undefined);
    mocks.request.mockResolvedValue(undefined);
  });

  it("1. `user` no ve «Eliminar» en un comprobante subido por `admin`", async () => {
    mocks.authUser = { id: "u-user", role: "user" };
    mocks.detail = makeReceiptDetail({ uploaded_by: "u-admin" });
    render(wrap(<DocumentView documentId="doc-draft" />));

    // El formulario está en modo edición (borrador) y aun así no ofrece borrar.
    expect(await screen.findByRole("button", { name: "Guardar" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Eliminar" })).not.toBeInTheDocument();
  });

  it("2. el propietario sigue viendo «Eliminar» (regresión del control positivo)", async () => {
    mocks.authUser = { id: "u-user", role: "user" };
    mocks.detail = makeReceiptDetail({ uploaded_by: "u-user" });
    render(wrap(<DocumentView documentId="doc-draft" />));

    expect(await screen.findByRole("button", { name: "Eliminar" })).toBeInTheDocument();
  });

  it("3. 403 al confirmar: cierra el diálogo, muestra aviso claro y no deja promesa rechazada", async () => {
    const user = userEvent.setup();
    mocks.authUser = { id: "u-admin", role: "admin" };
    mocks.detail = makeReceiptDetail({ uploaded_by: "u-admin" });
    mocks.deleteDocument.mockRejectedValue(new ApiError(403, "FORBIDDEN", "forbidden"));

    const unhandled: unknown[] = [];
    const onUnhandled = (event: PromiseRejectionEvent) => {
      unhandled.push(event.reason);
      event.preventDefault();
    };
    window.addEventListener("unhandledrejection", onUnhandled);

    render(wrap(<DocumentView documentId="doc-draft" />));
    await user.click(await screen.findByRole("button", { name: "Eliminar" }));
    const dialog = screen.getByRole("alertdialog");
    await user.click(within(dialog).getByRole("button", { name: "Eliminar" }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("No tienes permiso para eliminar este documento.");
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Boleta sintética" })).toBeInTheDocument();

    // Deja correr la cola de microtareas para detectar rechazos sin manejar.
    await new Promise((resolve) => setTimeout(resolve, 0));
    window.removeEventListener("unhandledrejection", onUnhandled);
    expect(unhandled).toHaveLength(0);
  });
});

describe("IMP4-T05-fix · FIX-07 (U01) — validación de montos por campo", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    window.localStorage.setItem("doclenz.locale", "es");
    mocks.usersEnabledArgs = [];
    mocks.users = [];
    mocks.updateFields.mockResolvedValue(undefined);
    mocks.updateReceipt.mockResolvedValue(undefined);
    mocks.request.mockResolvedValue(undefined);
    mocks.authUser = { id: "u-admin", role: "admin" };
    mocks.detail = makeReceiptDetail();
  });

  it("4. `abc` y `-5` bloquean el guardado y muestran el error junto al campo", async () => {
    const user = userEvent.setup();
    render(wrap(<DocumentView documentId="doc-draft" />));

    const subtotal = await screen.findByLabelText("Subtotal");
    fireEvent.change(subtotal, { target: { value: "abc" } });
    fireEvent.change(screen.getByLabelText("Total"), { target: { value: "-5" } });
    await user.click(screen.getByRole("button", { name: "Guardar" }));

    expect(mocks.updateReceipt).not.toHaveBeenCalled();

    const subtotalInput = screen.getByLabelText("Subtotal");
    const totalInput = screen.getByLabelText("Total");
    expect(subtotalInput).toHaveAttribute("aria-invalid", "true");
    expect(totalInput).toHaveAttribute("aria-invalid", "true");

    const errors = screen.getAllByRole("alert");
    const messages = errors.map((node) => node.textContent ?? "");
    expect(messages.filter((text) => text.includes("número mayor o igual a 0"))).toHaveLength(2);

    // El resto del formulario permanece intacto.
    expect(screen.getByLabelText("Serie")).toHaveValue("B001");
    expect(screen.getByLabelText("Razón social del emisor")).toHaveValue(
      "Empresa Sintética S.A.C.",
    );
  });

  it("5. corregir los montos vuelve a permitir el PATCH (vacío se admite como nulo)", async () => {
    const user = userEvent.setup();
    render(wrap(<DocumentView documentId="doc-draft" />));

    const subtotal = await screen.findByLabelText("Subtotal");
    fireEvent.change(subtotal, { target: { value: "abc" } });
    await user.click(screen.getByRole("button", { name: "Guardar" }));
    expect(mocks.updateReceipt).not.toHaveBeenCalled();

    fireEvent.change(subtotal, { target: { value: "" } });
    expect(screen.queryByText("El importe debe ser un número mayor o igual a 0.")).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Guardar" }));

    await waitFor(() => expect(mocks.updateReceipt).toHaveBeenCalledTimes(1));
    const payload = mocks.updateReceipt.mock.calls[0][0] as AnyRecord;
    expect(payload.subtotal).toBeNull();
    expect(payload.total_amount).toBe("100.00");
    expect(payload.tax_igv).toBe("15.25");
  });

  it("6. paridad ES/EN del mensaje de importe inválido", () => {
    expect(es["viewer.receipt.amountInvalid"]).toBe(
      "El importe debe ser un número mayor o igual a 0.",
    );
    expect(en["viewer.receipt.amountInvalid"]).toBe(
      "The amount must be a number greater than or equal to 0.",
    );
  });
});

describe("IMP4-T05-fix · FIX-05 (D04) — `user` en /team sin 403", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    window.localStorage.setItem("doclenz.locale", "es");
    mocks.usersEnabledArgs = [];
    mocks.usersError = false;
    mocks.users = [member("u-admin", "admin"), member("u-user", "user")];
    mocks.authUser = { id: "u-admin", role: "admin" };
  });

  it("7. `user` ve solo lectura con aviso y enlace a Inicio, sin consultar usuarios ni pintar error", () => {
    mocks.authUser = { id: "u-user", role: "user" };
    mocks.usersError = true; // Aunque la consulta estuviera en error, no debe gobernar la vista.
    render(wrap(<TeamView />));

    expect(screen.getByText("Solo el administrador puede gestionar el equipo.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Inicio" })).toHaveAttribute("href", "/");
    expect(screen.queryByText("No se pudo completar la operación")).not.toBeInTheDocument();
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Añadir usuario" })).not.toBeInTheDocument();

    // La consulta queda deshabilitada: no se dispara `GET /users`.
    expect(mocks.usersEnabledArgs).not.toHaveLength(0);
    expect(mocks.usersEnabledArgs.every((enabled) => enabled === false)).toBe(true);
  });

  it("8. `admin` conserva la vista de gestión y consulta usuarios", () => {
    render(wrap(<TeamView />));

    expect(screen.getByRole("button", { name: "Añadir usuario" })).toBeInTheDocument();
    expect(screen.getByRole("table")).toBeInTheDocument();
    expect(mocks.usersEnabledArgs.every((enabled) => enabled === true)).toBe(true);
  });
});

describe("IMP4-T05-fix · FIX-06 (U04) — mínimo de contraseña 12", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    window.localStorage.setItem("doclenz.locale", "es");
    mocks.request.mockResolvedValue(undefined);
  });

  it("9. 8–11 caracteres bloquean en cliente sin PATCH y explican el mínimo de 12", async () => {
    const user = userEvent.setup();
    render(wrapSettings(<PersonalTab />));

    await user.type(screen.getByLabelText("Contraseña actual"), "actual-sintetica");
    await user.type(screen.getByLabelText("Nueva contraseña"), "ocho1234");
    await user.click(screen.getByRole("button", { name: "Cambiar contraseña" }));

    expect(
      screen.getByText("La nueva contraseña debe tener al menos 12 caracteres."),
    ).toBeInTheDocument();
    expect(mocks.request).not.toHaveBeenCalled();

    await user.clear(screen.getByLabelText("Nueva contraseña"));
    await user.type(screen.getByLabelText("Nueva contraseña"), "once1234567");
    await user.click(screen.getByRole("button", { name: "Cambiar contraseña" }));
    expect(mocks.request).not.toHaveBeenCalled();
  });

  it("10. 12+ caracteres envían el PATCH y el input declara minLength 12", async () => {
    const user = userEvent.setup();
    render(wrapSettings(<PersonalTab />));

    const newPassword = screen.getByLabelText("Nueva contraseña");
    expect(newPassword).toHaveAttribute("minlength", "12");

    await user.type(screen.getByLabelText("Contraseña actual"), "actual-sintetica");
    await user.type(newPassword, "doce12345678");
    await user.click(screen.getByRole("button", { name: "Cambiar contraseña" }));

    await waitFor(() => expect(mocks.request).toHaveBeenCalledTimes(1));
    expect(mocks.request).toHaveBeenCalledWith("PATCH", expect.any(String), {
      current_password: "actual-sintetica",
      new_password: "doce12345678",
    });
  });

  it("11. mensaje ES/EN coherente con el mínimo 12", () => {
    expect(es["settings.personal.password.short"]).toBe(
      "La nueva contraseña debe tener al menos 12 caracteres.",
    );
    expect(en["settings.personal.password.short"]).toBe(
      "The new password must be at least 12 characters long.",
    );
  });
});
