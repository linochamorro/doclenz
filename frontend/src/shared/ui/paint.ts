/**
 * IMP8-T01 · CA-02 — utilidad compartida de pintura.
 *
 * React 18/19 puede agrupar el commit del 100 % con la navegación y desmontar
 * la vista sin llegar a pintarlo (causa raíz de `IMP7-T03`). `flushSync`
 * commitea el estado final y esta función cede **un** frame real antes de
 * abandonar la ruta; sin `requestAnimationFrame` (entornos no gráficos) se
 * resuelve de inmediato.
 */
export function nextPaintFrame(): Promise<void> {
  return new Promise<void>((resolve) => {
    if (typeof requestAnimationFrame === "function") {
      requestAnimationFrame(() => resolve());
    } else {
      resolve();
    }
  });
}
