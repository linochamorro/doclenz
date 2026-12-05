# IMP12-T02 — Frontend: impeccable, «Revisar»/aceptar todo, picker nativo, export/edición en lote y score

- **Bloque:** `P-05-IMP12` · **Tarea:** `IMP12-T02` · **Riesgo:** 2
- **Base:** `e1bfcd3` · **Fecha:** `2026-12-05` · **P4 = 0**
- **Paquete:** `docs/sdd/packages/P-05-IMP12-impeccable-ui-bulk-edit-native-picker.md`
- **Skill obligatoria:** `.agents/skills/impeccable/` (modos `audit`, `harden`, `polish` + `craft-floor`). Si el detector no está disponible, declararlo y continuar manualmente.

## Pase A (arranca en paralelo con backend)
1. **CA-01 pulido integral:** bordes nítidos y contraste ≥3:1 para todos los botones secundarios en Claro y Oscuro; inputs/select/textarea con borde visible en reposo y `:focus-visible` nítido; bloque «Límites del lote» con fondo tintado, borde completo y acento lateral; jerarquía/espaciado/tarjetas/tablas en Inicio, Biblioteca, Búsqueda, Visor, Revisión de lote, Evals, Configuración y Equipo. Sin rediseño: conservar Dirección A Navy, tipografías, cero gradientes. 0 overflow 1440×900 y 360×800 en ambos temas. Evidencia de pares de contraste calculada.
2. **CA-03 (parte UI):** renombrar «Ver completo» → «Revisar»/«Review»; mostrar «Aceptar y guardar todo el lote»/«Accept & save all» arriba **y** abajo de `/import-review` (misma acción, bloqueada solo por duplicados sin decisión), retirando la etiqueta antigua «Guardar lote»; botón «← Volver a Biblioteca» visible y remarcado en `/import-review` (arriba/abajo) y en el visor (cabecera/pie), conservando el contexto del lote.
3. **CA-06:** dejar de renderizar «Puntuación: …»/«Score: …» en `ResultCard`/`CitationLink`; mantener `score` en DTO/Evals.
4. TDD en `tests/frontend/` (RED→GREEN): etiquetas nuevas, dos acciones de aceptar todo con el mismo handler y bloqueo, regreso visible, ausencia de score y tokens/contraste visuales verificables. Actualizar pruebas afectadas sin debilitar.

## Pase B (tras cerrar `IMP12-T01`, con contratos reales)
5. **CA-02 picker:** al pulsar «Seleccionar carpeta», llamar primero a `POST system/pick-folder`; si `supported: true`, no abrir el input `webkitdirectory` y mostrar preview de DocLenz (`Carpeta: nombre`, soportados/ignorados) antes de importar; si `supported: false` o error, fallback transparente al input actual. Nunca mostrar rutas completas ni errores internos. Mantener ruta manual y límites.
6. **CA-04 export seleccionados:** botón «Exportar seleccionados a Excel» en las barras de selección de `/library` y `/search`, enviando `document_ids` al export real; deshabilitado sin selección y con estado de descarga.
7. **CA-05 edición masiva:** botón «Editar en lote» en la barra de `/search`; modal DocLenz accesible con conteo, aviso de ajenos no modificables, precarga del primer comprobante y checkboxes por campo para elegir qué propagar; «Aplicar a seleccionados» llama a `POST receipts/bulk-update`, muestra confirmación con conteo y refresca `/search`. i18n ES/EN completa.
8. TDD de CA-02/04/05 y actualización de pruebas existentes; `pnpm typecheck`, `lint`, `test`, `build` 0 y higiene 0.

## Entregables
`reports/implementation/IMP12/IMP12-T02-designer.md` (modos impeccable, contraste, viewports/temas, TDD, residuales) + evidencias `IMP12-T02-*` + capturas Claro/Oscuro en `reports/implementation/IMP12/evidence/`.

## Prohibiciones
`backend/`, contratos, `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`; commit/push; `temporary/`; datos reales; rutas de host. No te auto-apruebes.

- Architect: `architect` · `2026-12-05`
