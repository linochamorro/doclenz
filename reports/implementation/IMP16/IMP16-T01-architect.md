# IMP16-T01 — Cierre del Architect — Login, duplicados individuales, ruta y bulk-edit

- **Bloque:** `P-05-IMP16` · **Tarea:** `IMP16-T01` · **Riesgo:** 2
- **Base:** `2955c04` · **Commits:** `72cd552`, loop `c472abe`/`049a763` · **Fecha:** `2026-12-09` · **P4 = 0**
- **Dictamen:** **`PASSED`**

## Resultado
- **CA-01 Login:** 2 columnas equilibradas ≥960 px con hero `/login-hero.png` (ilustración sintética versionada) y fallback SVG Navy/Slate si falta/falla, copy ES/EN y tarjeta intacta; 360×800 en 1 columna, Claro/Oscuro sin overflow.
- **CA-02 Duplicados individuales:** para `draft` sin lote se consulta `check-duplicates` al cargar, al editar tipo/serie/correlativo y tras Re-extraer; alerta con datos del existente y solo `Conservar ambos`/`Reemplazar anterior` (RBAC `can_replace`), `Guardar` bloqueado sin decisión; `Reemplazar anterior` = PATCH `keep_draft=true` + `confirm-batch` con `replace_pairs` (fallo conserva el borrador); `Eliminar` no toca el anterior.
- **CA-03 Ruta:** campo `readOnly` con botón `Cambiar`; `pick-folder` nativo; `supported:false` avisa sin habilitar escritura; cambio con diálogo (actual/nueva), `Cancelar`/`Confirmar cambio` y PATCH validado.
- **CA-04 Bulk-edit:** snapshot de ids al abrir (nunca `[]`), error/éxito excluyentes, `Aplicar` deshabilitado tras éxito, cierre limpio y refresco.
- **TDD:** frontend **634/634**; backend **914+914**; `typecheck`/`lint`/`build`/`ruff`/`mypy` 0; contratos 0 drift/guardia 4/4 (42 `operationId`); higiene 0.

## Loop 1 (Auditor/Tester `M01`/`L01` + `R01`)
- **M01 MEDIUM:** la re-consulta usaba la tupla persistida y no detectaba la editada. Fix: `check-duplicates` acepta `candidates` normalizados (retrocompatible) y el visor envía la tupla local en carga/edición/reextracción.
- **L01:** error de consulta visible con `Reintentar` y `Guardar` bloqueado si el estado es desconocido.
- **R01:** `dictionaries.ts`/`styles.css` del aviso faltaban en el primer commit del loop; versionados en `049a763`.
- **R02 LOW (diferido):** durante el debounce/vuelo (~200 ms + RTT) `Guardar` sigue habilitado.

- Architect: `architect` (OpenCode Harness) · `2026-12-09`
