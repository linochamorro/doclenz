/**
 * `IMP13-T02` (`CA-05`) — acción universal «← Atrás»/«← Back».
 *
 * Vuelve a la página anterior real de la sesión (`navigate(-1)`) cuando el
 * router ya tiene historial propio; si la vista se abrió directo por URL (o se
 * recargó sin historial de la app) cae a un destino lógico (`/library`,
 * `/home` o el regreso contextual al lote). El visor puede interceptar el clic
 * con `onBack` para respetar «Cambios sin guardar».
 */

import { useLocation, useNavigate, type NavigateFunction } from "react-router-dom";

import { useI18n } from "../i18n/I18nProvider";
import type { TranslationKey } from "../i18n/dictionaries";

/** Clave de la entrada inicial de React Router. */
const INITIAL_LOCATION_KEY = "default";

/**
 * ¿Existe una entrada anterior dentro de la app? La clave distinta de
 * `default` confirma que el router ya empujó una vista. Tras una recarga en
 * una URL profunda, `history.state.idx` conserva la posición del navegador.
 */
export function hasBackHistory(
  locationKey: string,
  windowState: unknown = typeof window === "undefined" ? null : window.history.state,
): boolean {
  if (locationKey !== INITIAL_LOCATION_KEY) {
    return true;
  }
  if (windowState !== null && typeof windowState === "object") {
    const idx = (windowState as { idx?: unknown }).idx;
    if (typeof idx === "number" && idx > 0) {
      return true;
    }
  }
  return false;
}

/** Navegación reutilizable: historial real o destino de respaldo. */
export function goBackOrFallback(
  navigate: NavigateFunction,
  locationKey: string,
  fallback: string,
): void {
  if (hasBackHistory(locationKey)) {
    navigate(-1);
    return;
  }
  navigate(fallback);
}

export interface BackButtonProps {
  /** Destino lógico si no hay historial previo (por defecto `/library`). */
  fallback?: string;
  /** Intercepta el clic (p. ej. el visor abre «Cambios sin guardar»). */
  onBack?: () => void;
  className?: string;
  testId?: string;
  labelKey?: TranslationKey;
}

export function BackButton({
  fallback = "/library",
  onBack,
  className,
  testId = "back-button",
  labelKey = "nav.back",
}: BackButtonProps) {
  const { t } = useI18n();
  // Las pruebas de vistas aisladas pueden renderizar sin Router: se degrada a
  // un no-op en lugar de romper el render (mismo patrón que `DocumentView`).
  let navigate: NavigateFunction = () => {};
  let locationKey = INITIAL_LOCATION_KEY;
  try {
    navigate = useNavigate();
  } catch {
    // Sin Router: la acción queda inerte.
  }
  try {
    locationKey = useLocation().key;
  } catch {
    // Sin Router: se asume entrada directa.
  }

  function handleClick() {
    if (onBack) {
      onBack();
      return;
    }
    goBackOrFallback(navigate, locationKey, fallback);
  }

  return (
    <button
      type="button"
      className={["button-secondary", "button-back", className].filter(Boolean).join(" ")}
      data-testid={testId}
      onClick={handleClick}
    >
      {t(labelKey)}
    </button>
  );
}
