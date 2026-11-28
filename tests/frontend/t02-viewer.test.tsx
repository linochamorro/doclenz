import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type { DocumentDetail } from "../../frontend/src/shared/api/v1-planned-types";
import type { ReactNode } from "react";
import { MemoryRouter } from "../../frontend/node_modules/react-router-dom";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

function makeDoc(uploadedBy: string): DocumentDetail {
  return {
    id: "doc-1",
    title: "Factura de prueba",
    profile_id: "p1",
    document_date: "2026-01-15",
    status: "ready",
    page_count: 1,
    uploaded_by: uploadedBy,
    created_at: "2026-01-15T10:00:00Z",
    pages: [{ page_number: 1, text: "Párrafo uno.\n\nPárrafo dos.", image_url: null }],
    fields: [
      { name: "total", value: "100", page: 1, confidence: 0.9 },
      { name: "emisor", value: "Suiza Labs", page: 1, confidence: 0.8 },
    ],
  };
}

const mocks = vi.hoisted(() => ({
  doc: null as DocumentDetail | null,
  update: vi.fn(),
  updateReceipt: vi.fn(),
  remove: vi.fn(),
  authUser: null as { id: string; role: string } | null,
}));

vi.mock("../../frontend/src/shared/api/hooks", () => ({
  useDocument: () => ({ data: mocks.doc, isPending: false, isError: false }),
  useUpdateDocumentFields: () => ({ mutateAsync: mocks.update, isPending: false }),
  useDeleteDocument: () => ({ mutateAsync: mocks.remove, isPending: false }),
  useUpdateReceipt: () => ({ mutateAsync: mocks.updateReceipt ?? vi.fn(), isPending: false }),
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

import { DocumentView } from "../../frontend/src/features/viewer/DocumentView";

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

describe("F04-T02 · visor y edición", () => {
  beforeEach(() => {
    window.localStorage.setItem("doclenz.locale", "es");
    mocks.update.mockReset();
    mocks.remove.mockReset();
    mocks.doc = makeDoc("u-admin");
    mocks.authUser = { id: "u-admin", role: "admin" };
  });

  it("muestra Eliminar para admin siempre y para user solo en documento propio", () => {
    const first = renderViewer();
    expect(screen.getByRole("button", { name: "Eliminar" })).toBeInTheDocument();
    first.unmount();

    mocks.authUser = { id: "u-user", role: "user" };
    mocks.doc = makeDoc("u-admin");
    const second = renderViewer();
    expect(screen.queryByRole("button", { name: "Eliminar" })).not.toBeInTheDocument();
    second.unmount();

    mocks.doc = makeDoc("u-user");
    renderViewer();
    expect(screen.getByRole("button", { name: "Eliminar" })).toBeInTheDocument();
  });

  it("abre una confirmación accesible y la cierra con Escape", async () => {
    const user = userEvent.setup();
    renderViewer();
    await user.click(screen.getByRole("button", { name: "Eliminar" }));
    const dialog = screen.getByRole("alertdialog");
    expect(dialog).toBeInTheDocument();
    expect(dialog).toHaveFocus();
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
  });

  it("guarda todos los campos extraídos al editar", () => {
    renderViewer();
    fireEvent.change(screen.getByLabelText("total"), { target: { value: "150" } });
    fireEvent.click(screen.getByRole("button", { name: "Guardar campos" }));

    expect(mocks.update).toHaveBeenCalledWith({
      fields: [
        { name: "total", value: "150" },
        { name: "emisor", value: "Suiza Labs" },
      ],
    });
  });
});
