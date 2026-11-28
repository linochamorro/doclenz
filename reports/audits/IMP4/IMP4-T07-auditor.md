# Auditoría estática — IMP4-T07 (vía B)

- **Tarea:** `IMP4-T07` — auditoría integral de solo lectura (producto real + código).
- **Bloque:** `P-05-IMP4` (pre-`P-05b`) · **Riesgo:** 3 · **Vía:** B (estática) · **Rol:** `Auditor` independiente.
- **Base auditada:** `HEAD 8f12288` (`docs(IMP4-T06): cierra consistencia Inicio/Biblioteca y borrado tolerante`).
- **Fecha:** `2026-11-28` · **P4 = 0** · 100 % datos sintéticos · **Sin escrituras de producto, tests ni docs existentes**.
- **Dictamen:** `READY_WITH_CONCERNS` — 0 `CRÍTICA`, 7 `ALTA`, 12 `MEDIA`, 4 `BAJA`; sin `RIESGO ACEPTADO` ni `G-10`.

---

## 1. Alcance y metodología

**Alcance leído (solo lectura):**

- Gobernanza y contratos: `AGENTS.md`, `STATE.md`, `.agents/roles/auditor.md`, `reports/implementation/IMP4/IMP4-T07-audit-task.md`, `.agents/skills/{root-cause-diagnosis,security-audit,impeccable}/SKILL.md`.
- Producto: `frontend/src/**` (vistas, hooks, cliente HTTP, RBAC, i18n, modelo de comprobante) y `backend/app/**` (rutas, servicios, dominio, esquemas, dependencias, modelos).
- Artefacto contractual: `docs/architecture/openapi-v1.json` (operaciones y `operationId`), `tests/e2e/run_battery.py` (solo para el diferido `OBS-IMP4-02`).

**Método:**

1. Lectura íntegra de los archivos con flujo afectado; cada hallazgo se ancla a `archivo:línea`.
2. Búsquedas dirigidas (`ripgrep`) para `useEffect`, `ObjectURL`, `catch`, `as_draft`, `review_status`, `embedding_vector`, `operation_id`, claves i18n, controles RBAC y restos de Perfiles.
3. Verificación cruzada frontend ↔ backend (mismo campo, mismo tipo, mismo filtro, mismo permiso).
4. Inspección del `openapi-v1.json` versionado: **31 operaciones, 0 `operationId` duplicados en el artefacto**; el duplicado existe en el registro de rutas y se explica en `T07-N11`.
5. Diagnóstico de causa raíz con la skill `root-cause-diagnosis` (comportamiento observado → reproducción estática mínima → causa → superficies afectadas → corrección recomendada). No se implementó ninguna corrección.

**Cobertura Git:** árbol de trabajo en `HEAD 8f12288`; **no** se recorrió historial ni refs remotas (no hay remoto, `G-12`).

**Límites de esta vía:** no se arrancaron servidores, no se ejecutó Playwright, no se consultó la BD real ni se generó OpenAPI en vivo. Todo hallazgo estático es `CORROBORATED` (código inequívoco) o `INDICATIVE` (requiere confirmación en vivo del Tester). No se emite juicio funcional `PASSED`/`NO-PASSED`.

---

## 2. Confirmación de los hallazgos base

### `T07-B01` — La pestaña «Imagen» está activa pero la vista previa no se carga hasta un clic · **ALTA**

- **Evidencia:** `frontend/src/features/viewer/DocumentView.tsx:86` (`viewMode` nace en `"image"`), `:111-137` (`loadPreview` solo se define), `:93-101` (el único `useEffect` asociado a `detail` solo rellena campos y `selectedPage`), `:305-310` (primera invocación real: `onClick` de la pestaña), `:333` (placeholder `t("viewer.notfound")`), `:148-156` (no hay otro efecto ni disparo tras `isPending`).
- **Fallo:** al abrir la ruta `documents/:id` la pestaña marcada es «Imagen», pero `previewUrl` es `null` y no hay petición en curso; el área de imagen muestra «No se encontró el documento.» hasta que el usuario pulsa «Imagen» (o una página). El placeholder afirma un fallo de documento que no existe.
- **Causa raíz:** la carga se modeló como *side effect de un clic* (`onClick`), no como *side effect de la llegada de `detail`/cambio de página*. `loadPreview` quedó fuera de cualquier `useEffect`; el estado inicial `viewMode` no dispara nada.
- **Superficies afectadas:** primera vista del visor (borrador y confirmado), reapertura tras F5, deep link desde Biblioteca/Inicio/Búsqueda.
- **Fix mínimo:** `useEffect` que dispare `loadPreview` cuando `detail` existe, `viewMode === "image"`, `selectedPage` válido y no haya URL/error/carga en curso; alternativamente, efecto anclado a `[detail?.id, selectedPage]` con guarda de duplicado. Añadir prueba de regresión que monte el visor y espere `img[src^="blob:"]` **sin clics**.
- **Esfuerzo:** S.

### `T07-B02` — «Página 1» y «Fragmentos» se muestran fuera del condicional de pestaña · **MEDIA**

- **Evidencia:** `DocumentView.tsx:339-357` (selector de páginas siempre), `:358-375` (lista de páginas siempre, duplicando «Página 1»), `:376-383` (`<h3>Fragmentos</h3>` y `<ol>` siempre), `:322-337` (el condicional solo envuelve `<img>` vs `.ocr-text`; `previewLoading` y `previewError` se pintan **antes** de mirar `viewMode`).
- **Fallo:** en la pestaña «Imagen» se ven la lista de páginas y el texto OCR; en «Texto OCR», un `previewLoading`/`previewError` sustituye al texto OCR (el error de imagen oculta el contenido que el usuario pidió). Hay dos controles de página idénticos (selector + `page-list`).
- **Causa raíz:** el contenido de cada pestaña no está modelado como dos paneles mutuamente excluyentes; se mezcló navegación de páginas, estados de carga de la imagen y contenido OCR en un único bloque con un solo ternario.
- **Fix mínimo:** renderizar `page-selector` una sola vez (cuando `page_count > 1`), eliminar `page-list` o fusionarla, y envolver `previewLoading`/`previewError`/`<img>` en `viewMode === "image"`; envolver `Fragmentos` en `viewMode === "text"`. Prueba de regresión: con pestaña Imagen activa, `getByText("Fragmentos")` ausente; con Texto OCR, el error de preview no sustituye al texto.
- **Esfuerzo:** S.

### `T07-B03` — `loadPreview()` nunca envía `?page=`; el cambio de página siempre pide la página 1 · **ALTA**

- **Evidencia:** `DocumentView.tsx:124` (`requestBlob(endpoints.documentPreview(id))` sin query), `:137` (`useCallback` con dependencias `[detail, id]`, sin `selectedPage`), `:346-351` y `:364-369` (`setSelectedPage(...)` seguido de `loadPreview()`, que no lee la página). Backend sí soporta el parámetro: `backend/app/modules/ingestion/routes.py:699` (`page: int = Query(ge=1)`) y `:724-725` (renderiza esa página del PDF).
- **Fallo:** en un PDF multipágina, cambiar a «Página 2…N» vuelve a solicitar la página 1; la imagen no cambia y el usuario no recibe error. Además `loadPreview` no depende de `selectedPage`, por lo que cualquier futuro uso en un efecto capturaría un valor obsoleto.
- **Causa raíz:** el endpoint se creó con `page`, pero el catálogo del cliente no lo expone (`frontend/src/shared/api/endpoints.ts:47` acepta solo `id`) y el llamador nunca lo compone. El estado de página y la petición quedaron desacoplados.
- **Fix mínimo:** `documentPreview(id, page)` en `endpoints.ts` con `?page=${page}` (y opcional `thumbnail`), incluir `selectedPage` en la firma/dependencias de `loadPreview`, y dejar que el `useEffect` del fix `T07-B01` recargue al cambiar de página (quitar el `loadPreview()` manual de los botones para evitar doble petición). Añadir `AbortController` o token de secuencia para descartar respuestas fuera de orden.
- **Esfuerzo:** S.

---

## 3. Tabla priorizada (nuevos hallazgos + base)

> Evidencia: `CORROBORATED` = el código prueba el fallo sin ambigüedad; `INDICATIVE` = el código lo hace probable y requiere confirmación en vivo (Tester). Recomendación: `REMEDIATE` en todos los casos accionables; ningún `RIESGO ACEPTADO` (no hay `G-10`).

| ID | Sev. | Archivo:línea | Fallo | Causa raíz | Fix mínimo | Esf. | Evid. |
|---|---|---|---|---|---|---|---|
| `T07-B01` | **ALTA** | `frontend/src/features/viewer/DocumentView.tsx:86,93-101,111-137,305-310,333` | Imagen no se carga al entrar al visor; muestra «No se encontró el documento» | `loadPreview` solo se invoca desde `onClick`; no hay efecto al llegar `detail` | `useEffect` que dispare la carga con guardas; prueba sin clics | S | CORROBORATED |
| `T07-B02` | **MEDIA** | `DocumentView.tsx:322-383` | Páginas y Fragmentos visibles en Imagen; loading/error de preview oculta el texto OCR | Paneles de pestaña no excluyentes; navegación y OCR mezclados | Separar paneles por `viewMode`; un solo selector de páginas | S | CORROBORATED |
| `T07-B03` | **ALTA** | `DocumentView.tsx:124,137,346-369`; `frontend/src/shared/api/endpoints.ts:47`; `backend/.../ingestion/routes.py:699,724-725` | Cambiar de página siempre pide la página 1 | `page` no viaja en la URL y no está en deps | `documentPreview(id, page)` + deps + recarga por efecto | S | CORROBORATED |
| `T07-N01` | **ALTA** | `frontend/src/features/library/LibraryView.tsx:137-143`; `backend/.../ingestion/folder_import.py:342`; `.../ingestion/schemas.py:110` | La importación por carpeta crea documentos **confirmados**: aparecen en Inicio/Biblioteca antes de «Guardar lote» | El frontend no envía `as_draft`; el default del DTO es `False` | Enviar `as_draft: true` desde `handleImport`; prueba de que el lote no aparece hasta confirmar | S | CORROBORATED |
| `T07-N02` | **ALTA** | `frontend/src/features/library/ImportReviewView.tsx:336-395` (rama `:389-392`), `:584-591` | «Volver a cargar» en una fila correcta abre el selector, **ignora el archivo elegido y borra el documento** sin confirmación | `handleReload` trata toda fila con `documentId` como borrado; no re-sube | Para filas `ok/warnings`: subir el archivo elegido y sustituir la fila (mismo flujo que `failed/skipped`); «Eliminar» con confirmación | M | CORROBORATED |
| `T07-N03` | **ALTA** | `frontend/src/features/search/components/CitationLink.tsx:19-25,38`; `DocumentView.tsx` (sin `useSearchParams`); `backend/.../search/schemas.py:23-29,53-58` | La cita no lleva al fragmento: `?page`/`?chunk` se ignoran y el chunk se deduce del último número de la cadena (suele ser un importe/RUC del snippet) | El DTO no expone `chunk_index`/offsets; el visor no lee la query; heurística sobre texto libre | Añadir `chunk_index` y `char_*` al DTO; `DocumentView` lee `useSearchParams`, selecciona página y resalta el fragmento; pasar `chunk` explícito | M | CORROBORATED |
| `T07-N04` | **ALTA** | `backend/.../ingestion/routes.py:342-364`; `.../folder_import.py:381-394`; `.../search/service.py:153-155`; `.../query_service.py:263-271` | «Híbrida/semántica» es en la práctica solo léxica: ningún flujo de producción escribe `embedding_vector` (solo `evals/harness.py:258` y tests) | La indexación con `fastembed` nunca se cableó a ingesta/import/re-extracción; el canal semántico descarta chunks sin vector en silencio | Calcular y persistir embeddings al crear/sustituir chunks (o job de backfill) y exponer estado/backfill; prueba de que un sinónimo recupera | L | CORROBORATED |
| `T07-N05` | **ALTA** | `LibraryView.tsx:78-80`; `frontend/src/features/settings/components/SystemTab.tsx:55,106`; `SettingsView.tsx:109`; `backend/.../settings/schemas.py:15-26` | La cuota siempre muestra 0 MB usados: nunca hay alerta 85 % ni bloqueo 100 % en UI | El frontend lee `used_mb`, campo inexistente; el backend expone `used_bytes`/`usage_ratio`; `SystemTab` recibe `usedMb=0` por defecto | Derivar `usedMb` de `used_bytes` (o usar `usage_ratio`) y pasar el valor real a `QuotaBar`/`SystemTab`; prueba de 85 %/100 % | M | CORROBORATED |
| `T07-N06` | **MEDIA** | `DocumentView.tsx:68-91,139-146` | Al pasar de `documents/A` a `documents/B` se conserva `previewUrl` de A, `viewMode`, `saved`, errores y `confirmOpen`; se muestra la imagen del documento anterior | La vista no se remonta (misma ruta) y ningún efecto resetea estado por `documentId`; el `ObjectURL` en vuelo se asigna tras el desmontaje | `key={id}` en `DocumentView` (o efecto de reset por `id`) y `AbortController`/token en `loadPreview`; revocar en cleanup | M | CORROBORATED |
| `T07-N07` | **MEDIA** | `LibraryView.tsx:61-62,71,182,245-255,302-322` | El filtro Boleta/Factura solo se aplica a la página actual; al borrar la última fila de una página se muestra «Todavía no hay documentos» aunque existan | Filtro y paginación son de cliente sobre una página de servidor; `page` no se corrige tras mutaciones | Filtrar en servidor (o sobre el total) y reajustar `page` cuando `items.length === 0 && total > 0` | M | CORROBORATED |
| `T07-N08` | **MEDIA** | `LibraryView.tsx:72`; `backend/.../settings/routes.py:86-89` | Un `user` recibe 403 en cada visita a Biblioteca; la UI cae a `quota_mb=512`/`usedMb=0` en silencio | `GET /api/v1/settings/system` es solo `admin` y la vista lo consume para todos | Exponer cuota de solo lectura a cualquier autenticado (o endpoint propio) y manejar el error | M | CORROBORATED |
| `T07-N09` | **MEDIA** | `ImportReviewView.tsx:390,399,419-421`; `:221-223` | Borrado optimista sin rollback (la fila desaparece aunque el DELETE falle); `mutateAsync` sin `catch` (rechazo no manejado); «Guardar lote» falla en silencio | Se asume éxito y se descarta el error; `catch {}` vacío | `try/catch` con mensaje, restaurar fila si falla y `await` en las mutaciones; error visible en «Guardar lote» | M | CORROBORATED |
| `T07-N10` | **MEDIA** | `backend/.../ingestion/routes.py:824-832` | `confirm-batch` confirma cualquier id sin comprobar existencia de `Receipt` ni estado `draft`; ids inexistentes se ignoran en silencio | `continue` sin validación; sin `JOIN receipts` | Exigir `Receipt` y `review_status == "draft"`, devolver no encontrados y no forzar confirmados | S | CORROBORATED |
| `T07-N11` | **MEDIA** | `backend/.../contracts/routes.py:13-14`; `backend/.../ingestion/routes.py:546-547`; `backend/.../ingestion/app_factory.py:14-27` | Dos handlers `DELETE /api/v1/documents/{id}` con el mismo `route.name`, ruta y método: warning de `operationId` duplicado y handler de `contracts` inalcanzable que no borra el archivo físico | Restos de F01 no retirados al llegar F02; se parcheó el orden con un `insert(0)` | Eliminar la ruta de `contracts`, conservar solo la de ingesta y regenerar OpenAPI/contracts | S | CORROBORATED |
| `T07-N12` | **MEDIA** | `backend/.../search/service.py:146-151`; `query_service.py:241-248`; `receipts/service.py:119` | `search`/`query` no exigen `JOIN receipts` (sí `list_documents`): un confirmado sin recibo sigue apareciendo; además el chunk de resumen (`chunk_index=1_000_000`) es citable como fragmento OCR | Filtro por `review_status` sin join; el resumen se indexa como chunk normal | Exigir `Receipt` en ambos canales y excluir `_SUMMARY_CHUNK_INDEX` de citas/hits (o marcarlo como resumen) | M | CORROBORATED |
| `T07-N13` | **MEDIA** | `frontend/src/features/team/TeamView.tsx:107-109,114,188`; `backend/.../auth/schemas.py:9,24`; `backend/.../users/routes.py:19-24` | Crear usuario con contraseña < 12 da error genérico; el contador «X de 4 activos» y el límite cuentan usuarios **inactivos** | El frontend solo exige no vacío y usa `members.length` (incluye inactivos) | Validar ≥ 12 y contar `is_active`; alinear mensajes con `USER_LIMIT_REACHED` | S | CORROBORATED |
| `T07-N14` | **MEDIA** | `frontend/src/features/viewer/ReceiptEditor.tsx:85-90,112`; `backend/.../receipts/schemas.py:12,15,86` | `customer_doc_type` es texto libre en UI pero `Literal` en backend; montos con >2 decimales pasan el cliente y fallan con error genérico | Validación de cliente copiada del modelo viejo, no del DTO actual | `select` para el enum y regex de 2 decimales (o validación servidor→mensaje por campo) | S | CORROBORATED |
| `T07-N15` | **MEDIA** | `frontend/src/features/evals/EvalsView.tsx:112,186-188,213-223` | Un fallo al cargar métricas se muestra como «esta corrida aún no tiene métricas»; ejecutar corrida no da feedback de error; `status` se pinta crudo | Falta rama `isError`; `mutateAsync` sin `catch`; sin i18n del estado | Rama de error explícita, `catch` con mensaje y traducción de `status` | S | CORROBORATED |
| `T07-N16` | **BAJA** | `ImportReviewView.tsx:202,208-224` | `ObjectURL` de miniaturas nunca se revoca; el efecto asíncrono puede resolver tras desmontar | Caché en `useRef` sin cleanup | Revocar en `useEffect` de desmontaje y descartar respuestas tardías | S | CORROBORATED |
| `T07-N17` | **MEDIA** | `backend/.../domain/citations.py:31,96-116`; `frontend/src/features/query/QueryPanel.tsx:152-154`; `ReceiptEditor.tsx:427-429`; `EvalsView.tsx:112` | En inglés la respuesta/citas conservan «pág.», «chars» y la respuesta vacía en español; el tipo de comprobante y el estado se muestran sin traducir | Textos de presentación generados en dominio y valores de enum pintados crudos | Devolver claves/códigos y traducir en UI; `t()` para `receipt_type` y `status` | S | CORROBORATED |
| `T07-N18` | **BAJA** | `frontend/src/features/profiles/ProfilesView.tsx` (sin ruta); `shared/api/hooks.ts:385-426`; `shared/domain/rbac.ts:35`; `dictionaries.ts` (`nav.profiles`, `view.profiles.*`, `profiles.*`); `SearchFilters.tsx:91-104` | Código muerto de Perfiles y control «Perfil» duplicado junto a «Tipo de comprobante» | Retirada de IMP-T02 incompleta | Borrar vista/hooks/claves muertos y el selector legacy | M | CORROBORATED |
| `T07-N19` | **BAJA** | `frontend/src/features/shell/Topbar.tsx:62-71`; `App.tsx:125`; `TeamView.tsx:259-260`; `LibraryView.tsx:303`; `DocumentView.tsx:442-446` | Hamburguesa inerte en `/login`; dos cabeceras «Acciones» en Equipo; `aria-label` de paginación = «Comprobante»; «Campos guardados» persiste al editar | Controles copiados/estado no reseteado | Ocultar hamburguesa sin sesión, corregir cabeceras, clave de paginación y resetear `saved` | S | CORROBORATED |
| `T07-N20` | **BAJA** | `backend/.../ingestion/routes.py:746-747,798-800`; `frontend/src/features/library/UnreadableReviewView.tsx:42-61` | Imagen JPEG servida como `image/png`; `Content-Disposition` interpola el nombre sin sanear comillas; al reintentar ilegible se filtra el `ObjectURL` anterior | Rama de preview hardcodea el MIME; se reutiliza el filename sin escape; el efecto no revoca el anterior | Usar `Image.MIME`/`detected_format`, sanear cabecera y revocar URL previa en el cambio de `fileKey` | S | CORROBORATED |

---

## 4. Detalle de los hallazgos nuevos de mayor impacto

### 4.1 `T07-N01` — La importación por carpeta no crea borradores · ALTA

- **Activo/escenario:** contrato UX aprobado `draft/confirmed` (AGENTS §1, `P-05-IMP4`): «los borradores no aparecen en Inicio, Biblioteca ni Búsqueda hasta pulsar Guardar». Un `admin`/`user` importa una carpeta y vuelve a Inicio.
- **Evidencia:** `LibraryView.tsx:137-143` envía `{folder_path, recursive, profile_id}`; `ImportFolderRequest.as_draft` existe y vale `False` por defecto (`ingestion/schemas.py:110`); `folder_import.py:342` persiste `"draft" if payload.as_draft else "confirmed"`.
- **Impacto:** los documentos importados aparecen de inmediato en Inicio/Biblioteca/Búsqueda (todos los listados exigen `confirmed`), el «Guardar lote» queda sin efecto real y se rompe la separación revisión/confirmación que el bloque `IMP4` aprobó. Efecto secundario: `confirm-batch` confirma lo ya confirmado (`T07-N10`).
- **Recomendación:** `REMEDIATE` en el bloque correctivo único. `as_draft: true` explícito en el cliente y prueba de integración «importar → 0 en `GET /api/v1/documents` y en `GET /api/v1/receipts/summary` → Guardar lote → N».

### 4.2 `T07-N02` — «Volver a cargar» destruye el documento · ALTA

- **Evidencia:** `ImportReviewView.tsx:336-395`; la rama `else if (row.documentId)` de `:389-392` solo se alcanza para filas `ok/warnings`, y el `file` elegido en el input de `:337-341` se ignora. Botones en `:584-591`.
- **Impacto:** acción destructiva sin diálogo ni confirmación, disfrazada de recarga; el usuario pierde el documento importado (BD) y su archivo. Es el único flujo del lote donde una etiqueta no destructiva borra datos.
- **Recomendación:** `REMEDIATE` (ALTA). Reutilizar el flujo de `failed/skipped` (subir y sustituir) para todas las filas con `documentId`; reservar el borrado a «Eliminar» con confirmación (patrón `ReceiptDeleteButton`/`viewer.delete`).

### 4.3 `T07-N03` — Las citas no son verificables en el visor · ALTA

- **Evidencia:** `CitationLink.tsx:19-25` deduce el chunk con `citation.match(/\d+/g)` y toma el **último** número (la cadena incluye `chars a-b` y el `snippet`, con importes/RUC); `:38` genera `?page=&chunk=`. `DocumentView` no importa `useSearchParams` (grep en `frontend/src` solo lo encuentra en `UnreadableReviewView`). El DTO `SearchResult`/`Citation` no lleva `chunk_index` (`search/schemas.py:23-29,53-58`).
- **Impacto:** el requisito central «búsqueda con citas `[comprobante, página, fragmento]`» se degrada a un enlace decorativo: siempre abre la página 1 (además de `T07-B03`) y nunca resalta el fragmento. La cita textual sigue siendo correcta, pero no verificable por navegación.
- **Recomendación:** `REMEDIATE`. Exponer `chunk_index`/`char_start`/`char_end` en los DTO, pasar `chunk` desde `ResultCard`/`QueryPanel`, y en `DocumentView` seleccionar página + `scrollIntoView`/resaltado del fragmento. Corregir también `deriveChunk` (eliminar la heurística).

### 4.4 `T07-N04` — El canal semántico no tiene índice en producción · ALTA

- **Evidencia:** no existe ningún `embedding_vector =` en `backend/app` fuera de `modules/evals/harness.py:258`; ingesta (`ingestion/routes.py:342-364`), import por lote (`folder_import.py:381-394`) y re-extracción (`ingestion/routes.py:179-217`) crean `DocumentChunk` sin vector. `search/service.py:153-155` y `query_service.py:263-266` descartan `raw_vector is None`.
- **Impacto:** con un producto real, `mode=semantic` devuelve 0 candidatos y `hybrid` se comporta como `lexical` sin avisar (`search/service.py:207-212` fuerza `use_lexical` cuando el adaptador no está). El ADR-002/`RF-05` prometen recuperación híbrida con embeddings locales. Los E2E de búsqueda pasan porque el corpus de pruebas/evals inyecta vectores (`tests/integration/search/conftest.py:292`), no porque el producto los genere.
- **Recomendación:** `REMEDIATE` (o decisión explícita de Lino si se acepta «léxica solamente» — requeriría `G-10`, que no existe). Implementar indexación en la misma transacción de creación/sustitución de chunks (con `run_in_threadpool` y fallback si el modelo no está), más un backfill idempotente; medir latencia. Prueba de regresión: «sinónimo no presente literalmente» recupera.

### 4.5 `T07-N05` + `T07-N08` — La cuota miente y el `user` recibe 403 · ALTA / MEDIA

- **Evidencia:** `LibraryView.tsx:78-80` lee `settings.used_mb` (no existe; el DTO expone `used_bytes`, `quota_bytes`, `usage_ratio` en `settings/schemas.py:15-26`); `SystemTab.tsx:55` recibe `usedMb = 0` por defecto y `SettingsView.tsx:109` no lo pasa; `LibraryView.tsx:72` llama `GET /api/v1/settings/system` que exige `require_admin` (`settings/routes.py:86-89`).
- **Impacto:** la barra de cuota muestra siempre «0 MB de N MB usados»; la alerta del 85 % y el bloqueo del 100 % nunca se activan en UI (sí en backend con 413). Para `user`, además, hay un 403 en cada visita y el fallback silencioso a 512 MB. Es un control de producto exigido (`RF-09`) que no funciona.
- **Recomendación:** `REMEDIATE`. Calcular MB desde `used_bytes` (o consumir `usage_ratio`), pasar `usedMb` a `SystemTab`, y dar a `user` una lectura acotada de cuota (endpoint propio o ampliar el GET a `current_user` con solo campos de uso). Añadir pruebas de 85 %/100 % y de `user` sin 403.

### 4.6 `T07-N06` — Estado del visor no se reinicia entre documentos · MEDIA

- **Evidencia:** `DocumentView.tsx:68-91` (estados locales), `:139-146` (cleanup solo al desmontar), `:93-101` (reset parcial: campos y página, no `previewUrl`/`viewMode`/`saved`/errores), `App.tsx:34-37` (`DocumentRoute` reutiliza la misma instancia). `loadPreview` (`:111-137`) no cancela la petición anterior y asigna `objectUrlRef` al resolver.
- **Impacto:** al navegar A→B se ve la imagen de A hasta que se pulse una pestaña; mensajes de guardado/borrado de A persisten en B; una respuesta lenta de A puede pisar la imagen de B y dejar un `ObjectURL` sin revocar (fuga). Relacionado con `T07-B01` (sin efecto de carga, el estado viejo nunca se corrige).
- **Recomendación:** `REMEDIATE`. `key={id}` en `DocumentView` (reset total) o efecto de reset por `documentId`; token de secuencia/`AbortController` por carga y revocación garantizada en `finally`/cleanup.

### 4.7 `T07-N07` — Paginación y filtro de Biblioteca engañan · MEDIA

- **Evidencia:** `LibraryView.tsx:71` (`useDocuments({page})`), `:182` (filtro local sobre `visibleRows`), `:245-255` («Todavía no hay documentos» si la página quedó vacía), `:302-322` (paginación con `total` del servidor).
- **Impacto:** con > 10 comprobantes, filtrar «Boletas» puede mostrar una página vacía aunque existan boletas en otras páginas; tras borrar la última fila de la última página se afirma que no hay documentos. Es un estado vacío que miente, justo el patrón crítico del task packet.
- **Recomendación:** `REMEDIATE`. Filtrar en servidor por `profile_id` (ya soportado por `GET /documents`) o aplicar el filtro sobre el conjunto completo; corregir `page` a la última válida cuando `items.length === 0 && total > 0`; estado vacío distinto para «sin resultados del filtro» y «sin documentos».

### 4.8 `T07-N09` — Borrado optimista y fallo silencioso en revisión de lote · MEDIA

- **Evidencia:** `ImportReviewView.tsx:390,399` (`void deleteDocument.mutateAsync(...)` sin `await/catch`), `:391,400` (fila eliminada antes de saber el resultado), `:419-421` (`catch {}` en «Guardar lote»).
- **Impacto:** si el DELETE devuelve 403/404/409 la fila desaparece de la UI pero el documento sigue en BD (contradicción UI↔BD, el defecto que `IMP4-T06` acaba de corregir en la dirección contraria); el rechazo de promesa queda sin manejar; el fallo de «Guardar lote» no produce ningún aviso.
- **Recomendación:** `REMEDIATE`. `await` + `try/catch`, restaurar la fila y mostrar clave i18n; deshabilitar «Guardar lote» mientras corre y mostrar error si falla.

### 4.9 `T07-N12` — Superficies de búsqueda sin `JOIN receipts` y chunk de resumen citable · MEDIA

- **Evidencia:** `search/service.py:146-151` y `query_service.py:241-248` filtran solo `Document.review_status == "confirmed"`; en cambio `list_documents` (`ingestion/routes.py:456-460`) y `build_summary` (`receipts/service.py:357-376`) exigen `Receipt`. El resumen se guarda con `chunk_index = 1_000_000` (`receipts/service.py:31,119`) y entra en ambos canales (FTS + semántico).
- **Impacto:** un documento confirmado sin recibo (legacy o confirmado por `confirm-batch`) puede aparecer en Búsqueda/Consulta y no en Biblioteca/Inicio; una cita puede apuntar al chunk sintético `1000000`, que no es un fragmento OCR y no existe en la página.
- **Recomendación:** `REMEDIATE`. Añadir `JOIN receipts` a las dos consultas (o validar `document.receipt is not None` al construir candidatos) y excluir `_SUMMARY_CHUNK_INDEX` de los hits citables (dejarlo solo para match léxico interno o etiquetarlo como resumen sin cita).

### 4.10 `T07-N11` — Handler DELETE duplicado (resto legacy) · MEDIA

- **Evidencia:** `contracts/routes.py:13-14` y `ingestion/routes.py:546-547` definen `delete_document` con el mismo prefijo de documentos y `DELETE /api/v1/documents/{document_id}`; `app_factory.py:14-27` inserta una tercera copia al inicio para forzar precedencia. El `openapi-v1.json` solo publica una operación (gana la última registrada), pero ambas rutas con `include_in_schema=True` comparten `route.name`, ruta y método → `operationId` idéntico y el warning de FastAPI.
- **Impacto:** ruido conocido en logs; si el orden de rutas cambia, el handler de `contracts` borra la fila sin borrar el archivo físico (huérfano de almacenamiento) y con otro código de error (`NOT_FOUND` en vez de `DOCUMENT_NOT_FOUND`). Es código muerto con semántica distinta, no inocuo.
- **Recomendación:** `REMEDIATE`. Eliminar `contracts/routes.py` y el parche `_install_f02_delete_precedence`, conservar solo la ruta de ingesta, regenerar OpenAPI/TS y ejecutar la guardia de contratos.

---

## 5. Estado de los diferidos y recomendación de alcance

| Diferido | Estado verificado en `HEAD 8f12288` | Evidencia | ¿Bloque correctivo? |
|---|---|---|---|
| `D03` ítems vacíos como «-» | **Abierto** | `receiptModel.ts:186` `description: item.description.trim() \|\| "-"` | **Sí** — S: bloquear/omitir líneas vacías y validar en servidor |
| `D06` favicon 404 | **Abierto** | `frontend/index.html` sin `<link rel="icon">`; no existe `frontend/public/` | **Sí** — S: favicon + `<link>` |
| `D07`/`D09` cookie vs bearer | **Abierto** | `client.ts:170-196` (token en storage, solo Bearer en `Authorization`), `auth/routes.py:69-77` (cookie HttpOnly emitida), `current_user` acepta ambas (`dependencies.py:53-61`) | **Sí, con decisión** — M: una sola fuente (recomendado Bearer) o cookie-first; TDD + Tester |
| `D08` aviso genérico de importación | **Abierto** | `LibraryView.tsx:151-153` mapea todo a `IMPORT_NETWORK_ERROR_KEY` (`importFolder.ts:47`); además `reasonTranslationKey` no cubre `UNREADABLE_FILE`, `NOT_A_REGULAR_FILE`, `FOLDER_UNREADABLE`, `INVALID_UPLOAD`, `PERSISTENCE_FAILED`, `BATCH_TOO_LARGE`, `BATCH_TIME_BUDGET_EXCEEDED` (`importFolder.ts:11-27` vs `ingestion/schemas.py:78-99`) | **Sí** — M: mensaje por causa + completar el mapa |
| `U03` consulta vacía | **Abierto** | `SearchView.tsx:70` dispara `POST /search` en el montaje con `query=""`; `:130-134` muestra «Sin coincidencias» antes de buscar; `QueryPanel.tsx:51-63` envía `question=""` | **Sí** — S: bloquear envío vacío y estado inicial neutro |
| `U05` mensajes de corruptos | **Abierto** | `uploadErrorKey` (`receiptModel.ts:194-207`) solo distingue 3 códigos; PDF 0 bytes/falso/truncado cae en `state.error.title` o en el mensaje de extensión | **Sí** — S/M: códigos `INVALID_UPLOAD`/`UNREADABLE_RECEIPT` con mensaje específico |
| `OBS-IMP4-02` evidencias E2E a `IMP2/evidence` | **Abierto** | `tests/e2e/run_battery.py:52` (`EVIDENCE = .../IMP2/evidence`) | **Sí** — S: parametrizar a `IMP4/evidence` (solo tooling, sin producto) |

**Recomendación de alcance:** un **único bloque correctivo** antes de `P-05b` con, en este orden: (1) `T07-B01`/`B02`/`B03` + `T07-N01`/`N02`/`N06` (visor y lote, alto impacto y bajo esfuerzo), (2) `T07-N03`/`N12` (citas verificables + coherencia `Receipt`), (3) `T07-N05`/`N08` + `N07`/`N09`/`N13`/`N14`/`N15` (estados y validaciones), (4) `T07-N11` + `N18` (limpieza y contratos), (5) diferidos `D03`/`D06`/`D08`/`U03`/`U05`/`OBS-IMP4-02`, (6) `D07`/`D09` con decisión explícita de Lino. `T07-N04` (embeddings) es el único de esfuerzo `L`: si no entra en el bloque, debe registrarse como deuda con decisión de Lino (`G-10`) y **no** presentarse como «búsqueda híbrida operativa».

---

## 6. Riesgos de regresión y límites de la revisión estática

**Riesgos de regresión al corregir:**

- **Visor** (`B01`/`B02`/`B03`/`N06`): un efecto mal dependenciado puede provocar bucles de `preview` o doble petición por página; requiere `AbortController`/token y prueba de que cambiar pestaña no vuelve a pedir la imagen. Tocar `DocumentView` afecta a `IMP4-T02/T06` y a S19/S36/S40 del Gate E2E.
- **Lote** (`N01`): cambiar a `as_draft: true` altera los conteos esperados por los escenarios E2E de importación (los documentos dejarán de aparecer en Biblioteca antes de «Guardar lote»); hay que actualizar las aserciones del arnés, no relajarlas.
- **Citas** (`N03`/`N12`): añadir campos al DTO obliga a regenerar `openapi-v1.json`, `schema.ts` y `contracts-manifest.json`; la guardia de contratos (4/4) debe seguir en verde. Excluir el chunk de resumen puede reducir hits léxicos esperados en pruebas de búsqueda por RUC.
- **Cuota** (`N05`/`N08`): abrir `GET /api/v1/settings/system` a `user` cambia el contrato de autorización; alternativa más segura es un endpoint de solo lectura de uso. Verificar que `SystemTab` siga siendo solo `admin`.
- **Embeddings** (`N04`): indexar en la ingesta añade latencia y CPU; el modelo debe existir localmente (sin dependencias nuevas, `G-8`). Un backfill debe ser idempotente y no bloquear el arranque.
- **Auth** (`D07`/`D09`): unificar sesión puede invalidar tokens/cookies y romper los E2E de login; requiere pruebas de expiración, logout y 401.

**Límites (lo que necesita la vía A del Tester):**

- No se ejecutó el producto: no se confirmó en vivo el 403 de `user` en Biblioteca, el warning de OpenAPI, ni el `used_mb` en el DOM. Están probados por código, no por ejecución.
- La ausencia de embeddings se demostró por ausencia de escrituras en `backend/app`; si la BD local tuviera vectores de pruebas previas, un `semantic` podría devolver algo. El Tester debe subir un comprobante nuevo y consultar un sinónimo.
- El comportamiento de citas (página/fragmento) y el resalte requieren navegador real; aquí solo se prueba que el destino ignora la query y que la heurística del chunk es incorrecta.
- No se evaluó rendimiento ni accesibilidad visual (contraste, overflow móvil, focus visible): corresponden a `browser-qa`/`impeccable` en la vía A.
- No se recorrió historial Git ni refs remotas; el escaneo es del árbol en `HEAD 8f12288`.
- El dictamen funcional `PASSED`/`NO-PASSED` es del Tester; este informe es insumo, no cierre.

---

## 7. Controles verificados y cobertura no ejecutada

**Controles presentes (estático):**

- `list_documents` exige `JOIN receipts` y `review_status = "confirmed"` (`ingestion/routes.py:456-460`); `build_summary` hace lo mismo (`receipts/service.py:357-376`).
- `reextract` exige `Receipt` (`ingestion/routes.py:650-652`) y no altera `review_status`; `confirm-batch` sí está protegido por origen (`:822`), aunque le falta la validación de `T07-N10`.
- Borrado: `admin` o propietario en backend (`ingestion/routes.py:556-557`, `domain/rbac.py:39-42`) y `canDelete` en UI (`DocumentView.tsx:281,395`; `LibraryView.tsx:290`).
- `require_admin` en usuarios, `GET/PATCH /api/v1/settings/system` y respaldo (`users/routes.py:19-31`; `settings/routes.py:86-101,164-169`).
- RBAC de navegación: `/team` es `adminOnly` en `nav-items.ts:21` y `Sidebar.tsx:14`; un `user` que fuerza la ruta ve solo lectura (`TeamView.tsx:133-150`); Evals oculta «Ejecutar corrida» con `canRun` (`EvalsView.tsx:132,181-196`).
- `StrictMode`: las claves de un solo uso están protegidas contra el doble efecto (`UnreadableReviewView.tsx:34-61` con `recoveredRef`; `ImportReviewView.tsx:203,234-242` con `hydratedRef`); no se detectó doble consumo ni `ObjectURL` doble.
- Origen protegido en escrituras sensibles (`main.py:66-88`; `require_cookie_write_origin` en import/reextract/confirm-batch).
- Sanitización de nombres y de textos de error; `SafeHighlight` no inyecta HTML; `X-Content-Type-Options: nosniff` en preview/descarga.
- Secretos: no se leyó ni se imprimió ningún valor; no hay claves externas (`G-5` intacto).

**No ejecutado:** servidores, Playwright, consultas a BD real, generación de OpenAPI en vivo, pruebas de carga, dependencias, Docker, LLM reales, `%TEMP%`, `temporary/` (intacto), `git push` (no ejecutado).

---

## 8. Conclusión y recomendación

- **Dictamen:** `READY_WITH_CONCERNS`.
- **Bloqueantes funcionales para la aceptación de Lino:** `T07-B01`, `T07-B03`, `T07-N01`, `T07-N02`, `T07-N03`, `T07-N04`, `T07-N05`/`N08` (7 `ALTA`). Los `MEDIA` deben entrar en el mismo bloque correctivo; los `BAJA` pueden agruparse en el pulido final.
- **Sin `CRÍTICA`, sin `RIESGO ACEPTADO` y sin `G-10`:** ninguna observación se marca como aceptada; `T07-N04` requiere decisión explícita de Lino si no se corrige antes de `P-05b`.
- **Siguiente paso:** el Architect consolida este informe con la vía A (`IMP4-T07-audit-tester.md`) en `reports/verification/P05-IMP4-full-audit-architect.md` y define el alcance del bloque correctivo único. El Tester debe confirmar en vivo los `INDICATIVE` (403 de cuota, semántica sin vectores y navegación de citas) antes de declarar cualquier cierre.

---

**Ruta del reporte:** `reports/audits/IMP4/IMP4-T07-auditor.md`
**Cobertura Git:** árbol de trabajo en `HEAD 8f12288`; sin historial ni refs remotas.
**P4 = 0:** sin rutas absolutas del host, sin secretos y sin datos reales.
