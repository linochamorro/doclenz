# Auditoría estática y de seguridad — `IMP12-T03` (`P-05-IMP12`: pulido Impeccable, picker nativo, export/edición en lote y retiro de puntuación)

- **Tarea:** `IMP12-T03` · **Bloque:** `P-05-IMP12` · **Riesgo:** `3` (auditoría estática y de seguridad)
- **Rol:** `Auditor` independiente, sesión hija separada. Solo lectura del producto, pruebas, contratos, evidencias y estado; únicamente se escribieron este reporte y sus dos evidencias.
- **Base auditada:** `HEAD 0501fb5` (`test(IMP12-T03): cover impeccable ui, native picker, bulk actions and score removal`), producto `6e709b9`, base `e1bfcd3`, sin `git push`.
- **Rango de diff:** `e1bfcd3..0501fb5` (136 archivos). `6e709b9..0501fb5` es solo `tests/e2e/` + reportes/evidencias.
- **Fecha:** `2026-12-05` · **P4 = 0** · 100 % datos sintéticos · Sin secretos · Sin `G-10`.
- **Dictamen:** **`READY_WITH_CONCERNS`** — **0 `CRITICAL` / 0 `HIGH` / 0 `MEDIUM`**; 3 `LOW` y 9 `INFO`.
- **Inventario:** 0 `CRITICAL` · 0 `HIGH` · 0 `MEDIUM` · 3 `LOW` · 9 `INFO` · **0 `RIESGO ACEPTADO`**.
- **Evidencias:** `IMP12-T03-auditor-static.txt` y `IMP12-T03-auditor-contrast.txt` (misma carpeta).

---

## 1. Alcance, método y cobertura

**Leído (solo lectura):** `AGENTS.md`, `STATE.md`, `.agents/roles/auditor.md`, el paquete `P-05-IMP12`, `IMP12-T01-developer.md`, `IMP12-T02-designer.md`, `IMP12-T03-e2e.md`; backend (`system/*`, `ingestion/{routes,folder_import,path_policy,schemas}.py`, `receipts/{routes,service,schemas,export}.py`, `core/{config,dependencies}.py`, `main.py`, modelos); frontend (`ImportFolderDialog`, `importWorkflow`, `ImportReviewView`, `LibraryView`, `SearchView`, `BulkEditDialog`, `DocumentView`, `ReceiptEditor`, `CitationLink`, `ResultCard`, `hooks/endpoints/types`, `dictionaries`, `styles.css`); pruebas IMP12 y ajustes legacy; evidencias E2E y capturas.

**Checks ejecutados por el Auditor (sin Gate, suites completas, servidores ni `pnpm build`):**

| Check | Resultado real |
|---|---|
| `check-hygiene.py` | **0 findings (P4 = 0)** |
| `export-contracts.py --check` | Contratos sincronizados y hashes válidos (**0 drift**) |
| `contract_integrity.py` | exit 0 (manifest/hashes consistentes) |
| `ruff check .` (backend) | `All checks passed!` |
| `mypy --strict app` | **0 issues, 91 archivos** |
| Contratos (cálculo propio) | 33 paths, 39 operaciones, **0 `operationId` duplicados**, 3 endpoints nuevos + parámetro `document_ids` documentados |
| Guardia | `test_contract_guard.py`: **4 tests (4/4)** |
| `git diff --check e1bfcd3..0501fb5` | 7 líneas con trailing whitespace + 5 “blank line at EOF” en reportes/evidencias (cosmético, `I07`) |
| Alcance | 0 archivos fuera de `backend/`, `frontend/`, `tests/`, `docs/`, `reports/`, `tools/`; 0 cambios en dependencias/Docker/`.env*`/`STATE.md`/`tasks.md`/`docs/images` |
| E2E (JSON del arnés) | 76/76 PASSED, **0 `pageerror`**, **0 HTTP 5xx**, teardown 0 listeners |

**Cobertura y límites:**

- **Git:** se auditó `HEAD 0501fb5` y el diff completo desde `e1bfcd3`; no se ejecutó Gate ni servidores. La regresión funcional corresponde al Tester (en paralelo).
- **Dependencias:** el diff no añade ni cambia `pyproject.toml`, `uv.lock`, `package.json` ni `pnpm-lock.yaml`; no se repitieron `uv/pnpm audit` (vigente de `P-05-IMP11`: 0 salvo el `LOW minimatch` dev ya diferido a `P-05b`).
- **Picker nativo real:** no se abrió el diálogo Tk real (headless); la cobertura de ejecución es el contrato de degradación (`supported:false`) y el fallback. Cobertura del diálogo real: `LIMITED` (`I02`).
- **Cobertura estática del resto:** `SUFFICIENT` (auth/CSRF, RBAC, path policy, export, contratos, schema y capturas).

---

## 2. Veredicto por criterio

### `CA-02` — Selector nativo de carpeta sin popup y fallback seguro · **CONFORME**

- **Auth + CSRF:** `pick_folder` exige `current_user` y `require_cookie_write_origin` (`backend/app/modules/system/routes.py:41-51`); además el middleware global bloquea escrituras API con cookie sin `Origin` permitido (`backend/app/main.py:67-85`) y `SameSite=Lax` en la cookie (`backend/app/modules/auth/routes.py:78,121`).
- **Solo local:** `_is_local_request` exige host loopback en la conexión (`routes.py:25-32,50-51`); cualquier cliente remoto o headless recibe `{supported:false,cancelled:false,folder_path:null}` sin 500 (`routes.py:50-61`). Con `DOCLENZ_DISABLE_NATIVE_PICKER=1` (prefijo `DOCLENZ_`, `core/config.py:10-16,36`) degrada igual (E2E `S72` y `test_imp12_pick_folder_api.py:40-69`).
- **Sin fuga de internals:** `native_picker.py:46-72` captura cualquier excepción y la sustituye por `NativePickerError` de mensaje fijo; la ruta no registra ni devuelve `str(exc)`/stack trace y una excepción se traduce a `supported:false` (`routes.py:52-56`; prueba `test_imp12_pick_folder_api.py:109-132`). El `folder_path` va en el cuerpo JSON (contrato), nunca en la URL/access log.
- **Hilo:** `await run_in_threadpool(run_native_folder_picker)` (`routes.py:53`) y `root.withdraw()`/`root.destroy()` en `finally` (`native_picker.py:55-72`): no bloquea el event loop.
- **Preview seguro:** `POST /api/v1/documents/import-folder/preview` exige cookie+CSRF (`ingestion/routes.py:506-530`), body `extra="forbid"` con `MAX_FOLDER_PATH_LENGTH` (`ingestion/schemas.py:218-224`), reutiliza `resolve_import_root`/`FolderPathPolicy` (rechaza UNC/ADS/protegidas/reparse points/allowlist; `path_policy.py:89-125`) y `enumerate_candidates`/`BatchBudget` (200 archivos · 50 MB · 512 MB · 5 niveles; `folder_import.py:158-236`). Devuelve **solo** `folder_name`, conteos, basenames saneados y códigos estables (`folder_import.py:438-481`); no lee contenido ni devuelve rutas (prueba `test_imp12_folder_preview_api.py:40-61,151-168`).
- **UI:** la ruta nativa vive solo en `nativePathRef` y no se pinta (`ImportFolderDialog.tsx:169-170,263-270`); el preview muestra nombre/conteos traducidos (`:412-439`); el fallback es de un solo gesto y también ante error/excepción (`:250-293`); cancelar no cambia nada (`:272-274`). El nombre de carpeta y los issues se sanean en cliente (`importFolder.ts:100-107`) y los errores se mapean por código estable (`importFolder.ts:94-97`). Las pruebas exigen que la ruta no aparezca en `body.textContent` (`imp12-t02-paseb-picker.test.tsx:98,194`) y E2E `S72` verifica DOM sin rutas de unidad ni UNC.

### `CA-05` — Edición masiva en lote · **CONFORME**

- **Contrato estricto:** `BulkUpdateRequest` y `BulkUpdateFields` con `extra="forbid"`; `document_ids` 1..200; exactamente 9 campos (`issuer_ruc`, `issuer_name`, `issuer_address`, `payment_method`, `currency`, `customer_doc_type`, `customer_doc_number`, `customer_name`, `customer_address`) y al menos uno presente (`receipts/schemas.py:102-130`). `total_amount`, `items`, `series`, `correlative`, `receipt_type` y fechas quedan fuera del esquema (prueba `test_imp12_bulk_update.py:231-258`).
- **Solo campos enviados:** `model_dump(exclude_unset=True)` y `setattr` únicamente de esos campos (`receipts/service.py:494,513-517`); el test confirma que montos, ítems, serie, correlativo y tipo no cambian (`test_imp12_bulk_update.py:141-153`).
- **RBAC y reporte:** `admin` actualiza cualquiera; `user` solo `uploaded_by == user.id`; ajenos → `forbidden_ids`, inexistentes/sin `Receipt` → `not_found_ids`, ambos en orden de entrada y sin duplicados (`service.py:500-511`; test `:161-188`).
- **Atomicidad:** un único `session.commit()` al final y `rollback` + `500 BULK_UPDATE_FAILED` ante cualquier error (`service.py:534-539`; test `:260-279`).
- **Flags y reindexado:** `is_manually_edited=True`, `updated_by`, `updated_at` (`service.py:515-517`); reconstruye `ReceiptData`, recalcula warnings, sincroniza `Document.title`, actualiza el chunk resumen y re-vectoriza con `adapter_for_request` (`service.py:519-533`; test detecta el nuevo texto en el adaptador de embeddings `:155-158`).
- **Anti-N+1:** `selectinload(Document.receipt).selectinload(Receipt.items)` y precarga única de chunks resumen (`service.py:468-493`); test constante 6 SELECT con 1 y 4 documentos (`test_imp12_bulk_update.py:282-288`).
- **CSRF + auth:** `require_cookie_write_origin` (`receipts/routes.py:136-155`) y pruebas `test_imp12_bulk_update.py:191-228`.
- **UI:** `BulkEditDialog` con 9 checkboxes/enum de `customer_doc_type`, precarga del primer comprobante, aviso RBAC, envío solo de campos marcados, confirmación con tres conteos, foco atrapado/Escape (`BulkEditDialog.tsx:39-50,87-137,168-257`) y refresco de la consulta activa (`hooks.ts:113-122`; `SearchView.tsx:224-243`). E2E `S74` verifica admin (2/2) y `user` (1 actualizado, 1 ajeno intacto).

### `CA-04` — Exportar seleccionados a Excel · **CONFORME**

- `document_ids` acepta parámetro repetido y/o separado por comas, normaliza, deduplica preservando el orden de entrada, tope 200 (`422 TOO_MANY_DOCUMENT_IDS`) y vacío (`422 INVALID_DOCUMENT_IDS`) (`receipts/export.py:35-56`; `routes.py:110-112`).
- La consulta conserva `JOIN receipts`, `review_status == "confirmed"`, todos los filtros existentes y orden determinista (`export.py:168-212`); ids desconocidos o borradores se ignoran (test `test_imp12_export_document_ids.py:135-143`) y sin coincidencias devuelve libro válido de 2 hojas (`:159-167`).
- Formula Injection neutralizada en todos los textos de ambas hojas (`export.py:24,129-138,276-330`); 2 hojas `Comprobantes`/`Ítems`; `Fecha de carga` en hora local vía `astimezone` sobre UTC (`export.py:245-259`).
- Frontend: parámetro repetido y omitido si está vacío (`endpoints.ts:115-131`), selector solo con comprobantes confirmados en Búsqueda (`SearchView.tsx:192-209`) y filas marcadas en Biblioteca (`LibraryView.tsx:167-181`). E2E `S73` valida exactamente 2 filas por descarga real en ambas vistas.

### `CA-01` — Pulido visual Impeccable · **CONFORME** (con `I01`)

- Tokens con propósito (`styles.css:10-21,48-55`); controles con borde `#64748B` (**4.76:1** claro / **3.59:1** oscuro), hover/foco/acento por encima de 3:1, foco `:focus-visible` con `outline: 2px` y borde del anillo (`styles.css:557-563,590-636,3336-3340`); cálculo independiente en `IMP12-T03-auditor-contrast.txt`.
- «Límites del lote» tintado, borde completo y acento lateral 4px (`ImportFolderDialog.tsx:355-362`; `styles.css:1788-1815`), con texto ≥ 6.92:1.
- Superficies/hierarquía: paneles y tablas con borde reforzado y elevación plana, cabeceras 12px mayúsculas, hover de fila con tinte (`styles.css:480-490,696-726`); **0 gradientes** (grep + prueba determinista + E2E).
- Capturas reales: Claro/Oscuro, 1440×900 y 360×800; 18 capturas Pase A + 8 Pase B con `scrollWidth <= innerWidth`; E2E `S71` mide 18 muestras por combinación (mínimos 4.76:1 claro / 3.59:1 oscuro) y 0 overflow en Biblioteca, diálogo, revisión, visor y búsqueda. La dirección Navy, tipografía Lexend/Source Sans 3, layout y navegación no cambian.
- Observación `I01`: el contorno de paneles/bloques usa `--color-border-strong` (2.56:1 claro / 2.29:1 oscuro). Es decorativo, no un control; el bloque se distingue por tinte, acento y sombra. No incumple CA-01, pero si se exige 3:1 estricto para contornos basta subir el token.

### `CA-03` — «Revisar», aceptar todo el lote y regreso visible · **CONFORME**

- «Ver completo» → «Revisar»/«Review» (ES/EN) y ausencia de la etiqueta antigua en producto e i18n; el `aria-label` por fila añade el archivo (`ImportReviewView.tsx:418`, `dictionaries.ts:418`; prueba `imp12-t02-pase-a.test.tsx:264-289`).
- Dos acciones «Aceptar y guardar todo el lote» (`import-accept-all-top` / `-bottom`) generadas por el **mismo** `renderAcceptAll` con el **mismo** `acceptAllDisabled` y `handleSaveBatch` (`ImportReviewView.tsx:848-869,964,1161`); un único aviso `import-save-blocked` cuando hay duplicados sin decisión (`:1146-1153`). Pruebas 3–5 y E2E `S39/S42/S58/S65` demuestran ambos botones con mismo estado, bloqueo compartido y confirmación real del mismo lote.
- «← Volver a Biblioteca» remarcado arriba y abajo con `.button-back` (`ImportReviewView.tsx:872-884,965,1162`; `styles.css:608-621`); en el visor, cabecera y pie siempre ofrecen `← Volver a Biblioteca` o `← Volver a Revisión de lote` (`DocumentView.tsx:551-558,773-779`; `ReceiptEditor.tsx:827-845,859-872`), conservando el diálogo de cambios sin guardar.

### `CA-06` — Sin «Puntuación» manteniendo `score` · **CONFORME**

- `CitationLink` ya no acepta `score` ni pinta `Puntuación:`/`Score:` (`CitationLink.tsx:14-45`); `ResultCard` no lo pasa (`ResultCard.tsx:90`). `SearchResult.score` permanece en el DTO (`backend/app/modules/search/schemas.py:66`) y en Evals (módulo sin cambios). E2E `S75` exige 0 ocurrencias en tarjetas y `score` numérico en la API real.

---

## 3. Hallazgos

### `L01` — `LOW` · La edición masiva puede vaciar campos marcados con valor vacío

- **Activo:** integridad de datos de comprobantes (cabecera: dirección/forma de pago/dirección y nombre del cliente, RUC, etc.).
- **Escenario:** en `/search`, seleccionar comprobantes, abrir «Editar en lote» y marcar un campo cuyo valor de referencia está vacío (los tres campos que no viajan en `SearchReceipt` —`issuer_address`, `payment_method`, `customer_address`— siempre lo están; cualquier campo nulo del primer comprobante también). El input visible está vacío; al pulsar «Aplicar a seleccionados» se envía `""` y se **borra** ese campo en todos los seleccionados (hasta 200).
- **Evidencia:** `frontend/src/features/search/components/BulkEditDialog.tsx:73-85` (valores iniciales vacíos), `:121-137` (`trim()` y envío sin bloquear vacíos), `:204-215` (inputs de texto); `backend/app/modules/receipts/schemas.py:107-115` (acepta `""`); `backend/app/modules/receipts/service.py:513-517` (aplica tal cual, sin historial/undo).
- **Causa raíz:** el contrato acepta cadenas vacías como «limpiar el campo» y la UI no distingue «aplicar valor» de «vaciar» ni advierte; un checkbox marcado con input vacío es un gesto plausible.
- **Impacto:** pérdida de datos de contacto en lote sin confirmación específica ni deshacer. **Probabilidad:** baja-media (requiere marcar un campo vacío). **Confianza:** alta (código + contrato). **Cobertura:** estática `SUFFICIENT`; no hay prueba E2E de este gesto.
- **Recomendación:** `REMEDIATE` en `P-05b` — bloquear el envío de campos vacíos (o exigir confirmación explícita «se vaciará en N comprobantes»), o deshabilitar «Aplicar» cuando algún campo marcado está vacío.

### `L02` — `LOW` · `currency` sin validación de enum ni nulabilidad en `bulk-update`

- **Activo:** integridad de la cabecera y de los agregados por moneda (Inicio/Excel).
- **Escenario:** `POST receipts/bulk-update` con `fields.currency = null` → `setattr(receipt, "currency", None)` sobre columna `NOT NULL` → `IntegrityError` → rollback total y `500 BULK_UPDATE_FAILED`; con `currency = ""` o un valor arbitrario ≤ 8 caracteres → se persiste moneda vacía/inválida en hasta 200 comprobantes y el resumen agrupa por `""`.
- **Evidencia:** `backend/app/modules/receipts/schemas.py:111` (`currency: str | None`); `backend/app/adapters/db/models.py:198-200` (`nullable=False`, default `PEN`); `backend/app/modules/receipts/service.py:513-539`. El editor usa el mismo tipo permisivo (`schemas.py:81`), por lo que es una brecha preexistente ampliada por el lote.
- **Causa raíz:** se reutilizó `str` libre en lugar del `Literal["PEN","USD","EUR"]` ya definido (`schemas.py:13`).
- **Impacto:** fallo 500 controlado (sin corrupción, rollback) o dato inconsistente en métricas/export. **Probabilidad:** baja vía UI (el campo se precarga con `PEN`); media vía API. **Confianza:** alta. **Cobertura:** `SUFFICIENT` (esquema + modelo).
- **Recomendación:** `REMEDIATE` en `P-05b` — tipar `currency: Currency | None` (no nulo) y rechazar cadena vacía con `422`; opcionalmente alinear también el PATCH.

### `L03` — `LOW` · Segundo «Aplicar» tras el éxito envía `document_ids` vacío y pinta un error sobre la confirmación

- **Activo:** usabilidad/estado del modal de edición masiva (no seguridad).
- **Escenario:** tras un `bulk-update` exitoso, la vista limpia la selección (`clearSelection`) pero el diálogo sigue abierto con el resultado y «Aplicar a seleccionados» habilitado mientras haya campos marcados; un segundo clic envía `document_ids: []` → `422` y muestra `bulk-error` junto al resultado correcto.
- **Evidencia:** `frontend/src/features/search/SearchView.tsx:224-243` (limpia selección, no cierra), `:427-437` (modal permanece); `BulkEditDialog.tsx:238-247` (solo deshabilita por `busy` o sin campos); contrato exige 1..200 ids (`receipts/schemas.py:129`).
- **Causa raíz:** el modal no se cierra/inhabilita al confirmar y el handler usa el estado de selección ya vacío en lugar del contexto fijado al abrir.
- **Impacto:** mensaje de error confuso que puede hacer creer que la operación falló. **Probabilidad:** baja. **Confianza:** alta. **Cobertura:** estática `SUFFICIENT`.
- **Recomendación:** `REMEDIATE` en `P-05b` — cerrar el modal al confirmar o deshabilitar «Aplicar» cuando `result != null`.

### `INFO`

- **`I01` · Bordes de contenedor bajo 3:1 (decorativos).** `--color-border-strong` = 2.56:1 claro / 2.29:1 oscuro (`styles.css:15,49`); se usa en paneles, diálogos y contorno de `.import-limits` (`styles.css:480,1691,1788-1815`). No es control interactivo y el bloque se distingue por tinte + acento 4px; el texto cumple. Si se desea 3:1 estricto en contornos, subir el token. `DEFER`.
- **`I02` · Diálogo nativo real no ejercitado.** La apertura Tk real en Windows solo está cubierta por código (`native_picker.py:46-72`), un `tkinter` falso en unit y la degradación `supported:false` en E2E `S72`; el `run_in_threadpool` no se observa en vivo. Cobertura `LIMITED`; validación manual pendiente (ya prevista para Lino). Sin evidencia de defecto. `DEFER` (validación manual).
- **`I03` · Inicio a 360×800 no medido en este bloque.** El probe del Designer captura Inicio y Búsqueda solo a 1440; E2E `S71` mide 360 en Biblioteca/diálogo/revisión/visor/búsqueda, y el móvil de Inicio se cubrió a 390 en `S53`. Añadir Inicio a 360 al probe o validarlo a mano. `DEFER`.
- **`I04` · Flag de entorno sin documentar en `.env.example`.** `DOCLENZ_DISABLE_NATIVE_PICKER` (`core/config.py:36`) solo aparece en el paquete y reportes; tampoco figura `DOCLENZ_IMPORT_ALLOWED_ROOTS` (preexistente). Añadir ambos como opcionales comentados. `DEFER`.
- **`I05` · Confianza loopback y proxy local.** `request.client.host` (`system/routes.py:30-32`) vería `127.0.0.1` si un proxy local delante de Uvicorn recibiera clientes remotos; mitigado por cookie + `Origin` permitido y por exigir el secreto Bearer si se omite `Origin`. Diseño local-first; sin acción obligatoria. `DEFER`.
- **`I06` · Claves i18n sin consumidor.** `search.score` (ES/EN) y `viewer.backToLibrary` siguen definidas sin uso (`dictionaries.ts:491,586,1202,1295`); documentado por el Designer. Limpiar o reutilizar en `P-05b`. `DEFER`.
- **`I07` · Ruido cosmético en `git diff --check`.** 7 líneas con trailing whitespace en `IMP12-T01-developer.md` y “blank line at EOF” en 5 evidencias `.txt`. No afecta producto ni higiene (0). `DEFER`.
- **`I08` · Preview enumera basenames bajo la allowlist.** Cualquier usuario autenticado puede obtener nombres/conteos de una carpeta dentro de la allowlist (por defecto el home del proceso). Es el comportamiento preexistente de `import-folder` y el equipo es de confianza; el preview solo lo hace más barato. Recomendación: fijar `DOCLENZ_IMPORT_ALLOWED_ROOTS` a la carpeta de documentos (mínimo privilegio). `DEFER`.
- **`I09` · Descripciones legacy de pruebas.** Algunos `it(...)`/comentarios de `imp4/imp5/imp7` siguen nombrando «Guardar lote»/«Ver completo» aunque sus aserciones ya usan las etiquetas nuevas. Cosmético. `DEFER`.

---

## 4. Seguridad general, alcance y contratos

- **Sin datos reales, secretos ni rutas de host:** `check-hygiene = 0 (P4 = 0)` sobre árbol e índice; reportes y evidencias usan `<PROJECT_ROOT>`/rutas relativas; capturas y fixtures son sintéticos.
- **Sin XSS nuevo:** no se introduce `dangerouslySetInnerHTML`/`innerHTML`/`eval`; nombres de carpeta/archivo pasan por `_safe_name` en backend y `safeDisplayName` en cliente y se renderizan como texto (React escapa).
- **Sin dependencias nuevas ni Docker/LLM:** 0 cambios en manifiestos/lockfiles; `G-5`/`G-7` intactos; el picker usa solo `tkinter` estándar.
- **Contratos:** 39 operaciones con `operationId` únicos; `openapi-v1.json`, `schema.ts` y `contracts-manifest.json` regenerados y `--check` sin drift; guardia 4/4. `BulkUpdateFields` expone solo las 9 propiedades con `additionalProperties:false`; `PickFolderResponse`/`FolderPreviewResponse` no incluyen ruta del servidor.
- **Diff acotado:** producto solo en `backend/` y `frontend/` (más `schema.ts` generado); pruebas en `tests/`; documentación en `docs/architecture` y el paquete; 0 cambios en `STATE.md`, `docs/sdd/tasks.md`, `docs/images/` ni `temporary/`; `.pi/` local sin versionar y fuera de alcance.
- **E2E honesto (revisión del arnés):** sin `page.route`/`context.route`, sin `force=True`, sin `continue-on-failure`; `S71` mide estilos computados reales; `S72` valida el fallback con `DOCLENZ_DISABLE_NATIVE_PICKER=1`; `S73` abre el XLSX real con openpyxl; `S74` comprueba RBAC admin/user; `S75` exige ausencia de puntuación y `score` en la API. 0 `pageerror`, 0 HTTP 5xx.

---

## 5. Evidencias y P4

- `reports/audits/IMP12/IMP12-T03-auditor-static.txt` — HEAD/diff, checks reales, alcance, contratos, conteos de pruebas y E2E.
- `reports/audits/IMP12/IMP12-T03-auditor-contrast.txt` — cálculo WCAG independiente de tokens y pares de control.
- **P4 = 0** en ambos archivos y en este reporte (0 rutas absolutas del host, 0 secretos, 0 datos reales).
- No se editó producto, pruebas, contratos, `STATE.md`, `docs/sdd` ni `docs/images`; no se hizo commit ni `push`; no se usó `temporary/` ni `%TEMP%`; no se marcó `RIESGO ACEPTADO` (no hay `G-10`).

---

## 6. Dictamen

**`READY_WITH_CONCERNS`** — `CA-01`..`CA-06` conformes por análisis estático y evidencias disponibles; **0 `CRITICAL` / 0 `HIGH` / 0 `MEDIUM`**. Los tres `LOW` (`L01` vaciado accidental en lote, `L02` `currency` sin enum, `L03` segundo «Aplicar») y los nueve `INFO` no bloquean el cierre de `P-05-IMP12` ni la validación de Lino; se recomiendan para `P-05b` sin necesidad de `G-10`. La conformidad funcional final sigue siendo del Tester independiente y el Gate E2E.
