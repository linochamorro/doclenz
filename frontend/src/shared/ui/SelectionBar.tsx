/**
 * IMP10-T02 (`CA-05`) — barra de acciones en conjunto para Biblioteca y
 * Búsqueda. Presentacional: la vista decide qué botones renderizar y qué
 * hacer; aquí solo se garantiza el contador vivo, el `data-testid` estable y
 * el layout sin overflow en 360 px.
 */

import type { ReactNode } from "react";

import { useI18n } from "../../shared/i18n/I18nProvider";

export interface SelectionBarProps {
  /** `data-testid` de la barra completa (`selection-bar` / `search-selection-bar`). */
  testId: string;
  /** `data-testid` del contador (`selection-count`). */
  countTestId?: string;
  count: number;
  children: ReactNode;
}

export function SelectionBar({ testId, countTestId, count, children }: SelectionBarProps) {
  const { t } = useI18n();
  return (
    <div
      className="selection-bar"
      data-testid={testId}
      role="region"
      aria-label={t("selection.bar.label")}
    >
      <span
        className="selection-count"
        data-testid={countTestId}
        aria-live="polite"
      >
        {t("selection.selectedCount", { count })}
      </span>
      <div className="selection-actions">{children}</div>
    </div>
  );
}
