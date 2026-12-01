/**
 * Consulta local determinista por defecto. El modo LLM es opcional, exige
 * banner de privacidad y confirmación explícita antes de enviar; el botón
 * «Volver a modo local» anula consentimiento y envío pendiente al instante.
 * G-5 sigue sin autorizar: no hay llamadas reales ni lectura de claves.
 */

import { useMemo, useState, type FormEvent } from "react";

import { useQueryAnswer } from "../../shared/api/hooks";
import type { Citation, QueryMode } from "../../shared/api/v1-planned-types";
import { useI18n } from "../../shared/i18n/I18nProvider";
import { CitationLink } from "../search/components/CitationLink";
import { SafeHighlight, termsFromQuery } from "../search/components/SafeHighlight";

export interface QueryPanelProps {
  /** El proveedor solo se ofrece cuando la configuración/health lo habilita. */
  llmAvailable?: boolean;
}

export function QueryPanel({ llmAvailable = false }: QueryPanelProps) {
  const { t } = useI18n();
  const answer = useQueryAnswer();

  const [question, setQuestion] = useState("");
  const [mode, setMode] = useState<QueryMode>("local_extractive");
  const [consent, setConsent] = useState(false);
  const [pendingExternal, setPendingExternal] = useState(false);
  // `U03`: una pregunta vacía no se envía; el aviso es explícito.
  const [questionError, setQuestionError] = useState(false);

  const terms = useMemo(() => termsFromQuery(question), [question]);
  const showPrivacy = pendingExternal && mode === "llm_assisted" && !consent;

  function toggleExternal(checked: boolean) {
    if (checked) {
      setMode("llm_assisted");
      setConsent(false);
      setPendingExternal(true);
    } else {
      setMode("local_extractive");
      setConsent(false);
      setPendingExternal(false);
    }
  }

  function backToLocal() {
    setMode("local_extractive");
    setConsent(false);
    setPendingExternal(false);
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (question.trim() === "") {
      setQuestionError(true);
      setPendingExternal(false);
      return;
    }
    setQuestionError(false);
    if (mode === "llm_assisted" && !consent) {
      setPendingExternal(true);
      return;
    }
    setPendingExternal(false);
    void answer.mutateAsync({
      question: question.trim(),
      mode,
      external_llm_consent: consent,
    });
  }

  function confirmSend() {
    if (question.trim() === "") {
      setQuestionError(true);
      setPendingExternal(false);
      return;
    }
    setConsent(true);
    setPendingExternal(false);
    void answer.mutateAsync({
      question: question.trim(),
      mode: "llm_assisted",
      external_llm_consent: true,
    });
  }

  const data = answer.data;

  return (
    <section className="query-panel panel" aria-labelledby="query-panel-title">
      <h2 id="query-panel-title">{t("query.title")}</h2>
      <p className="view-subtitle">{t("query.subtitle")}</p>

      <form className="query-form" onSubmit={handleSubmit}>
        <div className="field">
          <label htmlFor="query-question">{t("query.question.label")}</label>
          <input
            id="query-question"
            type="text"
            value={question}
            aria-invalid={questionError ? "true" : undefined}
            aria-describedby={questionError ? "query-question-error" : undefined}
            onChange={(event) => {
              setQuestion(event.target.value);
              if (event.target.value.trim() !== "") {
                setQuestionError(false);
              }
            }}
          />
          {questionError ? (
            <span id="query-question-error" className="form-error" role="alert">
              {t("query.question.required")}
            </span>
          ) : null}
        </div>

        {llmAvailable ? (
          <div className="query-llm-controls">
            <label className="inline-check" htmlFor="query-llm-toggle">
              <input
                id="query-llm-toggle"
                type="checkbox"
                checked={mode === "llm_assisted"}
                onChange={(event) => toggleExternal(event.target.checked)}
              />
              <span>{t("query.llm.toggle")}</span>
            </label>
            <p className="cell-secondary">{t("query.llm.notice")}</p>
          </div>
        ) : null}

        {showPrivacy ? (
          <div className="notice privacy-notice" role="note">
            <p>{t("query.llm.privacy")}</p>
            <div className="form-actions">
              <button className="button-primary" type="button" onClick={confirmSend}>
                {t("query.llm.confirm")}
              </button>
              <button className="button-secondary" type="button" onClick={backToLocal}>
                {t("query.llm.backToLocal")}
              </button>
            </div>
          </div>
        ) : null}

        {mode === "llm_assisted" && !showPrivacy ? (
          <div className="form-actions">
            <span className="inline-confirm" role="status">
              {t("query.llm.sent")}
            </span>
            <button className="button-secondary" type="button" onClick={backToLocal}>
              {t("query.llm.backToLocal")}
            </button>
          </div>
        ) : null}

        <div className="form-actions">
          <button className="button-primary" type="submit" disabled={answer.isPending}>
            {answer.isPending ? t("query.submitting") : t("query.submit")}
          </button>
        </div>
      </form>

      {answer.isPending ? (
        <p className="state-loading" role="status">
          {t("common.loading")}
        </p>
      ) : answer.isError ? (
        <div className="empty-state" role="alert">
          <h2>{t("state.error.title")}</h2>
          <p>{t("state.error.description")}</p>
        </div>
      ) : data ? (
        <div className="query-answer">
          <h3>{t("query.answer.title")}</h3>
          <p className="query-answer-text">
            <SafeHighlight text={data.answer} terms={terms} />
          </p>
          <dl className="query-meta">
            <dt>{t("query.meta.mode")}</dt>
            <dd>{t(`query.mode.${data.mode_used}`)}</dd>
            {data.provider ? (
              <>
                <dt>{t("query.meta.provider")}</dt>
                <dd>{data.provider}</dd>
              </>
            ) : null}
          </dl>
          {data.citations.length > 0 ? (
            <ol className="citation-list">
              {data.citations.map((citation, index) => (
                <li key={`${citation.document_id}-${index}`} className="query-citation">
                  <p className="citation-snippet">
                    <SafeHighlight text={citation.snippet} terms={terms} />
                  </p>
                  <CitationLink
                    documentId={citation.document_id}
                    title={citation.title}
                    page={citation.page}
                    citation={citation.citation}
                    chunkIndex={(citation as Citation & { chunk_index?: number }).chunk_index}
                  />
                </li>
              ))}
            </ol>
          ) : null}
        </div>
      ) : (
        <p className="cell-secondary">{t("query.answer.empty")}</p>
      )}
    </section>
  );
}
