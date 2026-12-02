/**
 * IMP4-T02 · CA-05 + CA-06 lógica — progreso de subida, flujo borrador y
 * vista de archivo ilegible. Datos 100 % sintéticos.
 */

import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "../../frontend/src/shared/api/client";
import { MemoryRouter } from "../../frontend/node_modules/react-router-dom";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

const navigateMock = vi.hoisted(() => vi.fn());
const requestWithProgressMock = vi.hoisted(() => vi.fn());
const storeMock = vi.hoisted(() =>
  vi.fn((file: File) => `store-key-${file.name}`),
);
const takeMock = vi.hoisted(() =>
  vi.fn((key: string) => {
    if (key === "store-key-inlegible.pdf") {
      return new File(["contenido-sintetico"], "inlegible.pdf", {
        type: "application/pdf",
      });
    }
    return null;
  }),
);

/* jsdom no implementa URL.createObjectURL para File; se simula en pruebas. */
const createObjectURLMock = vi.fn(() => "blob:mock-url");
const revokeObjectURLMock = vi.fn();
beforeEach(() => {
  Object.defineProperty(URL, "createObjectURL", {
    value: createObjectURLMock,
    configurable: true,
    writable: true,
  });
  Object.defineProperty(URL, "revokeObjectURL", {
    value: revokeObjectURLMock,
    configurable: true,
    writable: true,
  });
});

vi.mock(import("../../frontend/node_modules/react-router-dom"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("react-router-dom")>();
  return {
    ...actual,
    useNavigate: () => navigateMock,
  };
});

vi.mock(import("../../frontend/src/shared/api/client"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/client")>();
  return {
    ...actual,
    requestWithProgress: requestWithProgressMock,
    storeUnreadableFile: storeMock,
    takeUnreadableFile: takeMock,
  };
});

vi.mock(import("../../frontend/src/shared/api/hooks"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    // `useUploadDocument` se conserva real: crea el FormData con review_status.
    useDocuments: () => ({
      data: { items: [], total: 0, page: 1, page_size: 10 },
      isPending: false,
      isError: false,
    }),
    useQuota: () => ({
      data: { used_mb: 0, quota_mb: 512, usage_ratio: 0, blocked: false },
      isPending: false,
      isError: false,
    }),
    useProfiles: () => ({ data: { items: [{ id: "p1", name: "General" }] } }),
    useImportFolder: () => ({ mutateAsync: vi.fn(), isPending: false }),
  };
});

vi.mock(import("../../frontend/src/features/auth/AuthProvider"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/features/auth/AuthProvider")>();
  return {
    ...actual,
    useAuth: () => ({
      user: { id: "u-admin", role: "admin" },
      isAuthenticated: true,
      isLoading: false,
    }),
  };
});

import { LibraryView } from "../../frontend/src/features/library/LibraryView";
import { DropZone } from "../../frontend/src/features/library/components/DropZone";
import { UnreadableReviewView } from "../../frontend/src/features/library/UnreadableReviewView";

function wrapLibrary(node: React.ReactNode, initialEntries: string[] = ["/"]) {
  return (
    <QueryProvider>
      <MemoryRouter initialEntries={initialEntries}>
        <I18nProvider>
          {node}
        </I18nProvider>
      </MemoryRouter>
    </QueryProvider>
  );
}

function renderDropZone(
  progress: {
    percent: number;
    phase: "uploading" | "processing" | "completed";
    fileName?: string;
  } | null = null,
) {
  return render(
    wrapLibrary(
      <DropZone usedMb={0} quotaMb={512} progress={progress} onFile={vi.fn()} />,
    ),
  );
}

function renderLibrary() {
  return render(wrapLibrary(<LibraryView />));
}

function makeFile(name: string, type: string) {
  return new File(["contenido-sintetico-de-prueba"], name, { type });
}

function defaultUploadResponse() {
  requestWithProgressMock.mockResolvedValue({ id: "doc-1", title: "Factura" } as never);
}

describe("IMP4-T02 · CA-05 · DropZone: botón estilizado y barra de progreso", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    window.localStorage.setItem("doclenz.locale", "es");
  });

  it("1. reemplaza el input crudo por un botón «Seleccionar archivo» con input oculto asociado", () => {
    renderDropZone();
    expect(screen.getByRole("button", { name: "Seleccionar archivo" })).toBeInTheDocument();
    const input = screen.getByLabelText("Seleccionar archivo");
    expect(input).toHaveAttribute("type", "file");
    expect(input).toHaveAttribute("hidden");
  });

  it("2. muestra la barra de progreso (role=" + '"progressbar"' + ") con porcentaje mientras sube", () => {
    renderDropZone({ percent: 40, phase: "uploading", fileName: "factura.pdf" });
    const progress = screen.getByRole("progressbar");
    expect(progress).toHaveAttribute("aria-valuenow", "40");
    expect(progress).toHaveAttribute("aria-valuemin", "0");
    expect(progress).toHaveAttribute("aria-valuemax", "100");
    expect(screen.getByText("Subiendo factura.pdf: 40 %…")).toBeInTheDocument();
  });

  it("3. muestra la fase de procesamiento (OCR) al 100 %", () => {
    renderDropZone({ percent: 100, phase: "processing", fileName: "factura.pdf" });
    expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "100");
    expect(
      screen.getByText("Procesando OCR y extrayendo datos… 100 %: factura.pdf"),
    ).toBeInTheDocument();
  });

  it("4. advierte al soltar múltiples archivos y carga solo el primero", () => {
    const onFile = vi.fn();
    const { container } = render(
      wrapLibrary(
        <DropZone usedMb={0} quotaMb={512} onFile={onFile} />,
      ),
    );
    const dropZone = container.querySelector(".drop-zone");
    expect(dropZone).not.toBeNull();
    const files = [
      new File(["a"], "uno.pdf", { type: "application/pdf" }),
      new File(["b"], "dos.pdf", { type: "application/pdf" }),
    ];
    fireEvent.drop(dropZone as HTMLElement, {
      dataTransfer: { files },
    } as unknown as React.DragEvent<HTMLDivElement>);
    expect(onFile).toHaveBeenCalledTimes(1);
    expect(onFile).toHaveBeenCalledWith(files[0]);
    expect(screen.getByRole("alert")).toHaveTextContent(/Se detectaron 2 archivos/);
  });

  it("5. rechaza en cliente un archivo de más de 50 MB sin llamar a la subida", () => {
    const onFile = vi.fn();
    render(wrapLibrary(<DropZone usedMb={0} quotaMb={512} onFile={onFile} />));
    const file = makeFile("grande.pdf", "application/pdf");
    Object.defineProperty(file, "size", { value: 60 * 1024 * 1024 });
    const input = screen.getByLabelText("Seleccionar archivo");
    fireEvent.change(input, { target: { files: [file] } });
    expect(screen.getByRole("alert")).toHaveTextContent("El archivo supera el límite de 50 MB.");
    expect(onFile).not.toHaveBeenCalled();
    expect(requestWithProgressMock).not.toHaveBeenCalled();
  });
});

describe("IMP4-T02 · CA-05 · flujo borrador (draft) al subir un documento", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    window.localStorage.setItem("doclenz.locale", "es");
    defaultUploadResponse();
  });

  it("6. envía review_status: «draft» y navega al visor de revisión en 201", async () => {
    const file = makeFile("factura.pdf", "application/pdf");
    renderLibrary();
    const input = screen.getByLabelText("Seleccionar archivo");
    fireEvent.change(input, { target: { files: [file] } });

    await waitFor(() => expect(requestWithProgressMock).toHaveBeenCalled());
    const [, , form] = requestWithProgressMock.mock.calls[0];
    expect(form instanceof FormData).toBe(true);
    expect(form.get("review_status")).toBe("draft");
    expect(form.get("file")).toBe(file);

    await waitFor(() =>
      expect(navigateMock).toHaveBeenCalledWith(`/documents/${"doc-1"}`),
    );
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("7. 422 UNREADABLE_RECEIPT: no guarda en BD, navega a /unreadable-review con el File en memoria", async () => {
    requestWithProgressMock.mockRejectedValue(new ApiError(422, "UNREADABLE_RECEIPT"));
    const file = makeFile("inlegible.pdf", "application/pdf");
    renderLibrary();
    const input = screen.getByLabelText("Seleccionar archivo");
    fireEvent.change(input, { target: { files: [file] } });

    await waitFor(() => expect(storeMock).toHaveBeenCalledWith(file));
    await waitFor(() =>
      expect(navigateMock).toHaveBeenCalledWith(
        expect.stringMatching(/^\/unreadable-review\?file=/),
      ),
    );
  });

  it("8. 422 NOT_A_RECEIPT: rechazo claro sin navegar", async () => {
    requestWithProgressMock.mockRejectedValue(new ApiError(422, "NOT_A_RECEIPT"));
    const file = makeFile("nota.txt", "text/plain");
    renderLibrary();
    const input = screen.getByLabelText("Seleccionar archivo");
    fireEvent.change(input, { target: { files: [file] } });

    await waitFor(() =>
      expect(screen.getByRole("alert")).toHaveTextContent(
        "El archivo no corresponde a una boleta ni a una factura.",
      ),
    );
    expect(navigateMock).not.toHaveBeenCalled();
  });

  it("9. 415 UNSUPPORTED_MEDIA_TYPE: rechazo claro sin navegar", async () => {
    requestWithProgressMock.mockRejectedValue(new ApiError(415, "UNSUPPORTED_MEDIA_TYPE"));
    // Extensión permitida para que el rechazo venga del servidor (415), no del cliente.
    const file = makeFile("documento.pdf", "application/pdf");
    renderLibrary();
    const input = screen.getByLabelText("Seleccionar archivo");
    fireEvent.change(input, { target: { files: [file] } });

    await waitFor(() =>
      expect(screen.getByRole("alert")).toHaveTextContent("Solo se aceptan archivos PDF e imágenes."),
    );
    expect(navigateMock).not.toHaveBeenCalled();
  });

  it("10. informa las fases reales de subida y procesamiento (OCR)", async () => {
    let onProgressHandler: ((e: { phase: string; percent: number }) => void) | undefined;
    // No se resuelve: así la barra de progreso se mantiene visible para inspección.
    requestWithProgressMock.mockImplementation((_m, _p, _form, onProgress) => {
      onProgressHandler = onProgress;
      return new Promise(() => {});
    });
    renderLibrary();
    const input = screen.getByLabelText("Seleccionar archivo");
    fireEvent.change(input, {
      target: { files: [makeFile("x.pdf", "application/pdf")] },
    });
    await waitFor(() => expect(onProgressHandler).toBeDefined());
    // Fase de subida con porcentaje real. `IMP8-T01` (`CA-02`) mapea el
    // 0..100 real de XHR a 0..35: 25 % de subida ⇒ 9 % de la barra total.
    act(() => {
      onProgressHandler({ phase: "uploading", percent: 25 });
    });
    expect(
      screen
        .getAllByRole("progressbar")
        .some((bar) => bar.getAttribute("aria-valuenow") === "9"),
    ).toBe(true);
    expect(screen.getByText("Subiendo x.pdf: 9 %…")).toBeInTheDocument();
    // `IMP8-T01` (`CA-02`): una sola etiqueta viva — DropZone es la única
    // fuente del estado; LibraryView ya no duplica «Procesando…».
    act(() => {
      onProgressHandler({ phase: "processing", percent: 100 });
    });
    expect(screen.getAllByText(/Procesando OCR y extrayendo datos…/)).toHaveLength(1);
    expect(
      screen
        .getAllByRole("progressbar")
        .some((bar) => bar.getAttribute("aria-valuenow") === "35"),
    ).toBe(true);
    expect(onProgressHandler).toBeDefined();
  });
});

describe("IMP4-T02 · CA-06 · vista de archivo ilegible (/unreadable-review)", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    window.localStorage.setItem("doclenz.locale", "es");
    takeMock.mockReturnValue(
      new File(["contenido-sintetico"], "inlegible.pdf", { type: "application/pdf" }),
    );
    defaultUploadResponse();
  });

  it("11. muestra la alerta de cabecera y el título de archivo ilegible", async () => {
    render(wrapLibrary(<UnreadableReviewView />, ["/unreadable-review?file=store-key-inlegible.pdf"]));
    await waitFor(() =>
      expect(screen.getByRole("heading", { name: "Archivo ilegible" })).toBeInTheDocument(),
    );
    expect(
      screen.getByText(
        "Este archivo no se pudo clasificar como comprobante (boleta o factura). No se guardó en la base de datos.",
      ),
    ).toBeInTheDocument();
  });

  it("12. muestra la imagen local del documento original y su nombre", async () => {
    render(wrapLibrary(<UnreadableReviewView />, ["/unreadable-review?file=store-key-inlegible.pdf"]));
    await waitFor(() => screen.getByText("inlegible.pdf"));
    const img = document.querySelector(".unreadable-image") as HTMLImageElement | null;
    expect(img).not.toBeNull();
    expect(img?.getAttribute("src")).toBe("blob:mock-url");
  });

  it("13. ofrece «Volver a cargar» y «Volver a Biblioteca»", async () => {
    render(wrapLibrary(<UnreadableReviewView />, ["/unreadable-review?file=store-key-inlegible.pdf"]));
    await waitFor(() =>
      expect(screen.getByRole("button", { name: "Volver a cargar" })).toBeInTheDocument(),
    );
    expect(screen.getByRole("button", { name: "Volver a Biblioteca" })).toBeInTheDocument();
  });

  it("14. «Volver a Biblioteca» navega a /library", async () => {
    const user = userEvent.setup();
    render(wrapLibrary(<UnreadableReviewView />, ["/unreadable-review?file=store-key-inlegible.pdf"]));
    await waitFor(() =>
      expect(screen.getByRole("button", { name: "Volver a Biblioteca" })).toBeInTheDocument(),
    );
    await user.click(screen.getByRole("button", { name: "Volver a Biblioteca" }));
    expect(navigateMock).toHaveBeenCalledWith("/library");
  });

  it("15. «Volver a cargar» con 201 navega al visor de revisión del documento", async () => {
    requestWithProgressMock.mockResolvedValue({ id: "doc-3" } as never);
    const user = userEvent.setup();
    render(wrapLibrary(<UnreadableReviewView />, ["/unreadable-review?file=store-key-inlegible.pdf"]));
    await waitFor(() =>
      expect(screen.getByRole("button", { name: "Volver a cargar" })).toBeInTheDocument(),
    );
    await user.click(screen.getByRole("button", { name: "Volver a cargar" }));
    await waitFor(() =>
      expect(navigateMock).toHaveBeenCalledWith(`/documents/${"doc-3"}`),
    );
  });

  it("16. «Volver a cargar» con UNREADABLE_RECEIPT se queda en la misma vista (File en memoria)", async () => {
    requestWithProgressMock.mockRejectedValue(new ApiError(422, "UNREADABLE_RECEIPT"));
    const user = userEvent.setup();
    render(wrapLibrary(<UnreadableReviewView />, ["/unreadable-review?file=store-key-inlegible.pdf"]));
    await waitFor(() =>
      expect(screen.getByRole("button", { name: "Volver a cargar" })).toBeInTheDocument(),
    );
    await user.click(screen.getByRole("button", { name: "Volver a cargar" }));
    await waitFor(() =>
      expect(navigateMock).toHaveBeenCalledWith(
        expect.stringMatching(/^\/unreadable-review\?file=/),
      ),
    );
    expect(storeMock).toHaveBeenLastCalledWith(
      expect.objectContaining({ name: "inlegible.pdf" }),
    );
  });

  it("17. sin clave de archivo muestra error y no renderiza imagen", async () => {
    render(wrapLibrary(<UnreadableReviewView />, ["/unreadable-review"]));
    await waitFor(() =>
      expect(screen.getByText("No se encontró el archivo para revisar.")).toBeInTheDocument(),
    );
    expect(screen.queryByRole("img")).toBeNull();
  });

  it("18. «Volver a cargar» deshabilita el botón y marca aria-busy mientras re-envía", async () => {
    // Se mantiene pendiente: nunca se resuelve, así el estado de carga persiste.
    requestWithProgressMock.mockImplementation(() => new Promise(() => {}));
    const user = userEvent.setup();
    render(wrapLibrary(<UnreadableReviewView />, ["/unreadable-review?file=store-key-inlegible.pdf"]));
    await waitFor(() =>
      expect(screen.getByRole("button", { name: "Volver a cargar" })).toBeInTheDocument(),
    );
    await user.click(screen.getByRole("button", { name: "Volver a cargar" }));
    await waitFor(() => {
      const b = screen.getByRole("button", { name: /Subiendo/ });
      expect(b).toBeDisabled();
      expect(b).toHaveAttribute("aria-busy", "true");
    });
  });
});
