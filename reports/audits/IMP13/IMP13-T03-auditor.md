# Auditoría estática y de seguridad — `IMP13-T03` (`P-05-IMP13`: cards en Visor, «← Atrás» con Búsqueda preservada, export único, retiro de LLM y Respaldo/Recuperación + picker/path policy)

- **Tarea:** `IMP13-T03` · **Bloque:** `P-05-IMP13` · **Riesgo:** `3` (auditoría estática y de seguridad)
- **Rol:** `Auditor` independiente en sesión hija separada. Solo lectura del producto, pruebas, contratos, evidencias y estado; únicamente se escribieron este reporte y tres evidencias en `reports/audits/IMP13/`.
- **Base auditada:** `HEAD b571cab` (`test(IMP13-T03): verify search restore after citation back`), producto `10f07cb`, base `f780c9c`, sin push.
- **Rango de diff:** `f780c9c..b571cab` (139 archivos). Producto: 27 archivos en `backend/` y `frontend/` (+2143/−338).
- **Fecha:** `2026-12-06` · **P4 = 0** · 100 % datos sintéticos · sin secretos · sin `G-10`.
- **Skill `impeccable`:** modos `critique` + `audit` + suelo `craft-floor`. `engine-probe` → **`engine 0.1.5 no disponible` (exit 127)**; no se instaló ni descargó nada. Evidencia visual determinista: capturas del bloque + cálculo WCAG propio.
- **Dictamen original (sobre `b571cab`):** **`NOT_READY`** — **0 `CRITICAL` / 1 `HIGH` / 4 `MEDIUM` / 7 `LOW` / 8 `INFO`**.
- **Inventario original:** 0 C · 1 H · 4 M · 7 L · 8 I · **0 `RIESGO ACEPTADO`** (no hay `G-10`).
- **Evidencias:** `IMP13-T03-auditor-static.txt`, `IMP13-T03-auditor-contrast.txt`, `IMP13-T03-auditor-restore-trace.txt` (misma carpeta).
- **Actualización (2026-12-06, fix `6630dd2`):** ver **§7 Reauditoría focalizada de `CA-03`**. `H01`, `M02`, `M04`, `L02`, `L04` y `L06` resueltos; `M01` y `M03` parciales (residuales `R-M01`/`R-M03`, `MEDIUM`); dictamen final **`READY_WITH_CONCERNS`** con **0 `CRITICAL`/`HIGH`**. Evidencias nuevas: `IMP13-T03-auditor-reaudit-static.txt` e `IMP13-T03-auditor-reaudit-h01.txt`.

---

## 1. Alcance, método y cobertura

**Leído (solo lectura):** `AGENTS.md`, `STATE.md`, `.agents/roles/auditor.md`, el paquete `P-05-IMP13`, `IMP13-T01-developer.md`, `IMP13-T02-designer.md`, `IMP13-T03-e2e.md`, `IMP13-T0{1,2,3}-task.md`; backend `modules/settings/{backup,routes,schemas}.py`, `modules/system/{native_picker,routes}.py`, `modules/ingestion/{path_policy,routes}.py`, `adapters/storage/local_quota.py`, `adapters/db/engine.py`, `core/{config,dependencies}.py`; frontend `BackButton`, `searchState`, `SearchView`, `CitationLink`, `ResultCard`, `SelectionQueue`, `DocumentView`, `ReceiptEditor`, `SystemTab`, `SettingsView`, `hooks/endpoints/schema`, `dictionaries`, `styles.css`; pruebas `test_imp13_*` y ajustes legacy; capturas del bloque; `openapi-v1.json`, `contracts-manifest.json` y `docs/architecture/04-api-and-component-contract.md`.

**Checks ejecutados (sin Gate, suites, servidores ni `pnpm build`):**

| Check | Resultado real |
|---|---|
| `check-hygiene.py` | **0 findings (P4 = 0)** |
| `export-contracts.py --check` | Contratos sincronizados y hashes válidos (**0 drift**) |
| Hashes del manifiesto (cálculo propio) | 2/2 OK |
| `ruff check backend` | `All checks passed!` |
| `ruff` (config del proyecto) sobre las 5 suites nuevas | **2 `E402`** (`L06`) |
| `mypy --strict backend/app` | **0 issues, 91 archivos** |
| Contratos (cálculo propio) | **42 operaciones, 42 `operationId` únicos, 0 vacíos**; guardia 4/4 declarada |
| `impeccable engine-probe` | **no disponible** (manual) |
| `git diff --check f780c9c..b571cab` | 1 blank line at EOF (docs) + ruido en 2 evidencias (`I07`) |
| Alcance | 0 archivos fuera de `backend/`, `frontend/`, `tests/`, `docs/`, `reports/`; 0 cambios en `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, dependencias, Docker o LLM |
| Git | HEAD `b571cab`; árbol limpio salvo `.pi/`; **0 remotos** → 0 `git push` |

**Cobertura y límites:**

- **Git:** se auditó `HEAD b571cab` y el diff completo desde `f780c9c`; no hay remoto configurado.
- **Ejecución funcional:** corresponde al Tester en paralelo; este informe no emite `PASSED`/`NO-PASSED` y no ejecutó el Gate. Los artefactos E2E (`IMP13-T03-e2e*.json/.txt`) se leyeron como evidencia documental, no se re-ejecutaron.
- **Diálogo nativo real:** no se abrió Tk en escritorio; cobertura `LIMITED` (`I02`). CA-07 en E2E usa `DOCLENZ_IMPORT_ALLOWED_ROOTS` (`tests/e2e/support/runtime.py:169`), no Escritorio/OneDrive reales (`I03`).
- **Restauración destructiva:** el hallazgo `H01` se demostró por traza estática de código (`CORROBORATED`), sin servidores ni suites; el escenario reproducible está en la evidencia `restore-trace`.
- **Cobertura estática del resto:** `SUFFICIENT` (auth/CSRF, RBAC, path policy, contratos, XSS, alcance, contraste).

---

## 2. Veredicto por criterio

### `CA-03` — Respaldo completo y Recuperación (solo `admin`) — **NO CONFORME por `H01`**; resto conforme con reservas

- **Formato v2:** `metadata.json` (todas las tablas vía `Base.metadata.tables`, **sin `users.password_hash`**, `backup.py:52,84-92,114-120`), `manifest.json` con `objects`/`database` + SHA-256 y `format_version: 2` (`:204-217`), snapshot binario consistente `sqlite3` (`migrate` vía `raw_connection().backup`, `:147-170`) serializado a `database/doclenz.db` (`:200`), y `files/<object_key>` con hash verificado (`:123-144`). El snapshot completo **sí** contiene hashes de contraseña: es la expectativa declarada del paquete y el ZIP queda `0600` dentro de `.backups/` (`:239-255`).
- **Listado/descarga sin traversal:** patrón `^doclenz-backup-[0-9a-f]{32}\.zip$` (`:36`), `resolve(strict=True)` + `parent == .backups` (`:318-328`), `nosniff` + `attachment` (`routes.py:286-291`), 403 `user` (`require_admin`). Listado sin rutas del host (`schemas.py:60-69`) y ordenado por fecha.
- **Restore — validaciones previas:** límites 1 GiB/10 000/512 MiB/2 GiB/ratio 500 (`:42-47,349-382`), allowlist `metadata|manifest|database/doclenz.db|files/*` (`:51,364-367`), rechazo de absolutas/UNC/`\`/`.`/`..` y entradas symlink (`:331-346,360-363`), manifiesto + SHA-256 de cada objeto y de la BD (`:444-558`), `PRAGMA integrity_check` + tablas `users`/`documents` + coherencia exacta `documents.storage_rel_path` ↔ manifiesto (`:472-497`), v1 → `422 RESTORE_UNSUPPORTED` sin tocar estado (`:528-529`).
- **Restore — aplicación:** respaldo preventivo **antes** de mutar (`:686`), `session.close()` + `engine.dispose(close=True)` (`:604-605`), `os.replace` de la BD (`:613`), limpieza `-wal`/`-shm` (`:573-579,612`), staging privado `0700` con verificación de raíz (`:561-570`), rollback de BD y de archivos ante fallo → `409 RESTORE_APPLY_FAILED` (`:630-650`), limpieza de staging (`:689`).
- **Códigos y RBAC:** 403 `user` en listar/descargar/restaurar (probado), CSRF `Origin` en `POST` (`routes.py:344`), `422` para ZIP corrupto/slip/bomb/manifest/hash y `422 RESTORE_INVALID_REQUEST` sin un único origen (`:345-346`).
- **Riesgos confirmados:** `H01` (el barrido de "archivos sobrantes" puede mover/eliminar la propia BD y archivos ajenos de la raíz), `M01` (no se reconcilia `storage_path` del respaldo con la raíz efectiva), `M02` (`OSError` de extracción → 500), `M03` (sin coordinación con conexiones en vuelo), `M04` (`os.link` obligatorio), y los `LOW` `L01`–`L05`, `L07`.
- **Carreras:** dos restauraciones simultáneas no se intercalan porque todo el trabajo síncrono ocurre en el event loop sin `await`; el riesgo real es con peticiones de escritura ya despachadas al threadpool (`M03`).

### `CA-06` — Selector nativo siempre delante — **CONFORME por contrato**, cobertura `LIMITED`

- Orden exacto antes de `askdirectory`: `withdraw` → `attributes("-topmost", True)` → `lift` → `focus_force` → `update` → `SetForegroundWindow` (`native_picker.py:71-104`), cada paso aislado en `try` para no abortar el diálogo; `destroy()` en `finally` (`:108-113`); `winfo_id()` dentro del mismo `try` (`:47-68`). Sin fugas: un fallo se convierte en `NativePickerError` de mensaje fijo y la ruta responde `200 {supported:false}` (`system/routes.py:57-69`), nunca 500.
- Pruebas unitarias verifican orden y contención (`tests/unit/test_imp13_native_picker.py:92-146`). El primer plano real depende del SO y no es observable en headless (`I02`): la validación final es manual con escritorio, ya prevista por el bloque.

### `CA-07` — Carpetas de usuario y registro del selector — **CONFORME** con reservas `LOW`/`INFO`

- `default_folder_policy()` suma `home`, `Desktop`, `Escritorio`, `Documents`, `Downloads` y `OneDrive*` si existen, más `DOCLENZ_IMPORT_ALLOWED_ROOTS` y las raíces elegidas (`path_policy.py:73-119`); `_add_existing_directory` exige `resolve(strict=True)`, directorio y no raíz (`:62-70`).
- Registro acotado (`deque(maxlen=32)` + `Lock`, `:34-35,183-198`), con `picked_roots()`/`reset_picked_roots()`; re-registrar mueve al extremo reciente. Es **global del proceso**, sin caducidad ni ámbito por usuario (`I04`), coherente con "en memoria acotada" y con que `admin` y `user` pueden importar carpetas.
- Barreras intactas: UNC/dispositivo (`\\\\`, `//`), ruta relativa de unidad (letra sin separador), flujos alternativos de NTFS (dos puntos posteriores al separador), controles C0, raíz de volumen, protegidas (`SystemRoot`/`ProgramFiles`/`/etc`,`/usr`…), y reparse/junction/symlink comprobados **antes y después** de `resolve(strict=True)` (`:147-180`). `resolve_import_root` exige allowlist (`:201-206`).
- `pick-folder` valida y **solo entonces** registra (`system/routes.py:64-74`); una selección inválida devuelve `folder_path:null` y no autoriza nada; exige loopback + `current_user` + CSRF.
- Rechazos del API: `403` para `PROTECTED_PATH`/`SYMLINK_ESCAPE`/`PATH_OUTSIDE_ALLOWED_ROOT` y `422` para forma inválida/no existe/no es directorio (`ingestion/routes.py:489-497,524-530`). El `403 PROTECTED_PATH` que documenta `S81` es coherente con el contrato de `IMP13-T01` y con la semántica de autorización; el `422` del brief era inexacto, no un defecto. No se relajó ninguna barrera respecto de `IMP12`.

### `CA-01` — Cards del Visor — **CONFORME**

- 5 `<section class="receipt-card receipt-card-{header,issuer,customer,amounts,items}">` con `aria-labelledby` a un `h3` real y cuerpo propio (`ReceiptEditor.tsx:623-690`); 20 celdas `.field.receipt-cell` con borde, tinte, etiqueta asociada y valor `aria-readonly` / `input|select|textarea` (`:209-216,621-690`). Se conservan `htmlFor`, `aria-invalid`, `aria-describedby` y layouts `field-full`/`field-two-thirds`.
- Contraste WCAG recalculado de forma independiente: **6.92:1 / 7.63:1** (etiqueta 12 px), **16.30:1 / 14.35:1** (valor), **15.05:1 / 13.36:1** (cabecera) en Claro/Oscuro → AA cumplido con margen (ver `IMP13-T03-auditor-contrast.txt`). Sin gradientes nuevos y reutilizando tokens de `IMP12`.
- 0 overflow a 1440×900 y 360×800, Claro y Oscuro, lectura y edición: 8 capturas reales y `S76` (5 cards/20 celdas). Revisión visual propia de `IMP13-T02-viewer-light-1440.png` y `IMP13-T03-e2e-cards-dark-360-edit.png`: jerarquía clara, celdas legibles; la tabla de Ítems conserva scroll interno (correcto) y el corte de columna en 360 es el contenedor con scroll (`I07` por `overflow:hidden` que puede recortar el anillo de foco).

### `CA-02` — Retirar «Proveedor LLM» — **CONFORME**

- Eliminada la sección `settings-llm-heading`, `llmStatusKey`, `LLM_PROVIDER_KEYS` y las 8 claves `settings.system.llm.*` (0 restantes en `dictionaries.ts`). Backend y adaptadores intactos y apagados (`G-5`): 0 archivos de LLM en el diff.
- `S77` verifica en vivo: admin sin panel LLM, con `Respaldo` y `Recuperación`; `user` sin panel ni sección. Las pruebas `t04-settings`/`imp5-t03-ui` afirman ausencia de la sección **y** presencia de Respaldo (no es una aserción de ausencia aislada).

### `CA-04` — Export único en Búsqueda — **CONFORME**

- Retirado `search-selection-export`; un único `[data-testid="search-export"]` junto a `Resultados`, `disabled` con 0 seleccionados y `title` + aviso visible `search-export-hint`; al seleccionar ≥1 envía **solo** `document_ids` de resultados con `receipt` confirmado (`SearchView.tsx:208-225,266-311`). El export global por filtros ya no se ofrece en `/search`.
- `S79` lo verifica con descarga real: 2 seleccionados → XLSX con exactamente 2 filas; deseleccionar vuelve a `disabled` + aviso. Sin `Puntuación` en la UI (`S75`/`S79` y grep: 0 usos de `search.score` en componentes).

### `CA-05` — «← Atrás» universal y restauración de Búsqueda — **CONFORME**

- `BackButton` (`BackButton.tsx:24-104`) usa `navigate(-1)` cuando `location.key !== "default"` o `history.state.idx > 0`, y cae al `fallback` si la entrada fue directa; `onBack` permite interceptar el clic. Presente en `/documents/:id`, `/import-review`, `/unreadable-review`, `/search`, `/library`, `/evals`, `/settings` y `/team`, con fallbacks existentes en `App.tsx`: `/library`, `/`, `/search` y el lote. `H-02` (`/home` inexistente) corregido a `/` (`LibraryView.tsx:215`).
- Persistencia: `searchState.ts` sanea tipos (`:39-108`), persiste `query/filters/submitted/page` (`:128-130`), marca `restoreOnReturn` solo al abrir desde resultados (`:133-135`) y se consume/limpia al montar `SearchView` (`:545-566`); el marcador no resucita búsquedas desde el sidebar. `CitationLink` usa `Link` (SPA) y `onOpen` solo en clic primario sin modificadores (`CitationLink.tsx:42-58,69-77`), eliminando la recarga que causaba `H-01`.
- Verificación externa: `S80` (Gate Loop 1) exige `/search` con query, filtro, modo, página (`21–23 de 23`) y tarjetas idénticas; fallback directo `/search→/library`, `/settings→/library`; regreso al lote intacto; 0 `pageerror`, 0 HTTP 5xx. Sin debilitar aserciones.

---

## 3. Hallazgos por severidad

### `H01` — `HIGH` · Restauración destructiva: el barrido de "archivos sobrantes" puede mover y eliminar la BD (y archivos ajenos de la raíz)

- **Activo:** base de datos completa (usuarios, comprobantes, ítems, ajustes, índices) y originales del estado restaurado.
- **Escenario:** admin con `DOCLENZ_STORAGE_PATH=data` (misma carpeta que `DOCLENZ_DB_URL=sqlite:///data/doclenz.db`, configuración admitida y fácil en una instalación vacía) crea un respaldo válido y lo restaura. `os.replace` deja la BD nueva en `<DB_DIR>/doclenz.db`; el barrido de "sobrantes" la trata como archivo ajeno, la mueve a `staging/rollback-files/` y el `finally` elimina el staging → **500 y BD destruida**. Variante: cualquier archivo ajeno en la raíz de almacenamiento (p. ej. `<STORAGE_ROOT>/notas.txt`) se mueve y se borra; no está en el respaldo preventivo y es irrecuperable.
- **Evidencia:** `backend/app/modules/settings/backup.py:613` (`os.replace` BD), `:622-629` (barrido `iterdir` → `os.replace(entry, saved)`), `:652-660` (conteo fuera del `try`), `:688-689` (`shutil.rmtree(staging)`); `backend/app/modules/settings/routes.py:366-377` no captura `OperationalError`/`OSError`; raíz configurable en `routes.py:189-213` y `adapters/storage/local_quota.py:86-138`. Traza completa en `IMP13-T03-auditor-restore-trace.txt`.
- **Causa raíz:** el barrido asume que todo archivo no-objeto de la raíz es un objeto obsoleto del producto y no excluye la BD ni sus sidecars (ya removidos) ni los archivos no registrados; además "apartar" se implementa sobre el staging que se borra al terminar. No hay guarda `storage.root == target_database.parent`.
- **Impacto:** pérdida total de datos con recuperación solo manual (descomprimir el preventivo), en una operación que se presenta como "Recuperación". **Probabilidad:** baja-media (requiere que la raíz de almacenamiento sea la carpeta de la BD o contenga archivos ajenos). **Confianza:** alta (traza determinista). **Cobertura:** `SUFFICIENT` estática; reproduce en pruebas con `DOCLENZ_STORAGE_PATH=data`.
- **Recomendación:** `REMEDIATE` **antes de cerrar `P-05-IMP13`**. (1) Excluir `target_database` y sus `-wal`/`-shm` del barrido; (2) rechazar `422/409` si `storage.root == target_database.parent`; (3) no borrar los sobrantes: cuarentena en `.restore-quarantine-<id>/` o limitar el barrido a claves con el patrón de objeto registradas en el propio respaldo; (4) pruebas de regresión para ambos casos.

### `M01` — `MEDIUM` · La restauración no reconcilia `system_settings.storage_path` del respaldo con la raíz efectiva

- **Activo:** acceso a los originales restaurados y coherencia del estado tras recuperar un respaldo antiguo.
- **Escenario:** el admin migra la raíz de almacenamiento (permitido tras copiar los archivos) y luego restaura un respaldo anterior. Los originales se escriben en la raíz **actual** (`storage._object_path`, derivado del adaptador vigente) mientras la BD restaurada devuelve la **ruta antigua** en `system_settings.storage_path`; a partir de ahí `GET /documents/{id}/download` busca en la ruta antigua (y `_validate_storage_root` puede crearla vacía) → documentos "sin archivo" hasta corregir a mano.
- **Evidencia:** `backend/app/modules/settings/backup.py:553-558` devuelve `metadata` y `_restore_database_and_files` (`:589-660`) **nunca lo usa**; `:614-621` escribe contra `storage._object_path`; `routes.py:114,347` reconstruye el adaptador desde la fila restaurada; `local_quota.py:112-138`.
- **Causa raíz:** el snapshot incluye `system_settings` pero el restore no comprueba que la ruta de almacenamiento del respaldo coincida con `str(storage.root)` ni la reescribe.
- **Impacto:** biblioteca aparentemente restaurada pero con todos los originales inaccesibles; recuperable restaurando el preventivo o corrigiendo la ruta. **Probabilidad:** baja (requiere historial de cambio de ruta). **Confianza:** alta. **Cobertura:** `SUFFICIENT`.
- **Recomendación:** `REMEDIATE` en el mismo loop: comparar `metadata["system_settings"][0]["storage_path"]` (o el snapshot) con `str(storage.root)` y responder `422 RESTORE_STORAGE_MISMATCH`, o forzar la fila al root actual dentro de la transacción de restore; prueba dedicada.

### `M02` — `MEDIUM` · `OSError` durante la extracción devuelve 500 en lugar de 422

- **Activo:** contrato de `POST /api/v1/settings/restore` ("422 archivos corruptos o inválidos sin alterar el estado").
- **Escenario:** ZIP con entradas legales pero en conflicto de prefijo (`files/a` y `files/a/b`, o `files/a/` como archivo): `_validate_entry_metadata` las acepta (nombres únicos, sin `..`); `_extract_entry` hace `target.parent.mkdir(parents=True, exist_ok=True)` sobre `files/a`, que ya es archivo → `FileExistsError`/`NotADirectoryError` (OSError) no capturado → **500** (estado intacto, staging limpiado). Igual con disco lleno durante la extracción.
- **Evidencia:** `backend/app/modules/settings/backup.py:349-382` (validación), `:405-433` (`_extract_entry`), `:681-685` (solo `zipfile.BadZipFile`), `routes.py:366-377`.
- **Causa raíz:** la validación no detecta colisiones de prefijo ni conflictos archivo/directorio, y la extracción no normaliza `OSError` a `RestoreError`.
- **Impacto:** 500 en un endpoint de administración con archivo corrupto; sin cambio de estado. **Probabilidad:** baja (requiere ZIP manipulado). **Confianza:** alta. **Cobertura:** `SUFFICIENT`.
- **Recomendación:** `REMEDIATE` en `P-05b` (o junto a `H01`): detectar prefijos en conflicto antes de extraer y envolver `_extract_entry` para mapear `OSError` a `422 RESTORE_INVALID_ZIP`/`409 RESTORE_APPLY_FAILED`.

### `M03` — `MEDIUM` · La sustitución de BD/archivos no se coordina con conexiones y escrituras en vuelo

- **Activo:** integridad de escrituras concurrentes durante una recuperación.
- **Escenario:** mientras el admin restaura, otra petición ya despachada al threadpool (subida, edición, re-extracción) mantiene una conexión SQLite. `bind.dispose(close=True)` no cancela conexiones en uso; `os.replace` sustituye el archivo (en Windows puede fallar con el handle abierto → 409 intermitente) y la escritura en vuelo se pierde o queda en el inodo anterior. Los conteos devueltos pueden no reflejar el estado final.
- **Evidencia:** `backend/app/modules/settings/backup.py:595-660` (sin lock global; `storage._lock` solo se usa en `:232,562`); `routes.py:333-365`; `adapters/db/engine.py:12-30` (`check_same_thread=False`, pool).
- **Causa raíz:** no existe exclusión mutua de restauración ni drenaje de conexiones/peticiones antes del swap.
- **Impacto:** pérdida de una escritura concurrente o 409 espurio; nunca corrupción silenciosa del respaldo. **Probabilidad:** baja (app local, un admin). **Confianza:** media-alta. **Cobertura:** `LIMITED` (no ejecutado).
- **Recomendación:** `REMEDIATE` en `P-05b`: lock de proceso dedicado a restore (y a escrituras críticas), o rechazar restore con `409` si hay transacciones activas; prueba con escritura en paralelo.

### `M04` — `MEDIUM` · `os.link` obligatorio para publicar el respaldo: 500 en sistemas de archivos sin hardlinks

- **Activo:** disponibilidad de `CA-03` cuando la raíz está en FAT32/exFAT o en un recurso SMB sin hardlinks.
- **Escenario:** `create_local_backup` publica con `os.link(temp, final)` + `unlink(temp)`; en un volumen sin soporte de hardlinks lanza `OSError`, que no figura entre los `except` de la ruta (`routes.py:235-246`) → **500** y ningún respaldo creado (el `.part` se limpia correctamente).
- **Evidencia:** `backend/app/modules/settings/backup.py:257-265`, `:266-274`; `backend/app/modules/settings/routes.py:235-247`.
- **Causa raíz:** se eligió hardlink para publicación atómica sin fallback; `os.replace` sobre el mismo volumen ya es atómico y está permitido porque el nombre es único (`uuid4`).
- **Impacto:** backup inutilizable en almacenamiento extraíble/red; sin pérdida de datos. **Probabilidad:** media-baja. **Confianza:** alta. **Cobertura:** `SUFFICIENT`.
- **Recomendación:** `REMEDIATE` en `P-05b`: usar `os.replace(temp, final)` bajo el mismo lock y mapear `OSError` a `503 STORAGE_UNAVAILABLE`.

### `L01` — `LOW` · Restore entre volúmenes distintos falla siempre con 409

- **Evidencia:** staging en `storage.root` (`backup.py:561-570`) y BD en otra ruta (`:582-586`); `os.replace(extracted.database, target_database)` (`:613`) lanza `EXDEV` si la raíz está en otra unidad y el rollback (`:644`) también → `409 RESTORE_APPLY_FAILED`. Sin pérdida (la mutación inicial falla), pero CA-03 queda inoperante con almacenamiento en otra unidad. **Recomendación:** `REMEDIATE`/documentar; copiar a un temporal junto a la BD y `os.replace` local.

### `L02` — `LOW` · Nombres reservados de Windows y puntos/espacios finales no se rechazan al validar el manifiesto

- **Evidencia:** `_OBJECT_KEY_PATTERN` (`backup.py:49`) y `_manifest_objects` (`:444-469`) aceptan `CON`, `AUX`, `file.`, etc., mientras `_validate_object_key` (`local_quota.py:308-316`) los rechaza. La extracción escribe en `staging/files/<key>` antes de fallar en `apply` (`backup.py:408-419,615`) → `409` en vez de `422` y posible apertura de un nombre de dispositivo en staging. **Recomendación:** `REMEDIATE`: reutilizar la misma validación de claves al leer el manifiesto.

### `L03` — `LOW` · TOCTOU entre el manifiesto y la escritura del ZIP

- **Evidencia:** `_object_manifest` calcula hash/tamaño (`backup.py:123-144`) y después `archive.write(storage.root / object_key, ...)` (`:250-252`) sin re-verificar. Si el archivo cambia en medio (escritura concurrente), el respaldo contiene bytes con hash distinto al manifiesto y **no se podrá restaurar**. **Recomendación:** `REMEDIATE`/`DEFER`: leer junto al hash (una sola apertura) o re-verificar con `verify_object` al cerrar.

### `L04` — `LOW` · Conexión `sqlite3` del rollback sin cerrar

- **Evidencia:** `backup.py:603` `rollback_database.write_bytes(_sqlite_snapshot(session).serialize())` no cierra la conexión en memoria (a diferencia de `:197-202`). Fuga acotada a restauraciones; `ResourceWarning` al recolectar. **Recomendación:** `DEFER`: `try/finally` con `snapshot.close()`.

### `L05` — `LOW` · La restauración bloquea el event loop mientras hashea todos los originales

- **Evidencia:** `routes.py:333` es `async def` y ejecuta `restore_local_backup` → `create_local_backup`/`verify_object` de forma síncrona (`backup.py:196-290,405-426,686`), sin `await`. Serializa restauraciones (positivo) pero congela al resto de la app durante segundos (S78 ≈ 10 s). **Recomendación:** `DEFER`: `run_in_threadpool` con el lock de `M03`.

### `L06` — `LOW` · El check `ruff` declarado no es reproducible para las suites nuevas

- **Evidencia:** `tests/unit/test_imp13_contracts.py:12` y `tests/unit/test_imp13_native_picker.py:15` importan tras `sys.path.insert` sin el `# noqa: E402` que sí usan las suites históricas (p. ej. `tests/unit/test_csrf_middleware_config.py:11`); con `--config backend/pyproject.toml` → **2 errores**. `ruff check backend` (el comando reportado) pasa porque no incluye `tests/`. La afirmación "`ruff` … `<suites nuevas>` → All checks passed" de `IMP13-T01-developer.md §6` no se reproduce. **Recomendación:** `REMEDIATE` (trivial): añadir `# noqa: E402` y reportar el comando exacto.

### `L07` — `LOW` · Huecos de regresión en CA-03

- **Evidencia:** `tests/integration/ingestion/test_imp13_backup_restore.py:138-439` cubre v2, listado/descarga, restore por nombre y por subida, RBAC+CSRF, ZIP inválido, zip-slip, zip-bomb, hash, manifiesto y "exactamente un origen". **No** cubre: entradas symlink, límite de 10 000, colisión de prefijo (`M02`), rollback 409 (`RESTORE_APPLY_FAILED`), coherencia `storage_path` (`M01`) ni `storage.root == DB_DIR` (`H01`). **Recomendación:** `REMEDIATE` junto con los fixes.

### `INFO`

- **`I01` · `search.score` sin consumidor.** `frontend/src/shared/i18n/dictionaries.ts:588,1329` siguen definiendo «Puntuación»/«Score»; grep confirma 0 usos en componentes. La UI no la muestra (requisito cumplido). `DEFER` (heredado de `IMP12 I06`).
- **`I02` · Primer plano real del selector no ejercitado.** Tk real no abierto (headless); cubierto por código, unit con `tkinter`/`ctypes` falsos y degradación `supported:false` en `S81`. Cobertura `LIMITED`; validación manual pendiente (declarada). `DEFER`.
- **`I03` · CA-07 en E2E usa la allowlist de entorno.** `tests/e2e/support/runtime.py:169` fija `DOCLENZ_IMPORT_ALLOWED_ROOTS` al workdir; Escritorio/Documents/Downloads/OneDrive y el registro por picker solo están cubiertos por unit/integración con el picker mockeado (`test_imp13_pick_folder_policy.py:34-43`). `DEFER`.
- **`I04` · Registro de raíces elegidas global y sin caducidad.** `path_policy.py:34-35,89-100`: 32 raíces para todo el proceso, compartidas por `admin`/`user`, sin expiración. Coherente con "en memoria acotada" del paquete; si se quiere "por sesión", habría que asociarlo a la sesión. `DEFER`.
- **`I05` · `pick-folder` devuelve la ruta absoluta elegida.** `system/routes.py:75-77` (contrato y prueba lo esperan); la UI no la pinta (`S81` verifica 0 rutas de unidad/UNC). Es la carpeta que el usuario acaba de elegir, no un secreto. `DEFER`.
- **`I06` · Documentación vs UI en Respaldo.** `docs/architecture/04-api-and-component-contract.md §17` dice "sin rutas del host" pero `SystemTab.tsx:350` muestra `settings.storage_path` completo (requisito explícito del paquete de explicar dónde se guarda). No es `P4` (dato de ejecución); corrigir la redacción. `DEFER`.
- **`I07` · `overflow: hidden` en `.receipt-card`.** `frontend/src/styles.css:2455-2462` puede recortar el anillo de foco de un input pegado al borde; el foco sigue siendo visible en el interior y no se observó recorte en las capturas. Revisar con teclado en `P-05b`. `DEFER`.
- **`I08` · Ruido de higiene cosmética.** `git diff --check`: blank line at EOF en `docs/architecture/04-api-and-component-contract.md:190`, `IMP13-T02-designer.md:234` y `IMP13-T02-green-focused.txt:37`; trailing whitespace en `IMP13-T02-red.txt`. `check-hygiene = 0`. Cosmético. `DEFER`.

> Nota adicional (no computa como hallazgo): `metadata.json` incluye `users` sin `password_hash` pero con email/rol (`backup.py:84-92`), y el snapshot `.db` incluye el hash. Es el comportamiento declarado y el ZIP queda `0600` bajo `.backups/`; el riesgo residual es el propio de un respaldo local no cifrado (admin-only). Sin `G-10` no se acepta nada: se documenta.

---

## 4. Seguridad general, alcance y contratos

- **Sin datos reales, secretos ni rutas de host:** `check-hygiene = 0 (P4 = 0)`; reportes y evidencias usan `<PROJECT_ROOT>`/rutas relativas; fixtures y capturas sintéticas; este informe no imprime hashes completos ni credenciales.
- **Sin XSS nuevo:** 0 `dangerouslySetInnerHTML`/`innerHTML`/`eval` en `frontend/src`; nombres de respaldo, `pre_restore_backup` y citas se renderizan como texto (React escapa); descarga con `saveBlobAs` → `sanitizeFilename` (`client.ts:326-336`).
- **CSRF/RBAC:** `POST /api/v1/settings/restore` y `POST /api/v1/settings/backup` exigen `require_cookie_write_origin`; listar/descargar/restaurar exigen `require_admin`; `user` recibe 403 (probado). `pick-folder` exige loopback + `current_user` + CSRF.
- **Sin dependencias nuevas ni Docker/LLM:** 0 cambios en manifiestos/locks; `G-5`/`G-7` intactos; solo `tkinter` estándar y `sqlite3`/`zipfile` de la stdlib.
- **Contratos:** 42 operaciones, 42 `operationId` únicos, 0 drift, hashes 2/2, guardia 4/4 declarada; `schema.ts` regenerado y reexportado en `v1-planned-types.ts`; los nuevos DTO no exponen rutas del host (`BackupArtifact` = `filename`/`created_at`/`size_bytes`).
- **Diff acotado:** producto solo en `backend/` y `frontend/` (más `schema.ts` generado); pruebas en `tests/`; documentación en `docs/architecture` y el paquete; **0** cambios en `STATE.md`, `docs/sdd/tasks.md`, `docs/images/` ni `temporary/`; `.pi/` local no versionado; 0 remotos y 0 push.
- **E2E honesto (revisión del arnés):** `S76` mide estilos computados y 0 overflow; `S77` exige ausencia de LLM y presencia de Respaldo/Recuperación; `S78` descarga y parsea el ZIP real y restaura por UI con 403/422; `S79` abre el XLSX y cuenta filas; `S80` exige `/search` con filtros/página/tarjetas idénticas; `S81` valida 403/`PROTECTED_PATH` y falta de rutas en el DOM. Sin `page.route`, sin `force=True`, sin `continue-on-failure`; 0 `pageerror`, 0 HTTP 5xx.

---

## 5. Evidencias y P4

- `reports/audits/IMP13/IMP13-T03-auditor-static.txt` — base, checks reales, contratos, alcance y revisión dirigida.
- `reports/audits/IMP13/IMP13-T03-auditor-contrast.txt` — cálculo WCAG independiente de los pares nuevos (Claro/Oscuro).
- `reports/audits/IMP13/IMP13-T03-auditor-restore-trace.txt` — traza estática reproducible de `H01`.
- **P4 = 0** en los cuatro archivos (0 rutas absolutas del host, 0 secretos, 0 datos reales).
- No se editó producto, pruebas, contratos, `STATE.md`, `docs/sdd` ni `docs/images`; no hubo commit/push; no se usó `temporary/` ni `%TEMP%`; no se marcó `RIESGO ACEPTADO` (no hay `G-10`).

---

## 6. Dictamen

**`NOT_READY`** — `CA-01`, `CA-02`, `CA-04`, `CA-05`, `CA-06` y `CA-07` son conformes por análisis estático y evidencias disponibles; `CA-03` es **funcionalmente rico y bien defensado en validación**, pero incumple el criterio del paquete **"Auditor sin `CRITICAL`/`HIGH`"** por `H01`: una restauración puede mover y eliminar la propia base de datos (y archivos ajenos de la raíz de almacenamiento) cuando la raíz coincide con la carpeta de la BD o contiene archivos no registrados. El resto son 4 `MEDIUM` (`M01`–`M04`), 7 `LOW` y 8 `INFO`, ninguno con `G-10`.

**Ruta de cierre recomendada:** corregir `H01` (excluir BD/sidecars del barrido + guarda `storage.root == DB_DIR` + cuarentena/no borrado de sobrantes + regresión) y, en el mismo loop, `M01`/`M02`/`M04` y `L02` (baratos y del mismo archivo); reauditar únicamente `CA-03` con el escenario de `IMP13-T03-auditor-restore-trace.txt`. La conformidad funcional final sigue siendo del Tester independiente y del Gate E2E.

---

## 7. Reauditoría focalizada de `CA-03` sobre el fix `6630dd2` (2026-12-06)

### 7.1 Base y método

- **Auditado:** `HEAD 6630dd2` (`fix(IMP13-T01): harden restore against destructive sweep and zip errors`), base `b571cab`, sin push.
- **Diff:** 34 archivos; **producto solo** `backend/app/modules/settings/backup.py` (+129/−30). 0 cambios en `frontend/`, `docs/`, contratos generados, `STATE.md`, `docs/sdd/tasks.md` o `docs/images`. Pruebas nuevas en `tests/integration/ingestion/test_imp13_backup_restore.py` (+191/−2) y ajuste `L06` en dos suites unitarias.
- **Checks propios (sin Gate/suites/servidores/build):** `check-hygiene = 0 (P4 = 0)`; `ruff check backend` 0; `ruff` (config del proyecto y por defecto) sobre las 5 suites IMP13 → 0; `mypy --strict` 0 (91 archivos); `export-contracts.py --check` 0 drift; **42 operaciones / 42 `operationId` únicos**.
- **Evidencias nuevas:** `IMP13-T03-auditor-reaudit-static.txt` (checks y tabla de verificación) e `IMP13-T03-auditor-reaudit-h01.txt` (traza de `H01`).
- **Corroboración externa (solo lectura):** `IMP13-T03-tester-h01-repro.*` (500, BD sin tablas, archivo ajeno eliminado en `b571cab`) e `-h01-fixed.*` (200, BD íntegra con todas sus tablas, `GET /documents` 200, archivo ajeno preservado). Coincide con la traza estática.

### 7.2 `H01` — **RESUELTO**

- **Mecanismo (archivo:línea):** el barrido ya no recorre la raíz. Lee `current_objects` desde `Document.storage_rel_path` antes de cerrar la sesión (`backup.py:675-677`), protege el nombre real de la BD y `-wal`/`-shm` (`:668-672`), impide que el manifiesto declare esos nombres como objetos (`:673-674`) y solo aparta claves obsoletas resueltas con `storage._object_path(key)` (`:703-713`; `OSError`/`StoragePathError` → se ignora).
- **Qué ya no se toca:** BD, `-wal`/`-shm`, `.backups/`, `.restore-*` (staging), `.incoming`, archivos no registrados y archivos ajenos. Los objetos registrados obsoletos sí se retiran (incluidos en el respaldo preventivo previo).
- **Regresión:** `test_restore_preserves_database_and_foreign_files_when_storage_is_the_db_directory` (`test_imp13_backup_restore.py:478-505`) reproduce la configuración `storage_root == DB dir`, conserva `notas.txt` ajeno, restaura `document-1`, retira `document-2` obsoleto y consulta la BD restaurada (un 500 habría hecho fallar los asserts). La evidencia en vivo del Tester confirma el mismo resultado.
- **Dictamen del hallazgo:** cerrado; el criterio del paquete "Auditor sin `CRITICAL`/`HIGH`" se cumple.

### 7.3 Estado de `M01`–`M04`, `L02`, `L04`, `L06`

| ID | Estado | Verificación |
|---|---|---|
| `M01` | **PARCIAL** | Resuelto el control de metadata: `format_version` metadata ↔ manifiesto (`backup.py:562-563`), `documents[].id` obligatorio/único (`:566-575`) e igualdad bidireccional con `documents.id` del snapshot restaurado (`:538-549`), con regresiones dedicadas. **No** se reconcilia `system_settings.storage_path` del respaldo con la raíz efectiva → residual `R-M01`. |
| `M02` | **RESUELTO** | Detección previa y orden-independiente de conflicto archivo/directorio (`backup.py:380-390`) y normalización de `OSError`/`BadZipFile` de extracción a `422 RESTORE_INVALID_ZIP` (`:469-478`); regresión con `files/a` + `files/a/b`. |
| `M03` | **PARCIAL** | `_RESTORE_LOCK` de proceso (`backup.py:62`), adquisición **no bloqueante** con `409 RESTORE_BUSY` (`:777-789`) y liberación en `finally`; la prueba valida 409 y el reintento posterior. Sigue sin coordinar peticiones ya despachadas al threadpool ni existe prueba real de escritura concurrente → residual `R-M03`. |
| `M04` | **RESUELTO** | `os.link` con fallback `os.replace(temp, final)` atómico en el mismo directorio (`backup.py:272-283`); regresión fuerza `OSError` en `os.link` y verifica respaldo + restauración. |
| `L02` | **RESUELTO** | `_object_key_is_safe` (`backup.py:54-61,368-373`) aplicado a entradas (`:402-404`) y a `objects` del manifiesto (`:503`); regresión con 8 nombres (`CON`, `PRN`, `AUX`, `NUL`, `COM1`, `LPT9`, `file.`, `file `). |
| `L04` | **RESUELTO** | Snapshot del rollback en variable con `close()` en `finally` (`backup.py:679-684`). |
| `L06` | **RESUELTO** | Imports con `importlib.import_module` (`test_imp13_contracts.py:13`, `test_imp13_native_picker.py:16`); `ruff` en 0 con la config del proyecto y con la por defecto. |

### 7.4 Hallazgos residuales

#### `R-M01` — `MEDIUM` · El restore sigue sin reconciliar `system_settings.storage_path` del respaldo con la raíz efectiva

- **Activo:** acceso a los originales tras recuperar un respaldo anterior a un cambio de ruta de almacenamiento.
- **Escenario:** el admin migra la raíz (permitido tras copiar los objetos) y después restaura un respaldo previo a la migración. Los originales se escriben en la raíz **vigente** (`backup.py:695-702`), pero la BD restaurada conserva el `storage_path` **antiguo**; la aplicación pasa a resolver descargas contra la ruta antigua (posiblemente vacía o con objetos previos) hasta que se corrija.
- **Evidencia:** `backup.py:695-702` (destino actual), `:96` (el snapshot incluye `system_settings`) y ausencia de comparación en `:552-625` y `:656-744`; `metadata` solo se usa para `documents[].id`. Recuperación disponible: PATCH de la ruta a la raíz vigente (verifica los objetos en el destino, `routes.py:189-213`) o restore del preventivo.
- **Causa raíz:** el restore trata la configuración de almacenamiento como dato restaurado, pero los archivos se colocan en la raíz del adaptador del momento; no se comprueba la coincidencia ni se reescribe la fila.
- **Impacto:** biblioteca temporalmente inaccesible; sin pérdida (preventivo + corrección en un paso desde Configuración). **Probabilidad:** baja (requiere historial de migración + respaldo antiguo). **Confianza:** alta. **Cobertura:** `SUFFICIENT` estática.
- **Recomendación:** `REMEDIATE` en `P-05b`: comparar `metadata["system_settings"][0]["storage_path"]` con `str(storage.root)` y responder `422 RESTORE_STORAGE_MISMATCH` o reescribir la fila al root actual dentro del restore; prueba dedicada.

#### `R-M03` — `MEDIUM` · El lock serializa restauraciones, pero no coordina escrituras ya en vuelo

- **Activo:** integridad de una escritura concurrente durante la recuperación.
- **Escenario:** mientras el admin restaura, una petición ya despachada al threadpool (subida, edición, re-extracción) mantiene una conexión. El lock solo cubre restore/restore; `bind.dispose(close=True)` no cancela conexiones en uso y `os.replace` sustituye el archivo → la escritura en vuelo puede perderse silenciosamente o provocar un 409 en Windows.
- **Evidencia:** lock exclusivo de restore (`backup.py:62,777-789`), `dispose`/`replace` sin drenaje (`:685-686,694`); la prueba de `M03` solo adquiere el lock a mano (`test_imp13_backup_restore.py:560-583`), no hay escritura concurrente real.
- **Causa raíz:** alcance del lock limitado a la exclusión mutua entre restauraciones.
- **Impacto:** pérdida de una escritura concurrente (ventana corta, app local, admin-only) o reintento por 409; sin corrupción del respaldo. **Probabilidad:** baja. **Confianza:** media-alta. **Cobertura:** `LIMITED` (no ejecutado).
- **Recomendación:** `REMEDIATE` en `P-05b`: drenar/coordinar conexiones antes del swap (lock de escritura compartido o `409` si hay transacciones activas) y prueba con escritura concurrente.

#### `N01` — `LOW` · Un `409 RESTORE_BUSY` se presenta como fallo de integridad

- **Evidencia:** el nuevo código usa 409 (`backup.py:785`) y la UI mapea cualquier 409 a `settings.system.restore.error.integrity` (`SystemTab.tsx:109-110`; `dictionaries.ts:721,1460`). El mensaje "El respaldo no superó la verificación de integridad" es incorrecto para "restauración en curso"; también lo era para `RESTORE_APPLY_FAILED` (preexistente).
- **Impacto:** mensaje engañoso en un caso raro; la operación no toca estado y se puede reintentar. **Recomendación:** `REMEDIATE` en `P-05b`: mapear por `ApiError.code === "RESTORE_BUSY"` a una clave "Recuperación en curso; reintenta en unos segundos".

#### `N02` — `INFO` · Los archivos no registrados ya no se limpian en la raíz

- **Evidencia:** el barrido solo considera `Document.storage_rel_path` (`backup.py:703-713`). Es la decisión segura (no borrar datos ajenos); consecuencia: restos huérfanos no registrados permanecen y suman a la cuota. `DEFER`.

#### `N03` — `INFO` · Posible `.part` residual si falla el `unlink` tras un `os.link` correcto

- **Evidencia:** `backup.py:279-283` ignora el `OSError` del `unlink`; el `.part` no coincide con el patrón del listado y no se sirve. Impacto despreciable. `DEFER`.

#### `N04` — `INFO` · El lock es de proceso

- **Evidencia:** `threading.Lock` (`backup.py:62`). Con un único worker (configuración actual) serializa correctamente; con varios procesos no lo haría. `DEFER`.

#### Residuales del informe original que siguen abiertos tal cual

- `L01` (restore entre volúmenes → 409), `L03` (TOCTOU manifiesto→ZIP) y `L05` (restore bloqueante en el event loop): sin cambios; el addendum del Developer los excluye explícitamente del loop. `DEFER`/`REMEDIATE` en `P-05b`.
- `L07` (huecos de regresión): reducido; permanecen sin prueba la reconciliación de `storage_path` (`R-M01`), la escritura concurrente real (`R-M03`), la persistencia de no registrados (`N02`) y una comprobación explícita de que `-wal`/`-shm` no se mueven.
- `INFO` `I01`–`I08`: sin cambios respecto del informe original (frontend y documentación no se tocaron en este fix).

### 7.5 Regresiones, contrato y alcance

- **Sin regresiones de contrato:** rutas/esquemas intactos → 42 operaciones, 42 `operationId` únicos, `export-contracts --check` 0 drift. Los nuevos códigos (`RESTORE_METADATA_INVALID`, `RESTORE_METADATA_MISMATCH`, `RESTORE_BUSY`) viajan en `ErrorResponse.code` (string libre) y no alteran el esquema.
- **Compatibilidad de respaldos:** v1 conserva `format_version` 1 en metadata y manifiesto → sigue respondiendo `422 RESTORE_UNSUPPORTED`; los v2 generados por `create_local_backup` incluyen `documents[].id`, por lo que la nueva comparación es coherente consigo misma.
- **Sin cambios de validación que rompan entradas legítimas:** el chequeo de prefijos no marca `database/doclenz.db` ni `files/<key>`; `_object_key_is_safe` acepta las claves reales.
- **Higiene/estáticos:** `check-hygiene = 0 (P4 = 0)`; `ruff` 0 (backend y suites, ambas configuraciones); `mypy --strict` 0 (91 archivos); 0 dependencias nuevas; 0 Docker/LLM.
- **Alcance:** el único archivo de producto del commit es `backup.py`; no se editó `STATE.md`, `docs/sdd`, `docs/images` ni `temporary/`; 0 push.

### 7.6 Dictamen de la reauditoría

**`CA-03` CONFORME CON RESERVAS.** `H01` está resuelto por mecanismo y por regresión, con corroboración en vivo del Tester; `M02`, `M04`, `L02`, `L04` y `L06` cerrados; `M01` y `M03` quedan **parcialmente** resueltos (`MEDIUM` residuales `R-M01` y `R-M03`, recuperables/acotados y sin `G-10`). `CA-01`, `CA-02` y `CA-04`–`CA-07` siguen conformes sin cambios.

**Dictamen final del bloque:** **`READY_WITH_CONCERNS`** — **0 `CRITICAL` / 0 `HIGH` / 2 `MEDIUM` (`R-M01`, `R-M03`) / `LOW` (`N01`, más `L01`/`L03`/`L05` heredados) / `INFO` (`N02`, `N03`, `N04` e `I01`–`I08`)**. Se cumple el requisito de 0 C/H del paquete; los dos `MEDIUM` residuales y los `LOW` se proponen para `P-05b` sin aceptación de riesgo (`G-10` inexistente). La conformidad funcional final sigue siendo del Tester independiente y del Gate E2E.
