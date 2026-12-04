# IMP11-T01 — Cierre del Architect — Fecha de carga, drag-to-pan y botón único «Guardar»

- **Bloque:** `P-05-IMP11` · **Tarea:** `IMP11-T01` · **Riesgo:** 2
- **Base:** `e611c05` · **Fecha:** `2026-12-03` · **P4 = 0**
- **Dictamen de tarea:** `PASSED` (pendiente Gate E2E y Tester en `IMP11-T02`)

## Resultado

### Backend (Developer)
- **CA-03 Excel:** `Fecha de carga` añadida como columna 22 (tras `Editado manualmente`, sin desplazar fechas 5/7 ni montos 16–20), ancho 18, valor `YYYY-MM-DD HH:MM` desde `document.created_at` y celda vacía si falta. `selectinload(Receipt.document)` evita N+1 (falsificación: 4 vs 7 SELECT).
- **Contratos:** `DocumentSummaryResponse.created_at` ya estaba expuesto; `export-contracts.py --check` 0 drift y guardia 4/4, sin regenerar `schema.ts`.
- **TDD:** RED `5 failed / 9 passed` → GREEN `14 passed`; 5 pruebas nuevas (3 unitarias + 2 de integración, incluida la guardia anti-N+1).
- **Calidad:** backend **723+723** (718 base + 5), `ruff` 0, `mypy --strict` 0 (87 archivos), higiene 0.

### Frontend (Designer)
- **CA-01 drag-to-pan:** con `zoom > 100` el contenedor expone `data-can-pan="true"`, cursor `grab`/`grabbing`, captura de puntero y `scrollLeft/scrollTop = inicio − delta`; `draggable={false}`, `user-select: none` solo al arrastrar y sin interceptar a ≤100 %. `pointerup`/`pointercancel` cierran el estado; sin `tabIndex` nuevo.
- **CA-02 botón único:** en `?from=import-review` queda un solo `Guardar`/`Save` (`keep_draft=true`), marca `Editado` y vuelve a `/import-review`; se elimina la rama de confirmación desde el visor y `removeBatchDocument`. `Guardar lote` sigue confirmando el lote completo. Sin `?from=import-review` el guardado confirma como antes.
- **CA-03 UI:** visor con `<time>` «Cargado el/Uploaded on `YYYY-MM-DD HH:MM`» desde `created_at`; Biblioteca con columna `Fecha de carga`/`Uploaded` separada de `Fecha de emisión`, `—` sin dato y `.table-scroll`; `formatUploadedAt` no reinterpreta zona.
- **TDD:** RED 20 failed/31 → GREEN **486/486**; tests de IMP10/IMP7 actualizados al botón único sin debilitar aserciones.
- **Calidad:** `typecheck`, `lint`, `build` 0; i18n ES/EN sin claves huérfanas; Claro/Oscuro y 360 px cubiertos por pruebas y CSS.

## Revisión del Architect
- Diff revisado línea a línea: sin restos de `saveToBatch`/`saveAndConfirm`/`removeBatchDocument` en producto ni pruebas.
- Pruebas combinadas ejecutadas sobre el árbol completo: backend focalizado **14/14**; frontend focalizado (7 archivos) **65/65**.
- Riesgos menores registrados para Auditor/Tester: posición final de la columna Excel (decisión documentada), formato sin conversión de zona (coherente con Excel/UI) y pan solo con ratón (el táctil conserva scroll nativo).

## Loop 1 (corrección del Architect)
- **Defecto:** al simplificar CA-02, `Guardar lote` confirmaba pero no retiraba los comprobantes del lote persistido (antes lo hacía la confirmación individual), dejando `/import-review` con documentos ya confirmados reenviables.
- **Fix TDD (Designer):** `removeBatchDocuments(documentIds)` deduplica ids, retira solo los presentes, descuenta `imported`/`total_found` una vez por documento y conserva `skipped`/`failed`; `handleSaveBatch` la invoca tras `confirmBatch` exitoso. RED `1 failed | 6 passed` → GREEN `8/8`; suite **489/489**; `typecheck`/`lint`/`build` 0.

## Loop 2 (Auditor `A01` MEDIUM — zona horaria)
- **Defecto:** `created_at` se persiste en UTC y se mostraba sin convertir en visor, Biblioteca y Excel (una subida local 00:13 aparecía 05:13 en UTC−5).
- **Fix TDD:** UI (`formatUploadedAt(value, timeZone?)`) interpreta el ISO sin zona como UTC, convierte con `Intl.DateTimeFormat`/`formatToParts` (`hourCycle: h23`) a la zona del navegador y mantiene el ISO original en `<time dateTime>`. Excel (`_timestamp_text(value, tz=None)`) asume UTC para naive, `astimezone(tz)` y formatea local; zona del servidor por defecto.
- **Pruebas:** UI 8 failed → 14/14 (Lima `05:13Z → 00:13`, naive, offset `−05:00`, inválidos); backend 6 failed/11 passed → 17/17 (unitarias con `America/Lima` + integración con esperado independiente). Backend **726+726**; frontend **495/495**; `ruff`/`mypy`/`typecheck`/`lint`/`build` 0; contratos 0 drift.
- **Residual:** Excel y UI usan la zona local del equipo (coherente en local-first); Excel conserva zona del servidor si se desplegara en otra zona.

## Residuales
- Actualizar `tests/e2e/battery.py` (S64 zoom/pan, S65 flujo `Guardar` + `Guardar lote`, fecha de carga) en `IMP11-T02`.
- Clave preexistente `viewer.receipt.save` sin uso (no introducida aquí) y QA visual en vivo a cargo de Tester/Auditor.

- Architect: `architect` (OpenCode Harness) · `2026-12-03`
