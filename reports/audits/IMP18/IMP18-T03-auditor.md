# Auditoría estática y de seguridad — `IMP18-T03` (`P-05-IMP18`: pestañas del visor en zoom, modal de carpeta sin scroll, respaldos `AAAAMMDD-XX`, contador en Biblioteca y preventivo oculto tras restore)

- **Tarea:** `IMP18-T03` · **Bloque:** `P-05-IMP18` · **Riesgo:** `3` (backend de respaldo/restore, contratos, UI y evidencia de Gate).
- **Rol:** `Auditor` independiente en sesión hija separada. Solo lectura de producto, pruebas, contratos, evidencias y estado. Únicamente se escribieron este informe y sus evidencias en `reports/audits/IMP18/`.
- **Base auditada:** `HEAD 9c77cc4` (`test(IMP18-T03): cover zoom tabs, wide modal, backup names and counter`), producto `4262ad0` (`feat(IMP18-T02)`) + `63e5b44` (`feat(IMP18-T01)`), sobre `c0f21e0` (cierre `P-05-IMP17`). Sin remoto y sin `push`.
- **Rango de diff:** `c0f21e0..9c77cc4` — 95 archivos: 2 de backend, 6 de frontend (incluye `schema.ts` generado), 2 de contratos, el paquete `P-05-IMP18`, 6 reportes, evidencias y 8 archivos de pruebas.
- **Fecha:** `2026-12-11` · **P4 = 0** en producto y en esta auditoría · 100 % datos sintéticos · sin secretos · sin `G-10`.
- **Dictamen:** **`READY_WITH_CONCERNS`** — **0 `CRITICAL` / 0 `HIGH` / 1 `MEDIUM` / 4 `LOW` / 5 `INFO`**; **0 `RIESGO ACEPTADO`** (no existe `G-10`).
- **Evidencias (misma carpeta, `P4 = 0`):** `IMP18-T03-auditor-static.txt`, `IMP18-T03-auditor-scope.txt`, `IMP18-T03-auditor-ca.txt`, `IMP18-T03-auditor-counter-edge.txt`.
- **G-11:** `temporary/` no fue leído, modificado ni eliminado. **G-12:** 0 `push`.

> La conformidad funcional (`PASSED`/`NO-PASSED`) es del Tester independiente y del Gate E2E; este informe no la emite y no ejecutó Gate, suites, servidores ni `pnpm build`.
>
> **Reauditoría del fix `a3a41f0` (2026-12-11):** ver **§6**. `M01`, `L01`, `L03` y `L04` quedan **resueltos**; `L04` reaparece de forma transitoria en la evidencia del Gate en curso (`L05`). Dictamen final: **`READY_WITH_CONCERNS`** — 0 `CRITICAL` / 0 `HIGH` / 0 `MEDIUM`, 2 `LOW` (`L02`, `L05`).

---

## 1. Alcance, método y cobertura

**Leído (solo lectura):** `AGENTS.md`, `STATE.md`, `.agents/roles/auditor.md`, el paquete `P-05-IMP18`, `IMP18-T0{1,2,3}-task.md`, `IMP18-T01-developer.md`, `IMP18-T02-designer.md`, `IMP18-T03-e2e.md`; backend `modules/settings/{backup,schemas,routes}.py`, `adapters/storage/local_quota.py`, `modules/ingestion/{routes,schemas}.py`; frontend `features/library/LibraryView.tsx`, `features/library/components/ImportFolderDialog.tsx`, `features/settings/components/SystemTab.tsx`, `features/viewer/DocumentView.tsx`, `shared/api/{schema.ts,hooks.ts}`, `shared/i18n/dictionaries.ts`, `styles.css`; pruebas `imp18-t02-designer.test.tsx`, `imp17-t02-layout.test.tsx`, `test_imp18_*`, `test_imp13_backup_restore.py`, `test_imp14_backup_settings.py`, `tests/e2e/battery.py` (`S51`, `S78`, `S84`, `S93`, `S98`..`S100`); contratos y manifiesto; evidencias `IMP18-T0{1,2,3}-*` y capturas `IMP18-T02-*`/`IMP18-T03-e2e-*`.

**Checks ejecutados (sin Gate, suites, servidores ni `pnpm build`):**

| Check | Resultado real |
|---|---|
| `check-hygiene.py` | **0 findings** (`P4 = 0`) en el momento del chequeo; después apareció **1 hallazgo P4** en evidencia concurrente del Tester (ver `L04`). Los archivos propios de esta auditoría son `P4 = 0` |
| `ruff check backend` | `All checks passed!` |
| `mypy --strict backend/app` | **0 issues, 92 archivos** |
| `export-contracts.py --check` | Contratos sincronizados y hashes válidos (**0 drift**) |
| `operationId` (cálculo propio sobre `openapi-v1.json`) | **43 operaciones / 43 ids únicos**, 0 duplicados, 0 sin id |
| Guardia de contratos 4/4 | Verificada por lectura (`test_contract_guard.py:29-67` + `contract_integrity.py:13-31`) y por el `--check` real; **no** se ejecutó como pytest (ámbito Tester) |
| Alcance | 0 cambios en `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `temporary/`; 0 dependencias nuevas; 0 Docker; 0 LLM |
| Análisis del diff | 0 `dangerouslySetInnerHTML`/`innerHTML`/`eval`/`new Function`, 0 ruta absoluta del host en producto/pruebas, 0 secreto |
| Git | Solo `main` en `9c77cc4`, sin remotos; sin modificaciones versionadas (`git status` solo con untracked: `.pi/`, esta auditoría y evidencias concurrentes del Tester); 0 push |

**Cobertura y límites:**

- **Git:** `HEAD 9c77cc4` + diff completo desde `c0f21e0`; sin remotos. Cobertura de archivos `SUFFICIENT`; historial/refs no escaneados (no aplica a este bloque).
- **Ejecución funcional:** Tester en paralelo; aquí solo lectura de evidencias. Se corroboraron **101 escenarios PASSED + `test_e2e_screenshots` = 102 nodos**, `0 pageerror` y `0 HTTP 5xx` en `IMP18-T03-e2e-results.txt` y `IMP18-T03-e2e-console.txt`.
- **Cobertura estática:** `SUFFICIENT` (nombres/correlativo, preventivo oculto/limpieza, rollback, contratos, RBAC, CSS/flexbox, a11y/i18n, contador y alcance).
- **Cobertura de ejecución propia:** `LIMITED` (el Auditor no ejecutó navegador, suites ni audits de dependencias por prohibición explícita de la tarea).
- **Auditoría de dependencias:** no ejecutada aquí (ámbito Tester); no hay archivos de dependencias en el diff, por lo que no se introduce superficie nueva.

---

## 2. Veredicto por criterio

### `CA-01` — Pestañas «Imagen»/«Texto OCR» y zoom visibles de 50 a 300 % — **CONFORME**

- **Causa raíz atendida:** `.viewer-tabs` y `.viewer-zoom` reciben `flex-shrink: 0` y `min-height: 2.5rem` (`styles.css:3205-3214`, `:3249-3257`), y los botones de pestaña se centran con `inline-flex` + `line-height: 1.2` (`:3215-3229`).
- **Un solo panel absorbe el zoom:** `.image-container` pasa a `flex: 1 1 auto; min-height: 0; overflow: auto` (`:3267-3280`); en escritorio se refuerza con `.viewer-pages .image-container/.ocr-panel` (`:1331-1337`). `.page-selector` conserva `flex-shrink: 0` (`:3340-3347`).
- **Sin regresión funcional:** el visor no cambió de JSX; `ZOOM_MIN 50`/`ZOOM_MAX 300` y el *drag-to-pan* siguen intactos, cubiertos por `imp18-t02-designer.test.tsx:316-326` y por `S98` (`battery.py:10395-10470`) en 1440×900 y 360×800, Claro/Oscuro.
- **A11y:** `role="tablist"`/`role="tab"` con `aria-controls`/`aria-selected` y `role="tabpanel"` (`DocumentView.tsx:683-698, 755-760`); la barra de zoom conserva `aria-label`s (`:710-747`).
- **Evidencia visual:** `IMP18-T03-e2e-zoom300-360x800-dark.png` muestra «Imagen» y «Texto OCR» completos y la barra «300 %» visibles en móvil Oscuro.

### `CA-02` — Modal «Importar carpeta» 760 px en 2 columnas sin scroll al importar — **CONFORME**

- **Ancho y rejilla:** `.import-folder-dialog` usa `width: min(760px, 94vw)`, `max-width: calc(100vw - 32px)`, `max-height: calc(100vh - 32px)` (`styles.css:2136-2147`); `.import-folder-layout` es grilla con 2 columnas en `≥768 px` y 1 columna en móvil (`:2159-2167`, `:2189-2193`).
- **Estructura:** límites en la columna izquierda (`ImportFolderDialog.tsx:366-375`) y origen/selección/progreso/estados en la derecha (`:377-587`); `.form-actions` queda fuera de la grilla a ancho completo (`:590-597`), con el mismo `button-primary` y `button-secondary`.
- **Estados y accesibilidad conservados:** picker nativo + fallback `webkitdirectory`, `role="dialog"`/`aria-modal`/`aria-labelledby`, focus trap y foco inicial en «Seleccionar carpeta» (`:189-194, 340-355`); progreso con `aria-live="polite"` (`:139-146`).
- **Evidencia:** `S93` (`battery.py:9591-9713`) mide 760 px, 2 columnas y `scrollHeight == clientHeight` vacío/seleccionado/**importando** en 1440×900 y 1366×768, y 328 px/1 columna en 360×800; la captura `IMP18-T03-e2e-modal-1366x768-importing.png` muestra «Importando…», la barra y los botones completos sin scroll.

### `CA-03` — Nombres `doclenz-backup-AAAAMMDD-XX.zip` con fecha local y correlativo atómico — **CONFORME (con reservas `LOW` de cobertura)**

- **Fecha local y correlativo:** `_backup_day_stamp()` usa `datetime.now().strftime("%Y%m%d")` (`backup.py:241-244`); `_next_daily_sequence()` solo cuenta nombres diarios del mismo día y devuelve `max + 1` (`:247-262`); `_allocate_daily_backup_name()` produce `:02d` (≥2 dígitos, `100` a partir del centenar) y evita colisión con `.part` (`:265-273`).
- **Atomicidad real:** la asignación, escritura, `testzip` y publicación (`os.link` con fallback `os.replace`) ocurren dentro de `storage._lock` (`:333-398`); el lock es por raíz y compartido entre instancias del adaptador (`local_quota.py:141-169`), por lo que dos peticiones concurrentes se serializan. La prueba de 5 hilos (`test_imp18_backup_names.py:172-190`) obtiene `-01`..`-05` sin colisiones.
- **`backup_id` legible:** se deriva del nombre (`backup.py:414`) → `20261211-01`; la UI lo muestra en `settings.system.backup.success` (`SystemTab.tsx:566-574`).
- **Compatibilidad histórica:** el patrón público acepta `\d{8}-\d{2,}` **y** `[0-9a-f]{32}` (`backup.py:43`) y lo usan listado, descarga y restore (`:433-468`); `test_imp18_backup_names.py:137-169` lista, descarga y restaura un ZIP renombrado a UUID.
- **Sin consumo por UUID:** `_next_daily_sequence` ignora todo nombre que no sea diario (`:255-261`), así que los históricos y el preventivo no consumen correlativos. Ver `L02` (falta prueba directa de esta regla).
- **Rechazo de nombres inseguros:** `fullmatch` estricto descarta traversal, mayúsculas, `.part`, `.pre-restore-` y un solo dígito (`tests/unit/test_imp18_backup_name_pattern.py:36-54`).

### `CA-04` — Contador «Mostrando N / X de Y» junto a «Filtrar por tipo» — **CONFORME CON RESERVA `MEDIUM` (`M01`)**

- **Implementación:** `visibleCount`/`allFilteredVisible`/`counterText` en `LibraryView.tsx:235-239`, renderizado con `data-testid="library-counter"`, `aria-live="polite"` y `aria-atomic="true"` junto a «Filtrar por tipo» (`:317-326`).
- **Estados:** total cuando todo cabe, singular `1 comprobante`, y `{shown} de {total}` cuando hay paginación; claves ES/EN en `dictionaries.ts:159-161, 977-979`.
- **Actualización por consulta:** `total` y `documents` vienen de `useDocuments({ page, page_size, profile_id })` (`:81-87, 106-108`); al filtrar, cambiar tamaño de vista, refrescar o **borrar**, los hooks invalidan `keys.documents` (`hooks.ts:343-383`), por lo que el contador se recalcula.
- **Evidencia:** `S99` (`battery.py:10473-10641`) con 35/17/18 comprobantes, `Mostrando 10 de 35`, `Mostrando 35 comprobantes` en «Todos», filtros por tipo, `Showing 35 receipts` en EN y 360×800 Oscuro sin overflow; pruebas deterministas en `imp18-t02-designer.test.tsx:397-461`.
- **Reserva `M01`:** en el caso de borrar la última fila de una página que queda fuera de rango, el texto puede afirmar «Mostrando {total} comprobantes» con 0 filas visibles (ver §3).

### `CA-05` — Preventivo interno oculto y eliminado tras restore exitoso — **CONFORME**

- **Nombre interno:** `.pre-restore-<32hex>.zip` (`backup.py:42, 276-281`), que no cumple `BACKUP_NAME_PATTERN`; por tanto `list_local_backups` lo ignora (`:439`) y `resolve_backup_artifact` responde `BACKUP_NAME_INVALID` → `422` en descarga/restore (`:458-468`, `test_imp18_pre_restore_backup.py:159-170`).
- **Contenido v2 íntegro:** reutiliza `_build_backup_payload` (metadata, manifest, snapshot SQLite, objetos y hashes) (`:293-330, 424-430`); la prueba verifica `metadata.json`, `manifest.json`, `database/doclenz.db` y `files/document-1.pdf` con bytes idénticos (`test_imp18_pre_restore_backup.py:172-177`).
- **Limpieza tras éxito / conservación ante fallo:** `_restore_local_backup_locked` crea el preventivo y, solo si `_restore_database_and_files` retorna, lo elimina y devuelve `None`; cualquier excepción conserva el archivo oculto (`backup.py:886-906`). Cubierto por `test_imp18_pre_restore_backup.py:103-131` (éxito: 1 respaldo) y `:133-201` (fallo: preventivo conservado y no descargable).
- **Sin respaldo fantasma:** tras crear 1, borrar documentos y restaurar, la lista devuelve exactamente 1 y la UI no contiene `.pre-restore` (`S100`, `battery.py:10643-10745`; `S78`/`S84` actualizados para `pre_restore_backup is None`).
- **Contrato y UI coherentes:** `RestoreResponse.pre_restore_backup: str | None` (`schemas.py:75`) regenerado como `anyOf [string, null]`; `SystemTab` distingue el caso con nombre y el caso limpiado con copy propia (`SystemTab.tsx:785-796`).
- **Sin tocar garantías:** formato v2, snapshot + FTS/vectores, manifiesto y hashes, preservación de `system_settings`, `_RESTORE_LOCK`, anti zip-slip/zip-bomb, rollback de BD/archivos y RBAC/CSRF permanecen intactos (`backup.py:777-921`, `routes.py:225-374`, `test_imp14_backup_settings.py:234-247`).

---

## 3. Hallazgos (7 campos obligatorios)

### `M01` — `MEDIUM` — El contador puede afirmar «Mostrando N comprobantes» con 0 filas tras borrar la última fila de una página

| Campo | Detalle |
|---|---|
| **ID / severidad** | `M01` · `MEDIUM` · evidencia `CORROBORATED` · cobertura `SUFFICIENT` (estado determinista) |
| **Síntoma** | Con `pageSize=10`, `total=11` y `page=2` (1 fila), al borrar esa fila la consulta devuelve `items=[]` y `total=10`; el contador muestra «Mostrando 10 comprobantes», la paginación desaparece y la tabla muestra «Sin resultados». Variante con `total>pageSize`: «Mostrando 0 de 20» y «3 / 2». |
| **Causa raíz** | `page` no se acota a `totalPages`: no existe efecto de *clamp* (`LibraryView.tsx:59, 108`), `handleBulkDeleted` no resetea `page` (`:156-164`) y la paginación se oculta cuando `total <= pageSize` (`:490`). `allFilteredVisible = total <= pageSize` toma el total como si la página vigente mostrara todas las filas (`:236-238`). El hueco de paginación es previo a IMP18; el contador nuevo lo hace visible. |
| **Corrección propuesta** | Efecto defensivo `if (page > totalPages) setPage(totalPages)` (o `setPage(1)` al confirmar borrado) + prueba determinista 11→10 en página 2 que afirme «Mostrando 10 comprobantes» **con las 10 filas visibles**. |
| **Impacto** | Solo UI/UX (sin pérdida de datos); el usuario queda en una página vacía sin control «Anterior». Afecta `CA-04` («actualizarse al eliminar»). |
| **Regresión / límites** | Cambio aislado en `LibraryView`; no toca backend, contratos ni RBAC. `S99` cubre página 1 y no este caso. |
| **Recomendación** | `REMEDIATE` antes de cerrar `IMP18` (bajo riesgo) o `DEFER` documentado a `P-05b`. Sin `G-10`, no se marca «riesgo aceptado». |

### `L01` — `LOW` — Deriva documental en `docs/architecture/04-api-and-component-contract.md`

| Campo | Detalle |
|---|---|
| **ID / severidad** | `L01` · `LOW` · evidencia `REPRODUCED` (lectura) · cobertura `SUFFICIENT` |
| **Síntoma** | La línea 202 sigue documentando `.import-folder-dialog` con `width: min(680px, 92vw)` y `max-width: 680px` (ahora 760 px) y la línea 188 dice que el éxito del restore «muestra los tres datos» con «aviso de respaldo preventivo» (ahora, en el caso normal, dos datos + copy «cleaned»). No documenta el contador de Biblioteca ni las reglas `flex-shrink` del visor. |
| **Causa raíz** | El contrato de arquitectura no se actualizó al cambiar `CA-01`, `CA-02`, `CA-04` y `CA-05`. |
| **Corrección propuesta** | Actualizar §`CA-03`/`CA-02` (modal 760, 2 columnas), §`CA-03` Recuperación (nullable + copy cleaned) y añadir el contador de Biblioteca. |
| **Impacto** | Documentación desalineada del producto; no afecta runtime ni contratos generados. |
| **Regresión / límites** | Solo documentación; `export-contracts --check` no cubre markdown. |
| **Recomendación** | `REMEDIATE` en el cierre documental de `IMP18-T03` (Architect). |

### `L02` — `LOW` — Casos límite de `CA-03`/`CA-05` sin prueba determinista propia

| Campo | Detalle |
|---|---|
| **ID / severidad** | `L02` · `LOW` · evidencia `CORROBORATED` · cobertura `SUFFICIENT` |
| **Síntoma** | No hay prueba que demuestre que un respaldo histórico UUID **no** consume el correlativo diario (las pruebas de nombres parten de un `.backups/` sin UUID previo), ni que el fallo de `unlink` tras un restore exitoso (`backup.py:900-903`) se comporta como se declara, ni una prueba RTL de la rama `success.cleaned` de `SystemTab` (solo la cubre el E2E). |
| **Causa raíz** | Cobertura TDD centrada en los caminos principales de `CA-03`/`CA-05`; los bordes se validaron por lectura y E2E. |
| **Corrección propuesta** | Añadir 3 pruebas: (a) UUID presente + nuevo respaldo → `-01`; (b) `unlink` con `OSError` → 200 con nombre interno y archivo no descargable; (c) `pre_restore_backup=null` → copy «cleaned» en ES/EN. |
| **Impacto** | Riesgo de regresión silenciosa en refactors futuros; comportamiento actual correcto por lectura. |
| **Regresión / límites** | Sin impacto funcional; `test_imp18_backup_names.py` y `test_imp18_pre_restore_backup.py` cubren el resto. |
| **Recomendación** | `REMEDIATE` (preferente) o `DEFER` a `P-05b`. |

### `L03` — `LOW` — Un fallo de limpieza tras restore exitoso expone el nombre interno `.pre-restore-<hex>.zip` en la UI

| Campo | Detalle |
|---|---|
| **ID / severidad** | `L03` · `LOW` · evidencia `CORROBORATED` · cobertura `SUFFICIENT` |
| **Síntoma** | Si `preventive_path.unlink()` falla con `OSError`, la respuesta devuelve `pre_restore_backup = ".pre-restore-…zip"` y `SystemTab` pinta «Respaldo preventivo: .pre-restore-…zip» (`backup.py:900-903`, `SystemTab.tsx:785-791`), un archivo que no aparece en «Respaldos disponibles» ni se puede descargar. |
| **Causa raíz** | Se reutiliza la copy del caso «respaldo preventivo visible» para un diagnóstico interno que ya no es descargable. |
| **Corrección propuesta** | En ese caso devolver `None` con log interno, o una clave i18n específica («el preventivo interno quedó retenido para diagnóstico»). |
| **Impacto** | Confusión puntual; sin exposición de rutas ni de datos (solo un nombre interno generado). |
| **Regresión / límites** | Caso muy improbable (`OSError` al borrar un archivo propio); el archivo queda oculto y fuera de cuota (`.backups` se excluye del cálculo, `local_quota.py:360-361`). |
| **Recomendación** | `DEFER` a `P-05b` o corregir con el copy específico. |

### `L04` — `LOW` — Un archivo de evidencia del Tester introduce `P4 > 0` (ruta absoluta del host)

| Campo | Detalle |
|---|---|
| **ID / severidad** | `L04` · `LOW` · evidencia `REPRODUCED` (check-hygiene) · cobertura `SUFFICIENT` |
| **Síntoma** | Durante la auditoría en paralelo el Tester escribió `reports/implementation/IMP18/evidence/IMP18-T03-tester-probe.json`; la línea 605 embebe un traceback con una ruta absoluta del host. `check-hygiene.py` reporta **1 finding (P4 = 1)** sobre ese archivo. |
| **Causa raíz** | La sonda vuelca el traceback crudo sin normalizar la ruta a `<PROJECT_ROOT>`. |
| **Corrección propuesta** | Normalizar/eliminar el traceback en la evidencia (o moverlo a `temporary/`), y reejecutar `check-hygiene.py` hasta 0 antes del commit («sin reportes, no hay commit»). |
| **Impacto** | Bloquea el commit por `G-6b`/higiene; no afecta producto, pruebas ni contratos. |
| **Regresión / límites** | Archivo generado por el Tester de forma concurrente; el Auditor no lo modifica (no es su ámbito). Reevaluar al cierre. |
| **Recomendación** | `REMEDIATE` (Tester/Architect) antes del commit de cierre. |

### `INFO`

| ID | Observación |
|---|---|
| `I01` | Los preventivos conservados tras fallos no tienen TTL ni barrido: pueden acumularse en `.backups/` (no cuentan para la cuota porque `.backups` se excluye). Conviene una nota de runbook en `P-05b`. |
| `I02` | `storage._lock` es un lock **en proceso** por raíz (`local_quota.py:141-169`); con varios workers Uvicorn el correlativo podría colisionar entre procesos. El despliegue local es de un solo proceso (`ADR-001`), así que no aplica hoy; revisar si se añaden workers. |
| `I03` | Los nombres diarios son predecibles frente a los UUID históricos. No cambia autorización: listado/descarga/restore siguen exigiendo `admin` + CSRF/origen (`routes.py:225-374`). Solo cambia la oscuridad del nombre. |
| `I04` | En sistemas sin *hardlinks*, el fallback `os.replace` (`backup.py:379-383`) sobrescribiría un archivo creado en la ventana asignación→publicación; la revalidación `exists()` bajo lock (`:346-347`) lo mitiga y el escritor externo está fuera del modelo de amenaza. Patrón preexistente. |
| `I05` | El Auditor no ejecutó Gate, suites, `tsc/eslint/build`, `uv audit` ni `pnpm audit` (prohibición de la tarea y ámbito Tester). Sin cambios de dependencias en el diff; el dictamen de dependencias queda para el Tester/CTO. |

---

## 4. Contratos, higiene y alcance

- **Contratos:** `RestoreResponse.pre_restore_backup` es el único cambio (`anyOf [string, null]`); `export-contracts.py --check` da **0 drift** y los hashes del manifiesto coinciden. **43 `operationId` únicos**, sin altas ni duplicados.
- **Guardia 4/4:** función `verify_contract_hashes` rechaza bytes mutados de OpenAPI y de TypeScript (`contract_integrity.py:24-31`); se validó por lectura + `--check` real. No se ejecutó pytest (ámbito Tester).
- **Seguridad:** sin nuevas rutas, dependencias, Docker ni LLM; backup/restore siguen detrás de `require_admin` + `require_cookie_write_origin`; sin XSS (`backup_id`/`filenames` se pintan como texto), sin rutas de host ni secretos. El preventivo oculto no es listable, descargable ni restaurable por nombre.
- **RBAC preservado:** un `user` no accede a la sección Sistema ni a los respaldos (`S100`/`S78` mantienen las aserciones RBAC del Gate).
- **Alcance:** 0 cambios en `STATE.md`, `docs/sdd/tasks.md`, `docs/images/` y `temporary/`; 0 push; sin modificaciones versionadas (solo untracked `.pi/`, esta auditoría y evidencias concurrentes del Tester). La única adición bajo `docs/sdd` es el paquete que autoriza el bloque.
- **Higiene:** `check-hygiene.py` dio **0** al momento del chequeo; al cierre de este informe aparece **1 hallazgo P4** en la evidencia concurrente del Tester (`L04`). Este informe y sus evidencias no contienen rutas absolutas del host, secretos ni datos reales (`P4 = 0`).

---

## 5. Dictamen

**`READY_WITH_CONCERNS`** — **0 `CRITICAL` / 0 `HIGH` / 1 `MEDIUM` / 4 `LOW` / 5 `INFO`**.

- **Requisito del paquete (sin `CRITICAL`/`HIGH`): cumplido.**
- `CA-01`, `CA-02`, `CA-03` y `CA-05` **conformes** por lectura y evidencia del Gate; `CA-04` **conforme con la reserva `M01`** (contador/página fuera de rango al borrar).
- **Sin `RIESGO ACEPTADO`**: no existe `G-10`. `M01` requiere decisión del CTO (`REMEDIATE` preferente o `DEFER` a `P-05b`); `L01` es cierre documental del Architect; `L02`/`L03` pueden diferirse con seguimiento.
- **Cobertura:** estática `SUFFICIENT`; ejecución propia `LIMITED` (el Auditor no ejecutó Gate, suites, servidores ni `pnpm build`; la conformidad funcional es del Tester).
- **Confinamiento:** `temporary/` intacto (`G-11`), 0 push (`G-12`), `P4 = 0` en producto y en esta auditoría (`L04` es un archivo concurrente del Tester).

---

## 6. Reauditoría focalizada de `M01`/`L01`/`L03`/`L02`/`L04` sobre `a3a41f0`

- **Base de la reauditoría:** `HEAD a3a41f0` (`fix(IMP18-T02): clamp library page and hide internal pre-restore name`) sobre `9c77cc4` (HEAD de la auditoría original). Un solo commit, sin remoto ni `push`.
- **Diff `9c77cc4..a3a41f0`:** `docs/architecture/04-api-and-component-contract.md`, `frontend/src/features/library/LibraryView.tsx`, `frontend/src/features/settings/components/SystemTab.tsx`, `frontend/src/shared/i18n/dictionaries.ts`, `tests/frontend/imp18-t02-designer.test.tsx`, `tests/frontend/imp13-t02-paseb.test.tsx`, reportes/evidencias. **0** cambios en `backend/`, contratos generados, dependencias, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `temporary/` ni `tests/e2e/` versionados.
- **Checks (mismos límites que §1, sin Gate/suites/servidores/build):**

| Check | Resultado real |
|---|---|
| `check-hygiene.py` | **0 findings (`P4 = 0`)** en las dos primeras ejecuciones (incluye `IMP18-T03-tester-probe.json` normalizado); al cierre apareció **1 finding** en la evidencia concurrente del Gate en curso (`IMP18-T03-e2e-loop1-pytest.txt`, ver `L05`). Archivos de esta auditoría: `P4 = 0` |
| `ruff check backend` | `All checks passed!` |
| `mypy --strict backend/app` | **0 issues, 92 archivos** |
| `export-contracts.py --check` | **0 drift**, hashes válidos |
| `operationId` | **43 / 43** únicos |
| Guardia 4/4 | Sin cambios en `contract_integrity.py` ni `test_contract_guard.py`; `--check` real verde (no se ejecutó pytest) |
| Git | `main` en `a3a41f0`, sin remotos, 0 push; sin modificaciones propias (al cierre de esta reauditoría el árbol de trabajo solo tiene `tests/e2e/battery.py` modificado por el Tester/Architect en curso, más untracked `.pi/` y esta auditoría) |

- **Evidencias nuevas:** `IMP18-T03-auditor-reaudit-static.txt`, `IMP18-T03-auditor-reaudit-m01.txt`, `IMP18-T03-auditor-reaudit-l01-l03.txt`, `IMP18-T03-auditor-reaudit-l02-l04.txt` (misma carpeta, `P4 = 0`).

### `M01` — RESUELTO (`MEDIUM` → cerrado)

- **Código:** `knownTotal` (`LibraryView.tsx:63`), `totalPages` y `currentPage = min(page, totalPages)` (`:68-69`); la consulta usa `currentPage` (`:87-96`) y la paginación también (`:520-536`). `useLayoutEffect` aplica el total del servidor antes del pintado (`:132-137`) y un `useEffect` sincroniza `page` con `totalPages` (`:141-143`).
- **Sin bucles:** el layout effect solo actualiza cuando el total cambia de verdad y el efecto de *clamp* devuelve el mismo estado cuando `page` ya está en rango (React no re-renderiza); `currentPage` acota consulta y paginación en el mismo render, sin esperar al efecto.
- **Caso 11 → 10:** página 2 (1 fila) → borrar → `knownTotal` pasa a 10 → `currentPage` 1 → la consulta pide página 1 y se pintan 10 filas con «Mostrando 10 comprobantes», sin paginación ni «Sin resultados».
- **Prueba determinista:** `imp18-t02-designer.test.tsx:468-497` (13) exige `mocks.pages.at(-1) === 1`, 10 filas, contador correcto y ausencia de paginación; RED→GREEN real (`IMP18-T02-loop1-red.txt`: 2 failed → `-green.txt`: 24/24; suite 684/684).
- **Evidencia visual real:** `IMP18-T02-loop1-m01-page2-before.png` (1 fila, «Mostrando 1 de 11», «2 / 2») y `IMP18-T02-loop1-m01-page1-after.png` (10 filas, «Mostrando 10 comprobantes», sin paginación); `docOverflow = 0` en `IMP18-T02-loop1-measurements.json`.
- **Residual de proceso (no defecto):** la re-verificación independiente del Tester sobre `a3a41f0` aún no está commiteada; el `tests/e2e/battery.py` del árbol de trabajo añade el escenario al `S99` (ver `I06`).

### `L01` — RESUELTO (`LOW` → cerrado)

- `docs/architecture/04-api-and-component-contract.md:202` ya documenta modal `min(760px, 94vw)`, `max-width: calc(100vw - 32px)`, grilla de 2 columnas y 1 columna en 360; `:203` documenta `flex-shrink: 0; min-height: 2.5rem` en tabs/zoom y que solo el contenedor de imagen absorbe el espacio; `:188` documenta `pre_restore_backup = null` y el aviso de preventivo interno sin nombre.
- **§20** (`:212-218`) consolida `CA-01`, `CA-02`, `CA-03`, `CA-04` y `CA-05` de IMP18, incluido el *clamp* de página del contador.
- **0 coincidencias** de `680px`/`min(680px`/`92vw`/«tres datos» en `docs/architecture` (la única mención de 680 queda en el paquete histórico `P-05-IMP17`, append-only de la fase previa).

### `L03` — RESUELTO (`LOW` → cerrado)

- `SystemTab.tsx:785-799` distingue tres casos: prefijo `.pre-restore` → copy `preRestoreInternal` **sin** el nombre interno; nombre visible normal → copy anterior; `null` → copy «cleaned».
- Claves ES/EN `dictionaries.ts:788-789` y `:1601-1602`: «El respaldo preventivo interno se conservó para diagnóstico», sin interpolar el nombre.
- Prueba `imp13-t02-paseb.test.tsx:258-284` (5b) con `.pre-restore-abc123.zip` exige el aviso y la **ausencia** del nombre interno; paridad i18n ampliada (`:384-387`).
- Evidencia visual `IMP18-T02-loop1-l03-preventivo-interno.png` y `measurements.json` (`showsInternalName = false`).

### `L04` — RESUELTO (`LOW` → cerrado)

- `IMP18-T03-tester-probe.json` (commiteado en `a3a41f0`) ya no contiene el traceback con ruta absoluta del host; registra solo `restore_status`/`restore_code`/conteos internos.
- `check-hygiene.py` sobre `a3a41f0` = **0** (verificado también en `IMP18-T03-tester-hygiene.txt`).
- **Condición:** el Gate/Tester final debe mantener `P4 = 0` al añadir sus evidencias. Al cierre de esta reauditoría, su archivo en curso `IMP18-T03-e2e-loop1-pytest.txt` vuelve a introducir rutas de host (`L05`): normalizar antes del commit.

### `L02` — PERMANECE `LOW` (acotado)

- **Cubierto ahora:** el preventivo interno no consume correlativo diario, demostrado extremo a extremo por el Gate (`S51` → `-01`, `S78` → `-02`, `S84` → `-03`; si el preventivo consumiera correlativo, `S84` sería `-04`). Que el UUID histórico tampoco lo consuma se deduce del código (`_next_daily_sequence` solo acepta nombres `\d{8}-\d{2,}`, `backup.py:247-262`) y de la sonda viva del Tester (sembrar el UUID no altera el listado), aunque no se observó un respaldo nuevo posterior al UUID. La rama `null` «cleaned» está cubierta por `S78`/`S84`/`S100` y la paridad i18n; la rama interna tiene prueba 5b.
- **Sigue sin prueba determinista:** el fallo `OSError` al borrar el preventivo tras un restore exitoso (`backup.py:896-903`) y una prueba unitaria explícita «UUID presente + respaldo nuevo → `-01`» (hoy solo end-to-end).
- **Recomendación:** `REMEDIATE` (2 pruebas) o `DEFER` documentado a `P-05b`; sin impacto funcional actual y sin `G-10`.

### `L05` — `LOW` (transitorio, concurrencia) — Evidencia del Gate en curso con `P4 > 0`

- **Síntoma:** durante la reauditoría apareció `reports/implementation/IMP18/evidence/IMP18-T03-e2e-loop1-pytest.txt` (creado 22:30:58, no versionado) con rutas absolutas del host en su salida cruda de `pytest`; `check-hygiene.py` pasa de 0 a **1 finding**.
- **Causa raíz:** la salida de `pytest` se volcó sin normalizar a `<PROJECT_ROOT>` (misma clase que `L04`).
- **Corrección:** normalizar la salida antes de commitear/entregar el Gate; reejecutar `check-hygiene.py` hasta 0.
- **Impacto:** bloquea el commit de cierre si queda así; no afecta producto ni pruebas.
- **Límite:** archivo del Tester/Architect en curso; el Auditor no lo edita. Es probable que se normalice antes del commit; se reporta el estado observado al cierre.
- **Recomendación:** `REMEDIATE` antes del commit de cierre.

### Observaciones de proceso (`INFO`)

- `I06` — El árbol de trabajo (no commiteado) añade al `S99` una mutación directa de SQLite (`review_status='draft'` y su restauración) para reproducir 11→10. Es ámbito Tester/Architect; el Auditor no lo ejecuta ni edita. Si se commitea, conviene declararlo como manipulación del workdir aislado (posible flakiness si el servidor lee la BD durante el `UPDATE`). No afecta producto.
- `I07` — El `IMP18-T03-tester.md` versionado sigue certificando `NO-PASSED` sobre `9c77cc4`; el dictamen definitivo debe emitirse sobre `a3a41f0` con el Gate/Tester final. Libro de proyecto, no defecto.

### Dictamen final

**`READY_WITH_CONCERNS`** — **0 `CRITICAL` / 0 `HIGH` / 0 `MEDIUM` / 2 `LOW` (`L02`, `L05`) / 7 `INFO`** (`I01`..`I07`).

- `M01`, `L01`, `L03` y `L04` **quedan resueltos** y verificados por código, prueba determinista y evidencia (visual/estática).
- `CA-01`..`CA-05` mantienen su veredicto de §2, con `CA-04` ya sin la reserva `M01`.
- **Sin `RIESGO ACEPTADO`**: `L02` es cobertura, no riesgo aceptado; el CTO decide `REMEDIATE` o `DEFER` sin `G-10`.
- **Condición de cierre:** el Tester/Gate final sobre `a3a41f0` debe confirmar `M01` (S99 ampliado) y mantener `check-hygiene = 0`; no es una condición técnica pendiente del código, sino de la verificación independiente en curso.
- `temporary/` intacto (`G-11`), 0 `push` (`G-12`), `P4 = 0` en producto y en esta auditoría.
