/**
 * `IMP17-T02` (`CA-06`) — selector de tamaño de vista «10 · 25 · 50 · Todos».
 *
 * Presentacional y accesible: `<label for>` explícito (el texto no se mezcla
 * con las opciones), `value` controlado y `onChange` tipado. `all` pide la
 * vista completa (el consumidor traduce a `page_size=1000`).
 *
 * Dirección A Navy; tokens semánticos, 0 gradientes.
 */

import { useI18n } from "../i18n/I18nProvider";

export type ViewSizeValue = number | "all";

export interface ViewSizeSelectorProps {
  /** Base del `id`/`htmlFor`, único dentro de la vista. */
  id: string;
  /** Etiqueta visible (clave i18n ya traducida). */
  label: string;
  /** Tamaños numéricos disponibles, en orden. */
  sizes: readonly number[];
  value: ViewSizeValue;
  onChange: (value: ViewSizeValue) => void;
  testId?: string;
}

export function ViewSizeSelector({
  id,
  label,
  sizes,
  value,
  onChange,
  testId,
}: ViewSizeSelectorProps) {
  const { t } = useI18n();
  return (
    <div className="view-size">
      <label className="view-size-label" htmlFor={id}>
        {label}
      </label>
      <select
        id={id}
        className="view-size-select"
        data-testid={testId}
        value={String(value)}
        onChange={(event) => {
          const next = event.target.value;
          onChange(next === "all" ? "all" : Number(next));
        }}
      >
        {sizes.map((size) => (
          <option key={size} value={size}>
            {size}
          </option>
        ))}
        {/* `CA-06`: la vista completa siempre está disponible al final. */}
        <option value="all">{t("common.all")}</option>
      </select>
    </div>
  );
}
