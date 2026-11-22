/**
 * Confinamiento de foco reutilizable para diálogos `aria-modal` (CA-06).
 *
 * Atrapa `Tab`/`Shift+Tab`, cierra con `Escape` y devuelve el foco al elemento
 * que abrió el diálogo. El manejador se registra en `document` en fase de
 * captura, de modo que funciona aunque el foco esté en el contenedor del
 * diálogo (`tabIndex={-1}`) o en cualquier control interno.
 */

import { useEffect, useRef, type RefObject } from "react";

export const FOCUSABLE_SELECTOR = [
  "a[href]",
  "button:not([disabled])",
  "input:not([disabled]):not([type='hidden'])",
  "select:not([disabled])",
  "textarea:not([disabled])",
  '[tabindex]:not([tabindex="-1"])',
].join(",");

/** Controles tabulables visibles dentro de un contenedor, en orden DOM. */
export function getFocusableElements(container: HTMLElement): HTMLElement[] {
  return Array.from(container.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR)).filter(
    (element) =>
      !element.hasAttribute("disabled") && element.getAttribute("aria-hidden") !== "true",
  );
}

export interface FocusTrapOptions {
  /** El diálogo solo está montado cuando está activo; permite usar `true`. */
  active: boolean;
  containerRef: RefObject<HTMLElement | null>;
  onClose: () => void;
  /** Foco inicial: primer control (por defecto) o el propio contenedor. */
  initialFocus?: "first" | "container";
  /** Alternativa al foco inicial (p. ej. el campo de ruta del modal de lote). */
  initialFocusRef?: RefObject<HTMLElement | null>;
}

export function useFocusTrap({
  active,
  containerRef,
  onClose,
  initialFocus = "first",
  initialFocusRef,
}: FocusTrapOptions): void {
  // Evita reiniciar el trap cuando el padre pasa una closure nueva en cada render.
  const onCloseRef = useRef(onClose);
  onCloseRef.current = onClose;

  useEffect(() => {
    if (!active) {
      return;
    }
    const node = containerRef.current;
    if (!node) {
      return;
    }

    const previouslyFocused = document.activeElement as HTMLElement | null;
    const firstControl = getFocusableElements(node)[0];
    const target = initialFocusRef?.current ?? (initialFocus === "container" ? node : firstControl ?? node);
    target.focus();

    function handleKeyDown(event: KeyboardEvent) {
      // Se vuelve a leer la ref: TypeScript no conserva el estrechamiento de
      // `node` dentro de una función que puede ejecutarse más tarde.
      const container = containerRef.current;
      if (!container) {
        return;
      }

      if (event.key === "Escape") {
        event.preventDefault();
        onCloseRef.current();
        return;
      }
      if (event.key !== "Tab") {
        return;
      }

      const controls = getFocusableElements(container);
      if (controls.length === 0) {
        event.preventDefault();
        container.focus();
        return;
      }

      const first = controls[0];
      const last = controls[controls.length - 1];
      const current = document.activeElement;

      if (event.shiftKey) {
        if (current === first || current === container) {
          event.preventDefault();
          last.focus();
        }
      } else if (current === last || current === container) {
        event.preventDefault();
        first.focus();
      }
    }

    document.addEventListener("keydown", handleKeyDown, true);
    return () => {
      document.removeEventListener("keydown", handleKeyDown, true);
      previouslyFocused?.focus();
    };
  }, [active, containerRef, initialFocus, initialFocusRef]);
}
