# Auditoría estática y de seguridad — `IMP14-T03` (`P-05-IMP14`: Búsqueda sin Consulta, Evals `AAAAMMDD-XX` y Respaldo/Recuperación sin configuraciones)

- **Tarea:** `IMP14-T03` · **Bloque:** `P-05-IMP14` · **Riesgo:** `3` (auditoría estática y de seguridad).
- **Rol:** `Auditor` independiente en sesión hija separada. Solo lectura de producto, pruebas, contratos, evidencias y estado; únicamente se escribieron este reporte y cuatro evidencias en `reports/audits/IMP14/`.
- **Base auditada:** `HEAD 37c674b` (`test(IMP14-T03): cover search without query, eval ids and settings-safe restore`), producto `9a0af8e` (`feat IMP14-T02`) sobre `2f1f446` (`feat IMP14-T01`), base `9890183` (cierre `P-05-IMP13`). Sin remoto y sin push.
- **Rango de diff:** `9890183..37c674b` — 53 archivos; producto en 3 archivos backend + 5 frontend; pruebas en 6 archivos; paquete SDD y reportes/evidencias.
- **Fecha:** `2026-12-07` · **P4 = 0** · 100 % datos sintéticos · sin secretos · sin `G-10`.
- **Dictamen:** **`READY_WITH_CONCERNS`** — **0 `CRITICAL` / 0 `HIGH` / 1 `MEDIUM` / 2 `LOW` / 9 `INFO`**; **0 `RIESGO ACEPTADO`** (no hay `G-10`).
- **Evidencias:** `IMP14-T03-auditor-static.txt`, `IMP14-T03-auditor-backup-tables.txt`, `IMP14-T03-auditor-restore-trace.txt`, `IMP14-T03-auditor-contrast.txt` (misma carpeta), todas `P4 = 0`.

> La conformidad funcional (`PASSED`/`NO-PASSED`) es del Tester independiente y del Gate E2E; este informe no la emite ni ejecutó suites, Gate, servidores ni `pnpm build`.

---

## 1. Alcance, método y cobertura

**Leído (solo lectura):** `AGENTS.md`, `STATE.md`, `.agents/roles/auditor.md`, el paquete `P-05-IMP14`, `IMP14-T01-developer.md`, `IMP14-T02-designer.md`, `IMP14-T03-e2e.md` y los `IMP14-T0{1,2,3}-task.md`; backend `modules/evals/{ids,service,schemas,routes}.py`, `modules/settings/{backup,routes,schemas}.py`, `adapters/db/models.py`; frontend `features/search/SearchView.tsx`, `features/evals/EvalsView.tsx`, `features/settings/components/SystemTab.tsx`, `shared/i18n/dictionaries.ts`, `styles.css`, `shared/ui/timestamp`; pruebas `tests/evals/test_eval_run_ids.py`, `tests/integration/ingestion/test_imp14_backup_settings.py`, `tests/frontend/imp14-t02-designer.test.tsx`, ajustes `imp13-t02-paseb`/`imp-t03-receipts-ui` y `tests/e2e/battery.py` (S51/S78/S82–S84); `openapi-v1.json` y `contracts-manifest.json`.

**Checks ejecutados (sin Gate, suites, servidores ni `pnpm build`):**

| Check | Resultado real |
|---|---|
| `check-hygiene.py` | **0 findings** en producto/pruebas y en los 5 archivos de este Auditor (`P4 = 0`); **1 finding** solo en la evidencia no versionada del Tester `IMP14-T03-tester-e2e-pytest.txt` (no tocada) → `I08` |
| `ruff check backend/app` | `All checks passed!` |
| `ruff` (config del proyecto) sobre `ids.py`, `service.py`, `backup.py` y 2 suites nuevas | `All checks passed!` |
| `mypy --strict backend/app tools/scripts` | **0 issues, 96 archivos** |
| `export-contracts.py --check` | Contratos sincronizados, hashes válidos (**0 drift**) |
| Contratos (cálculo propio sobre `openapi-v1.json`) | **42 operaciones / 42 `operationId` únicos, 0 duplicados** |
| `git diff --check 9890183..37c674b` | Ruido cosmético solo en evidencias (blank line EOF/trailing ws) y `tests/e2e/battery.py:8202` (blank line EOF) → `I05` |
| Alcance | 0 cambios en `STATE.md`, `docs/sdd/tasks.md`, `docs/images/` ni `temporary/`; sin dependencias nuevas |
| Git | `HEAD 37c674b`; árbol limpio salvo `.pi/` y una evidencia del Tester en paralelo; **0 remotos → 0 push** |

**Cobertura y límites:**

- **Git:** `HEAD 37c674b` + diff completo desde `9890183`; sin remoto.
- **Ejecución funcional:** Tester en paralelo; aquí solo lectura. Evidencias E2E (`IMP14-T03-e2e*.json/.txt`, `-green.txt`) leídas como documento, no re-ejecutadas.
- **Concurrencia real de IDs:** no se lanzaron hilos ni servidores; la lógica se evalúa estáticamente y contra la prueba determinista del bloque (`L02`).
- **Cobertura estática:** `SUFFICIENT` (ids Evals, backup/restore, alcance, contratos, i18n/a11y, XSS).

---

## 2. Veredicto por criterio

### `CA-01` — Retirar «Consulta / Preguntar» de `/search` — **CONFORME**

- `SearchView.tsx` ya no importa ni renderiza `QueryPanel` (`frontend/src/features/search/SearchView.tsx:14-46`, docblock `:9-11`). Grep global: `QueryPanel` solo se define en `features/query/QueryPanel.tsx:16,21` y no tiene consumidor en `/search`.
- Se conserva intacto el flujo: campo `#search-query`, filtros (`#search-receipt-type`, `#search-mode`), envío, paginación, selección múltiple, cola, edición/borrado en lote, export único y `BackButton` (`SearchView.tsx` render `:612-660`).
- `POST /api/v1/query` intacto: 0 cambios en `backend/app/modules/query*`, `main.py` ni `api/` en el diff. `S82` lo verifica en vivo (200 `local_extractive` con citas) y confirma ausencia de `#query-panel-title`, `#query-question`, heading «Consulta» y botón «Preguntar», junto con 2 resultados + export de 2 filas + edición en lote + «← Atrás» que restaura query/filtro/modo.
- Prueba frontend: `tests/frontend/imp14-t02-designer.test.tsx:191-204` (ausencia real + presencia de búsqueda/filtros/«← Atrás»).

### `CA-02` — Evals explicativo + ID `AAAAMMDD-XX` — **CONFORME** con reservas `LOW`/`INFO`

- **Generación segura:** `next_eval_run_id` usa fecha **UTC** (`ids.py:24-26`), consulta solo `id LIKE 'AAAAMMDD-%'` y calcula el mayor correlativo válido con `EVAL_RUN_ID_PATTERN = ^(\d{8})-(\d{2,})$`, rellenando a **mínimo 2 dígitos** (`ids.py:19,29-41`). Los UUID históricos quedan fuera del filtro/parseo (el `fullmatch` los descarta) y nunca se parsean al listar/consultar.
- **Reintentos acotados:** `execute_eval_run` reintenta ante `IntegrityError` de PK con `MAX_EVAL_RUN_ID_ATTEMPTS = 5`, `rollback` + recálculo, sin duplicar filas y sin re-ejecutar el harness (`service.py:40-62`).
- **Compatibilidad de contrato/DTO:** `EvalRun.id` sigue `String(36)` (`models.py:333`), `EvalsRun.id: str` (`schemas.py:22`) y el path param `run_id` es `string` en OpenAPI (sin `format: uuid`); `S82`/detalle y `test_list_runs_keeps_historical_uuid_ids` cubren UUID históricos. 0 drift de contratos.
- **Explicación clara ES/EN:** intro con comprobantes sintéticos y aviso «No modifica ni usa tus comprobantes reales» (`EvalsView.tsx:235-260`; `dictionaries.ts:221-230,989-998`); 4 grupos con descripción y dirección correcta — OCR `lower`, Extracción/Recuperación/Citas `higher` (`EvalsView.tsx:37-68`; textos `dictionaries.ts:641-654,1405-1418`). 6 métricas visibles (CER/WER, extracción, Recall@K/MRR, citas).
- **Historial legible:** ID en una línea (`white-space: nowrap`, `styles.css:1629-1633`), fecha `YYYY-MM-DD HH:MM` en `<time dateTime>` (`EvalsView.tsx:152-172`) y reflujo móvil a tarjetas con scroll interno para UUID (`styles.css:2256-2312`). `S83` mide `whiteSpace=nowrap`, `scrollWidth<=clientWidth` y formato de fecha a 1440/360, Claro/Oscuro y ES/EN.
- **Reservas:** `L02` (reintento solo captura `IntegrityError`) e `I03` (patrón `\d` Unicode, cosmético).

### `CA-03` — Respaldo operativo sin configuraciones + Recuperación con advertencia — **CONFORME** con 1 `MEDIUM`

- **metadata operativa completa, sin `system_settings`:** `_EXCLUDED_METADATA_TABLES = {system_settings}` (`backup.py:54-57`) y `_safe_columns` omite solo esa tabla (`:98-108`). Quedan las 11 tablas operativas: `users`, `document_profiles`, `profile_fields`, `documents`, `receipt_items`, `receipts`, `document_pages`, `document_chunks`, `document_field_values`, `eval_runs`, `eval_case_results` (`models.py`). `users.password_hash` sigue saneado (`:53`). Test fija la igualdad exacta del conjunto (`test_imp14_backup_settings.py:163-168`).
- **Snapshot íntegro con FTS/vectores:** `_sqlite_snapshot` hace backup binario completo de SQLite (`backup.py:186-209`), por lo que conserva `system_settings`, `document_chunks_fts` y tablas vectoriales (test `:177-194`).
- **Restore preserva la configuración local (resuelve `R-M01`):** captura la fila vigente **antes** del dispose (`backup.py:707`, `_capture_system_settings:111-119`), sustituye BD/archivos en la raíz **vigente** (`:723-732`) y reinserta la configuración en la base restaurada (`:122-131,766-767`). Tests: `test_imp14_backup_settings.py:197-275` (ruta/cuota/flags locales conservados; documento extra eliminado; archivo en la raíz actual; respaldo preventivo en `.backups`).
- **Salvaguardas conservadas:** respaldo preventivo antes de mutar (`:801`), lock no bloqueante `RESTORE_BUSY`/409 (`:66,815-820`), anti zip-slip/zip-bomb/allowlist/symlink (`:379-447`), barrido limitado a claves registradas con protección de BD y `-wal`/`-shm` (`:697-743`), rollback de BD+archivos ante fallo de aplicación (`:744-764`) y regresiones `H01`/`M01–M04` declaradas verdes (`test_imp13_backup_restore.py`).
- **UI de Respaldo/Recuperación:** el Respaldo declara el alcance operativo y excluye configuraciones locales (`SystemTab.tsx:352-357`; `dictionaries.ts:689-693,1453-1457`); la Recuperación exige un diálogo destacado con icono, borde ámbar, título, sobreescritura explícita, conservación de configuraciones y respaldo preventivo, pregunta directa y botones exactos `Cancelar` / `Sí, sobrescribir y restaurar` (`SystemTab.tsx:599-663`; `dictionaries.ts:725-736,1488-1499`). `role="dialog"`, `aria-modal`, `aria-labelledby`, `aria-describedby`, focus trap y Escape (`SystemTab.tsx:601-639`); foco inicial en `Cancelar` (acción segura) verificado en `imp14-t02-designer.test.tsx:362-368`.
- **Hallazgo:** `M01` — la reaplicación de `system_settings` queda fuera de la ventana de rollback.

---

## 3. Hallazgos por severidad

### `M01` — `MEDIUM` · La reaplicación de `system_settings` ocurre fuera de la ventana de rollback del restore

- **Activo:** configuración local vigente (`storage_path`, cuota, flags) y coherencia del estado tras una recuperación fallida.
- **Escenario:** la restauración valida el ZIP y sustituye BD y archivos (`backup.py:722-764`) dentro de un `try/except` con rollback; **después** del `dispose` ejecuta `_reapply_local_settings` (`:766-767`) y el bloque de conteo (`:768-775`) **fuera** de esa protección. Si la reaplicación falla (p. ej. snapshot de otro esquema sin una columna local como `semantic_enabled`, o `database is locked` por una escritura concurrente ya despachada al threadpool), la excepción no es `RestoreError`, `routes.py:366-377` no la captura → **HTTP 500**, la BD ya fue sustituida, el `finally` de `:803-804` borra `rollback.db`/`rollback-files` y `system_settings` queda con la fila del respaldo. Se incumple «preservar la configuración local vigente» bajo ese fallo.
- **Evidencia:** `backend/app/modules/settings/backup.py:707` (captura correcta, antes del dispose), `:744-764` (`try/except` de rollback limitado a la colocación), `:766-767` (reaplicación fuera), `:803-804` (`rmtree` del staging), `:111-131` (captura/reaplicación); `backend/app/modules/settings/routes.py:366-386` (captura de excepciones). Traza completa en `IMP14-T03-auditor-restore-trace.txt`.
- **Causa raíz:** la nueva mutación post-`os.replace` (reinsertar configuración) no se incluyó en el alcance del rollback; `local_settings` se captura bien antes del dispose, pero no hay reversión si su reaplicación falla.
- **Impacto:** recuperación operativa completada pero con configuración local incorrecta/ausente y respuesta 500; los originales quedan en la raíz vigente y la configuración puede apuntar a otra ruta hasta corregirla. Recuperable con el respaldo preventivo o `PATCH` manual de la ruta. **Probabilidad:** baja (requiere deriva de esquema entre versiones o lock concurrente). **Confianza:** alta (traza estática determinista). **Cobertura:** `SUFFICIENT`.
- **Recomendación:** `REMEDIATE` en `P-05b`: mover `_reapply_local_settings` (y el conteo) dentro del `try` protegido por el rollback —o capturar su error y restaurar BD+archivos desde `rollback.db`/`rollback-files` antes del `rmtree`— y añadir regresión con snapshot sin una columna local y/o lock concurrente. No bloquea el cierre (no es `CRITICAL`/`HIGH`).

### `L01` — `LOW` · El título de la advertencia de Recuperación queda bajo AA en Claro (4.39:1)

- **Activo:** legibilidad de una advertencia de acción destructiva.
- **Escenario:** `.restore-warning-title` usa `color: var(--color-warning)` (#B45309) sobre un fondo `color-mix(10% warning + 90% surface)` = **#F8EEE6** en Claro (`styles.css:1877-1900`). Contraste recalculado por este Auditor: **4.39:1** (< 4.5:1 AA para texto normal; 14 px en negrita no es «texto grande»). El diseñador reportó 4.80:1 midiendo sobre `#F8FAFC`, no sobre el fondo real mezclado. En Oscuro es 8.45:1 (OK).
- **Evidencia:** `frontend/src/styles.css:1877-1885` (fondo mezclado), `:1894-1900` (color warning del título); cálculo en `IMP14-T03-auditor-contrast.txt`.
- **Causa raíz:** el contraste se validó contra el token de fondo global y no contra el fondo efectivo del bloque con `color-mix`.
- **Impacto:** la advertencia sigue siendo legible (icono `AlertTriangle`, cuerpo a 15.56:1 y pregunta destacada), pero el título incumple AA por 0.11. **Probabilidad:** determinista en Claro. **Confianza:** alta. **Cobertura:** `SUFFICIENT`.
- **Recomendación:** `REMEDIATE` (trivial) en `P-05b`: oscurecer el color del título o aclarar el fondo del bloque hasta superar 4.5:1; actualizar la evidencia de contraste.

### `L02` — `LOW` · El reintento de IDs de Evals solo captura `IntegrityError`; la contención SQLite (`database is locked`) no se reintenta

- **Activo:** robustez de `POST /api/v1/evals/runs` bajo concurrencia real.
- **Escenario:** dos corridas simultáneas calculan el mismo `AAAAMMDD-XX`; la segunda espera el lock de escritura. Si la primera no confirma dentro del `busy_timeout`, SQLite devuelve `OperationalError: database is locked` (no `IntegrityError`), que `service.py:55-59` no captura → 500 sin reintento. La prueba del bloque (`test_eval_run_ids.py:89-121`) simula la colisión de forma determinista, no con hilos reales.
- **Evidencia:** `backend/app/modules/evals/service.py:40-62`; `tests/evals/test_eval_run_ids.py:89-121`; nota del desarrollador `IMP14-T01-developer.md §7.4`.
- **Causa raíz:** el reintento acotado cubre colisión de PK pero no la espera de lock; no hay prueba con concurrencia real.
- **Impacto:** en el peor caso una corrida concurrente devuelve 500 en lugar de reintentar; sin duplicados ni corrupción. **Probabilidad:** baja (escrituras de Evals cortas y app local de 1 admin). **Confianza:** media. **Cobertura:** `LIMITED` (no ejecutado con hilos).
- **Recomendación:** `DEFER`/`REMEDIATE` en `P-05b`: capturar también `OperationalError` de lock dentro del límite de intentos o documentar el `busy_timeout`; opcional prueba con hilos.

### `INFO`

- **`I01` · `R-M01` resuelto (positivo).** El restore ya no conserva el `storage_path` del respaldo: captura la fila local vigente antes del dispose y la reinserta, con archivos en la raíz actual (`backup.py:111-131,706-767`; `test_imp14_backup_settings.py:197-275`). Cierra el residual `R-M01` de `IMP13-T03`.
- **`I02` · Fila local ausente (`local_settings is None`) es defensiva.** `_reapply_local_settings` retorna sin tocar (`:125-126`) y sobreviviría el `system_settings` del respaldo; en el flujo HTTP es inalcanzable porque `_load_system_settings` crea `id="default"` antes del restore (`routes.py:56-70`). `DEFER`.
- **`I03` · `EVAL_RUN_ID_PATTERN` usa `\d` (dígitos Unicode).** Los ids son ASCII generados por la app; efecto cosmético/teórico. `DEFER`.
- **`I04` · Mantenimiento de la lista de exclusión.** `_EXCLUDED_METADATA_TABLES` solo contiene `system_settings`; si en el futuro se añaden tablas de configuración local, deben excluirse también. Documentar en el código. `DEFER`.
- **`I05` · Ruido cosmético de `git diff --check`.** Blank line EOF en 4 evidencias y trailing whitespace en `IMP14-T02-red.txt`; blank line EOF en `tests/e2e/battery.py:8202`. No es `P4`. `DEFER`.
- **`I06` · El snapshot SQLite sigue conteniendo `system_settings.storage_path`.** Es intencional para integridad (y el ZIP queda en `.backups` bajo control admin); no se expone en `metadata.json` ni en la UI. Documentar como residual propio de respaldos locales no cifrados. `DEFER`.
- **`I07` · `QueryPanel` se conserva sin superficie en `/search`.** Cubierto por pruebas aisladas (`t03-query`, `imp5-t03-ui`) y por el contrato `POST /api/v1/query`; decisión documentada en `SearchView.tsx:9-11`. `DEFER`.
- **`I08` · Evidencia no versionada del Tester con ruta de host.** Al cierre de este informe, `reports/implementation/IMP14/evidence/IMP14-T03-tester-e2e-pytest.txt` (sin seguimiento Git, generada por el Tester en paralelo) contiene una ruta absoluta del host y hace fallar `check-hygiene` (1 finding). Es material ajeno a este Auditor y no se tocó; debe normalizarse a `<PROJECT_ROOT>` o excluirse antes del commit de cierre para mantener `check-hygiene = 0`. `REMEDIATE` (Tester/Architect).
- **`I09` · El árbol de trabajo tiene PNG regenerados por la corrida E2E paralela.** Al cierre de este informe, `git status` muestra 7 PNG modificados en el árbol de trabajo (2 en `docs/images/` y 5 evidencias de IMP12/IMP13) regenerados por el Gate E2E del Tester en paralelo. **El diff comprometido `9890183..37c674b` está limpio** (0 cambios en `docs/images/`); estas modificaciones no están en ningún commit y deben restaurarse (`git checkout -- docs/images` y evidencias) antes del commit de cierre para dejar el árbol limpio. No las tocó este Auditor. `REMEDIATE` (Architect/Tester).

---

## 4. Seguridad general, alcance y contratos

- **Sin datos reales, secretos ni rutas de host:** `check-hygiene` da 0 findings en producto/pruebas y en los 5 archivos de este Auditor (`P4 = 0`); el único finding es la evidencia no versionada del Tester (`I08`). Pruebas y capturas sintéticas; este informe no imprime credenciales ni hashes completos.
- **Sin XSS nuevo:** 0 `dangerouslySetInnerHTML`/`innerHTML`/`eval` en los componentes cambiados; los textos son i18n estáticos y React escapa `run.id`, `pre_restore_backup` y nombres de archivo.
- **RBAC/CSRF intactos:** los endpoints `settings/backup` y `settings/restore` exigen `require_admin` + `require_cookie_write_origin`; `S84` ejercita el diálogo y `Cancelar` con 0 peticiones de restore.
- **Backup/restore endurecido:** allowlist de entradas, rechazo de symlink, `..`, rutas absolutas o UNC, límites de tamaño y ratio, verificación `PRAGMA integrity_check` + coherencia documentos↔manifiesto↔metadata, respaldo preventivo, lock y rollback (con la salvedad `M01`).
- **Sin dependencias nuevas ni Docker/LLM:** 0 cambios en manifiestos/locks; `G-5`/`G-7` intactos; Evals sigue siendo local/determinista.
- **Contratos:** 42 operaciones, 42 `operationId` únicos, 0 drift, guardia 4/4 (evidencia `IMP14-T01-contracts.txt`); `EvalRun.id` sin cambio de esquema, `run_id` tipo string.
- **Diff acotado:** producto solo en `backend/` (3) y `frontend/` (5); pruebas en `tests/`; paquete en `docs/sdd/packages/`; **0** cambios en `STATE.md`, `docs/sdd/tasks.md`, `docs/images/` ni `temporary/`; `.pi/` local no versionado; 0 remotos y 0 push.
- **E2E honesto (revisión del arnés):** los `+` de `tests/e2e/battery.py` no contienen `page.route`, `force=True`, `continue-on-failure`, `skip` ni mocks; `S82`/`S83`/`S84` usan API/UI reales, miden `whiteSpace`/`overflow` computados, descargan/parsean el ZIP real y verifican que `Cancelar` no dispara restore.

---

## 5. Evidencias y `P4`

- `reports/audits/IMP14/IMP14-T03-auditor-static.txt` — base, checks reales, contratos, alcance y límites.
- `reports/audits/IMP14/IMP14-T03-auditor-backup-tables.txt` — cobertura de tablas operativas, exclusión de `system_settings`, snapshot FTS/vectores y ruta de captura/reaplicación.
- `reports/audits/IMP14/IMP14-T03-auditor-restore-trace.txt` — traza estática de `M01` (reaplicación fuera del rollback) y ruta defensiva `I02`.
- `reports/audits/IMP14/IMP14-T03-auditor-contrast.txt` — cálculo WCAG independiente (incluye el 4.39:1 de `L01`).
- **P4 = 0** en los cinco archivos (0 rutas absolutas del host, 0 secretos, 0 datos reales).
- No se editó producto, pruebas, contratos, `STATE.md`, `docs/sdd` ni `docs/images`; no hubo commit/push; no se usó `temporary/` ni `%TEMP%`; no se marcó `RIESGO ACEPTADO` (no hay `G-10`).

---

## 6. Dictamen

**`READY_WITH_CONCERNS`** — `CA-01`, `CA-02` y `CA-03` cumplen el diseño y las salvaguardas exigidas, y **0 `CRITICAL` / 0 `HIGH`** satisface el criterio de salida del paquete. Quedan un `MEDIUM` (`M01`: la reaplicación de `system_settings` queda fuera de la ventana de rollback y, ante deriva de esquema o lock concurrente, respondería 500 sin revertir la configuración local) y dos `LOW` (`L01` contraste 4.39:1 del título de advertencia en Claro; `L02` el reintento de IDs no cubre `database is locked`). Ninguno afecta el camino feliz verificado por el bloque ni introduce regresiones observables; `R-M01` de `IMP13` queda resuelto.

**Ruta recomendada antes de `P-05b` (no bloqueante para el cierre de `IMP14`):** incluir `M01` en el alcance del rollback del restore y corregir `L01` (trivial); `L02`, `I03`, `I04` e `I05` pueden diferirse a `P-05b`. La conformidad funcional final corresponde al Tester independiente y al Gate E2E.
