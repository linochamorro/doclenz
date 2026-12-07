# IMP14-T02 — Cierre del Architect — Sin Consulta, Evals claro y advertencia de restore

- **Bloque:** `P-05-IMP14` · **Tarea:** `IMP14-T02` · **Riesgo:** 2
- **Base:** `9890183` · **Commits:** `9a0af8e` · **Fecha:** `2026-12-07` · **P4 = 0**
- **Dictamen:** **`PASSED`**

## Resultado
- **CA-01:** `SearchView` ya no importa ni renderiza `QueryPanel`; búsqueda, filtros, selección, edición en lote, export único y «← Atrás» intactos. `POST /query` se conserva para contratos/Evals.
- **CA-02:** Evals explica que usa comprobantes sintéticos y no toca los reales; cada grupo tiene descripción no técnica y dirección (OCR «más bajo, mejor»; Extracción/Recuperación/Citas «más alto, mejor»); historial con ID `AAAAMMDD-XX`/UUID en una línea y fecha `YYYY-MM-DD HH:MM` sin truncar (reflujo a 360 px).
- **CA-03:** Respaldo aclara alcance operativo sin configuraciones locales; Recuperación muestra diálogo de alerta destacado con la pregunta de sobrescritura y botones exactos `Cancelar` / `Sí, sobrescribir y restaurar`, conservando focus trap, Escape y `aria`.
- **TDD:** RED 13/13 → GREEN; frontend **590/590** (74 archivos); `typecheck`/`lint`/`build` 0; capturas Claro/Oscuro 1440/360; higiene 0.

## Residuales (`P-05b`)
- `L01` LOW: contraste del título de la advertencia en Claro 4.39:1 (bajo AA 4.5) sobre el fondo tintado.
- Claves/i18n heredadas y detalles visuales INFO del Auditor.

- Architect: `architect` (OpenCode Harness) · `2026-12-07`
