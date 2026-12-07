# IMP14-T03 — Gate E2E Human-Like: Búsqueda sin Consulta, Evals `AAAAMMDD-XX` y restore settings-safe

- **Bloque:** `P-05-IMP14` · **Tarea:** `IMP14-T03` · **Riesgo:** 3
- **Base:** `HEAD 9a0af8e` (backend `2f1f446` + frontend `9a0af8e`) · **Fecha:** `2026-12-07`
- **Alcance modificado:** exclusivamente `tests/e2e/` — 0 cambios en `backend/`, `frontend/`, contratos, dependencias, `STATE.md` ni `docs/sdd/tasks.md`
- **G-11 estricto:** `temporary/` no fue leído, modificado ni eliminado; todo el material efímero vive en el workdir de `tests/.tmp` que gestiona el runtime
- **P4 = 0:** sin rutas del host, sin secretos y sin datos reales en arnés, reporte ni evidencias
- **Dictamen del Gate:** **CONFORME / PASSED — 86/86 nodos** · `0 pageerror` · `0 HTTP 5xx`

## 1. Ejecución

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP14/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP14-T03-e2e
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

- Navegador real `msedge` headless sobre **Uvicorn** y **Vite** reales con SQLite aislada.
- `0` mocks, `0` `page.route`, `0` `continue-on-failure` artificial, `0` clics forzados.
- Duración: **536.31 s**; suma de escenarios: **523.49 s**; `86` nodos recolectados.

## 2. Adaptación de escenarios existentes

| Escenario | Cambio |
|---|---|
| `S51` | El respaldo v2 descargado se valida con `metadata.json` **sin** `system_settings` y **con** `receipts`, `receipt_items` y `eval_runs`; snapshot `database/doclenz.db`, 23 `files/` = 23 `objects`. |
| `S23` | Se mantiene la verificación por API de `POST /api/v1/query` (200 `local_extractive`, citas) y el bloqueo `LLM_DISABLED`; no había aserciones de UI del antiguo panel. |
| `S78` | `metadata.json` sin `system_settings`/con `eval_runs`; el diálogo de Recuperación se valida con el aviso destacado y los botones **`Cancelar`** y **`Sí, sobrescribir y restaurar`** (ya no `Restaurar ahora`). |
| Helpers | Se reutilizan `_workbook_rows`, `_download_selected_xlsx`, `_capture_evidence`, `_search_card`, `_library_row` y el flujo de restauración existente. |

## 3. Escenarios nuevos

### 3.1 `S82` — `CA-01` Búsqueda sin «Consulta / Preguntar» — **PASSED**

- `/search`: `#query-panel-title` **0**, `#query-question` **0**, sin heading «Consulta» ni botón «Preguntar»; `search-back` presente.
- `POST /api/v1/query` real: **200** `local_extractive` con 26 citas.
- Con el token del lote: 2 resultados, filtro `boleta`, modo `lexical`; 2 seleccionados; export único descarga exactamente 2 filas (`B010-00092001/2`); el modal de edición en lote abre con «2 comprobantes seleccionados»; cita → visor → «← Atrás» vuelve a `/search` con query, filtro y modo intactos.

### 3.2 `S83` — `CA-02` Evals explicativo e IDs diarios — **PASSED**

- Intro ES/EN: «¿Qué es Evals?» / «What is Evals?», comprobantes **sintéticos**, aviso **«No modifica ni usa tus comprobantes reales»** y 4 comprobaciones claras.
- 4 grupos con descripción y dirección: OCR `lower` («Más bajo, mejor»), Extracción/Recuperación/Citas `higher` («Más alto, mejor»); **6 métricas** visibles.
- Dos corridas reales por UI: IDs **`20261207-03`** y **`20261207-04`**, correlativo siguiente a las 2 corridas previas del día (`previous_sequence=2`), sin UUID; formato `AAAAMMDD-XX` en una sola línea (`white-space: nowrap`, sin recorte) y fecha `YYYY-MM-DD HH:MM` en `<time>`.
- 1440×900 Claro ES, 1440×900 Oscuro EN, 360×800 Claro ES y 360×800 Oscuro EN: textos, grupos, historial y **0 overflow**.

### 3.3 `S84` — `CA-03` restore settings-safe — **PASSED**

- Se crea un respaldo y, después, un documento extra; se cambia la configuración local por API (`quota_mb=6144`, `storage_path` nuevo con copia de archivos, `semantic_enabled=False`).
- Confirmación por UI: aviso destacado «Esta acción reemplaza tus datos actuales», conservación de configuraciones locales y respaldo preventivo; botones `Cancelar` y `Sí, sobrescribir y restaurar`.
- `Cancelar`: **0** peticiones de restore y configuración intacta.
- `Sí, sobrescribir y restaurar`: **200**; `restored_documents=26`, `restored_receipts=26`, `pre_restore_backup` visible y lista refrescada.
- Tras restaurar: cuota **6144** y `storage_path` **nuevo** vigentes, `semantic_enabled=False`; el documento extra desaparece (operativo sobrescrito) y el documento conocido sigue accesible.

## 4. Tabla de nodos (86/86)

`85 passed, 0 failed` + `test_e2e_screenshots` → **86/86** · `counts.total=85` escenarios + `S30` + capturas.

| Nodo | Escenario | Resultado | s |
|---|---|---|---|
| `S23` | Consulta local determinista y LLM bloqueado (API) | PASSED | 0.06 |
| `S51` | Respaldo v2 + metadata sin settings | PASSED | 3.06 |
| `S78` | Respaldo/restore con nuevo diálogo | PASSED | 7.55 |
| `S82` | `CA-01` Búsqueda sin Consulta | PASSED | 5.14 |
| `S83` | `CA-02` Evals y IDs diarios | PASSED | 23.78 |
| `S84` | `CA-03` restore settings-safe | PASSED | 9.38 |
| `S30` | Capturas CA-07 (2 + 14) | PASSED | 4.72 |
| `test_e2e_screenshots` | Capturas CA-07 (16) | PASSED | — |

El resto de los 79 escenarios previos también pasó. Detalle completo en `IMP14-T03-e2e-results.json`.

## 5. Consola y red

- `page_errors`: **0** · `HTTP 5xx`: **0**.
- `network_events` (120): `401` × 109, `404` × 6, `422` × 3, `415` × 2 — todas esperadas por los flujos.
- `console_events` (120): solo los avisos del navegador por esas respuestas; ningún `console.error` propio.

## 6. Teardown e higiene

- `port 8000: 0 listeners` · `port 5173: 0 listeners` · `workdir removed: yes`.
- `docs/images/` restaurado con `git checkout -- docs/images`.
- `temporary/` **intacto** (G-11; no se tocó ni se ejecutó `Remove-Item`); capturas ajenas de `IMP13` restauradas; `.pi/` local no versionado.
- `check-hygiene.py = 0 (P4 = 0)`; salida de pytest normalizada a `<PROJECT_ROOT>`.

## 7. Evidencias (`reports/implementation/IMP14/evidence/`)

- `IMP14-T03-e2e-results.json` / `.txt` — 85 escenarios + `S30`, con detalle de `S82`..`S84`.
- `IMP14-T03-e2e-console.json` / `.txt` — consola, `pageerror`, red y teardown.
- `IMP14-T03-e2e-pytest.txt` — salida completa normalizada.
- `IMP14-T03-e2e-green.txt` — resumen GREEN.
- `IMP5-T04-dev-bootstrap.json` / `.txt` — sonda real de `S29` (nombre histórico conservado).

## 8. Conclusión

`IMP14-T03` **CONFORME / PASSED**: Búsqueda ya no expone «Consulta/Preguntar» y conserva búsqueda/filtros/selección/edición/export/«← Atrás»; Evals explica qué evalúa y genera IDs diarios legibles en una sola línea; el restore sobrescribe lo operativo y **preserva** cuota y `storage_path` locales tras cancelar o confirmar. Gate **86/86**, `0 pageerror`, `0 HTTP 5xx`, higiene 0 y `temporary/` intacto.
