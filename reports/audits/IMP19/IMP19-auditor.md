# `P-05-IMP19` — Auditoría independiente (static + reproducibilidad)

- **Bloque:** `P-05-IMP19` · **Tarea:** `IMP19-T03` (auditoría) · **Auditor:** independiente.
- **Base:** `fb4eb68` · **HEAD auditado:** `a612f86` (`IMP19-T01` + `IMP19-T02`).
- **Fecha:** `2026-12-12` · **Modo:** solo lectura + evidencias en `reports/audits/IMP19/`.
- **Sin cambios** en producto, tests, `STATE.md`, `docs/sdd/tasks.md`, `temporary/`, `IMP/`, `IMP2/`, `docs/images/`. Sin commit ni `git push`. `G-11` respetado.
- **Alcance del diff:** 74 archivos (`3` backend, `14` frontend, `21` tests, `3` docs de contrato + paquete, resto reportes/evidencias). Sin dependencias nuevas (`pyproject.toml`/`uv.lock`/`package.json`/`pnpm-lock.yaml` intactos). Sin rutas absolutas del host en el diff.

> Nota de contexto: en el árbol compartido, el Tester de `IMP19-T03` modificó `tests/e2e/battery.py` mientras se ejecutaba esta auditoría. Ese cambio **no** forma parte de `a612f86` y no se audita aquí; el Gate E2E pertenece a `IMP19-T03` (ver `I05`).

---

## 1. Resumen ejecutivo

| Severidad | Cantidad |
|---|---|
| `CRITICAL` | **0** |
| `HIGH` | **0** |
| `MEDIUM` | **0** |
| `LOW` | **4** (`L01`–`L04`) |
| `INFO` | **5 iniciales** (`I01`–`I05`; `I05` cerrado y `I06`–`I08` añadidos en §11) |

**Dictamen final: `READY_WITH_CONCERNS`.** Cero `CRITICAL`/`HIGH`/`MEDIUM`. Los `LOW` son residuales acotados (fallback no idempotente bajo fallo de transporte, huecos de cobertura del stream, comentario desactualizado y copy de parada temprana); ninguno bloquea `CA-01`..`CA-05` ni introduce fuga de datos, bypass de seguridad o corrupción de BD.

> **Reauditoría final (§11):** el Gate E2E de `IMP19-T03` se ejecutó y verificó (106/106, 107 nodos); `I05` queda **cerrado**, `L02` se reduce y se añaden `I06`–`I08` como `INFO`. Se mantienen **0 `CRITICAL`/`HIGH`/`MEDIUM`** y los 4 `LOW` acotados.

---

## 2. Método y verificaciones ejecutadas

1. Lectura de `AGENTS.md`, `STATE.md`, paquete `P-05-IMP19` y §21 de `docs/architecture/04-api-and-component-contract.md`.
2. Diff completo `fb4eb68..HEAD` (backend, frontend, contratos, tests) + lectura del código en contexto.
3. Sonda manual del stream con SQLite y datos sintéticos (sin autenticación, cookie sin `Origin`, métricas de storage caídas, carpeta vacía, solo no soportados, límite `max_files=1`), fixtures retirados al terminar.
4. Ejecuciones independientes (ver evidencias):
   - Backend `unit`+`integration`: **941 passed, 3 skipped**; `evals`: **47 passed** → **988 passed + 3 skipped**.
   - Focal IMP19: **36 passed**.
   - Frontend completo: **87 archivos / 709 pruebas passed**; focal IMP19+IMP15: **35 passed**.
   - `tsc --noEmit` 0 · `eslint src` 0 · `vite build` OK (warning preexistente de chunk > 500 kB).
   - `ruff check backend` 0 · `mypy --strict backend/app` 0 en 92 archivos.
   - `export-contracts.py --check`: sincronizado; **44/44 `operationId` únicos**; guardia **4/4**.
   - `check-hygiene.py`: **0 findings (P4 = 0)**.

Evidencias: `reports/audits/IMP19/evidence/` (`IMP19-audit-head.txt`, `IMP19-audit-contracts.txt`, `IMP19-audit-static.txt`, `IMP19-audit-backend.txt`, `IMP19-audit-frontend.txt`, `IMP19-audit-stream-probe.json`, `IMP19-audit-hygiene.txt`).

---

## 3. `CA-02` — Seguridad y corrección del stream NDJSON

**Veredicto: CONFORME** (con `L01`/`L02`/`L04` como residuales, sin bloqueo).

### 3.1 Controles de seguridad — verificados

| Control exigido | Evidencia | Resultado |
|---|---|---|
| `current_user` (admin/user) | `backend/app/modules/ingestion/routes.py:536` | OK; sin auth la sonda devuelve **401 `UNAUTHENTICATED`** en JSON antes del primer byte. |
| `require_cookie_write_origin` (CSRF) | `routes.py:549` + middleware global `backend/app/main.py:66-89` | OK; mismo mecanismo que `import-folder`, se ejecuta antes de planificar; la sonda con cookie y sin `Origin` devuelve **403 `ORIGIN_NOT_ALLOWED`**. |
| `_load_system_settings` + `_storage_adapter` | `routes.py:550-554` | OK; `422/409` de `_storage_adapter` y `503` de storage conservan JSON. |
| `resolve_import_root` + política | `folder_import.py:495` (`plan_folder_import`) | OK; 403/422 antes del stream (test 403 fuera de allowlist y 422 carpeta inexistente). |
| Límites 200 / 50 MB / 512 MB / profundidad 5 | `ImportLimits`, `enumerate_candidates`, `MAX_DOCUMENT_BYTES` | OK; sonda `max_files=1` con 2 PDF: `total=1`, `b.pdf → TOO_MANY_FILES` en el resumen. |
| Cuota / reserva de disco | `_batch_storage` vía `_make_processor` (`folder_import.py:432-454`) | OK; mismas excepciones y parada limpia que el lote. |
| `O_NOFOLLOW` / confinamiento | `folder_import.py:144-155` (`_read_confined`) | OK; mismo patrón que `import-folder` (sin regresión). |
| Roles/estado de sesión revalidados en el generador | `routes.py:593-603` | OK; `User` re-obtenido por id, `is_active` + `session_version`. |

### 3.2 Errores previos al primer byte

- `FolderImportInputError → 422`, `FolderPathError → 403/422` (mismos tres códigos que `import-folder`), `StoragePathError/StorageMetricsError → 503` (`routes.py:569-579`). La enumeración se materializa en `plan_folder_import` antes de devolver `StreamingResponse` (`folder_import.py:495-509`).
- La sonda confirma `401`, `403` (`ORIGIN_NOT_ALLOWED`), `503` (`STORAGE_UNAVAILABLE`) y los tests confirman `422` (`FOLDER_NOT_FOUND`) con `Content-Type: application/json` y sin líneas NDJSON.
- `import-folder` se mantiene retrocompatible: `test_legacy_import_folder_still_returns_json_summary` en verde y `run_folder_import` reutiliza `_make_processor`.

### 3.3 Sesión propia, cierre del request y locks

- `routes.py:581-585` captura `user.id`/`session_version` y ejecuta `session.close()` **antes** de devolver el stream; el generador abre su propia sesión con `app.state.session_factory` (`routes.py:593`). Esto resuelve el `database is locked` de SQLite documentado en `D01` y es robusto tanto si la dependencia `yield` se libera antes o después del body.
- No hay doble commit: cada archivo se confirma una vez en `_BatchProcessor.process` (`folder_import.py:375-413`) y no existe commit final del lote.
- Rollback por archivo: ante fallo de persistencia se hace `session.rollback()` y `storage.delete(stored.object_key)` (`folder_import.py:399-408`); el staging de `store_stream` limpia `.part` en su `finally`.
- Sin fugas: el `with session_factory()` cierra la sesión del generador en éxito, error y desconexión del cliente.

### 3.4 Contenido NDJSON

- Solo nombres saneados (`_safe_name`) y códigos estables. La sonda y `test_stream_never_leaks_host_paths_or_exception_text` confirman **0 rutas del host**, `Traceback`, `OSError` o `PermissionError`.
- Eventos: `progress` inicial `0/N`, `progress` por archivo, `complete` con el `FolderImportResponse` serializado y `error` con código fijo `IMPORT_STREAM_FAILED` sin `str(exc)` (`routes.py:587-609`; `folder_import.py:540-574`).
- Cabeceras correctas: `application/x-ndjson`, `Cache-Control: no-cache`, `X-Accel-Buffering: no` (`routes.py:611-615`), verificadas en test y sonda.
- Estado anómalo 0 candidatos: `progress(0,0,"")` + `complete` vacío, sin excepción (sonda). Carpeta solo con no soportados: `total=0` y `skipped` en el resumen.
- Sin `GZipMiddleware` ni buffer intermedio: el progreso llega en vivo.

### 3.5 Riesgos residuales del stream

- **`L01`** fallback cliente no idempotente (ver §7).
- **`L04`** copy de parada temprana (cuota/disco/tiempo) y forzado del 100 % con `N` = total de candidatos, no importados.
- **`I02`** excepciones inesperadas silenciadas sin traza de servidor (no hay infraestructura de logging en el backend).
- **`I03`/`I04`** detalles heredados/de rendimiento (ver §8).

---

## 4. `CA-03` — Fechas `DD-MM-AAAA`

**Veredicto: CONFORME.**

- **Utilidad única:** `frontend/src/shared/ui/dates.ts:38-88`.
  - `formatDateDMY`: ISO válido → `DD-MM-AAAA`; vacío, inválido, `30-02-2026`, `20-10-2026` o texto → `null`. Acepta el inicio de un instante ISO.
  - `parseDateDMYToISO`: dos dígitos por campo, año 1000–9999, calendario real (`29-02-2024` válido; `29-02-2026`, `30-02-2026`, `32-01-2026`, ISO, texto o parciales → `null`), vacío → `""`.
- **Fecha+hora:** `timestamp.ts:17-61` → `DD-MM-AAAA HH:MM` con `Intl` y zona explícita; `<time dateTime>` conserva el ISO.
- **Visor:** `ReceiptEditor.tsx:193-234` convierte al cargar (`toEditorReceipt`), valida en `save` (`781-796`) y convierte a ISO en el PATCH (`buildPatchPayload`, `209-222`); vacío → `null`. Placeholder `DD-MM-AAAA`/`DD-MM-YYYY` en `dictionaries.ts`; CSS `.receipt-date-input` con `min-width: 12ch` y `tabular-nums` (`styles.css:3042-3046`). Lectura y edición usan el formato visible.
- **Vistas:** Biblioteca (emisión y carga, `LibraryView.tsx:466-473`), Inicio (`HomeView.tsx:96`), Revisión de lote (fila y duplicado, `ImportReviewView.tsx:277,1030`), Búsqueda (`ResultCard.tsx:144`, `SelectionQueue.tsx:109`), Evals y Respaldos (heredan `formatUploadedAt`; `SystemTab.tsx:609,729-735`). `BulkEditDialog` no edita fechas (9 campos, ninguno de fecha).
- **API/BD/query params ISO intactos:** no hay cambios en esquemas, `receipts/schemas.py`, `SearchFilters` (`<input type="date">` con `date_from`/`date_to` ISO) ni en el PATCH (test 8 verifica `issue_date: "2026-05-22"`, `due_date: null`). El OpenAPI solo añade la ruta del stream, sin cambios de DTO.
- **Excel:** `export.py:126` `DD-MM-YYYY` para emisión/vencimiento (número de fecha real, neutralización de Formula Injection intacta) y `export.py:245-259` fecha de carga `DD-MM-AAAA HH:MM` como texto generado internamente (sin entrada de usuario). Tests de `number_format` y de fecha de carga en verde.
- **Observación `L03`:** comentarios de `EvalsView.tsx:8,152` siguen citando `YYYY-MM-DD HH:MM` aunque el render usa `formatUploadedAt` (`DD-MM-AAAA HH:MM`). Solo documentación interna.

---

## 5. `CA-04` — Orden de Biblioteca por emisión

**Veredicto: CONFORME.**

- `backend/app/modules/ingestion/routes.py:790-797`:
  `COALESCE(Receipt.issue_date, Document.document_date)`; `CASE ... IS NULL` asc para nulos al final; `effective_issue_date DESC`; desempate `Document.created_at DESC, Document.id DESC`.
- **Portabilidad:** solo `COALESCE` + `CASE` sobre columnas `Date` (`models.py:143,195`), sin sintaxis de motor; válido en SQLite y PostgreSQL. La verificación PostgreSQL real sigue en CI (fuera de esta corrida local).
- **Nulos y paginación:** `test_imp19_library_order.py` cubre fallback, nulos al final, paginación `2+2` y desempate `created_at`/`id`. Sin cambios en el `total`.
- **Edición → reordenación:** al editar `issue_date`, `persist_receipt`/`update` sincronizan `document_date` (`backend/app/modules/receipts/service.py:224,285,442`), por lo que la nueva posición se refleja en el siguiente `GET`; no hay test automatizado específico de ese flujo (`L02`).
- Coste: el `COALESCE` evita índices; con el volumen local es aceptable.

---

## 6. `CA-01` / `CA-05` — Copy y selector de respaldo

**Veredicto: CONFORME.**

- **`CA-01`:** `dictionaries.ts` ES `COMPROBANTES · BOLETAS Y FACTURAS`, EN `RECEIPTS · INVOICES & SALES RECEIPTS`. «SUNAT» no aparece en texto visible del Login (solo en comentarios internos de `LoginView.tsx:30` y otros módulos). Pruebas ES/EN y capturas del Designer coherentes.
- **`CA-05`:** `SystemTab.tsx:729-735` genera `{filename} · {DD-MM-AAAA HH:MM} · {tamaño}` con fallback a `artifact.created_at`, para diarios (`doclenz-backup-AAAAMMDD-XX.zip`) y UUID; el `value` sigue siendo el `filename` que consume el restore. Pruebas ES/EN y medición a 360 px.
- **`CA-03` en Excel y `CA-04`** ya cubiertos arriba.

---

## 7. Hallazgos

| ID | Sev. | Archivo:línea | Causa | Impacto | Fix sugerido |
|---|---|---|---|---|---|
| `L01` | LOW | `frontend/src/shared/api/client.ts:301-307,327-334`; `frontend/src/shared/api/hooks.ts:450-459`; `docs/architecture/04-api-and-component-contract.md` §21 | El fallback a `import-folder` se activa también cuando `fetch` rechaza **después** de enviar la petición o cuando llega un `200` que no es NDJSON. En ambos casos el servidor pudo procesar (total o parcialmente) los archivos; la afirmación «nada se procesó» no es demostrable. | Duplicado de borradores en `/import-review` tras un fallo de transporte/proxy poco frecuente (los borradores no aparecen en Biblioteca; el usuario puede resolver duplicados en la revisión). | Fallar con error visible en vez de reintentar automáticamente ante rechazo de `fetch`/`200` no NDJSON, o añadir una clave de idempotencia por solicitud aceptada por ambos endpoints. Corregir la frase del contrato §21 y del comentario de `hooks.ts`. |
| `L02` | LOW | `tests/integration/ingestion/test_imp19_import_folder_stream.py` (7 casos) frente a `test_folder_import_api.py` | El endpoint nuevo no tiene pruebas automatizadas de 401/403 CSRF/503, revocación de sesión dentro del generador, carpeta vacía, parada por cuota/disco/tiempo ni edición de `issue_date` → reordenación. La sonda manual cubrió 401/403/503, carpeta vacía y `TOO_MANY_FILES`. | Una regresión futura en esos caminos no la detectaría la suite (la seguridad está compartida y verificada estáticamente, pero no fijada por test en la ruta nueva). | Añadir 4–6 casos espejo de `test_folder_import_api.py` para la ruta `/stream` y un test «PATCH fecha → GET orden». |
| `L03` | LOW | `frontend/src/features/evals/EvalsView.tsx:8,152` | Comentarios obsoletos `YYYY-MM-DD HH:MM`. | Solo mantenibilidad/documentación; el render ya usa `DD-MM-AAAA HH:MM`. | Actualizar los comentarios al formato visible. |
| `L04` | LOW | `backend/app/modules/ingestion/folder_import.py:548-570`; `frontend/src/features/library/components/ImportFolderDialog.tsx:105-125`; `frontend/src/features/library/importWorkflow.ts:126-137` | En parada temprana (cuota/disco/tiempo) el evento final emite `processed < total` con `current_name: ""`; el medidor muestra «Preparando el lote…» a un porcentaje intermedio y `importManual` fuerza luego `100 %` con `N` = total de candidatos, no importados. | Copy momentáneamente engañoso antes de navegar; el resumen real de `/import-review` es correcto. | Añadir un campo `stopped`/`reason` al evento, o mapear el estado de parada a un texto «Lote detenido»; no forzar el 100 % cuando el resumen tenga parada temprana. |
| `I01` | INFO | `backend/app/modules/ingestion/folder_import.py:495-509` | La enumeración se completa antes del primer byte; el límite de 200 aplica a candidatos soportados, no a la cantidad de entradas no soportadas del árbol. | En carpetas enormes el primer `progress` puede tardar (no hay actividad visible). Comportamiento heredado de `preview/import`. | Considerar preview previo o un tope de entradas exploradas; no bloquea. |
| `I02` | INFO | `backend/app/modules/ingestion/routes.py:608-609` | `except Exception` responde `IMPORT_STREAM_FAILED` sin traza ni log. | Diagnóstico de fallos inesperados limitado (el backend no tiene logging estructurado). | Registrar en servidor el tipo de excepción (nunca `str` en la respuesta). |
| `I03` | INFO | `backend/app/modules/ingestion/routes.py:551-554` (y `485-488`) | `_storage_adapter` convierte `StoragePathError`/`ValueError` en `HTTPException`, por lo que el `except (StoragePathError, ValueError)` es código muerto. | Sin impacto funcional; paridad con `import-folder` (heredado). | Limpiar el `except` o dejar que el helper devuelva excepciones de dominio. |
| `I04` | INFO | `backend/app/modules/ingestion/folder_import.py:498` + `432-454` | `storage.metrics()` se ejecuta en el plan y otra vez al crear `_batch_storage`. | Escaneo doble del almacenamiento por importación (coste menor). | Reutilizar las métricas del plan. |
| `I05` | INFO | `HEAD a612f86` / `tests/e2e/battery.py` (en HEAD) | El HEAD auditado solo contiene `T01`/`T02`; la batería E2E de HEAD aún espera copy/fechas antiguas y su actualización es parte de `T03` (en curso en el árbol compartido). | El Gate E2E no es verificable en este HEAD; no es un defecto de producto. | Cerrar `T03` y ejecutar el Gate con la batería actualizada antes de la validación de Lino. |

Sin `CRITICAL`, sin `HIGH`, sin `MEDIUM`. No se acepta ningún riesgo con `G-10`.

---

## 8. Evaluación de las pruebas nuevas

- **Deterministas:** backend con `TestClient` y SQLite por fixture, OCR/embedding deterministas, fechas y `created_at` explícitos; frontend con lector NDJSON controlado, `requestAnimationFrame` stubbeado y promesas «gate», sin timers ni red real. Las repeticiones focal (36 backend, 35 frontend) y las suites completas fueron estables.
- **No maquilladas:** las aserciones nuevas verifican comportamiento observable (eventos `0..N`, 100 % antes de navegar, ausencia de rutas/excepciones, ISO en el PATCH, `number_format`, orden con nulos/desempate/paginación, copy ES/EN). Las pruebas existentes se ajustaron al nuevo formato sin eliminar garantías (se añadieron comprobaciones de progreso, fallback, ISO y login).
- **Huecos reales:** los de `L02` (seguridad/edge del stream y edición→reordenación) y la actualización del Gate E2E (`I05`). La sonda manual mitiga parcialmente el riesgo de 401/403/503, carpeta vacía y límite.

---

## 9. Contratos, estáticos, higiene y alcance

| Comprobación | Resultado |
|---|---|
| `export-contracts.py --check` | Sincronizado, `0` drift |
| Guardia de contratos | **4/4** |
| `operationId` | **44/44 únicos** (`import_folder_stream` nuevo) |
| `ruff check backend` | 0 |
| `mypy --strict backend/app` | 0 (92 archivos) |
| `tsc --noEmit` / `eslint src` | 0 / 0 |
| `vite build` | OK (warning preexistente de chunk > 500 kB) |
| `check-hygiene.py` | **0 findings (P4 = 0)** |
| Dependencias nuevas | Ninguna |
| `temporary/`, `IMP/`, `IMP2/`, `docs/images/` | Intactos (sin coincidencias en el diff) |
| `STATE.md` / `docs/sdd/tasks.md` | Sin cambios (cierre en `T03`) |
| Commit / push | Ninguno |

`ruff format --check` reporta 19 archivos sin formatear (incluidos archivos no tocados por IMP19); **no forma parte del DoD del proyecto** (`ruff check` sí está en 0) y la desviación es preexistente, por lo que no se registra como hallazgo.

---

## 10. Dictamen

**`READY_WITH_CONCERNS`** — `0 CRITICAL` / `0 HIGH` / `0 MEDIUM`.

`CA-01`, `CA-02`, `CA-03`, `CA-04` y `CA-05` cumplen lo especificado en el paquete: el stream replica la seguridad, cuotas y confinamiento de `import-folder`, valida antes del primer byte, emite solo nombres saneados y usa una sesión propia sin locks; las fechas visibles/editables son `DD-MM-AAAA` manteniendo ISO en BD/API/query params y Excel; la Biblioteca ordena por emisión con nulos al final y desempate estable; el copy del Login ya no menciona «SUNAT» y el selector de respaldo muestra fecha/hora/tamaño.

Los `LOW` (`L01`–`L04`) son residuales acotados y remediables en `P-05b` o en el mismo cierre de `IMP19-T03` si el CTO lo estima; no hay riesgos aceptados (`G-10` no aplica). El Gate E2E quedó pendiente en la auditoría inicial (`I05`); la reauditoría final de §11 lo verifica y cierra.

---

## 11. Reauditoría final de cierre (`2026-12-12`)

- **HEAD de producto:** `a612f86` (sin cambios de producto desde la auditoría inicial). **Único cambio nuevo en el árbol:** `tests/e2e/battery.py` + el reporte/evidencias del Tester. `git diff --name-only` devuelve solo `tests/e2e/battery.py`; backend, frontend, tests unit/integration/frontend, `STATE.md`, `docs/sdd/tasks.md`, `temporary/`, `IMP/`, `IMP2/` y `docs/images/` siguen intactos. Sin commit ni `git push`.
- **Diff E2E:** 1030 inserciones / 44 eliminaciones. **Veredicto: `CONFORME`.**
- **Evidencias de esta reauditoría:** `reports/audits/IMP19/evidence/IMP19-auditor-final-e2e.txt`, `IMP19-auditor-final-e2e-summary.json` e `IMP19-auditor-final-checks.txt`.

### 11.1 Verificación del diff E2E

| Escenario | Comprobación independiente | Resultado |
|---|---|---|
| `S101` (CA-01) | Eyebrow ES/EN exacto, `SUNAT` ausente del `body` (case-insensitive), 0 overflow y una pantalla a 1366×768 y 1440×900 (Claro/Oscuro), 360×800 sin overflow; 6 capturas. | PASSED |
| `S86` (CA-03) | Placeholder y valores `DD-MM-AAAA`; rechazo real de `30-02-2026` con `aria-invalid` y **sin PATCH** (espera acotada de 1 s); PATCH posterior con cuerpo ISO `2026-05-22`/`2026-06-30`; lectura DMY tras recarga. | PASSED |
| `S102` (CA-02) | **1 POST** a `/api/v1/documents/import-folder/stream` y **0** al legado; `200 application/x-ndjson`; muestras `0/3 → 1/3 → 2/3 → 3/3`; 2 muestras intermedias con texto vivo; `atNavigation` con `value=max=3` y «100 %»; modal 758×596 con `scrollHeight == clientHeight`; carpeta vacía `0/0` sin `role=alert`; nombres sin `/` ni `\`. | PASSED |
| `S103` (CA-03) | Visor, Biblioteca, Búsqueda, Evals, respaldos, lote y Excel en DMY; filtros ISO; API persiste ISO. | PASSED |
| `S104` (CA-04) | 5 documentos sintéticos con nulos y fechas; API y UI con el mismo orden; nulos al final; desempate `created_at DESC, id DESC`; edición a `2027-01-05` reubica la fila al primer puesto y muestra `05-01-2027`. | PASSED |
| `S105` (CA-05) | Respaldo diario y UUID legado con `filename · DD-MM-AAAA HH:MM · tamaño`, hora exacta del diario, `value=filename`, 3 viewports, ES/EN, Claro/Oscuro y overflow 0. | PASSED |

- **Sin muletas:** 0 `page.route`/`context.route`, 0 mocks, 0 `storage_state`, 0 `add_init_script`. Los observadores de `S102` (MutationObserver + `requestAnimationFrame` + `history.pushState`) son instrumentación de medición que llama a las funciones originales, no sustituyen la app ni la red. La espera fija de 1 s de `S86` es una aserción negativa acotada, no un `timeout` ciego que tape un fallo.
- **Sin debilitar aserciones existentes:** `S09` sustituye `wait_for_timeout(400)` por `expect_response` + espera del enlace real; `S39`/`S42`/`S58` activan «Todos» (`page_size=1000`) y esperan el enlace del documento (el orden nuevo puede sacar filas de la página 10); `S78` espera la hidratación de respaldos; `S83`/`S87`/`S58` actualizan el formato visible; `S88`/`S92` añaden la ausencia explícita de «SUNAT»; `S56`/`S72` reconocen también el endpoint stream. No se eliminó ninguna comprobación de persistencia, seguridad o contenido.
- **Sin rutas del host, datos reales ni cambios de producto:** `check-hygiene = 0`; `S102` verifica que los nombres del stream no contienen separadores; `S105` opera sobre el storage aislado de `tests/.tmp` del servidor que arranca el propio arnés. No se tocó `docs/images/`, `temporary/`, `IMP/` ni `IMP2/`.

### 11.2 Coherencia Gate ↔ evidencias

| Evidencia del Tester | Verificación del Auditor |
|---|---|
| `IMP19-T03-e2e-results.json`: 106/106 escenarios, 0 fallos, 16 capturas (2 renovadas) | Coincide: `counts = {total:106, passed:106, failed:0, screenshots:16}`; capturas `imp-05-viewer-receipt-items-{light,dark}.png` |
| `page_errors` 0, HTTP 5xx 0 | Confirmado: `page_errors: []`; 169 eventos de red, **0** con status ≥ 500 (401/415/422 esperados de pruebas negativas) |
| Teardown 0 listeners y workdir eliminado | Confirmado: `port 8000: 0 listeners`, `port 5173: 0 listeners`, `workdir removed: yes` |
| `IMP19-T03-tester-pytest.txt`: 107 passed (`106` + `test_e2e_screenshots`) | Coherente con 106 escenarios + capturas |
| Backend 988 + 988, frontend 709/709 | Evidencias `IMP19-T03-tester-backend.txt` y `-frontend.txt` coherentes con la auditoría inicial (988 + 3 skipped, 709) |
| Contratos 0 drift / guardia 4/4 / 44 `operationId` | Reejecutado por el Auditor: 0 drift, **4 passed**, **44/44** |
| `docs/images` restaurado | `git status docs/images` vacío; 30 archivos presentes sin cambios |
| `temporary/` intacto | Sin cambios ni escrituras; contenido previo con fecha `2026-12-06` |
| Higiene 0 | `check-hygiene.py = 0` en el árbol actual (incluye reporte/evidencias del Tester y los del Auditor) |

> El Auditor **no reejecutó** la batería E2E completa: el fixture de sesión ejecuta los 106 escenarios una sola vez y reescribiría las capturas/evidencias del Tester, además de ocupar 8000/5173. La verificación independiente se hizo sobre el **código del arnés** (diff completo) y los **artefactos machine-readable** (`IMP19-T03-e2e-results.json`, `-console.json`, `-green.txt`, `-tester-pytest.txt`), cruzando contadores, muestras de `S102`, orden de `S104` y opciones de `S105`.

### 11.3 Estado de residuales tras el cierre

| ID | Estado final |
|---|---|
| `L01` | **Vigente** (fallback no idempotente ante fallo de transporte/200 no NDJSON). El E2E no ejercita ese camino; sigue acotado a duplicados de borradores y documentado. |
| `L02` | **Vigente, reducido.** Cerrados por el E2E: carpeta vacía (`S102`) y «PATCH fecha → reordenación» (`S104`). Siguen sin test automatizado específico del stream: 401/403 CSRF/503, revocación `session_version`, parada por cuota/disco/tiempo. Cubiertos por la sonda del Auditor (401/403/503), el middleware compartido y la suite backend del endpoint legado. |
| `L03` | **Vigente** (comentarios obsoletos en `EvalsView.tsx`; sin impacto funcional). |
| `L04` | **Vigente** (copy de parada temprana por cuota/disco/tiempo; el E2E solo cubre éxito y carpeta vacía). |
| `I01`–`I04` | **Vigentes** (enumeración previa al primer byte, ausencia de log de excepciones, `except` muerto heredado, doble `metrics()`). |
| `I05` | **CERRADO**: `T03` actualizó la batería y el Gate E2E pasó 106/106 (107 nodos). |
| `I06` | **Nuevo INFO:** el arnés escribe capturas con prefijos de fases previas (`IMP16-…`, `IMP17-…`, `IMP18-…`, `IMP5-…`) dentro de `reports/implementation/IMP19/evidence/`; es comportamiento histórico del arnés y el Tester restauró las evidencias de `IMP12`/`IMP13`. Parametrizar el prefijo en `P-05b` si se desea. |
| `I07` | **Nuevo INFO:** `tests/e2e/battery.py` sigue fuera del alcance de `ruff check` del backend; el archivo mantiene **73 avisos preexistentes** idénticos a HEAD (`E501`, `F401`, `B905`, `F841`, `UP035`). El diff no introduce avisos nuevos; no es regresión de `IMP19`. |
| `I08` | **Nuevo INFO:** `S105` limpia los archivos de `.backups` del storage del servidor sin un guard explícito `is_relative_to(workdir)`; es seguro porque el arnés arranca su propio servidor sobre `tests/.tmp` y elimina el workdir al terminar. Endurecer el guard si el arnés se reutiliza fuera de ese supuesto. |

### 11.4 Chequeos del árbol actual

- `check-hygiene.py = 0` (P4 = 0) · contratos **0 drift** · guardia **4/4** · **44/44 `operationId`** · sin dependencias nuevas · producto sin cambios · `docs/images/` limpio · `temporary/` intacto.
- Suites verificadas: backend **988 + 3 skipped** en ambos órdenes y frontend **709/709** (evidencias del Tester, coherentes con la ejecución independiente del Auditor).
- `ruff check` (backend) 0; el diff E2E no añade hallazgos de lint respecto a HEAD (`I07`).

### 11.5 Dictamen final

**`READY_WITH_CONCERNS`** — **0 `CRITICAL` / 0 `HIGH` / 0 `MEDIUM`**.

El diff E2E es **`CONFORME`**: cubre `CA-01`..`CA-05` en vivo sin muletas, sin debilitar aserciones y sin tocar producto, con Gate **106/106** (107 nodos), 0 `pageerror`, 0 HTTP 5xx, teardown completo, suites/contratos/higiene en verde y `docs/images` restaurado. Los residuales `L01`–`L04` quedan acotados para `P-05b` sin `G-10`; `I05` se cierra y se añaden solo `INFO` (`I06`–`I08`). No hay bloqueo para la validación de Lino.
