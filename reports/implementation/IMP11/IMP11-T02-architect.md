# IMP11-T02 — Cierre del Architect — Auditoría, Gate E2E y cierre IMP11

- **Bloque:** `P-05-IMP11` · **Tarea:** `IMP11-T02` · **Riesgo:** 2
- **HEAD final:** `33eef84` (producto `bcd85f8`) · **Base:** `e611c05` · **Fecha:** `2026-12-04` · **P4 = 0**
- **Dictamen:** **`PASSED`** (CA-01..CA-03, Gate 72/72, DoD)

## Auditoría
- `reports/audits/IMP11/IMP11-T02-auditor.md`: `READY_WITH_CONCERNS`, **0 `CRITICAL` / 0 `HIGH`**; 1 MEDIUM (`A01`), 2 LOW, 5 INFO.
- **Loop 1 (coherencia CA-02):** `Guardar lote` no retiraba del lote persistido los comprobantes confirmados (antes lo hacía la confirmación individual). Corregido con `removeBatchDocuments` + TDD (RED 1 failed → GREEN 8/8).
- **Loop 2 (`A01` MEDIUM):** `created_at` UTC se mostraba sin convertir (05:13 por 00:13 en UTC−5). Corregido en UI (`Intl` a zona local, ISO preservado en `<time>`) y Excel (`naive = UTC` → `astimezone` local), con pruebas deterministas. Backend 726+726; frontend 495/495.
- Diferidos a `P-05b` sin `G-10`: `A02` LOW (`ignored_ids` en la limpieza del lote), `A03` LOW (decisión de duplicados al volver del visor, preexistente), `A04`–`A08` INFO (rama `save("confirmed")` sin consumidor, espacios finales, nombre de evidencia S29, relabel `library.table.date`, robustez de `storage`).

## Gate y verificación independiente
- **Gate final: 72/72 PASSED**, 0 `pageerror`, 0 HTTP 5xx.
- **CA-01:** drag-to-pan real a 200 % (cursor `grab`/`grabbing`, scroll 140/140 y retorno), sin pan a 100 %, `draggable=false`, sin selección, 1440×900 y 360×800, Claro/Oscuro, overflow 0.
- **CA-02:** botón único `Guardar` (`keep_draft=true`) → `draft` + `Editado` + `Editados: N`; `Guardar lote` confirma todo, navega a Biblioteca y vacía el lote persistido; `/import-review` queda vacío; carga individual confirma; duplicados y «Cambios sin guardar» intactos.
- **CA-03:** fecha de carga local en visor (`<time>`), Biblioteca (columna separada) y Excel real (columna 22); ES/EN, 360 px y Claro/Oscuro sin overflow.
- **Incidente de entorno documentado:** la primera corrida del Loop 2 dio 65/72 por `S43 HTTP 500 DOCUMENT_PERSISTENCE_FAILED` (contención SQLite, no reproducida en dos corridas completas posteriores: 71/71 y 72/72). Evidencia conservada en `IMP11-T02-e2e-loop2-attempt1-*`; residual para CTO/`P-05b`, sin cambios de producto.

## DoD
- Backend **726+726** (+3 skipped); frontend **495/495**; `ruff`/`mypy --strict`/`tsc`/`eslint`/`build` 0.
- Contratos 0 drift, guardia 4/4, 36 `operationId` únicos; `uv audit`/`pnpm audit` 0.
- Higiene 0 (P4 = 0); teardown 0 listeners; `temporary/`, `IMP/` e `IMP2/` intactos; `docs/images/` restaurado; 0 push.

## Alcance
- `e611c05..33eef84`: backend export, frontend viewer/library/i18n/styles/timestamp, tests backend/frontend/e2e, `docs/architecture/04-*`, paquete y reportes/evidencias. Sin `STATE.md`, `docs/sdd/tasks.md` ni `docs/images` en commits de producto/E2E.

- Architect: `architect` (OpenCode Harness) · `2026-12-04`
