import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type { QueryRequest, QueryResponse } from "../../frontend/src/shared/api/v1-planned-types";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

const mocks = vi.hoisted(() => ({
  mutate: vi.fn(),
  answer: undefined as QueryResponse | undefined,
  llmAvailable: false,
}));

vi.mock("../../frontend/src/shared/api/hooks", () => ({
  useQueryAnswer: () => ({
    mutateAsync: mocks.mutate,
    data: mocks.answer,
    isPending: false,
    isError: false,
  }),
}));

import { QueryPanel } from "../../frontend/src/features/query/QueryPanel";

function renderQuery() {
  return render(
    <I18nProvider>
      <QueryPanel llmAvailable={mocks.llmAvailable} />
    </I18nProvider>,
  );
}

async function ask(user: ReturnType<typeof userEvent.setup>) {
  await user.type(screen.getByRole("textbox", { name: "Pregunta" }), "¿Cuál es el total?");
  await user.click(screen.getByRole("button", { name: "Preguntar" }));
}

describe("F04-T03 · CA-07 — consulta local y LLM opcional", () => {
  beforeEach(() => {
    window.localStorage.setItem("doclenz.locale", "es");
    mocks.mutate.mockReset();
    mocks.answer = undefined;
    mocks.llmAvailable = false;
  });

  it("por defecto usa modo local sin consentimiento y sin banner de privacidad", async () => {
    const user = userEvent.setup();
    renderQuery();

    expect(screen.queryByText(/Se enviarán únicamente los fragmentos/)).not.toBeInTheDocument();
    await ask(user);

    expect(mocks.mutate).toHaveBeenCalledTimes(1);
    expect(mocks.mutate).toHaveBeenCalledWith(
      expect.objectContaining({ mode: "local_extractive", external_llm_consent: false }),
    );
  });

  it("exige banner y confirmación explícita antes de enviar al proveedor externo", async () => {
    mocks.llmAvailable = true;
    const user = userEvent.setup();
    renderQuery();

    await user.click(screen.getByRole("checkbox", { name: "Asistente externo (LLM)" }));
    await ask(user);

    expect(mocks.mutate).not.toHaveBeenCalled();
    expect(
      screen.getByText(
        "Se enviarán únicamente los fragmentos recuperados de esta consulta al proveedor externo.",
      ),
    ).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Confirmar envío" }));
    expect(mocks.mutate).toHaveBeenCalledWith(
      expect.objectContaining({ mode: "llm_assisted", external_llm_consent: true }),
    );
  });

  it("el toggle «Volver a modo local» anula el consentimiento al instante", async () => {
    mocks.llmAvailable = true;
    const user = userEvent.setup();
    renderQuery();

    await user.click(screen.getByRole("checkbox", { name: "Asistente externo (LLM)" }));
    await ask(user);
    expect(
      screen.getByText(
        "Se enviarán únicamente los fragmentos recuperados de esta consulta al proveedor externo.",
      ),
    ).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Volver a modo local" }));
    expect(screen.queryByText(/Se enviarán únicamente los fragmentos/)).not.toBeInTheDocument();
    expect(screen.getByRole("checkbox", { name: "Asistente externo (LLM)" })).not.toBeChecked();

    await user.click(screen.getByRole("button", { name: "Preguntar" }));
    expect(mocks.mutate).toHaveBeenCalledWith(
      expect.objectContaining({ mode: "local_extractive", external_llm_consent: false }),
    );
  });

  it("renderiza la respuesta y sus citas de forma segura (sin HTML crudo)", () => {
    mocks.answer = {
      answer: 'Resumen <script>alert(1)</script> de Suiza Labs',
      mode_used: "local_extractive",
      provider: null,
      citations: [
        {
          document_id: "doc-9",
          title: 'Factura <img src=x onerror=1>',
          page: 4,
          snippet: 'Suiza Labs <script>malo</script>',
          citation: "[Factura, pág. 4, frag. 2]",
          // IMP5-T02 (`A05`): el enlace usa el chunk_index real del DTO.
          chunk_index: 2,
        },
      ],
    } as QueryResponse;
    const { container } = renderQuery();

    expect(screen.getByText("Respuesta")).toBeInTheDocument();
    expect(container.querySelector("script")).toBeNull();
    expect(container.querySelector("img")).toBeNull();
    expect(container.textContent).toContain("<script>alert(1)</script>");
    expect(container.textContent).toContain("<img src=x onerror=1>");

    const documentId = "doc-9";
    const link = screen.getByRole("link");
    expect(link).toHaveAttribute("href", `/documents/${documentId}?page=4&chunk=2`);
  });

  it("muestra el banner de privacidad en inglés y no envía sin confirmación", async () => {
    mocks.llmAvailable = true;
    window.localStorage.setItem("doclenz.locale", "en");
    const user = userEvent.setup();
    renderQuery();

    await user.click(screen.getByRole("checkbox", { name: "External assistant (LLM)" }));
    await user.type(screen.getByRole("textbox", { name: "Question" }), "What is the total?");
    await user.click(screen.getByRole("button", { name: "Ask" }));

    expect(
      screen.getByText(
        "Only the fragments retrieved for this query will be sent to the external provider.",
      ),
    ).toBeInTheDocument();
    expect(mocks.mutate).not.toHaveBeenCalled();

    await user.click(screen.getByRole("button", { name: "Confirm send" }));
    expect(mocks.mutate).toHaveBeenCalledWith(
      expect.objectContaining({ mode: "llm_assisted", external_llm_consent: true }),
    );
  });
});
