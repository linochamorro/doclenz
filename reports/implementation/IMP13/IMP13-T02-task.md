# IMP13-T02 — Frontend: cards, LLM fuera, respaldo/recuperación, export único y «Atrás»

- **Bloque:** `P-05-IMP13` · **Tarea:** `IMP13-T02` · **Riesgo:** 2
- **Base:** `f780c9c` · **Fecha:** `2026-12-06` · **P4 = 0**
- **Skill:** `.agents/skills/impeccable/` (`audit`, `harden`, `polish`, `craft-floor`); declarar engine si no está.

## Pase A (paralelo al backend)
1. **CA-01 cards en Visor (`ReceiptEditor.tsx` + `styles.css`):** encapsular `Cabecera`, `Emisor`, `Cliente`, `Montos` e `Ítems` en sub-cards con borde/cabecera/espaciado; cada par etiqueta+valor (lectura) y etiqueta+campo (edición) en celdas nítidas con fondo sutil y borde; 0 overflow 1440×900 y 360×800 en Claro/Oscuro; conservar a11y y campos completos.
2. **CA-02 retirar «Proveedor LLM»:** eliminar la sección visual y sus claves i18n sin consumidor; el backend sigue apagado bajo `G-5`.
3. **CA-04 export único en Búsqueda:** retirar `search-selection-export` de la barra; dejar un único «Exportar a Excel» junto a «Resultados», deshabilitado con 0 seleccionados (`title`/aviso «Selecciona al menos un comprobante para exportar») y habilitado con ≥1 enviando `document_ids` de los seleccionados. El export global por filtros deja de usarse en esa vista.
4. **CA-05 botón universal «← Atrás»/«← Back»:** componente reutilizable que vuelve a la página anterior real (`navigate(-1)`) con fallback lógico (`/library` o `/home`) si no hay historial; presente en cabeceras de `/documents/:id`, `/import-review`, `/unreadable-review`, `/search`, `/library`, `/evals`, `/settings`, `/team`. En el visor conserva el diálogo «Cambios sin guardar» y el regreso contextual al lote; desde `/import-review` conserva el lote.
   - **Preservación de `/search`:** persistir en `sessionStorage` `query`, `filters`, `submitted`, `page` y la consulta activa al buscar/abrir un documento; al volver, restaurar exactamente filtros/página/resultados (React Query puede reutilizar caché, pero el estado debe rehidratarse desde storage). Marcar el estado como «restaurar al volver» al abrir un documento desde Búsqueda y limpiarlo tras restaurar, para que entrar desde el sidebar no resucite una búsqueda vieja. Mantener `/import-review` intacto.
5. TDD en `tests/frontend/` para cards visibles en lectura/edición, ausencia de LLM, export único (0/≥1, payload), botón Atrás (historial/fallback) y restauración de búsqueda (query/filtros/página). Actualizar pruebas existentes sin debilitar. `pnpm typecheck/lint/test/build` 0, higiene 0.

## Pase B (tras `IMP13-T01`, con contratos reales)
6. **CA-03 UI Respaldo/Recuperación en `SystemTab.tsx`:** mostrar ubicación `<storage>/.backups/`, botón «Crear respaldo», lista real de respaldos con fecha/tamaño y «Descargar»; sección «Recuperación» solo `admin` con carga `.zip` o selección de respaldo local, diálogo de confirmación explícito (respaldo preventivo), estados de progreso/éxito/error y refresco de la lista. Hooks/endpoints para `GET /api/v1/settings/backups`, descarga y `POST /api/v1/settings/restore` (multipart). Nunca mostrar rutas absolutas del host.
7. TDD de CA-03 UI (lista, descarga, confirmación, éxito/error, RBAC) y ajustes de pruebas. Verificación final de estáticos/higiene.
## Entregables
`reports/implementation/IMP13/IMP13-T02-designer.md` (modo impeccable/engine, TDD RED/GREEN, contraste/temas/viewports, residuales) + evidencias `IMP13-T02-*` y capturas Claro/Oscuro.

## Prohibiciones
`backend/`, contratos, `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`; commit/push; `temporary/`; datos reales; rutas de host. No te auto-apruebes.

- Architect: `architect` · `2026-12-06`
