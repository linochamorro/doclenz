# IMP14-T03 — Verificación independiente del Tester

- **Bloque:** `P-05-IMP14` · **Tarea:** `IMP14-T03` · **Rol:** `tester` (sesión hija independiente, OpenCode)
- **HEAD verificado:** `37c674b` (`test(IMP14-T03): cover search without query, eval ids and settings-safe restore`) · **producto:** `9a0af8e` (`feat(IMP14-T02)` sobre `2f1f446` / `IMP14-T01`) · **base:** `9890183` (cierre `P-05-IMP13`)
- **Paquete:** `docs/sdd/packages/P-05-IMP14-evals-query-backup-restore.md`
- **Fecha:** `2026-12-07` · **P4 = 0** · 100 % datos sintéticos · 0 Docker · 0 LLM reales · 0 `git push`
- **G-11 estricto:** `temporary/` no fue tocado, leído para contenido ni borrado; no se ejecutó `Remove-Item` sobre él. El scratch efímero vivió en `tests/.tmp/imp14-t03-tester/`.
- **Independencia:** no se reutilizaron aserciones del implementador para el veredicto. Se escribió un script propio de verificación en vivo que solo reutiliza infraestructura de arranque y fixtures sintéticos del arnés (`start_environment`/`stop_environment`, `ApiClient`, helpers de login y descarga). El Gate se ejecutó con el comando contractual, sin editar `tests/e2e/`.
- **Auditor:** `reports/audits/IMP14/IMP14-T03-auditor.md` → `READY_WITH_CONCERNS`, **0 `CRITICAL` / 0 `HIGH`** / 1 `MEDIUM` (`M01`) / 2 `LOW` / 9 `INFO`. El criterio de salida (sin `C`/`H`) se cumple; residuales a `P-05b` (§7).

> **Dictamen:** **`CONFORME / PASSED`**. `CA-01`..`CA-03` verificados en vivo sobre Uvicorn + Vite reales y SQLite aislada, con 0 mocks y 0 `page.route`; Gate E2E **86/86**; backend **815+815** (+3 skipped); frontend **590/590**; estáticos, contratos, auditorías e higiene en verde; `temporary/`, `docs/images/` e `IMP/`/`IMP2/` intactos y 0 push.

---

## 1. Entorno y método

| Campo | Valor |
|---|---|
| Backend | Uvicorn real (`app.main:app`, `127.0.0.1:8000`) con `DOCLENZ_DB_URL` a SQLite aislada en `tests/.tmp/e2e-<uuid>/metadata.sqlite3` |
| Frontend | Vite real (`pnpm dev`, `127.0.0.1:5173`) |
| Navegador | Playwright real, canal `msedge`, headless |
| Datos | Fixtures SUNAT sintéticos del arnés; 0 comprobantes reales; cuentas sintéticas `admin`/`user` del provision |
| Muletas | **0** `page.route`/`context.route`, 0 mocks, 0 overrides de rate-limit, 0 clics forzados, 0 `skip` |
| Evidencia en vivo | `IMP14-T03-tester-live-results.json/.txt`, `IMP14-T03-tester-*-*.png`, script reproducible `IMP14-T03-tester-live-verify.py` |
| Gate | `DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP14/evidence DOCLENZ_E2E_EVIDENCE_STEM=IMP14-T03-tester-e2e uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short` |

---

## 2. Resultado por criterio (`CA-01` .. `CA-03`)

| CA | Resultado | Evidencia principal |
|---|---|---|
| **CA-01** `/search` sin «Consulta/Preguntar», `POST /query` vivo y flujo intacto | **PASSED** | `IMP14-T03-tester-live-results.json` → `ca01`; `IMP14-T03-tester-search-light-1440.png`; Gate `S82` |
| **CA-02** Evals explicativo, 4 direcciones e IDs `AAAAMMDD-XX` legibles | **PASSED** | `ca02`; `IMP14-T03-tester-evals-{light,dark}-{1440,360}.png`; Gate `S83` |
| **CA-03** Respaldo operativo sin configuraciones + advertencia de sobreescritura y restore settings-safe | **PASSED** | `ca03`; `IMP14-T03-tester-restore-dialog-{light,dark}-1440.png`; Gate `S84`, `S51`, `S78` |

En vivo: **0 `pageerror`**, **0 HTTP 5xx** y 8 4xx esperadas (`401` de la sonda de sesión); **0 `console.error` propios** (los 8 avisos son «Failed to load resource» de esas 401).

### CA-01 — Búsqueda sin «Consulta / Preguntar»

- En `/search`, con sesión real: `#query-panel-title` **0**, `#query-question` **0**, heading «Consulta» **0**, botón «Preguntar» **0**; `[data-testid="search-back"]` **1**.
- `POST /api/v1/query` sigue respondiendo por API: **200**, `mode_used=local_extractive`, respuesta no vacía y **2 citas** reales con 2 comprobantes cargados.
- Flujo conservado: 2 comprobantes sintéticos con el token `ZZIM10SEARCH2026BULK`, filtro `boleta`, modo `lexical` → **2 tarjetas**; selección de ambas → «2 seleccionados»; export único → XLSX con **2 filas** (`B010-00092001`, `B010-00092002`); edición en lote abre con «2 comprobantes seleccionados»; cita → visor → «← Atrás» restaura `/search` con query, tipo `boleta` y modo `lexical`.
- Gate `S82` reproduce el mismo flujo y añade `POST /query` con 26 citas sobre la biblioteca del escenario.

### CA-02 — Evals explicativo e IDs `AAAAMMDD-XX`

- **Explicación ES/EN:** «¿Qué es Evals?» / «What is Evals?», «prueba automática de calidad», «comprobantes de ejemplo sintéticos» y aviso destacado **«No modifica ni usa tus comprobantes reales»**; 4 comprobaciones claras («Qué revisa Evals»).
- **Direcciones visibles:** OCR `lower` («Más bajo, mejor»), Extracción `higher`, Recuperación `higher`, Citas `higher` («Más alto, mejor»); 6 métricas visibles (CER, WER, Precisión/Recall, Recall@K, MRR, Exactitud de citas).
- **Dos corridas reales por UI** en SQLite aislada limpia: IDs **`20261207-01`** y **`20261207-02`**, `201 Created`, formato `^\d{8}-\d{2,}$` y sin UUID. En el Gate `S83`, tras las corridas previas del día, fueron **`20261207-03`** y **`20261207-04`** (`previous_sequence=2`): el correlativo diario funciona sobre estado previo.
- **Historial:** ID en **una sola línea** (`white-space: nowrap`, `scrollWidth == clientWidth`: 90/90 y 93/93) y fecha `YYYY-MM-DD HH:MM` en `<time>` sin truncar («2026-12-07 09:25»).
- **UUID histórico legible:** fila UUID sintética insertada tras el restore → visible completa (`0f9c1a2b-…-0c1d2e3f4a5b`), `nowrap`, fecha `2025-12-31 19:00` legible, a 1440×900 Claro y 360×800 Oscuro. El listado no parsea el id; la lectura por detalle de un UUID histórico está cubierta por `test_list_runs_keeps_historical_uuid_ids`.
- **1440/360 × Claro/Oscuro:** textos ES/EN, grupos/direcciones e historial correctos y **0 overflow** global en las 4 combinaciones (medido con `scrollWidth - clientWidth`). Capturas `IMP14-T03-tester-evals-*` (4) y Gate `S83` en las mismas 4 combinaciones.

### CA-03 — Respaldo sin configuraciones y Recuperación con advertencia

- **Respaldo:** `POST /api/v1/settings/backup` → 200; `metadata.json` **sin `system_settings`** y con las tablas operativas (`users`, `document_profiles`, `profile_fields`, `documents`, `document_pages`, `document_chunks`, `document_field_values`, `receipts`, `receipt_items`, `eval_runs`, `eval_case_results`); el snapshot SQLite conserva FTS/vectores y `system_settings` por integridad, tal como define `IMP14-T01-task.md`.
- **Diálogo de Recuperación** (`[data-testid="restore-overwrite-warning"]`, borde ámbar + icono): «Esta acción reemplaza tus datos actuales», «sobrescribirá por completo la base de datos y los comprobantes actuales», «configuraciones locales … se conservarán», «respaldo preventivo» y la pregunta exacta «¿Estás seguro de que deseas sobrescribir la base de datos actual y restaurar esta copia de seguridad?». Botones exactos **`Cancelar`** y **`Sí, sobrescribir y restaurar`** (1 de cada uno). Capturas Claro/Oscuro.
- **`Cancelar`:** **0** peticiones a `/api/v1/settings/restore` (listener de red + espera de 600 ms) y configuración local intacta (`quota_mb=6144`, `storage_path` actual).
- **Confirmar:** **200**; `restored_documents=2`, `restored_receipts=2`; `pre_restore_backup` presente y visible en la lista, con el `.zip` preventivo creado en la raíz vigente `B/.backups`.
- **Preservación/sobrescritura:** tras restaurar se mantienen `quota_mb=6144`, `storage_path` local B (ruta resuelta idéntica) y `semantic_enabled=false`; el documento extra posterior al respaldo desaparece (`404`) y el documento conocido sigue accesible (`200`). Gate `S84`: misma semántica con 26 documentos/26 receipts.

---

## 3. Gate E2E Human-Like (comando contractual)

| Métrica | Resultado |
|---|---|
| Nodos | **86/86 PASSED** (`85` escenarios + `S30` + `test_e2e_screenshots`) |
| Duración | `575.90 s` |
| `pageerror` | **0** |
| HTTP 5xx | **0** |
| Red 4xx (esperadas) | **118**: `401` ×109 (sonda de sesión), `404` ×4, `415` ×2, `422` ×3 |
| `console.error` propios | **0** (solo avisos del navegador por esas 4xx) |
| Capturas CA-07 | 2 renovadas (1440×900 Claro/Oscuro) + 14 verificadas = **16** |
| Teardown | `port 8000: 0 listeners`, `port 5173: 0 listeners`, workdir del Gate eliminado |

Escenarios del bloque: `S82` (CA-01), `S83` (CA-02), `S84` (CA-03) PASSED; `S51` y `S78` PASSED con metadata sin `system_settings` y nuevo diálogo. Evidencia: `IMP14-T03-tester-e2e-pytest.txt`, `-results.json/.txt`, `-console.json/.txt`, `-green.txt`.

---

## 4. Suites, estáticos y contratos

| Comprobación | Comando | Resultado |
|---|---|---|
| Backend canónico | `uv run --project backend python -m pytest -c backend/pyproject.toml tests/unit tests/integration tests/evals -q` | **815 passed, 3 skipped** (501 s) |
| Backend invertido | `... tests/evals tests/integration tests/unit -q` | **815 passed, 3 skipped** |
| Frontend | `pnpm --dir frontend test` | **590/590** en **74 archivos** |
| Typecheck | `pnpm --dir frontend typecheck` | **0** |
| Lint | `pnpm --dir frontend lint` | **0** |
| Build | `pnpm --dir frontend build` | **0** (aviso preexistente de chunk > 500 kB) |
| Ruff | `uv run --project backend ruff check backend` | **0** |
| Mypy estricto | `uv run --project backend mypy --strict backend/app tools/scripts` | **0** (96 archivos) |
| Contratos | `export-contracts.py --check` + `test_contract_guard.py` | **0 drift** · guardia **4/4** · **42** operaciones / **42** `operationId` únicos |
| `uv audit` | `uv audit --project backend` | **0** vulnerabilidades (74 paquetes) |
| `pnpm audit` | `pnpm --dir frontend audit` | **1 LOW dev** (`minimatch` GHSA-3924-r96c-gp9w); preexistente, fuera de alcance, **no parcheado** |
| Higiene | `check-hygiene.py` | **0 findings (P4 = 0)** |

Evidencias: `IMP14-T03-tester-backend-canonical.txt`, `-backend-inverted.txt`, `-frontend-tests.txt`, `-frontend-build.txt`, `-static.txt`, `-hygiene.txt`.

---

## 5. Alcance, higiene y teardown

- **Diff `9890183..37c674b`:** 53 archivos = 8 de producto (3 backend: `ids.py`, `service.py`, `backup.py`; 5 frontend: `SearchView`, `EvalsView`, `SystemTab`, `dictionaries`, `styles.css`), 6 de pruebas (`tests/e2e/battery.py`, `tests/evals/test_eval_run_ids.py`, `tests/frontend/imp14-t02-designer.test.tsx`, ajustes `imp13-t02-paseb`/`imp-t03-receipts-ui`, `tests/integration/ingestion/test_imp14_backup_settings.py`), el paquete SDD y reportes/evidencias. **0** cambios en `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `docs/architecture/`, dependencias (`pyproject`/`uv.lock`/`package.json`/lockfile) ni `temporary/`.
- **`temporary/`:** comparación previa/posterior de **50/50 entradas idénticas** en ruta y tamaño; sin altas, bajas ni `Remove-Item`. G-11 respetado.
- **`docs/images/`:** el Gate reescribe por diseño las 2 capturas del Visor (CA-07); se restauraron a HEAD y quedan **30/30 idénticas** al estado previo. También se restauraron a HEAD las 5 evidencias PNG de `IMP12`/`IMP13` que el Gate regenera como efecto colateral del arnés (`I09` del Auditor). El diff comprometido no contiene cambios en `docs/images/`.
- **`IMP/` e `IMP2/`:** sin cambios en el diff ni en el árbol.
- **Teardown:** 0 listeners en 8000/5173/4173; 0 procesos `uvicorn`/`vite`; los workdirs propios de `tests/.tmp` se eliminaron (el runtime reportó `workdir removed: no` por el handle de SQLite en el instante del `rmtree`; la carpeta se borró después y no quedó ningún `e2e-*` de esta sesión).
- **Git:** 0 commit y 0 push desde esta sesión; árbol con solo `?? .pi/`, el reporte/evidencias del Tester y los archivos del Auditor (ajenos).

---

## 6. Observaciones y residuales (no bloqueantes)

| ID | Severidad | Estado | Detalle |
|---|---|---|---|
| `M01` | MEDIUM | A `P-05b` | `_reapply_local_settings` (y el conteo) queda fuera del `try` con rollback: ante deriva de esquema o `database is locked` tras el `os.replace`, respondería 500 sin revertir la configuración local. No se reprodujo en el camino feliz; coincide con el Auditor. Sin `G-10`. |
| `L01` | LOW | A `P-05b` | Contraste 4.39:1 del título de advertencia en Claro (bajo AA para texto normal); el cuerpo, icono y borde sí son legibles y no dependen solo del color. |
| `L02` | LOW | A `P-05b` | El reintento de IDs de Evals captura `IntegrityError` de PK, no `database is locked`; mitigado por el reintento de login/serialización SQLite del arnés. |
| `I06` | INFO | A `P-05b` | El snapshot SQLite contiene `system_settings.storage_path` por integridad; no se exporta en `metadata.json` ni se reaplica. Respaldo local no cifrado, bajo control admin. |
| `I08` | INFO | **Resuelto** | La evidencia cruda del Gate tenía una ruta del host; se normalizó a `<PROJECT_ROOT>` y `check-hygiene = 0`. |
| `I09` | INFO | **Resuelto** | PNG regenerados por el Gate (`docs/images` + 5 de `IMP12`/`IMP13`) restaurados a HEAD. |

No hay `CRITICAL`/`HIGH`, ni `RIESGO ACEPTADO`, ni `G-10`. La deuda `pnpm audit` LOW (`minimatch`, dev) sigue visible y **no** fue parcheada (fuera de alcance y sin autorización).

---

## 7. Conclusión

`P-05-IMP14` / `IMP14-T03` es **`CONFORME / PASSED`** sobre `37c674b`: Búsqueda ya no expone «Consulta/Preguntar» y conserva búsqueda, filtros, selección, edición en lote, export único y «← Atrás»; Evals explica qué evalúa, con comprobantes sintéticos, dirección de las 4 métricas e IDs diarios `AAAAMMDD-XX` correlativos y legibles (UUID históricos incluidos); el Respaldo excluye configuraciones locales de su metadata y la Recuperación advierte la sobreescritura con `Cancelar`/`Sí, sobrescribir y restaurar`, preservando cuota/`storage_path`/flags locales y sobrescribiendo solo lo operativo, con respaldo preventivo. Gate **86/86**, backend **815+815** (+3 skipped), frontend **590/590**, estáticos/contratos/auditorías/higiene en verde, `temporary/` intacto y 0 push. Queda pausa para revisión del CTO y validación de Lino antes de `P-05b`.
