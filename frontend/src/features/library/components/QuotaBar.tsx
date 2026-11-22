/** Barra de cuota pura: porcentaje, marca de alerta al 85 % y bloqueo al 100 %. */

import { quotaLevel, quotaPercent } from "../../../shared/domain/quotas";
import { useI18n } from "../../../shared/i18n/I18nProvider";
import type { TranslationKey } from "../../../shared/i18n/dictionaries";

export interface QuotaBarProps {
  usedMb: number;
  quotaMb: number;
}

export function QuotaBar({ usedMb, quotaMb }: QuotaBarProps) {
  const { t } = useI18n();
  const percent = quotaPercent(usedMb, quotaMb);
  const level = quotaLevel(usedMb, quotaMb);

  const message: TranslationKey | null =
    level === "blocked" ? "quota.blocked" : level === "alert" ? "quota.alert" : null;

  return (
    <section className={`quota quota-level-${level}`} aria-label={t("quota.title")}>
      <div className="quota-heading">
        <span>{t("quota.title")}</span>
        <span className="quota-marker-hint">{t("quota.marker")}</span>
      </div>
      <div
        className="quota-bar"
        role="progressbar"
        aria-label={t("quota.title")}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={percent}
        data-level={level}
      >
        <div className="quota-bar-fill" style={{ width: `${percent}%` }} />
        <span className="quota-bar-marker" aria-hidden="true" />
      </div>
      <p className="quota-detail">
        {t("quota.used", { used: Math.round(usedMb), quota: quotaMb, percent })}
      </p>
      {message ? (
        <p className={`quota-message quota-message-${level}`} role="status">
          {t(message)}
        </p>
      ) : null}
    </section>
  );
}
