/**
 * Panel de Evals (RF-08): cuatro grupos de métricas sobre la corrida activa,
 * historial con detalle y ejecución restringida a administradores.
 * Las corridas son deterministas/locales: solo se habla con la API v1.
 */

import { useState } from "react";

import { useCreateEvalsRun, useEvalsRun, useEvalsRuns } from "../../shared/api/hooks";
import type { EvalsMetrics, EvalsRun } from "../../shared/api/v1-planned-types";
import { canRunEvals } from "../../shared/domain/rbac";
import { useI18n } from "../../shared/i18n/I18nProvider";
import type { TranslationKey } from "../../shared/i18n/dictionaries";
import { useAuth } from "../auth/AuthProvider";

interface MetricDef {
  label: TranslationKey;
  read: (metrics: EvalsMetrics) => number;
}

interface MetricGroup {
  title: TranslationKey;
  metrics: MetricDef[];
}

/** Los cuatro grupos exigidos por RF-08 / CA-08 sobre el tipo congelado `EvalsMetrics`. */
const METRIC_GROUPS: readonly MetricGroup[] = [
  {
    title: "evals.group.ocr",
    metrics: [
      { label: "evals.metric.cer", read: (m) => m.ocr_cer },
      { label: "evals.metric.wer", read: (m) => m.ocr_wer },
    ],
  },
  {
    title: "evals.group.extraction",
    metrics: [{ label: "evals.metric.extraction", read: (m) => m.extraction_accuracy }],
  },
  {
    title: "evals.group.retrieval",
    metrics: [
      { label: "evals.metric.recallAtK", read: (m) => m.recall_at_k },
      { label: "evals.metric.mrr", read: (m) => m.mrr },
    ],
  },
  {
    title: "evals.group.citations",
    metrics: [{ label: "evals.metric.citation", read: (m) => m.citation_accuracy }],
  },
];

function formatPercent(value: number): string {
  return `${(value * 100).toFixed(1)} %`;
}

function MetricsPanel({ metrics }: { metrics: EvalsMetrics }) {
  const { t } = useI18n();

  return (
    <div className="evals-metrics">
      {METRIC_GROUPS.map((group) => (
        <section className="evals-metric-group" key={group.title}>
          <h3>{t(group.title)}</h3>
          <dl className="evals-metric-list">
            {group.metrics.map((metric) => (
              <div className="evals-metric" key={metric.label}>
                <dt>{t(metric.label)}</dt>
                <dd>{formatPercent(metric.read(metrics))}</dd>
              </div>
            ))}
          </dl>
        </section>
      ))}
    </div>
  );
}

function RunHistory({
  runs,
  activeId,
  onSelect,
}: {
  runs: EvalsRun[];
  activeId: string | null;
  onSelect: (id: string) => void;
}) {
  const { t } = useI18n();

  return (
    <div className="table-scroll">
      <table className="data-table">
        <thead>
          <tr>
            <th scope="col">{t("evals.history.id")}</th>
            <th scope="col">{t("evals.history.status")}</th>
            <th scope="col">{t("evals.history.created")}</th>
          </tr>
        </thead>
        <tbody>
          {runs.map((run) => (
            <tr key={run.id} className={run.id === activeId ? "row-active" : undefined}>
              <td>
                <button
                  type="button"
                  className="link-button"
                  aria-current={run.id === activeId ? "true" : undefined}
                  onClick={() => onSelect(run.id)}
                >
                  {run.id}
                </button>
              </td>
              <td>{run.status}</td>
              <td>{run.created_at}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function EvalsView() {
  const { t } = useI18n();
  const { user } = useAuth();
  const runsQuery = useEvalsRuns();
  const createRun = useCreateEvalsRun();
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const runs = runsQuery.data?.items ?? [];
  const activeId = selectedId ?? runs[0]?.id ?? null;
  const detailQuery = useEvalsRun(activeId ?? "");
  const canRun = canRunEvals(user);

  if (runsQuery.isPending) {
    return (
      <section className="view">
        <p className="state-loading" role="status">
          {t("common.loading")}
        </p>
      </section>
    );
  }

  if (runsQuery.isError) {
    return (
      <section className="view">
        <div className="empty-state" role="alert">
          <h2>{t("state.error.title")}</h2>
          <p>{t("state.error.description")}</p>
        </div>
      </section>
    );
  }

  return (
    <section className="view">
      <header className="view-header">
        <h1>{t("view.evals.title")}</h1>
        <p className="view-subtitle">{t("view.evals.subtitle")}</p>
      </header>

      <section
        className="panel evals-dataset"
        role="region"
        aria-label={t("evals.dataset.title")}
      >
        <h2>{t("evals.dataset.title")}</h2>
        <p className="view-subtitle">{t("evals.dataset.description")}</p>
        <ul className="dataset-list">
          <li>{t("evals.dataset.classification")}</li>
          <li>{t("evals.dataset.rejection")}</li>
          <li>{t("evals.dataset.fields")}</li>
          <li>{t("evals.dataset.suite")}</li>
        </ul>
      </section>

      <div className="toolbar">
        <span className="counter" aria-live="polite">
          {t("evals.history.title")}
        </span>
        {canRun ? (
          <button
            className="button-primary"
            type="button"
            disabled={createRun.isPending}
            onClick={() => {
              void createRun.mutateAsync({});
            }}
          >
            {createRun.isPending ? t("evals.executing") : t("evals.execute")}
          </button>
        ) : (
          <p className="notice" role="note">
            {t("evals.readonly.notice")}
          </p>
        )}
      </div>

      {runs.length === 0 ? (
        <div className="empty-state" role="status">
          <h2>{t("state.empty.title")}</h2>
          <p>{t("evals.history.empty")}</p>
          <p className="empty-state-hint">{t("state.empty.description")}</p>
        </div>
      ) : (
        <div className="evals-layout">
          <section className="panel" aria-label={t("evals.history.title")}>
            <RunHistory runs={runs} activeId={activeId} onSelect={setSelectedId} />
          </section>

          <section className="panel evals-detail" aria-labelledby="evals-detail-heading">
            <h2 id="evals-detail-heading">{t("evals.detail.title")}</h2>
            {detailQuery.isPending ? (
              <p className="state-loading" role="status">
                {t("common.loading")}
              </p>
            ) : detailQuery.data?.summary ? (
              <MetricsPanel metrics={detailQuery.data.summary} />
            ) : (
              <p className="empty-state-hint" role="status">
                {activeId ? t("evals.detail.empty") : t("evals.detail.select")}
              </p>
            )}
          </section>
        </div>
      )}
    </section>
  );
}
