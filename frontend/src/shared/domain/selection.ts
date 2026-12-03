/**
 * IMP10-T02 (`CA-05`) — regla pura de borrado en lote compartida por las
 * vistas. Vive en `shared/domain` (no en `shared/api`) para que la UI pueda
 * importarla sin arrastrar los hooks de React Query; `shared/api/hooks.ts` la
 * reexporta para conservar la API pública que fijó el Developer.
 */

import type { SearchResult } from "../api/v1-planned-types";

/**
 * Filtra los resultados a los `document_id` que el usuario puede borrar.
 *
 * `can_delete` se interpreta de forma conservadora para la UX: la ausencia del
 * campo (respuesta antigua o cacheada) cuenta como **permitido**; solo un
 * `false` explícito —ajeno para un `user`— excluye la fila.
 *
 * Sin `selectedIds` devuelve todos los permitidos en el orden de `results`
 * (útil para «seleccionar todos»); con `selectedIds` devuelve solo los
 * seleccionados que además son borrables, preservando el orden de la selección
 * y sin duplicados.
 */
export function selectedDeletableIds(
  results: readonly Pick<SearchResult, "document_id" | "can_delete">[],
  selectedIds?: Iterable<string>,
): string[] {
  const allowed = results
    .filter((result) => result.can_delete !== false)
    .map((result) => result.document_id);
  if (selectedIds === undefined) {
    return allowed;
  }
  const deletable = new Set(allowed);
  const picked: string[] = [];
  const seen = new Set<string>();
  for (const id of selectedIds) {
    if (deletable.has(id) && !seen.has(id)) {
      seen.add(id);
      picked.push(id);
    }
  }
  return picked;
}
