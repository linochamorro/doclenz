# Auditoría estática de cierre — `IMP6-T03` (import-batch, búsqueda estructurada, filtros y exportación Excel)

- **Tarea:** `IMP6-T03` · **Bloque:** `P-05-IMP6` · **Riesgo:** `3` (Auditor estático obligatorio)
- **Rol:** `Auditor` independiente (solo lectura; no se editó producto, tests, contratos ni reportes existentes)
- **Base auditada:** `HEAD 53e9907` (`feat(IMP6-T02): designer UI for viewer return, native folder import, structured search, filters and Excel export`)
- **Rango de diff:** `a9946a5..HEAD` (`ea1ffa2` IMP6-T01 backend · `b6bd47a` IMP6-T02 API/tipos · `53e9907` IMP6-T02 UI)
- **Fecha:** `2026-12-01` · **P4 = 0** · 100 % datos sintéticos · Sin secretos · Sin `git push`
- **Dictamen:** **`READY_WITH_CONCERNS`** — 0 `CRITICAL` / 0 `HIGH`; **1 `MEDIUM`** funcional y 6 `LOW` que no bloquean el Gate E2E del Tester pero conviene resolver antes de la validación de Lino.
- **Inventario:** 0 `CRITICAL` · 0 `HIGH` · 1 `MEDIUM` · 6 `LOW` · 6 `INFO` · **0 `RIESGO ACEPTADO`** (no existe `G-10`).

---

## 1. Alcance y método

**Leído (solo lectura):**

- Gobernanza: `AGENTS.md`, `STATE.md`, `.agents/roles/auditor.md`, `.agents/skills/security-audit/SKILL.md`, `.agents/skills/impeccable/SKILL.md`.
- Encargo: `docs/sdd/packages/P-05-IMP6-ux-search-folder-export.md`, `reports/implementation/IMP6/IMP6-T01-developer.md`, `IMP6-T02-developer.md`, `IMP6-T02-designer.md` y el diff completo `a9946a5..HEAD`.
- Backend: `modules/ingestion/{routes,folder_import,multipart,schemas,validation}.py`, `modules/receipts/{routes,export,service,schemas}.py`, `modules/search/{routes,service,schemas,structured,embedding_index}.py`, `domain/search.py`, `core/{dependencies,config}.py`, `main.py`, `adapters/db/{models,engine}.py`, `pyproject.toml`, `uv.lock`.
- Frontend: `features/viewer/{DocumentView,ReceiptEditor}.tsx`, `features/library/{LibraryView,importFolder}.ts(x)`, `features/library/components/ImportFolderDialog.tsx`, `features/search/{SearchView}.tsx`, `features/search/components/{SearchFilters,ResultCard,SafeHighlight}.tsx`, `shared/api/{client,endpoints,hooks,v1-planned-types,schema}.ts`, `shared/i18n/dictionaries.ts`, `styles.css`.
- Pruebas y tooling: `tests/integration/ingestion/{test_import_batch_api,test_export_xlsx,test_embeddings_ingestion}.py`, `tests/integration/search/{test_structured_search,test_search_api,test_search_citation_consistency,conftest}.py`, `tests/unit/{test_imp6_contracts,test_contract_guard}.py`, `tests/frontend/imp6-t02-{api,ui}.test.tsx`, `tools/scripts/{export-contracts,check-hygiene,contract_integrity}.py`.

**Método:**

1. Lectura íntegra de cada flujo nuevo y anclaje de todo hallazgo a `archivo:línea`.
2. Enumeración de la superficie de escritura/lectura: multipart, staging, cuota, persistencia, `JOIN receipts`, orden SQL, cabeceras HTTP, celdas de texto y campos de búsqueda.
3. Verificación de contratos sin regenerar: `export-contracts.py --check` = `0`, hashes del manifiesto y unicidad de `operationId` recalculada sobre `docs/architecture/openapi-v1.json`.
4. `check-hygiene.py` = `0 findings (P4=0)` ejecutado sobre el árbol actual (incluye este reporte al escribirse).
5. Aplicación de `security-audit` (superficie de sesión/CSRF, autorización, ingesta de archivos, datos sensibles) e `impeccable` modo `audit` (a11y, theming, responsive, i18n) con evidencia determinista estática; `engine-probe` no disponible → autoauditoría manual, sin instalar nada.
6. No se emite dictamen funcional `PASSED`/`NO-PASSED` y no se implementó ninguna corrección.

**Cobertura Git:** árbol de producto en `HEAD 53e9907`. No se recorrió historial ni refs remotas; `git remote -v` está vacío, por lo que `G-12` no puede haberse violado.

**No ejecutado (por contrato de la tarea):** Playwright, Uvicorn, Vite, base de datos real, suite de pruebas, dependencias nuevas, Docker, LLM reales, `%TEMP%`, borrado de `temporary/`, `git push`.

---

## 2. Veredicto

Los cinco criterios están implementados de forma coherente con el paquete y la superficie de seguridad de `import-batch` y del libro `.xlsx` es **sólida**:

- El lote multipart está confinado al `.incoming` del almacenamiento, con límites efectivos (200 archivos / 50 MB por archivo / 512 MB por petición), validación por *magic bytes*, `as_draft` forzado en servidor, nombres saneados a `basename`, errores por archivo sin rutas y limpieza garantizada en `finally`.
- La exportación respeta `JOIN receipts` + `confirmed`, orden determinista, dos hojas con las columnas exactas del paquete, `freeze_panes`, autofiltro, formatos numéricos y **neutraliza Formula Injection en las 14 columnas de texto de cabecera y en las 5 de ítems** (la única celda de texto no derivada de BD son las cabeceras, que son constantes estáticas).
- La búsqueda estructurada devuelve solo datos de `receipts`/`receipt_items`, regenera y re-vectoriza el resumen en `PATCH`, conserva citas en chunks OCR reales y valida montos/fechas con `422`.

No hay hallazgos `CRITICAL`/`HIGH`, por lo que el criterio de salida del paquete («Auditor: `READY` sin hallazgos `CRÍTICA`/`ALTA`») se cumple. El veredicto formal es **`READY_WITH_CONCERNS`** por un defecto funcional `MEDIUM` real: **una consulta vacía sin filtros devuelve toda la biblioteca** (y la página `/search` pinta resultados al cargar), en contra de `CA-04` («si hay al menos un filtro activo») y del diferido `U03`.

---

## 3. Hallazgos

> Severidad del proyecto: `CRITICAL`/`HIGH`/`MEDIUM`/`LOW`/`INFO`. Evidencia: `CORROBORATED` = el código prueba el hecho sin ejecución; `INDICATIVE` = requiere confirmación en vivo (Tester). Ningún hallazgo se declara aceptado.

| ID | Sev. | Título | Evidencia | Recomendación |
|---|---|---|---|---|
| `IMP6-T03-A01` | `MEDIUM` | Consulta vacía sin filtros devuelve toda la biblioteca y `/search` pinta resultados al cargar | `CORROBORATED` | `REMEDIATE` |
| `IMP6-T03-A02` | `LOW` | La validación «selección vacía» del selector nativo es inalcanzable | `CORROBORATED` | `REMEDIATE` |
| `IMP6-T03-A03` | `LOW` | La tarjeta estructurada descarta el `snippet` limpio del backend y no señala la coincidencia OCR | `CORROBORATED` | `REMEDIATE` |
| `IMP6-T03-A04` | `LOW` | Exportación en `/search`: se habilita con frase pero la frase no viaja; una búsqueda solo por texto no puede exportar | `CORROBORATED` | `REMEDIATE` |
| `IMP6-T03-A05` | `LOW` | Un archivo > 50 MB aborta todo el lote (413) y deja inalcanzable la rama por archivo | `CORROBORATED` | `REMEDIATE` |
| `IMP6-T03-A06` | `LOW` | Regla de profundidad triplicada en cliente y cupo 200/50/512 solo en el diálogo | `CORROBORATED` | `REMEDIATE` |
| `IMP6-T03-A07` | `LOW` | Extracto OCR del `snippet` se posiciona sobre texto normalizado (desplazamiento por tildes) | `CORROBORATED` | `REMEDIATE` |
| `IMP6-T03-I01` | `INFO` | `openpyxl` sin cota superior, a diferencia del resto de dependencias | `CORROBORATED` | `DEFER` |
| `IMP6-T03-I02` | `INFO` | `import-batch` no declara `requestBody` multipart en OpenAPI (mismo patrón que `POST /api/v1/documents`) | `CORROBORATED` | `DEFER` |
| `IMP6-T03-I03` | `INFO` | Evidencias RED contienen trazas del intérprete con marcador `<HOME>` | `CORROBORATED` | `DEFER` |
| `IMP6-T03-I04` | `INFO` | La exportación no envía `Cache-Control: no-store` | `CORROBORATED` | `DEFER` |
| `IMP6-T03-I05` | `INFO` | `matched_items` no tiene tope por resultado | `CORROBORATED` | `DEFER` |
| `IMP6-T03-I06` | `INFO` | El apóstrofo de neutralización queda visible en la celda exportada | `CORROBORATED` | `DEFER` |

### 3.1 `IMP6-T03-A01` — Consulta vacía sin filtros devuelve toda la biblioteca · **MEDIUM**

- **Activo/escenario:** búsqueda (`POST /api/v1/search`) y página `/search` con el formulario vacío (carga inicial o «Buscar» sin texto ni filtros).
- **Evidencia:**
  - `backend/app/modules/search/service.py:234-246` — `_filters_active()` considera activo **cualquier** filtro no nulo, incluido `review_status`.
  - `backend/app/modules/search/routes.py:43` — la ruta **siempre** pasa `review_status="confirmed"`; el guard de `service.py:258` nunca es falso.
  - `backend/app/modules/search/service.py:475-480` — cuando `fts_match_expression()` no produce expresión (consulta vacía o sin tokens), el camino léxico/híbrido llama a `_filter_only_candidates()`, que con `review_status` activo devuelve **todos** los comprobantes confirmados paginados.
  - `frontend/src/features/search/SearchView.tsx:87` — `useSearch(activeRequest)` se ejecuta sin `enabled`; `hooks.ts:612-619` no condiciona la consulta. Con `submitted = null` la petición inicial va con `query: ""` y sin filtros.
  - `frontend/src/features/search/SearchView.tsx:125-129` y `components/SearchFilters.tsx:257` — «Buscar» solo se deshabilita por errores de validación, nunca por formulario vacío.
  - `frontend/src/shared/i18n/dictionaries.ts:468` y `:1057` — existe la clave `search.validation.required` («Escribe un texto o activa al menos un filtro») que **nadie usa**.
  - `docs/architecture/04-api-and-component-contract.md:106` — `U03` sigue declarado diferido («bloquea la consulta vacía con aviso explícito»).
  - En modo `semantic` puro no se llama a `_filter_only_candidates` (`service.py:465-486`), por lo que la misma consulta vacía devuelve `[]`: comportamiento **inconsistente por modo**.
- **Reproducción segura (estática):** `POST /api/v1/search` con `{"query": "", "page_size": 20}` y cookie de sesión devuelve la primera página de comprobantes confirmados en vez de `items: []`; la UI lo pinta en `.result-list` al abrir `/search`.
- **Impacto:** regresión funcional y de expectativa: la pantalla de búsqueda muestra toda la biblioteca sin búsqueda, contradice `CA-04` y el diferido `U03`, y confunde el conteo «1–20 de N». No hay escalada de privilegios (el mismo usuario ya lista esos comprobantes en `/library`).
- **Probabilidad:** alta (ocurre en cada carga de `/search`). **Confianza:** alta (`CORROBORATED`). **Cobertura:** suficiente (estático).
- **Recomendación `REMEDIATE`:** (1) excluir `review_status` de `_filters_active()` (o evaluar solo filtros de usuario); y (2) en frontend, no disparar la búsqueda sin texto ni filtros (`enabled: submitted !== null && (query.trim() !== "" || hasActiveFilters(filters))`) mostrando `search.validation.required`; mantener la búsqueda con filtros activos que exige `CA-04`.
- **Prueba exigida (Tester/Developer):** `POST /api/v1/search` con consulta vacía y sin filtros → `items: []`, `total: 0` en `lexical`, `hybrid` y `semantic`; con único filtro de monto/tipo/fecha → resultados; `/search` recién abierta no muestra tarjetas; «Buscar» vacío muestra el aviso y no emite petición.

### 3.2 `IMP6-T03-A02` — Validación «selección vacía» inalcanzable · **LOW**

- **Activo/escenario:** `CA-02`, selector nativo de carpeta; el usuario cancela el explorador o elige una carpeta sin archivos.
- **Evidencia:** `frontend/src/features/library/components/ImportFolderDialog.tsx:103-106` — `applySelection()` asigna `selection = null` cuando `files.length === 0`, de modo que el bloque que renderiza `selection.errorKey` (`:180-209`) no se monta. `frontend/src/features/library/importFolder.ts:178-180` define `library.importFolder.selection.empty`, que queda **sin uso**. Las pruebas `tests/frontend/imp6-t02-ui.test.tsx:481-497` cubren «no es carpeta» y «sin soportados», no la selección vacía.
- **Impacto:** `CA-02` pide «notificar con mensajes claros» si la selección está vacía; hoy no hay feedback (el usuario vuelve al diálogo sin explicación). Cosmético, no rompe el flujo.
- **Probabilidad:** media. **Confianza:** alta (`CORROBORATED`). **Cobertura:** suficiente.
- **Recomendación `REMEDIATE`:** conservar `selection` con `summarizeFolderSelection([], recursive)` (o marcar un estado `emptySelection`) para mostrar la clave existente; añadir prueba de selección vacía.
- **Prueba exigida:** disparar `change` con `files = []` → mensaje «No se seleccionó ninguna carpeta.» y «Importar» deshabilitado.

### 3.3 `IMP6-T03-A03` — La tarjeta estructurada descarta el `snippet` limpio · **LOW**

- **Activo/escenario:** `CA-03`, resultado cuya coincidencia proviene del texto OCR (no de un campo de `receipts` ni de un ítem).
- **Evidencia:** `backend/app/modules/search/structured.py:158-177` construye `clean_snippet` (estructurado + extracto OCR acotado a 180 caracteres) y `backend/app/modules/search/routes.py:79-88` lo entrega en `SearchResult.snippet`. `frontend/src/features/search/components/ResultCard.tsx:67-129` **no renderiza** `result.snippet` cuando existe `receipt`; solo resalta `matched_items` (`:105-125`). Si la coincidencia está únicamente en el OCR, la tarjeta no muestra ninguna coincidencia ni resaltado.
- **Impacto:** el usuario no ve por qué el resultado coincide; se desperdicia el trabajo del backend y `CA-03` («campos coincidentes con resaltado seguro») queda incompleto para coincidencias OCR. No hay volcado masivo (el extracto está acotado), por lo que la intención del criterio se respeta.
- **Probabilidad:** media-alta (términos que solo aparecen en el OCR). **Confianza:** alta (`CORROBORATED`). **Cobertura:** suficiente.
- **Recomendación `REMEDIATE`:** añadir bajo la ficha una línea secundaria `Texto: …` con `SafeHighlight` sobre `result.snippet` **solo** cuando el snippet aporte términos no presentes en los campos ya mostrados; mantiene la tarjeta escaneable y evita el volcado.
- **Prueba exigida:** resultado con `receipt` y término solo-OCR → la tarjeta muestra el extracto resaltado y no el bloque completo.

### 3.4 `IMP6-T03-A04` — Exportación en `/search`: frase ignorada y texto libre no exportable · **LOW**

- **Activo/escenario:** `CA-05` en `/search` con «Frase exacta» o con búsqueda solo por texto.
- **Evidencia:** `frontend/src/features/search/SearchView.tsx:89` — `filtersActive = hasActiveFilters(...)`, que **incluye** `phrase` (`components/SearchFilters.tsx:40-49`), por lo que la exportación se habilita con una frase. `SearchView.tsx:92-107` construye `ExportReceiptsParams` con `q: optional(parsed.text)` y **omite** `submitted.filters.phrase`; `:167-177` deshabilita el botón si `!filtersActive`, por lo que una búsqueda solo por texto (sin filtros) no puede exportarse aunque el endpoint acepte `q`.
- **Impacto:** el libro descargado puede incluir comprobantes que la búsqueda no mostró (frase ignorada) o impedir exportar el subconjunto de una búsqueda textual. Datos siempre del propio usuario; no hay exposición indebida.
- **Probabilidad:** media. **Confianza:** alta (`CORROBORATED`). **Cobertura:** suficiente.
- **Recomendación `REMEDIATE`:** concatenar la frase a `q` (o añadir `phrase` al contrato del export) y habilitar el botón también cuando `submitted` tenga consulta de texto no vacía.
- **Prueba exigida:** búsqueda `"Servicio Zeta"` (solo frase) → el `q` del export contiene la frase; búsqueda solo texto → botón habilitado y libro acotado.

### 3.5 `IMP6-T03-A05` — Un archivo > 50 MB aborta todo el lote · **LOW**

- **Activo/escenario:** `CA-02`, lote con un archivo que supera 50 MB.
- **Evidencia:** `backend/app/modules/ingestion/multipart.py:89-101` lanza `FilePartTooLarge` durante el parseo (respuesta global `413 FILE_TOO_LARGE`, `routes.py:584-585`); la rama por archivo de `backend/app/modules/ingestion/folder_import.py:545-547` (`FILE_TOO_LARGE` en `failed`) queda inalcanzable por HTTP, igual que el chequeo agregado `routes.py:536-537` (`BATCH_TOO_LARGE` 422), que no puede dispararse con los límites por defecto porque el parser corta antes con 413.
- **Impacto:** un solo archivo grande pierde el lote completo (los demás ni se evalúan). El diálogo lo bloquea antes en cliente, por lo que el caso es alcanzable solo con clientes no-UI o manipulación; el resultado es coherente con lo declarado en `IMP6-T01-developer.md` §5.4.
- **Probabilidad:** baja. **Confianza:** alta (`CORROBORATED`). **Cobertura:** suficiente.
- **Recomendación `REMEDIATE` (opcional):** documentar el comportamiento 413 *todo-o-nada* en `04-api-and-component-contract.md` y retirar o justificar las ramas muertas; alternativa: subir el tope del parser a `max_batch_bytes` y dejar el corte por archivo a `run_staged_import`.
- **Prueba exigida:** lote de 2 archivos donde uno excede 50 MB → código y semántica documentados (todo-o-nada) y sin residuos en `.incoming`.

### 3.6 `IMP6-T03-A06` — Regla de profundidad triplicada y cupos solo en el diálogo · **LOW**

- **Activo/escenario:** `CA-02`, recursividad y límites de lote.
- **Evidencia:** `frontend/src/shared/api/hooks.ts:357` (`MAX_BATCH_DEPTH = 5`), `:360-366` (`folderDepth`), `:377-386` (`selectBatchFiles`) frente a `frontend/src/features/library/importFolder.ts:113` (`BATCH_MAX_DEPTH = 5`), `:127-133` (`batchFileDepth`) y `:152-190` (`summarizeFolderSelection`). Además `selectBatchFiles` no aplica el tope de 200 archivos, 50 MB ni 512 MB: esos cupos viven solo en el diálogo (el backend los revalida, por lo que no hay bypass real).
- **Impacto:** deriva silenciosa si cambia `MAX_IMPORT_DEPTH` o un cupo en backend: el diálogo y el envío podrían discrepar (un usuario vería «200 archivos» y enviaría 250, recibiendo `422 TOO_MANY_FILES`). Mantenibilidad y defensa en profundidad.
- **Probabilidad:** baja (hoy los valores coinciden). **Confianza:** alta (`CORROBORATED`). **Cobertura:** suficiente.
- **Recomendación `REMEDIATE`:** una sola constante/módulo compartido por diálogo y hook, y aplicar el recorte de 200 en `selectBatchFiles`.
- **Prueba exigida:** prueba unitaria que importe ambas rutas y compare constantes; `selectBatchFiles` con 250 archivos devuelve 200.

### 3.7 `IMP6-T03-A07` — Extracto OCR posicionado sobre texto normalizado · **LOW**

- **Activo/escenario:** `CA-03`, `snippet` cuando el término solo está en el OCR y el texto tiene tildes o mayúsculas.
- **Evidencia:** `backend/app/modules/search/structured.py:146-155` calcula `positions` sobre `normalize_text(normalized)` y recorta `normalized` (texto original). `backend/app/domain/search.py:141-145` aplica `NFKD`, elimina combinantes y `casefold()`, lo que **acorta o alarga** la cadena respecto del original; con acentos antes de la coincidencia el índice se desplaza.
- **Impacto:** el extracto puede empezar unos caracteres antes/después (ventana de 40 caracteres de margen lo mitiga). Cosmético; no afecta citas (`page`/`chunk_index` son del chunk real).
- **Probabilidad:** media con texto acentuado. **Confianza:** alta (`CORROBORATED`). **Cobertura:** suficiente.
- **Recomendación `REMEDIATE`:** buscar sobre el original con una comparación normalizada por token o recortar con margen fijo (`start = max(0, pos - 40)`) validando el resultado.
- **Prueba exigida:** extracto con «Óptica» antes del término → el fragmento empieza dentro de ±40 caracteres del término.

### 3.8 Informativos (`INFO`)

- **`IMP6-T03-I01`** — `backend/pyproject.toml:12` fija `openpyxl>=3.1.5` sin cota superior, mientras el resto usa rangos (`alembic>=1.14,<2.0`, `fastapi>=0.115,<1.0`). `uv.lock` fija `3.1.5` + `et-xmlfile 2.0.0` y `uv audit` = 0 (74 paquetes). Recomendación `DEFER`: añadir `<4.0` al próximo toque de dependencias.
- **`IMP6-T03-I02`** — `docs/architecture/openapi-v1.json` documenta `POST /api/v1/documents/import-batch` sin `requestBody` (el handler consume `request.stream()`), igual que el preexistente `POST /api/v1/documents`. El frontend construye el `FormData` a mano y funciona. Recomendación `DEFER`: declarar el `multipart/form-data` con `files`/`as_draft` cuando se aborde el contrato de ingesta.
- **`IMP6-T03-I03`** — `reports/implementation/IMP6/evidence/IMP6-T01-dev-red*.txt` reproducen trazas del intérprete con el marcador `<HOME>` y segmentos `AppData/Roaming/uv`; no hay usuario, unidad de disco ni secreto y `check-hygiene = 0`. Recomendación `DEFER`: recortar trazas de terceros en futuras evidencias.
- **`IMP6-T03-I04`** — `backend/app/modules/receipts/routes.py:105-112` devuelve datos sensibles sin `Cache-Control: no-store`; el navegador podría cachear el `.xlsx`. Recomendación `DEFER`: añadir la cabecera (una línea) en el próximo toque del endpoint.
- **`IMP6-T03-I05`** — `backend/app/modules/search/structured.py:67-86` devuelve `matched_items` sin tope; `ReceiptPatchRequest.items` (`receipts/schemas.py:95`) tampoco limita cantidad (solo `line_number <= 10_000`), por lo que un comprobante sintético con miles de ítems coincidentes inflaría la respuesta. Recomendación `DEFER`: tope de 20–50 ítems + indicador de total.
- **`IMP6-T03-I06`** — `backend/app/modules/receipts/export.py:90-95` neutraliza con apóstrofo; openpyxl almacena `'=...` como texto (verificado por la prueba) y Excel lo muestra con el apóstrofo. Es la mitigación estándar y no reabre la inyección. Recomendación `DEFER`: valorar `quotePrefix` si molesta visualmente.

---

## 4. Controles verificados (conformes)

### 4.1 `POST /api/v1/documents/import-batch`

| Control | Evidencia | Resultado |
|---|---|---|
| Límite 200 archivos | `ingestion/folder_import.py:58,114-120,510-511`; `routes.py:519,534-535` | **OK** — `422 TOO_MANY_FILES`; el parser admite 201 para que el error sea de dominio |
| Límite 50 MB/archivo | `multipart.py:19,89-94`; `folder_import.py:545-546`; `validation.py:12,155-156` | **OK** (todo-o-nada, ver `A05`) |
| Límite 512 MB/petición | `multipart.py:25-27,95-96`; `folder_import.py:59,512-513` | **OK** — `413 BATCH_TOO_LARGE` verificado por prueba |
| Tipos PDF/PNG/JPG/JPEG/WEBP | `folder_import.py:236,539-541`; `validation.py:66-94` | **OK** — extensión + *magic bytes*; renombrar un PDF a `.png` da `UNSUPPORTED_MEDIA_TYPE` |
| Multipart confinado | `multipart.py:117-125` (temporales en `.incoming`), `routes.py:501-521` | **OK** — nunca `%TEMP%` ni ruta del cliente |
| `as_draft` forzado | `routes.py:527,568`; `folder_import.py:500,532`; prueba `test_batch_forces_draft_even_if_client_sends_false` | **OK** — `as_draft=false` sigue creando `draft` |
| Cookie `HttpOnly` + CSRF | `routes.py:499`; `dependencies.py:97-103`; `main.py:66-89`; pruebas `test_batch_cookie_write_requires_allowed_origin` | **OK** — doble barrera (middleware global + ruta), falla cerrado sin `Origin` |
| Autorización | `routes.py:489` (`current_user`), `rbac.ts:56-58` | **OK** — `admin` y `user`; anónimo `401` |
| Path traversal / rutas de host | `routes.py:108-112`, `folder_import.py:130-138`; prueba `test_batch_response_never_echoes_server_paths` | **OK** — `basename`, control chars fuera, `..` → `document` |
| Errores por archivo | `folder_import.py:317-329`; prueba `test_batch_skips_unsupported_types_with_clear_reason` | **OK** — `skipped`/`failed` con `reason` estable y nombre saneado |
| Temporales y reserva | `routes.py:598-606` (`form.close` → `cleanup_staged_files` → `release_incoming_reservation`), `multipart.py:149-160` | **OK** — limpieza en éxito/error; `parse()` limpia si lanza |
| Compatibilidad `import-folder` | `routes.py:438-483` sin cambios funcionales; `test_import_folder_route_remains_available` | **OK** |
| Cuota/almacenamiento | `folder_import.py:413-426,306-313` | **OK** — base + publicados por lote, corte limpio con `QUOTA_EXCEEDED` |

### 4.2 `GET /api/v1/receipts/export.xlsx`

| Control | Evidencia | Resultado |
|---|---|---|
| Solo `confirmed` + `JOIN receipts` | `receipts/export.py:141-146`; prueba `test_export_keeps_only_confirmed_receipts_with_join` | **OK** |
| Autenticación | `receipts/routes.py:72`; prueba `test_export_requires_authentication` | **OK** — `401` |
| Filtros `receipt_type/fechas/montos/q` | `routes.py:74-92`, `export.py:147-158` | **OK** — `422 INVALID_AMOUNT/RANGE/DATE(_RANGE)` |
| Orden determinista | `export.py:159-170` (tipo · nulos al final · fecha DESC · emisor · número · id) | **OK** — prueba con orden exacto |
| 2 hojas y columnas | `export.py:23-59,203-213` | **OK** — 21 + 11 columnas idénticas al paquete |
| `freeze_panes` y autofiltro | `export.py:183-184,271-272` | **OK** — `A2` + `A1:U*`/`A1:K*` |
| Formatos numéricos | `export.py:187-200,242-269` | **OK** — `#,##0.00`, `#,##0.###`, `DD/MM/YYYY` |
| Cabeceras XLSX/nosniff/disposición | `routes.py:104-112` | **OK** — nombre generado por fecha, sin entrada del usuario |
| Formula Injection (todas las celdas de texto) | `export.py:21,90-99`; `_text()` en las 14 columnas (`:219-232`) y en ítems (`:252-262`); prueba `test_export_neutralizes_formula_injection_in_every_text_cell` | **OK** — `= + - @ \t \r` → prefijo `'`; cabeceras son constantes estáticas; ninguna celda de texto derivada de BD evita `_text` |
| Lectura con `openpyxl` | pruebas `test_export_*` cargan el libro y verifican `data_type != "f"` | **OK** |

### 4.3 Búsqueda estructurada y rango de montos

| Control | Evidencia | Resultado |
|---|---|---|
| `SearchResult.receipt` sin OCR masivo | `search/schemas.py:27-56`; `structured.py:89-108` | **OK** — 15 campos + `matched_items` |
| Datos editados reflejados | `receipts/service.py:102-152` (re-vectoriza resumen), `routes.py:776-809`; pruebas `test_edited_receipt_is_found_and_snippet_is_clean`, `test_edited_amount_*`, `test_semantic_summary_prioritizes_edited_header` | **OK** |
| Snippet limpio | `structured.py:158-177`; `test_edited_receipt_is_found_and_snippet_is_clean` | **OK** (UI no lo muestra: `A03`) |
| Citas `page/chunk` verificables | `service.py:177-231`, `:420-438`; el chunk de resumen nunca se emite como cita; `test_edited_header_is_recalled_through_a_real_chunk` | **OK** |
| `amount_min/max` solo `confirmed` + `Receipt` | `domain/search.py:174-188`, `service.py:249-290,370-380` | **OK** |
| Validaciones `422` | `service.py:109-122`; pruebas de negativo, rango invertido, fechas invertidas | **OK** — `INVALID_AMOUNT`, `INVALID_AMOUNT_RANGE`, `INVALID_DATE_RANGE`, `INVALID_DATE` |
| Sin NaN/Infinity | `pydantic 2.14.4` rechaza `NaN`/`Infinity` en `Decimal` (verificado con el intérprete del proyecto, solo lectura) | **OK** |
| Sin expresión FTS inyectable | `service.py:135-145` entrecomilla y escapa comillas | **OK** |

### 4.4 Contratos

| Control | Evidencia | Resultado |
|---|---|---|
| `export-contracts.py --check` | ejecutado en `HEAD 53e9907` | **`0`** — «Contratos sincronizados y hashes válidos» |
| Guardia | `test_contract_guard.py` 4 pruebas; hashes del manifiesto recalculados por el script | **OK** (4/4 estructural) |
| `operationId` únicos | 34 operaciones recalculadas sobre `openapi-v1.json` | **0 duplicados** (desaparece el duplicado histórico `delete_document`) |
| Rutas nuevas | `import_batch_api_v1_documents_import_batch_post`, `export_receipts_xlsx_api_v1_receipts_export_xlsx_get` | **OK** |
| `schema.ts` coherente | `ImportBatchResponse`, `SearchReceipt`, `SearchReceiptItem`, `amount_min/max`, `receipt` | **OK**; `v1-planned-types.ts` reexporta `Frozen[...]` sin duplicar |
| `import-folder` no rota | `test_import_folder_route_remains_available` | **OK** |

### 4.5 Frontend, a11y e i18n (estático)

- **`CA-01`:** acciones de cabecera y barra inferior (`DocumentView.tsx:415-422`, `ReceiptEditor.tsx:684-692`) con `alertdialog` de cambios sin guardar, `useFocusTrap`, `aria-modal`/`aria-labelledby`/`aria-describedby` (`DocumentView.tsx:683-718`). No navega en silencio desde el botón (`:334-341`).
- **`CA-02`:** `<input type="file" webkitdirectory multiple>` oculto accionado por botón etiquetado, conteos y validaciones ES/EN, checkbox en fila (`styles.css:654-665`), `<details>` para la ruta manual. `ImportBatchSummary` alimenta `/import-review` por `sessionStorage` con la misma clave y forma que `import-folder`.
- **`CA-03`:** ficha `<dl>` con tipo/serie/RUC/emisor/fecha/moneda/subtotal/IGV/total e ítems con `SafeHighlight` (React escapa; sin HTML); cita con `page`/`chunk_index` conservada.
- **`CA-04`:** tres filas (`filter-row-3`, `filter-row-2`), `Fecha exacta` fuera de la UI (`date_eq` sigue en contrato), `type="number" min=0 step=0.01`, `aria-invalid`/`aria-describedby`, `role="alert"` y botón deshabilitado con error.
- **`CA-05`:** botones en `/library` y `/search`, `isPending` + `aria-busy`, `role="status"` de éxito y `role="alert"` de error, sin abandonar la vista.
- **Temas/estilos:** `styles.css` solo usa tokens; `grep` de `gradient` da **0 apariciones reales** (solo comentarios). `.field.inline-check` corrige la alineación (`.field` es `flex` columna, `:492-497`).
- **i18n:** claves ES/EN presentes en pares para todo lo nuevo; el tipo `Record<TranslationKey, string>` y la prueba 22 garantizan paridad (`search.validation.required` existe pero no se usa: `A01`).
- **Sin riesgo de DOM:** no hay `dangerouslySetInnerHTML`, `innerHTML`, `eval` ni `console.*`/`debugger` nuevos en el diff.

---

## 5. Matriz de criterios de aceptación (estático)

| CA | Criterio | Veredicto estático | Evidencia / observación |
|---|---|---|---|
| `CA-01` | Botones de regreso sin destruir edición | **CUMPLE** | Cabecera + barra inferior; `alertdialog` en edición; foco atrapado. Responsive/teclado real → Tester |
| `CA-02` | Selector nativo, conteos, límites, recursivo, errores | **CUMPLE PARCIAL** | Flujo, conteos, 200/50/512 y profundidad 0/5 correctos; falta aviso de selección vacía (`A02`) y unificar profundidad/cupos (`A06`); `webkitdirectory` real → Tester |
| `CA-03` | Tarjetas estructuradas con resaltado | **CUMPLE PARCIAL** | Ficha completa y sin OCR crudo; no muestra coincidencia cuando el término solo está en OCR (`A03`); extracto puede desplazarse (`A07`) |
| `CA-04` | Filas de filtros, validaciones, montos, solo-filtros | **CUMPLE PARCIAL** | Layout y validaciones OK; la consulta vacía sin filtros devuelve toda la biblioteca (`A01`) |
| `CA-05` | Excel + botones/estado/errores | **CUMPLE** | Endpoint seguro y determinista; botones con estados; en `/search` la frase no viaja y el texto libre no exporta (`A04`) |

---

## 6. Riesgos residuales

1. **Diferido `U03`** (consulta vacía con aviso) sigue abierto y ahora tiene un efecto lateral mayor (`A01`); si no se corrige, la validación manual de Lino verá la biblioteca completa en `/search`.
2. **Citas de datos editados:** cuando el término existe solo en `receipts` (no en el OCR), la cita apunta al primer chunk real y el dato no está en el texto OCR. Es verificable como documento, no como fragmento literal; comportamiento declarado por `IMP6-T01` (`DEV-IMP6-T01-03`) y aceptado por diseño, no por `G-10`.
3. **Embeddings previos:** documentos anteriores a `A06` no tienen vector en el chunk de resumen; el recall léxico del resumen funciona y el semántico queda para el backfill de `P-05b` (`DEV-IMP6-T01-02`).
4. **Costo de `PATCH`:** cada guardado re-vectoriza el resumen (adaptador memorizado por proceso). En documentos largos añade latencia; no se midió (fuera de alcance, lo cubre `performance-review` si se requiere).
5. **Exportación completa en memoria:** `query_receipts` carga todos los comprobantes confirmados y `build_workbook` serializa en RAM. Con la cuota actual (512 MB de archivos) es aceptable; un crecimiento grande exigiría streaming o `write_only`.
6. **Payload de `matched_items` sin tope** (`I05`).
7. **Un archivo > 50 MB aborta el lote** (`A05`): documentado, pero conviene fijarlo por escrito en el contrato.

Ninguno de estos riesgos se marca como «aceptado»; requieren decisión de Lino vía `G-10` si se decidiera no corregirlos.

---

## 7. Pruebas que faltan (para el Tester y el Developer)

1. `POST /api/v1/search` con `query: ""` y **sin** filtros → `items: []`, `total: 0`, en `lexical`, `hybrid` y `semantic` (`A01`).
2. `/search` recién abierta → sin `.result-list` con tarjetas; «Buscar» vacío muestra el aviso y **no** emite petición (`A01`).
3. Selección de carpeta vacía en `ImportFolderDialog` → mensaje `selection.empty` y «Importar» deshabilitado (`A02`).
4. Resultado con `receipt` y término solo-OCR → extracto visible y resaltado, sin bloque OCR completo (`A03`).
5. Export en `/search` con solo frase → `q` incluye la frase; con solo texto → botón habilitado y libro acotado (`A04`).
6. Lote con un archivo > 50 MB → código/semántica esperada y **0 residuos** en `.incoming` (temporales limpiados) (`A05`).
7. Lote de 201 archivos → `422 TOO_MANY_FILES`; lote > 512 MB → `413 BATCH_TOO_LARGE`; con 200 exactos → se procesa.
8. Nombres hostiles (`../../x.pdf`, `..`, control chars, nombre de 600 caracteres) → `basename` saneado, sin rutas en la respuesta y sin escritura fuera del staging.
9. `.xlsx` con un comprobante por cada columna de texto iniciando en `=`, `+`, `-`, `@`, tabulador y CR → **ninguna** celda con `data_type == "f"` (ampliar la prueba al conjunto completo de columnas).
10. `GET /api/v1/receipts/export.xlsx` con `Origin` cruzado y cookie → `403`; sin sesión → `401`; solo `draft`/huérfanos → libro vacío con cabeceras.
11. Gate E2E real de los 5 `CA` en escritorio 1440×900 y móvil 360×800, Claro/Oscuro y ES/EN (lo ejecuta el Tester).

---

## 8. Límites de esta revisión

- **Estática:** no se ejecutaron servidores, Playwright, la suite de pruebas ni la app. Los veredictos de comportamiento en navegador (pick nativo, overflow a 360 px, contraste renderizado, descarga real del `.xlsx`) son `INDICATIVE` y corresponden al Tester.
- No se midió rendimiento ni memoria; no se probó el adaptador PostgreSQL/`pgvector` en ejecución (solo lectura del código y del contrato dual).
- La comprobación de Formula Injection es por inspección de la ruta de datos + la prueba existente; no se abrió el libro en Excel/LibreOffice real.
- No se auditaron dependencias más allá de la evidencia `uv audit` (74 paquetes, 0 vulnerabilidades) y del contenido de `uv.lock` (solo `openpyxl` + `et-xmlfile`).
- No se revisó historial ni refs remotas (`G-12` no autorizado); no hay remoto configurado.

---

## 9. Higiene, alcance y cumplimiento

- `check-hygiene.py` = **0 findings (P4=0)** en el árbol actual; `export-contracts.py --check` = **0**.
- Sin secretos, sin datos reales, sin rutas absolutas del host, sin `%TEMP%`, sin `Vite /@fs/`; evidencias con marcadores `<PROJECT_ROOT>`/`<HOME>`.
- `temporary/` intacto (`git status` no lo toca); `docs/images/`, `IMP/`, `IMP2/` y `tests/e2e/` sin cambios en el diff.
- 3 commits locales (`ea1ffa2`, `b6bd47a`, `53e9907`) sin remoto configurado → **0 `git push`**.
- Sin listeners en `8000`/`5173` al momento de la revisión.
- Archivos fuera de producto en el árbol de trabajo: `STATE.md` modificado y `docs/sdd/packages/P-05-IMP6-...md`, `reports/implementation/IMP6/IMP6-T01-task.md`, `IMP6-T02-task.md` sin versionar; son gobernanza del Architect, no producto. `docs/architecture/04-api-and-component-contract.md` (§8) lo declaró el Designer.
- **No se editó** producto, tests, contratos, `STATE.md`, `docs/sdd` ni reportes existentes; este informe es el único artefacto nuevo.

---

## 10. Firma

- **Dictamen:** **`READY_WITH_CONCERNS`** — sin `CRITICAL`/`HIGH`; 1 `MEDIUM` (`A01`) y 6 `LOW`.
- **Condición recomendada antes de la validación de Lino:** corregir `A01` (consulta vacía sin filtros) y, en el mismo toque, `A02`–`A04` (son cambios pequeños y localizados).
- **No bloquea:** Gate E2E del Tester ni el cierre documental, siempre que `A01` quede registrado y con prueba que lo cubra.
- **Sin `RIESGO ACEPTADO`:** no existe `G-10`; cualquier decisión de no corregir debe proponerse a Lino con `PROPONER_G10`.
