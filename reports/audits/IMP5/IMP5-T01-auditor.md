# Auditoría PRE — `IMP5-T01` (backend: embeddings, cookie `HttpOnly`, cuota, citas y consistencia)

- **Tarea:** `IMP5-T01` · **Bloque:** `P-05-IMP5` · **Riesgo:** `3` (Auditor PRE/POST obligatorio)
- **Rol:** `Auditor` independiente (solo lectura; sin editar producto, tests, contratos ni reportes existentes)
- **Base auditada:** `HEAD 4f29683` (`docs(IMP4-T07): audita producto completo y prioriza bloque correctivo`)
- **Fecha:** `2026-11-28` · **P4 = 0** · 100 % datos sintéticos · Sin secretos
- **Dictamen PRE:** **`READY_WITH_CONCERNS`** — diseño viable, con **4 condiciones bloqueantes** (`C-01`, `C-02`, `C-03`, `C-06`) que deben resolverse antes de escribir/commitear el bloque afectado.
- **Inventario:** 0 `CRITICAL` · 4 `HIGH` · 7 `MEDIUM` · 5 `LOW` · **0 `RIESGO ACEPTADO`** (no existe `G-10`).

---

## 1. Alcance y método

**Leído (solo lectura):**

- Gobernanza: `AGENTS.md`, `STATE.md`, `.agents/roles/auditor.md`, `.agents/skills/security-audit/SKILL.md` y su referencia de lentes.
- Encargo: `reports/implementation/IMP5/IMP5-T01-task.md`, `docs/sdd/packages/P-05-IMP5-full-audit-remediation.md`, `reports/verification/P05-IMP4-full-audit-architect.md`, `reports/audits/IMP4/IMP4-T07-auditor.md`.
- Producto: `backend/app/**` (auth, dependencias, main, ingestion, receipts, search, settings, users, contracts, adapters de embeddings/almacenamiento, modelos y migraciones) y puntos de contacto del frontend solo para evaluar la transición (`frontend/src/shared/api/client.ts`, `AuthProvider.tsx`).
- Pruebas y tooling: `tests/integration/{test_auth_rbac.py,ingestion/**,search/**}`, `tests/evals/**`, `tests/unit/test_{contract_guard,openapi_security_contract,full_api_mount}.py`, `tools/scripts/export-contracts.py`, `tools/scripts/check-hygiene.py`.

**Método:**

1. Lectura íntegra de cada flujo afectado y anclaje de toda condición a `archivo:línea`.
2. Búsqueda dirigida de rutas de escritura, `require_cookie_write_origin`, `localStorage`, `embedding_vector`, `JOIN receipts`, `_SUMMARY_CHUNK_INDEX`, `operation_id` y límites de cuentas.
3. Verificación cruzada backend ↔ pruebas ↔ contratos congelados (sin ejecutar servidores ni Playwright).
4. Diagnóstico de causa raíz y diseño de pruebas falsables (skill `root-cause-diagnosis`); la skill `security-audit` se usó para la superficie de sesión/CSRF, autorización y exposición de datos.
5. No se implementó ninguna corrección y no se emite dictamen funcional `PASSED`/`NO-PASSED`.

**Cobertura Git:** árbol de producto en `HEAD 4f29683`; el paquete y el task packet están sin versionar en el árbol de trabajo y se leyeron como encargo. No se recorrió historial ni refs remotas (`G-12` no autorizado).

**No ejecutado:** servidores, Playwright, base de datos real, generación en vivo de OpenAPI, benchmark, dependencias, Docker, LLM reales, `%TEMP%`, borrado de `temporary/`, `git push`.

---

## 2. Veredicto PRE

El diseño de `IMP5-T01` es **técnicamente viable y coherente** con `ADR-001`, `ADR-002` y `ADR-003`: la cookie ya existe con `HttpOnly`, `SameSite=Lax`, `path=/api/v1`, `Secure` condicionado a HTTPS y revocación por `session_version`; el middleware global ya bloquea escrituras con cookie sin `Origin`; el adaptador `FastEmbed` es perezoso; y el endpoint de cuota puede construirse sin abrir `settings/system`.

Pero **no puede cerrarse tal como está escrito** por cuatro razones:

1. **`C-01`** — `T01` cambia DTOs públicos (`chunk_index`, cuota, respuesta de `confirm-batch`) y el paquete prohíbe tocar contratos hasta `T02`; a la vez exige `export-contracts.py --check = 0` y guardia `4/4` al cerrar `T01`. Es aritméticamente imposible: el guard compara bytes regenerados contra los congelados.
2. **`C-02`** — añadir `JOIN Receipt` a `search`/`query` (M11) hace que **todas** las fixtures de búsqueda y el harness de Evals devuelvan 0, porque siembran `Document` sin `Receipt`.
3. **`C-03`** — `NullEmbeddingAdapter` devuelve tuplas vacías y el tipo `EmbeddingVector` rechaza cualquier longitud distinta de 384; si el helper asigna ese valor, la ingesta lanza excepción, hace rollback y **borra el archivo**: se pierde el documento.
4. **`C-06`** — `confirm-batch` confirma cualquier id existente, incluye borradores ajenos y documentos sin `Receipt`, sin estado `draft` ni política de propiedad.

Las condiciones `C-04`, `C-05`, `C-07`–`C-16` son **no bloqueantes para iniciar**, pero deben quedar resueltas antes del Auditor POST.

---

## 3. Condiciones `REMEDIATE`

> Severidad: `HIGH`, `MEDIUM`, `LOW`. Evidencia: `CORROBORATED` = el código prueba el hecho; `INDICATIVE` = requiere confirmación en vivo (Tester/T02). Ninguna condición se marca como aceptada.

### 3.1 Bloqueantes

#### `C-01` — Política de contratos de `T01` contradictoria · **HIGH** · BLOQUEANTE

- **Activo/escenario:** cierre y commit de `T01` con criterios `CA-02`/`CA-03`/`CA-04`.
- **Evidencia:** `reports/implementation/IMP5/IMP5-T01-task.md` §3 prohíbe tocar contratos y §4.4 exige «contratos 0 drift/guardia 4/4»; `tools/scripts/export-contracts.py:120-144` regenera OpenAPI desde la app viva y compara bytes; `tests/unit/test_contract_guard.py:29-36` valida hashes del manifiesto. `T01` añade `chunk_index` a `SearchResult`/`Citation` (`backend/app/modules/search/schemas.py:23-29,53-58`), un endpoint/esquema de cuota y una respuesta tipada de `confirm-batch`, por lo que `openapi-v1.json` y `schema.ts` cambian inevitablemente.
- **Impacto:** el guard falla al cerrar `T01`; el commit queda bloqueado por «sin reportes, no hay commit» y por `CA-10`; o se commitea con drift conocido, lo que degrada la garantía contractual.
- **Probabilidad:** alta. **Confianza:** alta (`CORROBORATED`). **Cobertura:** suficiente (estático).
- **Recomendación `REMEDIATE`:** decidir antes de tocar DTOs entre:
  - **(A, recomendada)** autorizar a `T01` a regenerar `openapi-v1.json`, `schema.ts` y `contracts-manifest.json` al cierre; `T02` pasa a verificar + cablear frontend. Actualizar propiedad de archivos y §4.4 del task packet.
  - **(B)** mover los cambios públicos de `A05`, cuota y `confirm-batch` a `T02`; pero entonces `T01` no puede declarar `CA-02`/`CA-03`.
  - **(C)** commit con drift esperado: **no aceptable** sin excepción explícita de Lino (`G-9`) y sin `G-10`.
- **Prueba exigida:** al cierre de `T01`, `uv run --project backend python tools/scripts/export-contracts.py --check` = 0 y guardia `4/4` (si se elige A); si se elige B, el Tester no puede contar `CA-02`/`CA-03` como cumplidos.

#### `C-02` — `M11` (`JOIN Receipt`) rompe las fixtures de búsqueda y Evals · **HIGH** · BLOQUEANTE

- **Activo/escenario:** búsqueda léxica/semántica/híbrida y consulta con corpus existente; Evals de recuperación.
- **Evidencia:** `backend/app/modules/search/service.py:31-41` y `:146-151`, `backend/app/modules/search/query_service.py:39-49` y `:241-249` solo filtran `review_status`; al añadir `JOIN receipts`, `tests/integration/search/conftest.py:204-295` siembra `Document` **sin `Receipt`** y `backend/app/modules/evals/harness.py:221-261` hace lo mismo. Las fixtures usan perfiles `invoice`/`contract`/`note`, mientras `receipts.receipt_type` solo admite `boleta`/`factura` (`backend/app/adapters/db/models.py:176-181`).
- **Impacto:** los tests de búsqueda/consulta y las métricas de Evals pasan de resultados reales a 0; el Developer podría «arreglarlo» relajando el JOIN o excluyendo documentos, que es justo el defecto que `M11` corrige. También desaparecerían documentos legacy sin recibo (deseado) pero sin prueba de transición.
- **Probabilidad:** alta. **Confianza:** alta (`CORROBORATED`). **Cobertura:** suficiente.
- **Recomendación `REMEDIATE`:** actualizar las fixtures para crear un `Receipt` por documento confirmado (mapeando `receipt_type` a `boleta`/`factura` y manteniendo `Document.profile_id` para los filtros), o sembrar receipts equivalentes en el harness de Evals. Añadir pruebas explícitas: documento con `Receipt` aparece; documento sin `Receipt` se excluye en léxico, semántico, híbrido y query; `build_summary` y `list_documents` siguen coherentes. No relajar el JOIN.
- **Prueba exigida:** `P-15`–`P-20` (abajo) y suite de Evals en verde con el nuevo sembrado.

#### `C-03` — Fallo de vectorización puede perder el documento · **HIGH** · BLOQUEANTE

- **Activo/escenario:** subida, lote, re-extracción y edición con `semantic_enabled=true` o con adaptador no disponible.
- **Evidencia:** `backend/app/adapters/embeddings/null_adapter.py:11-18` devuelve `[()]`; `backend/app/adapters/db/types.py:27-37` lanza `ValueError` si el vector no tiene 384 valores finitos; `backend/app/modules/ingestion/routes.py:342-364` crea chunks y `:367-372` hace rollback + `storage.delete(...)` ante cualquier excepción. Un helper que asigne el resultado del adaptador sin validar provoca `500` y pérdida del archivo.
- **Impacto:** disponibilidad de datos: el comprobante se rechaza aunque el OCR y la extracción hayan sido correctos. Con `NullEmbeddingAdapter` el fallo sería sistemático en tests/CI sin caché.
- **Probabilidad:** alta si no se diseña la guarda. **Confianza:** alta (`CORROBORATED`). **Cobertura:** suficiente.
- **Recomendación `REMEDIATE`:** una sola abstracción (`app/adapters/embeddings/runtime.py` o `app/core/embedding_index.py`) que: (1) compruebe `available()` de forma segura y memorice el fallo; (2) valide `len(vector) == VECTOR_DIMENSIONS` y finitud; (3) capture **toda** excepción del adaptador; (4) deje `embedding_vector=None` y permita persistir el documento. La vectorización nunca debe condicionar la transacción del documento. Prohibido importar ONNX en import de módulo y prohibido pasar `Session` al threadpool.
- **Prueba exigida:** `P-07`, `P-08`, `P-09`, `P-10` (Null, adaptador que lanza, vector corto/NaN, `semantic_enabled=false`): en todos, `POST /api/v1/documents` = `201`, documento/receipt/chunks persistidos, archivo presente y vectores `None` cuando corresponde.

#### `C-06` — `confirm-batch` sin estado, `Receipt` ni propiedad · **HIGH** · BLOQUEANTE

- **Activo/escenario:** confirmación de borradores desde `/import-review` por `admin` y `user`; integridad de estados.
- **Evidencia:** `backend/app/modules/ingestion/routes.py:809-838` recorre ids, ignora inexistentes y hace `review_status="confirmed"` sin comprobar `draft`, `Receipt` ni `uploaded_by`; `:493-502` permite leer cualquier documento (incluido `draft`) a cualquier autenticado; `:556-557` solo protege el borrado. `ConfirmBatchRequest` (`:805-806`) no tiene tope, deduplicación ni rechazo de lista vacía.
- **Impacto:** un `user` puede confirmar borradores de otro usuario o documentos sin recibo; se crean estados inconsistentes que luego desaparecen de listados/búsqueda; una lista enorme produce N consultas y puede agotar el request.
- **Probabilidad:** media-alta. **Confianza:** alta (`CORROBORATED`). **Cobertura:** suficiente.
- **Recomendación `REMEDIATE`:** `Field(min_length=1, max_length=200)` en la lista, deduplicación preservando orden, una sola consulta `select(Document).where(Document.id.in_(...))` con `JOIN Receipt`, exigir `review_status == "draft"`, política explícita: `admin` confirma cualquiera; `user` solo `uploaded_by == user.id`; devolver `ignored_ids` para inexistente, ya confirmado, no `draft`, sin `Receipt` o de otro propietario; respuesta tipada `{confirmed, document_ids, ignored_ids}`; actualizar las pruebas existentes `tests/integration/ingestion/test_review_status.py:240-290` (hoy afirman `set(body) == {"confirmed","document_ids"}`).
- **Prueba exigida:** `P-21`–`P-25`.

### 3.2 No bloqueantes (obligatorias antes del POST)

#### `C-04` — CSRF: middleware global cubre, pero falta defensa en profundidad y prueba exhaustiva · **MEDIUM**

- **Activo/escenario:** toda escritura autenticada por cookie.
- **Evidencia:** `backend/app/main.py:66-88` aplica un middleware global a `POST/PUT/PATCH/DELETE` bajo `/api/v1/`; `backend/app/core/dependencies.py:97-103` implementa `require_cookie_write_origin`. Solo tres rutas lo invocan explícitamente: `ingestion/routes.py:406` (import-folder), `:646` (reextract), `:822` (confirm-batch). **No lo invocan:** `ingestion/routes.py:232` (upload), `:546` (delete), `:598` (patch fields), `:608` (patch receipt); `users/routes.py:27,57,93`; `settings/routes.py:96,164`; `evals/routes.py:67`; `auth/routes.py:81` (logout) y `:128` (preferences).
- **Impacto:** hoy no hay bypass porque el middleware es global, pero cualquier router futuro montado fuera de `/api/v1`, cambio de prefijo o retirada del middleware deja escrituras sin CSRF. El literal `"doclenz_session"` (`main.py:74`) duplica `SESSION_COOKIE` (`core/dependencies.py:18`) y el prefijo `/api/v1/` ignora `settings.api_prefix` (`core/config.py:22`).
- **Probabilidad:** baja hoy / media a futuro. **Confianza:** alta. **Cobertura:** suficiente.
- **Recomendación `REMEDIATE`:** o bien añadir `require_cookie_write_origin` a las rutas enumeradas, o bien declarar el middleware como único gate con un test parametrizado que recorra **todas** las rutas de escritura y verifique `403` sin `Origin`/con `Origin` inválido y no `403` con el origen permitido. En ambos casos: usar `SESSION_COOKIE` y `api_prefix` en el middleware. Mantener `SameSite=Lax`, `HttpOnly` y `Secure` condicionado a HTTPS.
- **Prueba exigida:** `P-02`–`P-05`.

#### `C-05` — El login sigue devolviendo `access_token` al navegador · **MEDIUM**

- **Activo/escenario:** sesión única `HttpOnly` en navegador; XSS.
- **Evidencia:** `backend/app/modules/auth/routes.py:78` devuelve `access_token`; el frontend lo persiste y lo envía desde `frontend/src/shared/api/client.ts:14,61-66,170-197,234-237`. Mantener Bearer para API/CLI es correcto, pero el navegador recibe el mismo token en el cuerpo del login.
- **Impacto:** un XSS puede exfiltrar el token durante el login y conservar acceso hasta 15 min (o el TTL vigente), aunque la cookie sea `HttpOnly`. No es CSRF, pero contradice el objetivo de «fuente única HttpOnly».
- **Probabilidad:** media. **Confianza:** alta. **Cobertura:** suficiente.
- **Recomendación `REMEDIATE`:** en `T02`, eliminar todo uso de `localStorage`/`Authorization` en el navegador y usar `credentials: "include"`/`withCredentials`; añadir prueba que escanee `localStorage` y el código. Opcionalmente, emitir `access_token` solo si el cliente declara `X-DocLenz-Client: api` (y devolver el resto de campos al navegador); si no se hace, registrar el residual y **proponer `G-10` a Lino** (no se acepta aquí).
- **Prueba exigida:** `P-01`, `P-06`, `P-11` + prueba frontend de `localStorage` vacío (T02).

#### `C-07` — Endpoint de cuota: ruta, esquema, redondeo y umbrales · **MEDIUM**

- **Activo/escenario:** `GET` de cuota para `admin` y `user`; configuración sensible.
- **Evidencia:** `backend/app/modules/settings/schemas.py:15-26` expone `storage_path`, `disk_free_bytes`, `reserve_bytes`, `llm_enabled`, `llm_provider`; `settings/routes.py:86-93` es solo `admin`; `local_quota.py:578-590` calcula `usage_ratio` y `warning_active`; `domain/quota.py:8` y `local_quota.py:18` duplican `0.85`; `settings/routes.py:34-48` **crea y commitea** la fila de settings desde un `GET`.
- **Impacto:** si se reutiliza `SystemSettingsResponse` para `user`, se filtra la ruta local y el estado del disco; si se monta `GET /api/v1/documents/quota`, el orden de rutas lo captura `GET /api/v1/documents/{document_id}` (`ingestion/routes.py:493`); el redondeo de `used_mb` y el borde 85/100 % pueden mentir.
- **Probabilidad:** media. **Confianza:** alta. **Cobertura:** suficiente.
- **Recomendación `REMEDIATE`:** usar `GET /api/v1/settings/quota` (preferido) o declarar `GET /api/v1/documents/quota` **antes** de `GET /api/v1/documents/{document_id}`; `current_user` (no `require_admin`); esquema estrecho exacto `{used_bytes, quota_bytes, used_mb, quota_mb, usage_ratio, alert_threshold, blocked}`; prohibido `storage_path`, `disk_free_bytes`, `reserve_bytes`, `llm_*`. Extraer un builder puro para testear umbrales con aritmética entera (`used*100 >= quota*85`, `used >= quota`), no con `float`; documentar redondeo (`used_mb = round(used_bytes / 1048576, 1)` o el elegido) y probarlo. No crear la fila en el `GET`; si falta, usar defaults de `Settings` sin commit. Un fallo de métricas → `503 STORAGE_METRICS_UNAVAILABLE` sin ruta ni detalles internos.
- **Prueba exigida:** `P-11`–`P-14`.

#### `C-08` — Exclusión del chunk resumen y recall de cabecera · **MEDIUM**

- **Activo/escenario:** citas verificables; búsqueda por RUC/emisor/importe.
- **Evidencia:** `receipts/service.py:31,99-124` crea el resumen con `chunk_index=1_000_000`; `search/service.py:31-41,146-151` y `query_service.py:39-49,241-249` lo incluyen; no hay filtro. Al excluirlo de hits se pierde el único chunk con campos editados que no estén en el OCR.
- **Impacto:** sin exclusión, una cita puede apuntar a un fragmento sintético que no existe en la página; con exclusión mal hecha, búsquedas por RUC podrían dejar de encontrar comprobantes cuyos datos solo viven en la cabecera editada.
- **Probabilidad:** media. **Confianza:** alta. **Cobertura:** suficiente.
- **Recomendación `REMEDIATE`:** constante única en un módulo neutral (no importar `receipts.service` desde `search`); excluir `1_000_000` en SQL léxico, selección semántica y `_load_chunk_rows`; prueba de que ningún hit/cita lo expone; prueba de que un RUC de cabecera sigue siendo recuperable por el texto OCR o, si no lo es, decisión explícita de producto (no silenciosa). Si el resumen se excluye de retrieval, **no vectorizarlo** (ahorra CPU) y documentar que `apply_receipt_patch` no re-vectoriza OCR.
- **Prueba exigida:** `P-16`, `P-17`, `P-26`.

#### `C-09` — Latencia, transacción, lote y backfill de embeddings · **MEDIUM**

- **Activo/escenario:** ingesta individual y lote; búsqueda híbrida sobre corpus existente.
- **Evidencia:** `ingestion/routes.py:342-364` añade chunks y hace `flush/commit`; `folder_import.py:305-311` ejecuta `store_stream` con el lock del almacenamiento durante la validación; `:60` fija 600 s de presupuesto; `fastembed_adapter.py:71-78` usa batch 64; solo `evals/harness.py:247-258` escribe vectores hoy. Las mediciones publicadas (`docs/architecture/00-overview.md:100`) son de consulta con 12 chunks, no de ingesta masiva.
- **Impacto:** vectorizar dentro de la transacción o del lock alarga el bloqueo de SQLite/almacenamiento; una carga inicial del modelo puede añadir segundos a la primera subida; el lote puede superar su presupuesto; los documentos previos quedan sin vector y la promesa «híbrida» solo aplica a documentos nuevos.
- **Probabilidad:** media-alta. **Confianza:** alta (estático); latencia real `INDICATIVE`. **Cobertura:** limitada (no se ejecutó benchmark).
- **Recomendación `REMEDIATE`:** calcular todos los vectores **antes** de mutar la sesión y **fuera** de `store_stream`/lock; un batch por documento/página; en `upload_document` (async) usar `run_in_threadpool`; no pasar `Session` al threadpool. Medir mediana y rango (frío/caliente) y registrarlo sin extrapolar. Contabilizar el tiempo en el presupuesto del lote o justificar por qué no. Definir backfill idempotente para documentos existentes **o** declarar explícitamente que la semántica aplica solo a documentos nuevos, con decisión de CTO/Lino (sin `G-10` no se acepta el residual). Probar el número de llamadas al adaptador (no una por chunk).
- **Prueba exigida:** `P-10`, `P-27`, `P-28`.

#### `C-10` — Alcance exacto de `M10` (`operation_id` duplicado) · **MEDIUM**

- **Activo/escenario:** ruta `DELETE /api/v1/documents/{id}`, OpenAPI y contratos.
- **Evidencia:** `backend/app/modules/contracts/routes.py:13-27` define el handler duplicado; `backend/app/main.py:13,100` incluye el router; `backend/app/modules/ingestion/app_factory.py:14-27,42` instala una tercera copia al inicio para forzar precedencia; el handler canónico está en `ingestion/routes.py:546-595` y sí borra el archivo y devuelve `DOCUMENT_NOT_FOUND`.
- **Impacto:** el duplicado genera warning de `operationId`; si cambia el orden, el handler de `contracts` borra la fila sin archivo y con otro código. Retirarlo cambia el registro de rutas y obliga a regenerar contratos en `T02`.
- **Probabilidad:** media. **Confianza:** alta. **Cobertura:** suficiente.
- **Recomendación `REMEDIATE`:** eliminar el handler y, si el módulo queda vacío, el router/import en `main.py`; eliminar `_install_f02_delete_precedence` y su llamada; conservar el handler de ingesta. Prueba: exactamente una ruta `DELETE` para ese path, `operationId` único, sin warning de FastAPI, borrado con cascada y `404 DOCUMENT_NOT_FOUND`. Ajustar `tests/unit/test_openapi_security_contract.py:36,52-56` y `tests/unit/test_full_api_mount.py:24` solo si el path/operación cambia (no debería).
- **Prueba exigida:** `P-25`, `P-26`.

#### `C-11` — `M04` sin cambio de contrato disruptivo · **LOW**

- **Activo/escenario:** `GET /api/v1/users` y límite de 4 cuentas activas.
- **Evidencia:** `users/routes.py:19-24` devuelve todos los usuarios; `auth/schemas.py:42-52` ya incluye `is_active`; los triggers SQLite/Postgres ya cuentan solo activos (`backend/alembic/versions/a7ef2dbdf480_core_persistence_schema.py:284-305`); `domain/rbac.py:6-36` contiene la política. El defecto vivo está en el frontend (`TeamView.tsx`, T03), no en el conteo de BD.
- **Impacto:** si `T01` filtra inactivos por defecto en `GET /api/v1/users`, `TeamView` pierde la posibilidad de mostrarlos y se rompe compatibilidad; si no se prueba, se puede «corregir» un límite que ya funciona.
- **Probabilidad:** baja. **Confianza:** alta. **Cobertura:** suficiente.
- **Recomendación `REMEDIATE`:** no cambiar el contrato por defecto; añadir pruebas de que un inactivo no cuenta, que tras desactivar se puede crear otro usuario y que el quinto activo devuelve `409 USER_LIMIT_REACHED`. Si se añade `include_inactive`/`active_only`, que el default preserve el comportamiento actual y se documente en `T02`.
- **Prueba exigida:** `P-24`.

#### `C-12` — `B08` MIME real y `Content-Disposition` saneado · **LOW**

- **Activo/escenario:** `/preview` y `/download`.
- **Evidencia:** `ingestion/routes.py:721-728` despacha por `document.mime_type`, pero `:731-757` devuelve siempre `image/png` para imágenes y `:754` interpola `original_filename` sin sanear comillas; `:798-802` añade `.png` al nombre del PDF sin sanear; `:522-526` ya sanea el `download` con fallback + RFC 5987; `:93-97` permite `"` y `;` en el nombre.
- **Impacto:** un JPEG se sirve como PNG (con `nosniff` puede no renderizar); un nombre con comillas puede romper el parámetro `filename`; no hay inyección CRLF porque los caracteres de control se eliminan, pero la cabecera queda mal formada.
- **Probabilidad:** media. **Confianza:** alta. **Cobertura:** suficiente.
- **Recomendación `REMEDIATE`:** derivar el MIME de `PIL.Image.MIME`/`image.format` (JPEG→`image/jpeg`, PNG→`image/png`; thumbnail y PDF renderizado→`image/png`), y sanear el nombre inline con el mismo criterio que `/download` (comillas y `;` fuera de `filename`, `filename*` para UTF-8). Mantener `X-Content-Type-Options: nosniff`.
- **Prueba exigida:** `P-28`.

#### `C-13` — Origen permitido en desarrollo y producción local · **MEDIUM**

- **Activo/escenario:** login y escrituras con cookie desde el navegador.
- **Evidencia:** `backend/app/core/config.py:27-30` solo permite `http://127.0.0.1:5173` y `http://localhost:5173`; el middleware exige `Origin` exacto (`main.py:71-87`). Si el SPA se sirve en otro puerto/host (`4173`, LAN, `vite preview`), el login y todas las escrituras devuelven `403`.
- **Impacto:** regresión de usabilidad difícil de diagnosticar; el E2E actual usa 5173, pero la validación de Lino podría usar otro origen.
- **Probabilidad:** media. **Confianza:** alta. **Cobertura:** suficiente.
- **Recomendación `REMEDIATE`:** verificar el origen real de la guía de arranque y documentarlo; probar login/escritura con cada origen permitido; no ampliar a `*`. Si se requiere otro origen, hacerlo configurable por entorno y probado, no implícito.
- **Prueba exigida:** `P-05` + escenario E2E de T04.

#### `C-14` — Evidencia con adaptador real vs. determinista · **MEDIUM**

- **Activo/escenario:** `CA-02` («búsqueda semántica/híbrida real»).
- **Evidencia:** `fastembed_adapter.py:80-87` intenta construir el modelo (y podría descargarlo si falta caché); `tests/integration/search/conftest.py:104-128` usa un adaptador determinista; `tests/integration/ingestion/conftest.py:166-182` no inyecta adaptador de embeddings. En CI sin caché, el adaptador real no está disponible.
- **Impacto:** un test que se salta el adaptador real no demuestra `CA-02`; un test que lo fuerza en CI puede intentar red y fallar; un test determinista no prueba el modelo real.
- **Probabilidad:** media. **Confianza:** alta. **Cobertura:** suficiente.
- **Recomendación `REMEDIATE`:** tests deterministas obligatorios (siempre corren) + **un** test de integración con `FastEmbedAdapter` real que se ejecute en local cuando `available()` sea verdadero y se **skip con razón explícita** cuando no; el Tester debe reportar el entorno y no contar el skip como PASSED. Sin descargas, sin dependencias nuevas; cerrar el adaptador.
- **Prueba exigida:** `P-06`, `P-11` y evidencia del Tester con la corrida real local.

#### `C-15` — Documentación OpenAPI de seguridad incompleta · **LOW**

- **Activo/escenario:** contrato OpenAPI de operaciones autenticadas.
- **Evidencia:** `main.py:136-144` declara `security` solo para 7 operaciones; no incluye `search`, `query`, documentos (salvo delete), receipts, evals ni la nueva cuota.
- **Impacto:** el contrato no describe la cookie/Bearer en la mayoría de endpoints; el endpoint de cuota nacería sin esquema de seguridad declarado.
- **Probabilidad:** alta (documental). **Confianza:** alta. **Cobertura:** suficiente.
- **Recomendación `REMEDIATE`:** añadir la cuota y, si el alcance lo permite, todas las operaciones autenticadas al conjunto documentado (`bearerAuth` + `sessionCookie`); prueba de que la cuota declara seguridad y que login sigue público. Regenerar en `T02`.
- **Prueba exigida:** `P-13`.

#### `C-16` — Alcance de la revocación en `logout` · **LOW**

- **Activo/escenario:** cierre de sesión y multi-pestaña/CLI.
- **Evidencia:** `auth/routes.py:107-109` incrementa `session_version`, lo que invalida **todos** los tokens del usuario, no solo el `jti` actual; `jti` se emite (`:59`) pero no se persiste.
- **Impacto:** cerrar sesión en una pestaña cierra también la CLI/API y otras pestañas; es aceptable para un equipo local, pero debe ser intencional y probado.
- **Probabilidad:** alta (por diseño). **Confianza:** alta. **Cobertura:** suficiente.
- **Recomendación `REMEDIATE`:** documentar la semántica elegida; si se requiere revocación por sesión, añadir denylist por `jti` (fuera del alcance mínimo). Probar logout con dos tokens: ambos quedan `401` (comportamiento actual) o solo el actual, según decisión.
- **Prueba exigida:** `P-03`.

---

## 4. Riesgos y regresiones

| Riesgo | Disparador | Mitigación exigida |
|---|---|---|
| Contratos en rojo al cerrar `T01` | Añadir `chunk_index`, cuota y respuesta de confirm | `C-01`: decidir política y ejecutar `--check` al cierre |
| Búsqueda/Evals a 0 | `JOIN receipts` sin sembrar `Receipt` | `C-02`: migrar fixtures y harness; pruebas con/sin recibo |
| Pérdida de documento por vector inválido | `NullEmbeddingAdapter`/error ONNX | `C-03`: validar y capturar; nunca rollback por embeddings |
| Escritura CSRF sin gate | Router futuro fuera de `/api/v1` | `C-04`: dependencia explícita o test exhaustivo del middleware |
| Confirmación cruzada de borradores | `confirm-batch` sin `uploaded_by`/`draft` | `C-06`: política y pruebas cruzadas |
| Latencia de ingesta/lote | Vectorizar dentro de transacción/lock | `C-09`: fuera de transacción, batch, medición |
| Cuota filtra ruta o miente | Reutilizar `SystemSettingsResponse`; float en 85/100 | `C-07`: esquema estrecho y aritmética entera |
| Cita apunta al resumen | `chunk_index=1_000_000` | `C-08`: exclusión y prueba de no cita |
| Semántica solo para documentos nuevos | Sin backfill | `C-09`: backfill o alcance declarado por CTO/Lino |
| Regresión de visor/E2E por DTO | `chunk_index` y `?page/?chunk` | `T02` y E2E S19/S36/S40; `T01` no toca frontend |
| Origen no permitido | SPA en otro puerto/host | `C-13`: verificar y documentar |
| Falso PASSED de semántica | Test determinista contado como real | `C-14`: evidencia local + skip explícito |

**Regresiones funcionales a vigilar:** `M11` altera el conjunto de resultados de búsqueda (documentos sin `Receipt` desaparecen, incluidos legacy); `M10` altera el orden de rutas (debe seguir ganando el handler de ingesta); `M09` cambia la forma de la respuesta (los tests actuales esperan 2 claves); `C-07` añade un endpoint que no debe colisionar con `/{document_id}`; `C-12` cambia el `Content-Type` de previews (el frontend debe seguir renderizando).

---

## 5. Pruebas exigidas

> El Developer escribe las pruebas en `tests/{unit,integration,evals}/` bajo TDD RED→GREEN. El Tester las re-ejecuta por `archivo::test` sin duplicar conteos, en orden canónico e invertido, y no acepta aserciones de ausencia como PASSED.

### 5.1 `CA-02` — Cookie, embeddings y cuota (≥ 12)

| ID | Prueba | Resultado exigido |
|---|---|---|
| `P-01` | Login emite cookie `HttpOnly`, `SameSite=Lax`, `path=/api/v1`; en HTTPS `Secure` | Cabecera correcta |
| `P-02` | Cookie sola: `GET /api/v1/auth/me` sin `Authorization` | `200` |
| `P-03` | Logout con cookie revoca `session_version` y limpia cookie | `204`; cookie posterior `401`; `max-age=0` |
| `P-04` | Escritura con cookie y sin `Origin` | `403 ORIGIN_NOT_ALLOWED` |
| `P-05` | Escritura con cookie y `Origin` inválido / permitido | `403` / no `403` |
| `P-06` | Bearer sigue funcionando para API/CLI sin `Origin` | `200` en una operación de escritura/lectura |
| `P-07` | Subida con adaptador determinista | `201`; todos los chunks con vector de 384 |
| `P-08` | Subida con `semantic_enabled=false` | `201`; vectores `None`; híbrido degrada a léxico |
| `P-09` | Subida con `NullEmbeddingAdapter` y con adaptador que lanza | `201`; documento/receipt/chunks persistidos; vectores `None`; archivo presente |
| `P-10` | Adaptador devuelve vector corto/NaN o menos vectores que textos | `201`; vectores `None`; sin `500`; sin pérdida |
| `P-11` | Subida real + `POST /search` `mode="semantic"` y `"hybrid"` | Devuelve el documento; `embedding_vector` no nulo (adaptador real local; skip razonado en CI) |
| `P-12` | `GET /api/v1/settings/quota` como `admin` y como `user` | `200` ambos; claves exactas; sin `storage_path`/`disk_free_bytes`/`reserve_bytes`/`llm_*`; sin `403` |
| `P-13` | Cuota sin sesión y con métricas no disponibles | `401`; `503` sin ruta interna |
| `P-14` | Umbrales 0 %, 84.99 %, 85 %, 99.9 %, 100 %, >100 % | `warning`/`blocked` correctos con aritmética entera; `alert_threshold=0.85`; redondeo documentado |

### 5.2 `CA-03` — `chunk_index`, `M04`, `M09`, `M10`, `M11`, `B08` (≥ 12)

| ID | Prueba | Resultado exigido |
|---|---|---|
| `P-15` | `POST /search` léxico | Cada `SearchResult` incluye `chunk_index` igual al chunk de BD |
| `P-16` | `POST /query` | Cada `Citation` incluye `chunk_index` igual al chunk autoritativo |
| `P-17` | Búsqueda/consulta sobre documento con chunk resumen | Ningún hit/cita tiene `chunk_index == 1_000_000` |
| `P-18` | Documento confirmado con `Receipt` | Aparece en léxico, semántico, híbrido y query |
| `P-19` | Documento confirmado sin `Receipt` | Se excluye en los cuatro canales; `list_documents` y `build_summary` coherentes |
| `P-20` | Evals de recuperación tras `M11` | Métricas no caen a 0; corpus sembrado con `Receipt` |
| `P-21` | `confirm-batch` con ids válidos `draft` + `Receipt` | `confirmed == N`; `document_ids` preserva orden; `ignored_ids` vacío |
| `P-22` | `confirm-batch` con inexistente, ya confirmado, sin `Receipt`, no `draft` | Se incluyen en `ignored_ids`; no se mutan |
| `P-23` | `user` B intenta confirmar borrador de A; `admin` intenta el mismo | `user`: ignorado y sigue `draft`; `admin`: confirmado |
| `P-24` | `M04`: 4 activos → quinto `409`; desactivar uno → alta `201`; inactivos no cuentan | Límite correcto y `GET /api/v1/users` conserva inactivos con `is_active` |
| `P-25` | `M09` lista vacía / > 200 / duplicados | `422`/límite o deduplicación definida; sin N+1; sin `500` |
| `P-26` | `M10`: rutas y OpenAPI | Exactamente un `DELETE /api/v1/documents/{id}`; `operationId` único; sin warning de duplicado; borrado con cascada/archivo |
| `P-27` | `M11` + `A05` en orden canónico e invertido | Suite backend `0 failed` en ambos órdenes; guardia y `--check` según `C-01` |
| `P-28` | `B08`: JPEG, PNG, thumbnail, PDF, nombre con comillas/`;` | `image/jpeg`, `image/png`, `image/png`, `image/png`; `Content-Disposition` sin comillas rotas; `nosniff` |
| `P-29` | Lote: `as_draft` y vectorización | Cada archivo `draft`/`confirmed` con vectores; re-extracción idempotente sin duplicar chunks |
| `P-30` | Llamadas al adaptador | Una llamada por lote/documento (≤ `ceil(n/64)`), no una por chunk; tiempo medido |

### 5.3 Transversales

- Suites backend completas en **orden canónico e invertido** (`0 failed`), sin `skipped` nuevos no justificados.
- `ruff`, `mypy --strict` sobre `backend/`; `check-hygiene.py = 0 (P4 = 0)` tras cada escritura.
- Evidencia RED→GREEN por prueba (`archivo::test`), sin duplicar conteos.
- Contratos: ver `C-01`; si se elige A, `export-contracts.py --check = 0` y guardia `4/4`; si B, `T01` no puede declarar `CA-02/03`.
- Sin `git push`, sin dependencias nuevas, sin Docker, sin LLM reales, `temporary/` intacto.

---

## 6. Criterios de aceptación y evidencia

| CA | Verificación exigida |
|---|---|
| `CA-01` | Este informe PRE + Auditor POST al cerrar `T01`; 0 bloqueantes abiertos; sin `RIESGO ACEPTADO` ni `G-10` |
| `CA-02` | `P-01`–`P-14` en verde; evidencia del adaptador real local o skip razonado (no contado como PASSED); cuota `admin`/`user` sin `403` |
| `CA-03` | `P-15`–`P-30` en verde; suites en ambos órdenes; `M09` con pruebas cruzadas; `M10` sin warning; `M11` con fixtures migradas |
| Contratos | Política `C-01` resuelta antes del commit; `--check` y guardia coherentes con la decisión |
| Higiene | `check-hygiene.py = 0`; 0 rutas absolutas del host; 0 secretos; 0 datos reales |

---

## 7. Límites de esta revisión

- **Estática:** no se arrancaron servidores, no se ejecutó Playwright, no se consultó la BD real, no se generó OpenAPI en vivo ni se midió latencia. Las afirmaciones de comportamiento en navegador (envío de `Origin`, `SameSite`, render de MIME) son `CORROBORATED` por especificación/código, no reproducidas en vivo; corresponden al Tester/T02.
- **Sin historial Git ni refs remotas:** cobertura del árbol de producto en `HEAD 4f29683`; el paquete/task están sin versionar.
- **Sin auditoría de dependencias:** no hay paquetes nuevos en el alcance; `uv audit`/`pnpm audit` quedan para el DoD del Tester.
- **Sin benchmark:** las cifras de latencia de ingesta no se miden aquí; `C-09` exige medición real y sin extrapolación.
- **Dictamen funcional:** este informe es insumo de diseño y riesgo; el `PASSED`/`NO-PASSED` es del Tester. El Auditor POST verificará que las condiciones se cerraron y que no se abrió una ruta equivalente.
- **Observación de higiene (no de producto):** el task packet `reports/implementation/IMP5/IMP5-T01-task.md` contiene una ruta de API sin el prefijo `/api/v1` (`POST /api/v1/auth/login` es la forma canónica), lo que `check-hygiene.py` clasifica como «host path». No se edita aquí por pertenecer al Architect; se escala para que el cierre de `T01` pueda declarar `check-hygiene = 0`. Este informe, aislado, devuelve 0 findings.

---

## 8. Firma

- **Auditor:** `auditor` (sesión hija independiente, OpenCode Harness)
- **Fecha:** `2026-11-28`
- **Base:** `HEAD 4f29683`
- **Datos:** 100 % sintéticos · Sin Docker · Sin LLM reales · Sin dependencias nuevas · Sin `%TEMP%` · `temporary/` intacto · 0 `git push`
- **P4 = 0:** sin rutas absolutas del host, sin secretos y sin datos reales.

---

# Auditoría POST — `IMP5-T01` (backend: embeddings, cookie `HttpOnly`, cuota, citas y consistencia)

- **Tarea:** `IMP5-T01` · **Bloque:** `P-05-IMP5` · **Riesgo:** `3` (Auditor POST obligatorio)
- **Rol:** `Auditor` independiente (solo lectura; sin editar producto, tests, contratos, `STATE.md` ni `docs/sdd`)
- **Base auditada:** `HEAD d980426` — `feat(IMP5-T01): index embeddings, harden cookie auth and repair citations`
- **Fecha:** `2026-11-28` · **P4 = 0** · 100 % datos sintéticos · Sin secretos
- **Dictamen POST:** **`READY_WITH_CONCERNS`** — las 4 condiciones bloqueantes del PRE (`C-01`, `C-02`, `C-03`, `C-06`) están resueltas en sus escenarios principales y los criterios `CA-02`/`CA-03` son defendibles, pero quedan **4 hallazgos nuevos `MEDIUM`** y **4 condiciones `PARCIAL`** (más `C-05` `PENDIENTE` por diseño) que deben cerrarse o planificarse antes de declarar `T01` cerrada sin reservas (no se emite `RIESGO ACEPTADO`: no existe `G-10`).
- **Inventario POST:** 0 `CRITICAL` · 0 `HIGH` · **4 `MEDIUM`** (`N-01`, `N-02`, `N-03`, `N-05`) · **6 `LOW`** (`N-04`, `N-06`, `N-07`, `N-08`, `N-09`, `N-13`) · **3 `INFO`** (`N-10`, `N-11`, `N-12`) · 0 `RIESGO ACEPTADO`.

## 9.1 Alcance, método y cobertura

**Leído (solo lectura):** `AGENTS.md`, `STATE.md`, `.agents/roles/auditor.md`, el informe PRE de este mismo archivo, `reports/implementation/IMP5/IMP5-T01-task.md`, `reports/implementation/IMP5/IMP5-T01-developer.md`, `docs/sdd/packages/P-05-IMP5-full-audit-remediation.md`, el diff completo `4f29683..d980426` (50 archivos) y las evidencias `reports/implementation/IMP5/evidence/IMP5-T01-dev-*.txt`. Se inspeccionaron en el árbol de `HEAD` los módulos `auth`, `ingestion`, `receipts`, `search`, `settings`, `users`, `evals`, `profiles`, `domain` y `adapters` de embeddings/almacenamiento, además de los tests nuevos y modificados.

**Verificado con comandos de solo lectura (sin servidores, sin Playwright, sin BD real):**

| Comprobación | Resultado |
|---|---|
| `uv run --project backend python tools/scripts/export-contracts.py --check` | 0 drift; hashes válidos (`4/4`) |
| `uv run --project backend python tools/scripts/check-hygiene.py` | `0 findings (P4=0)` |
| Lectura de `docs/architecture/openapi-v1.json` | 26 paths · 32 operaciones · 32 `operationId` únicos · 0 duplicados; 1 sola `DELETE /api/v1/documents/{document_id}` |
| OpenAPI: seguridad | `quota`, `search`, `query`, documentos, receipts, evals, users y settings declaran `bearerAuth` + `sessionCookie`; `health` y `login` públicos; `logout` `[{}, bearerAuth, sessionCookie]` |
| Reproducción unitaria de `safe_embed` con adaptador que devuelve enteros fuera de rango | **`OverflowError` propagado** (ver `N-01`), sin escribir archivos |

**No ejecutado:** suites completas (se revisaron las evidencias del Developer: canónica e invertida `618 passed / 3 skipped`; focalizadas `18 + 32 + 42 + 29`; FastEmbed real `1 passed`; RED `14 failed / 6 passed / 3 errors`), servidores, Playwright, base de datos real, benchmark, dependencias, Docker, LLM reales, `%TEMP%`, `git push` ni borrado de `temporary/`.

**Cobertura Git:** árbol de producto en `HEAD d980426` y diff de ese commit. No se recorrió historial ni refs remotas; el repositorio no tiene remotos configurados y no se hizo `push`.

## 9.2 Veredicto POST

**`READY_WITH_CONCERNS`.** La implementación cierra los defectos estructurales del bloque (contratos, `Receipt` en búsqueda/Evals, cookie y CSRF, cuota estrecha, `confirm-batch` con propiedad, `chunk_index`, resumen excluido, `M04`/`M10`/`B08`) y las pruebas nuevas atacan los riesgos reales, no solo el camino feliz. Sin embargo:

1. La promesa de `C-03` («cualquier error de vectorización se captura; nunca se pierde el documento/archivo») **no es absoluta**: `_validate_vector` solo captura `TypeError`/`ValueError` y `safe_embed` no aísla cada vector (`N-01`).
2. La vectorización del upload se ejecuta **en el event loop** de un endpoint `async`, no en `run_in_threadpool` como exigía `C-09` (`N-02`).
3. La exclusión del chunk resumen elimina también la recuperación de campos editados de cabecera (p. ej. RUC corregido) sin prueba ni decisión de producto explícita (`N-03`).
4. `query` ignora `SystemSettings.semantic_enabled`, a diferencia de `search` (`N-05`).

Ninguno es `CRITICAL`/`HIGH`; los dos primeros deben corregirse o quedar explícitamente planificados antes del cierre de `IMP5-T01`/`T02`, y `N-03`/`N-05` requieren decisión funcional o fix acotado.

## 9.3 Condiciones PRE `C-01`..`C-16`

> `RESUELTO` = cumple lo exigido y hay evidencia verificable. `PARCIAL` = el escenario principal funciona, pero queda una brecha concreta. `PENDIENTE` = no se abordó en `T01` por diseño y debe cerrarse en otra tarea.

| ID | Estado | Evidencia verificable |
|---|---|---|
| `C-01` | **RESUELTO** | `docs/architecture/contracts-manifest.json:4-5` con hashes nuevos; `frontend/src/shared/api/schema.ts:30-35` (`Citation.chunk_index`), `:218-226` (`QuotaResponse`), `:329-339` (`SearchResult.chunk_index`); `tools/scripts/export-contracts.py --check` = 0 y guardia `4/4`; 32 `operationId` únicos |
| `C-02` | **RESUELTO** | `tests/integration/search/conftest.py:282-297` siembra `Receipt`; `backend/app/modules/evals/harness.py:242-255` siembra `Receipt` en Evals; pruebas con/sin recibo en `tests/integration/search/test_search_citation_consistency.py:129-205` |
| `C-03` | **PARCIAL** | `embedding_index.py:82-89` valida 384/finitud y `:99-105` captura errores del adaptador; `ingestion/routes.py:327-340` vectoriza antes de mutar la sesión; tests `test_embeddings_ingestion.py:200-227` cubren Null, excepción, vector corto/NaN/Inf. **Brecha:** `_validate_vector` puede lanzar `OverflowError` (N-01) y en upload el error queda fuera del bloque que borra el archivo (`routes.py:360-379`) |
| `C-04` | **RESUELTO** | `require_cookie_write_origin` invocado en 15 escrituras + 3 mutaciones deshabilitadas: `ingestion/routes.py:252,413,560,615,630,660,859`; `users/routes.py:43,77,115`; `settings/routes.py:149,218`; `evals/routes.py:84`; `auth/routes.py:89,138`; `profiles/routes.py:175,187,199`. Matriz `test_csrf_cookie_writes.py:47-100` |
| `C-05` | **PENDIENTE (T02 por diseño)** | `auth/routes.py:79` sigue devolviendo `access_token`; el frontend persiste sesión y envía Bearer (`frontend/src/shared/api/client.ts:14,66,171-179,236,330`). El task packet prohíbe retirarlo en `T01`; no se acepta riesgo, se traslada a `IMP5-T02` |
| `C-06` | **RESUELTO** | `ingestion/routes.py:836-892`: `Field(min_length=1,max_length=200)`, deduplicación con `dict.fromkeys`, una sola consulta con `JOIN Receipt`, exige `draft`, `admin` cualquiera y `user` solo `uploaded_by`; `ignored_ids`; pruebas `test_confirm_batch_validation.py:88-167` |
| `C-07` | **RESUELTO** | `settings/routes.py:104-138` (`current_user`, sin `require_admin`, sin crear fila); `settings/schemas.py:29-38` esquema estrecho exacto; `domain/quota.py:38-59` aritmética entera (`*100 >= *85`, `>=`), redondeo `used_mb`; pruebas `test_quota_api.py:12-73` y `test_quota_policy.py:13-53` |
| `C-08` | **PARCIAL** | Exclusión implementada en `search/service.py:32-44,153-160` y `query_service.py:43-58,251-258`; resumen no vectorizado (`receipts/service.py:100-125`) y prueba `test_patch_receipt_does_not_vectorize_the_summary_chunk` (`test_embeddings_ingestion.py:279-303`). **Brecha:** los campos editados que solo viven en el resumen dejan de ser recuperables; no hay prueba ni decisión de producto (N-03) |
| `C-09` | **PARCIAL** | Vectorización por lote, antes de mutar la sesión y fuera del lock de `store_stream` (`embedding_index.py:92-121`; `folder_import.py:342-355`; `routes.py:327-340`); una llamada por documento (`test_adapter_is_called_once_per_document_not_once_per_chunk`). **Brechas:** sin `run_in_threadpool` en upload async (N-02), sin medición de latencia y sin backfill |
| `C-10` | **RESUELTO** | `backend/app/modules/contracts/routes.py` eliminado; `_install_f02_delete_precedence` retirado de `ingestion/app_factory.py`; único handler en `ingestion/routes.py:552`; `test_route_consistency.py:25-53` exige 1 `DELETE`, IDs únicos y módulo ausente |
| `C-11` | **RESUELTO** | `users/routes.py:26-31` devuelve todos con `is_active` (sin cambio de DTO); triggers SQLite/PostgreSQL cuentan solo activos (`a7ef2dbdf480_core_persistence_schema.py:284-305,340-352`); `test_inactive_users_do_not_count_for_the_active_limit` (`test_auth_rbac.py:377-430`) |
| `C-12` | **RESUELTO** | `ingestion/routes.py:105-112` `_content_disposition` (fallback ASCII + `filename*`); `:755-785` MIME real vía `PIL.Image.MIME` (JPEG→`image/jpeg`, PNG/thumbnail/PDF→`image/png`); pruebas `test_preview_mime.py:58-174` |
| `C-13` | **RESUELTO** | `backend/app/core/config.py:27-30` mantiene solo orígenes `127.0.0.1:5173` y `localhost:5173`; no se amplió a `*` ni se alteró el middleware; sin prueba nueva (comportamiento preexistente, sin cambio de producto) |
| `C-14` | **RESUELTO** | `evidence/IMP5-T01-dev-embeddings-real.txt` registra `available=True`, 384 y finitud, con `1 passed` sin skip; prueba `test_real_fastembed_ingestion_generates_semantic_hits` (`test_embeddings_ingestion.py:306-336`) conserva skip razonado en CI |
| `C-15` | **RESUELTO** | `main.py:134-190`: `health` y `login` públicos; el resto declara `bearerAuth`+`sessionCookie` (30 operaciones); `logout` `[{}, bearerAuth, sessionCookie]`; `test_openapi_security_contract.py:30-43`; verificado sobre el JSON congelado. INFO: `logout` no documenta 401/503 (N-10) |
| `C-16` | **PARCIAL** | `auth/routes.py:89-121` revoca `session_version` y limpia cookie con `path=/api/v1`; pruebas cookie (`test_auth_rbac.py:121-136,243-278`). **Brecha:** no hay prueba de dos tokens/CLI simultáneos y la semántica global solo está narrada en el reporte del Developer, no en arquitectura (N-09) |

## 9.4 Hallazgos nuevos

### `N-01` — `safe_embed` puede propagar `OverflowError` y romper la garantía de `C-03` · **MEDIUM**

- **Activo/escenario:** subida, lote o re-extracción con un adaptador que devuelve valores no representables en `float32` (bug de adaptador o inyección de prueba).
- **Evidencia:** `backend/app/modules/search/embedding_index.py:82-89` solo captura `TypeError`/`ValueError`; `:99-105` valida cada vector fuera de un `try`. Reproducido por lectura con un adaptador que devuelve `[[10**400] * 384]`: `_validate_vector` lanza `OverflowError` y `safe_embed` no lo contiene. En upload, `assign_embeddings` (`ingestion/routes.py:327-340`) se ejecuta **antes** del bloque `try` que hace rollback y `storage.delete` (`:360-379`), por lo que un fallo deja el archivo publicado huérfano y responde 500. En lote ocurre lo mismo antes del `try` de `folder_import.py:375-405`.
- **Impacto:** disponibilidad e higiene de almacenamiento: el comprobante no se persiste y el objeto queda sin fila; contradice la condición bloqueante `C-03` («ningún error de vectorización puede perder documento/archivo»).
- **Probabilidad:** baja con el adaptador real (devuelve `float` finitos); media con adaptadores inyectados o futuros. **Confianza:** alta (`REPRODUCED` estáticamente + reproducción unitaria). **Cobertura:** suficiente.
- **Recomendación `REMEDIATE`:** envolver la validación de cada vector en `try/except Exception` (o todo `safe_embed`) y devolver `None`; opcionalmente mover la vectorización dentro de un bloque que, ante cualquier excepción, deje `embedding_vector=None` y continúe. No se acepta el residual.
- **Prueba exigida:** adaptador que devuelve enteros gigantes/complejos o un objeto que rompe `np.asarray`; `POST /documents` = `201`, documento/receipt/chunks persistidos, archivo presente y vectores `None`.

### `N-02` — La vectorización del upload async bloquea el event loop · **MEDIUM**

- **Activo/escenario:** primera subida (carga perezosa de ONNX) y subidas con muchos chunks.
- **Evidencia:** `upload_document` es `async def` (`ingestion/routes.py:245-246`) y ejecuta `adapter_for_request(...)` + `assign_embeddings(...)` de forma síncrona (`:337-340`); `adapter_for_request` termina en `get_cached_embedding_adapter` (`embedding_index.py:71-79`), que llama a `make_embedding_adapter` (`factory.py:19-21`) y este a `FastEmbedAdapter.available()` → `_ensure_model()` (`fastembed_adapter.py:61-69,80-87`), cargando el modelo ONNX en el hilo del event loop. `adapter.embed` también corre allí.
- **Impacto:** durante la primera carga y la inferencia, el proceso no atiende otras peticiones (health, `/me`, UI concurrente). No afecta la transacción de BD ni la integridad; es un riesgo de latencia/disponibilidad percibida, y contradice la recomendación explícita de `C-09` («en `upload_document` usar `run_in_threadpool`»).
- **Probabilidad:** alta en la primera subida; media después. **Confianza:** alta (`CORROBORATED`). **Cobertura:** suficiente (estático; no se midió latencia).
- **Recomendación `REMEDIATE`:** resolver el adaptador y ejecutar `assign_embeddings` con `await run_in_threadpool(...)`, o pre-calentar el modelo en el `lifespan` y cachear el adaptador; medir frío/caliente sin extrapolar.
- **Prueba exigida:** prueba de latencia o instrumentación que demuestre que el endpoint no bloquea el bucle (p. ej. una petición concurrente ligera responde durante la vectorización) y medición real en `T04`.

### `N-03` — La exclusión del resumen elimina recall de campos editados de cabecera · **MEDIUM**

- **Activo/escenario:** búsqueda por RUC, razón social o importe corregidos en el visor cuando el OCR no los capturó (o los capturó mal).
- **Evidencia:** `receipts/service.py:100-125` mantiene el resumen actualizado con los datos editados, pero `search/service.py:32-44,153-160` y `query_service.py:43-58,251-258` lo excluyen de léxico, semántico y citas; no hay índice alternativo de cabecera ni prueba de recuperación por un RUC que solo exista en el resumen. Antes de `T01` el resumen participaba en la recuperación léxica, por lo que hay una pérdida de recall respecto del comportamiento anterior.
- **Impacto:** un comprobante cuyo RUC/emisor solo está en la cabecera editada puede no aparecer al buscar ese dato; es una decisión funcional que el PRE exigió explicitar y que hoy no está resuelta ni probada. Las citas siguen siendo verificables (no se cita el resumen), pero se pierde descubribilidad.
- **Probabilidad:** media (OCR suele capturar RUC, pero las correcciones manuales son un caso de uso central). **Confianza:** alta (`CORROBORATED`). **Cobertura:** suficiente.
- **Recomendación `REMEDIATE` / decisión de producto:** definir en `T02`/`T04` una de dos: (a) índice de cabecera no citable (campos de `receipts` consultados aparte y citados a la página 1 con snippet de cabecera), o (b) declarar explícitamente que la búsqueda solo cubre texto OCR y que las correcciones no son buscables; en ambos casos, prueba con RUC presente solo en cabecera. No marcar como aceptado sin `G-10`.
- **Prueba exigida:** documento con OCR sin el RUC corregido y `receipts.issuer_ruc` con el valor nuevo; buscar el RUC nuevo y verificar el resultado esperado según la decisión.

### `N-04` — Umbral 85 duplicado como literal en `assess_storage` · **LOW**

- **Activo/escenario:** decisión de aviso de cuota en subidas (`assess_storage`).
- **Evidencia:** `backend/app/domain/quota.py:89` usa `quota_bytes * 85` mientras `quota_snapshot` usa `WARNING_PERCENT` (`:57`); el módulo ya declara `WARNING_PERCENT = 85` (`:9`).
- **Impacto:** si el umbral cambia, una de las dos rutas queda desalineada; hoy el valor coincide y no hay defecto funcional.
- **Probabilidad:** baja. **Confianza:** alta (`CORROBORATED`). **Cobertura:** suficiente.
- **Recomendación `REMEDIATE` (trivial):** reemplazar `85` por `WARNING_PERCENT` y añadir una prueba que compare ambas rutas.
- **Prueba exigida:** umbral 85 % en `assess_storage` y `quota_snapshot` con el mismo valor.

### `N-05` — `query` ignora `SystemSettings.semantic_enabled` · **MEDIUM**

- **Activo/escenario:** consulta local (`/api/v1/query`) con la semántica desactivada.
- **Evidencia:** `backend/app/modules/search/query_service.py:426` ejecuta siempre `_semantic_hits(...)`; no consulta `SystemSettings.semantic_enabled` (no existe `_semantic_enabled` en este módulo). En cambio, `search/service.py:198-221` sí degrada a léxico cuando el toggle está apagado. `embedding_index.py:64-68` define `semantic_enabled_for_session`, pero no se usa.
- **Impacto:** el toggle de configuración no se respeta en consulta: se sigue cargando/ejecutando el modelo y se recuperan fragmentos semánticos aunque el usuario lo haya desactivado; comportamiento inconsistente y CPU innecesaria. No hay fuga de datos ni cambio de permisos.
- **Probabilidad:** alta al usar el toggle. **Confianza:** alta (`CORROBORATED`). **Cobertura:** suficiente.
- **Recomendación `REMEDIATE`:** gatear `_semantic_hits` con `SystemSettings.semantic_enabled` (reutilizar `semantic_enabled_for_session` o un helper neutral) y probar `query` con el toggle en `false` (solo léxico).
- **Prueba exigida:** `query` con `semantic_enabled=false` no llama al adaptador y devuelve resultados léxicos; con `true`, híbrido.

### `N-06` — Código muerto y duplicación del gate semántico · **LOW**

- **Activo/escenario:** mantenimiento de `embedding_index` y `search`.
- **Evidencia:** `embedding_index.py:64-68,155` exporta `semantic_enabled_for_session` sin llamadores; `search/service.py:198-200` reimplementa la misma lectura.
- **Impacto:** deuda de mantenimiento y riesgo de que la corrección de `N-05` se implemente por triplicado.
- **Probabilidad:** alta (documental). **Confianza:** alta (`CORROBORATED`). **Cobertura:** suficiente.
- **Recomendación `REMEDIATE`:** unificar en un helper neutral y usarlo en `search` y `query`.
- **Prueba exigida:** ninguna funcional adicional; cobertura por las pruebas de `N-05`.

### `N-07` — El middleware de CSRF conserva literales en lugar de constantes · **LOW**

- **Activo/escenario:** futuras rutas o cambios de prefijo/cookie.
- **Evidencia:** `main.py:72-75` usa `"/api/v1/"` y `"doclenz_session"` en duro, mientras `core/dependencies.py:18` define `SESSION_COOKIE` y `core/config.py:22` define `api_prefix`. La defensa en profundidad por ruta ya cubre el presente, por lo que no hay bypass actual.
- **Impacto:** si cambia el prefijo o el nombre de cookie, el middleware puede dejar de proteger silenciosamente; las rutas explícitas seguirían cubriendo las escrituras conocidas.
- **Probabilidad:** baja hoy. **Confianza:** alta (`CORROBORATED`). **Cobertura:** suficiente.
- **Recomendación `REMEDIATE` (bajo):** usar `SESSION_COOKIE` y `settings.api_prefix` en el middleware y añadir una prueba parametrizada que descubra todas las rutas de escritura.
- **Prueba exigida:** la matriz de CSRF ya existente, extendida a `PATCH/DELETE /api/v1/profiles/{id}` y a un prefijo alternativo en un test de configuración.

### `N-08` — Pruebas de exclusión del resumen sin control positivo · **LOW**

- **Activo/escenario:** `test_summary_chunk_is_never_returned_by_search` y `test_summary_chunk_is_never_cited_by_query`.
- **Evidencia:** `tests/integration/search/test_search_citation_consistency.py:94-126` solo afirman `all(... != SUMMARY_CHUNK_INDEX)`; si la consulta no devolviera nada, la prueba pasaría igualmente. No hay un chunk normal con el mismo texto que demuestre que la consulta funciona y que solo el resumen queda fuera.
- **Impacto:** una regresión futura que vacíe los resultados pasaría desapercibida; no invalida el comportamiento actual, pero debilita la prueba.
- **Probabilidad:** media (calidad de prueba). **Confianza:** alta (`CORROBORATED`). **Cobertura:** suficiente.
- **Recomendación `REMEDIATE`:** añadir un chunk normal con el mismo texto y afirmar que aparece exactamente él y nunca el resumen (control positivo + negativo).
- **Prueba exigida:** la descrita.

### `N-09` — Revocación global de `logout` sin prueba de dos tokens ni nota arquitectónica · **LOW**

- **Activo/escenario:** navegador + CLI/pestaña simultáneos.
- **Evidencia:** `auth/routes.py:89-121` incrementa `session_version`, lo que invalida todos los tokens del usuario; solo hay pruebas de un token (`test_auth_rbac.py:121-136,243-249`). La semántica está descrita en `IMP5-T01-developer.md §5` (`C-16`), no en `docs/architecture/`.
- **Impacto:** el comportamiento es intencional para un equipo local, pero no queda verificado que ambos tokens queden `401` ni documentado en la fuente canónica.
- **Probabilidad:** alta por diseño. **Confianza:** alta (`CORROBORATED`). **Cobertura:** suficiente.
- **Recomendación `REMEDIATE` (documental + prueba):** añadir una prueba con dos tokens (cookie y Bearer) y una nota en `docs/architecture/04-api-and-component-contract.md` o el ADR de sesión. No se acepta el residual.
- **Prueba exigida:** dos tokens del mismo usuario; tras logout, ambos `401`.

### `N-10` — OpenAPI de `logout` sin respuestas 401/503 · **INFO**

- **Activo/escenario:** contrato de la operación de cierre de sesión.
- **Evidencia:** `main.py:138,169-170,188-190` excluye `logout` del bloque general y solo añade 403; no documenta 401 (token inválido) ni 503 (BD/autenticación no disponible), que el handler sí puede producir.
- **Impacto:** documental; no cambia el comportamiento.
- **Probabilidad:** alta (documental). **Confianza:** alta. **Cobertura:** suficiente.
- **Recomendación `REMEDIATE` (bajo, T02):** añadir 401/503 a `logout` y regenerar contratos.
- **Prueba exigida:** aserción en `test_openapi_security_contract.py` sobre las respuestas de `logout`.

### `N-11` — `GET /api/v1/settings/quota` tiene efectos de filesystem y coste O(n) · **INFO**

- **Activo/escenario:** render de Biblioteca/Configuración que consulte la cuota.
- **Evidencia:** `settings/routes.py:120-122` construye `LocalQuotaStorageAdapter`, cuyo `__init__` llama a `_validate_storage_root` (`local_quota.py:116,164`) y puede crear el directorio; `metrics()` recorre el árbol (`local_quota.py:578-582`). No crea la fila `system_settings` (correcto) y no filtra rutas.
- **Impacto:** un `GET` puede crear el directorio por defecto y recorrer todo el almacenamiento en cada llamada; con muchos archivos, la UI puede notar latencia. No es un problema de seguridad.
- **Probabilidad:** media. **Confianza:** alta (`CORROBORATED`). **Cobertura:** suficiente.
- **Recomendación `DEFER` (T02/T04):** cachear `used_bytes` por request o por intervalo corto, o documentar el coste; no cambiar la semántica de la cuota.
- **Prueba exigida:** benchmark de cuota con N documentos; verificación de que un `GET` no crea configuración (ya existe `test_quota_does_not_create_system_settings_row`).

### `N-12` — Dos instancias de `FastEmbedAdapter` en el proceso · **INFO**

- **Activo/escenario:** ingesta + búsqueda en la misma app.
- **Evidencia:** `embedding_index.py:46-61` mantiene un adaptador cacheado para ingesta; `search/app_factory.py:31-33` crea otro para búsqueda. Ambos usan el mismo modelo/caché, pero pueden cargar dos copias en memoria.
- **Impacto:** consumo de RAM duplicado en equipos modestos; sin impacto funcional porque el espacio de embeddings es el mismo.
- **Probabilidad:** media. **Confianza:** alta (`CORROBORATED`). **Cobertura:** suficiente.
- **Recomendación `DEFER`:** compartir un proveedor de embeddings (por ejemplo, inyectar el adaptador cacheado en `app.state.search_embedding_adapter` en producción) o documentar la duplicación. Medir en `T04`.
- **Prueba exigida:** opcional; medición de memoria en el benchmark de `T04`.

### `N-13` — Prueba de origen permitido demasiado laxa · **LOW**

- **Activo/escenario:** `test_cookie_writes_accept_the_exact_local_origin`.
- **Evidencia:** `tests/integration/ingestion/test_csrf_cookie_writes.py:99-100` solo afirma `status_code != 403`; un `500` también pasaría, aunque el objetivo sea demostrar que el origen permitido no bloquea.
- **Impacto:** una regresión que convierta el request válido en 500 no sería detectada por esta prueba.
- **Probabilidad:** baja. **Confianza:** alta (`CORROBORATED`). **Cobertura:** suficiente.
- **Recomendación `REMEDIATE` (bajo):** afirmar códigos esperados por ruta (2xx/4xx controlados) y, cuando aplique, el efecto en BD.
- **Prueba exigida:** la matriz con expectativas explícitas por endpoint.

## 9.5 Riesgos residuales

| ID | Riesgo | Estado / responsable |
|---|---|---|
| `R-01` | `access_token` se sigue devolviendo en login y el navegador lo guarda/usó en `localStorage` (`client.ts:14,171-179`); un XSS podría exfiltrarlo aunque la cookie sea `HttpOnly` | **Abierto — `IMP5-T02`** (Opción B); no se acepta; sin `G-10` |
| `R-02` | Vectorización en el event loop del upload (N-02) y sin medición de latencia | **Abierto — corregir en `T01`/`T02` y medir en `T04`**; no se acepta |
| `R-03` | Sin backfill: la búsqueda semántica/híbrida solo cubre documentos nuevos o re-extraídos; los previos sin vector quedan fuera de la parte semántica | **Abierto — decisión CTO/Lino** (backfill idempotente o alcance declarado); no se acepta |
| `R-04` | Campos de cabecera editados no buscables tras excluir el resumen (N-03) | **Abierto — decisión de producto `T02`/`T04`**; no se acepta |
| `R-05` | `query` ignora `semantic_enabled` (N-05) | **Abierto — corregir en `T02`**; no se acepta |
| `R-06` | `safe_embed` puede propagar excepciones no controladas (N-01) y dejar archivo huérfano | **Abierto — `REMEDIATE`**; no se acepta |
| `R-07` | Cuota `O(n)` por `GET` y posible creación del directorio de almacenamiento (N-11) | **Diferido a `T02`/`T04`** como optimización, no como riesgo aceptado |
| `R-08` | Dos copias del modelo en memoria (N-12) | **Diferido a `T04`** (medición), no aceptado |
| `R-09` | Semántica de revocación global de `logout` (N-09) | **Documentar/probar en `T02`**; no aceptado |
| `R-10` | Artefactos de gobernanza (`AGENTS.md`, `STATE.md`, `docs/sdd/tasks.md`, paquete, task packet y este informe) no forman parte de `d980426`; el commit de cierre debe incluirlos | **Pendiente del Architect**; no es defecto de producto |

**Ningún riesgo se marca como `RIESGO ACEPTADO`.** No existe `G-10`; las recomendaciones son `REMEDIATE`, `PROPONER_G10` (solo si Lino decide aceptar explícitamente alguno) o `DEFER` con tarea asignada.

## 9.6 Pruebas que faltan

1. **`N-01`:** adaptador que devuelve enteros fuera de rango / objeto no convertible; `POST /documents` = `201`, archivo presente, vectores `None`.
2. **`N-02`/`C-09`:** medición de latencia de ingesta fría/caliente y prueba de que el upload no bloquea el event loop (petición concurrente ligera).
3. **`N-03`:** documento con RUC/emisor solo en cabecera editada; búsqueda por ese valor con el resultado que decida el producto.
4. **`N-05`:** `query` con `semantic_enabled=false` no invoca el adaptador y degrada a léxico.
5. **`C-16`:** dos tokens (cookie + Bearer) del mismo usuario; logout deja ambos `401`.
6. **`N-08`:** control positivo de la exclusión del resumen (chunk normal con el mismo texto aparece; resumen no).
7. **`C-04`:** matriz CSRF completa para `PATCH/DELETE /api/v1/profiles/{profile_id}` y para un prefijo/cookie alternativo del middleware.
8. **`C-07`:** cuota end-to-end tras una subida real: `used_bytes` aumenta, `user` obtiene `200`, umbrales 85/100 con almacenamiento real.
9. **`C-12`:** miniatura de un JPEG (hoy solo se prueba miniatura PNG) y nombres no ASCII en `Content-Disposition`.
10. **`C-14`:** prueba/revisión con adaptadores separados de ingesta y búsqueda (como en producción) para confirmar que comparten espacio de embeddings; o inyectar el mismo proveedor.

## 9.7 Higiene, alcance y commits

- **`check-hygiene.py` = 0** (P4 = 0) verificado en el árbol de trabajo; las evidencias del Developer normalizan `<PROJECT_ROOT>`/`<PYTHON_HOME>` y no contienen rutas absolutas del host, secretos ni datos reales.
- **Contratos:** `--check` = 0, guardia `4/4`, 26 paths/32 operaciones/32 IDs únicos, 1 solo `DELETE` de documento.
- **Alcance del commit `d980426`:** 50 archivos; solo backend, tests, contratos, `frontend/src/shared/api/schema.ts`, reporte/evidencias del Developer. **Sin** cambios en `frontend/` fuera de `schema.ts`, **sin** `tests/e2e/`, **sin** `docs/images/`, **sin** `IMP/`/`IMP2/`, **sin** `pyproject.toml`/`uv.lock` (0 dependencias nuevas), **sin** remoto y **sin** `push`.
- **Cambios laterales revisados:** `ingestion/app_factory.py` (retiro de precedencia `M10`), `main.py` (seguridad OpenAPI y retiro del router de contratos), `evals/routes.py` y `profiles/routes.py` (CSRF), `users/routes.py` (CSRF + docstring), `folder_import.py` (vectorización), `receipts/service.py` (constante neutral), tests de auth/ingesta adaptados. No se detectó cambio de producto fuera del alcance salvo los justificados por `C-04`/`C-10`/`C-15`.
- **Observación de fixture (no producto):** `tests/integration/test_auth_rbac.py` pasó de `create_app` a `create_f02_app` sin justificación explícita en el reporte; amplía el alcance del fixture de auth a ingestión/settings/perfiles. La suite verde no muestra regresión, pero conviene documentar el motivo o volver a `create_app` si no es necesario.
- **Higiene de Git:** `d980426` es local; no hay remotos configurados; no se ejecutó `git push`. El árbol tiene cambios de gobernanza sin commitear (`AGENTS.md`, `STATE.md`, `docs/sdd/tasks.md`, paquete, task packet y este informe), que deben entrar en el commit de cierre bajo la regla «sin reportes, no hay commit».

## 9.8 Conclusión POST

`IMP5-T01` **cierra las condiciones bloqueantes del PRE en su núcleo** y la evidencia es coherente: contratos sincronizados, corpus citable con `Receipt`, `confirm-batch` seguro, cuota estrecha para `admin`/`user`, `chunk_index` verificable, resumen fuera de citas, `M04`/`M10`/`B08` corregidos y `C-14` con adaptador real local. La suite y las evidencias del Developer son plausibles y están normalizadas (P4 = 0), sin cambios laterales de producto.

No obstante, **no es `READY` sin reservas**: `N-01` reabre parcialmente `C-03`, `N-02` incumple la forma exigida por `C-09`, `N-03` deja una pérdida de recall de cabecera sin decisión, y `N-05` desalinea el toggle semántico. Se recomienda que el Architect aplique los fixes acotados de `N-01`/`N-02`/`N-05` (y decida `N-03` con CTO/Lino) antes de que el Tester cierre `CA-02`/`CA-03`; el resto son mejoras de prueba/documentación para `T02`/`T04`.

**Dictamen:** `READY_WITH_CONCERNS` · **Cobertura:** `SUFFICIENT` (estática + evidencias) / `LIMITED` (sin ejecución de suites ni navegador) · **0 `RIESGO ACEPTADO` sin `G-10`** · **P4 = 0**.

- **Auditor:** `auditor` (sesión hija independiente, OpenCode Harness)
- **Fecha:** `2026-11-28`
- **Base:** `HEAD d980426`
- **Datos:** 100 % sintéticos · Sin Docker · Sin LLM reales · Sin dependencias nuevas · Sin `%TEMP%` · `temporary/` intacto · 0 `git push`

---

## §9.1 Re-verificación POST (Loop 2) — `HEAD 64d8645`

- **Tarea:** `IMP5-T01` · **Bloque:** `P-05-IMP5` · **Riesgo:** `3`
- **Rol:** `Auditor` independiente (solo lectura; sin editar producto, tests, contratos, `STATE.md` ni `docs/sdd`)
- **Base:** `HEAD 64d8645` — `fix(IMP5-T01): close auditor post findings in ingestion and query` (diff `d980426..64d8645`)
- **Fecha:** `2026-11-28` · **P4 = 0** · Datos sintéticos · Sin secretos
- **Dictamen Loop 2:** **`READY_WITH_CONCERNS`** — los cuatro `MEDIUM` (`N-01`, `N-02`, `N-03`, `N-05`) y los seis `LOW` (`N-04`, `N-06`, `N-07`, `N-08`, `N-09`, `N-13`) están **resueltos** con código y prueba; quedan únicamente residuales ya conocidos y fuera del alcance de `T01` (`C-05` en `T02`, backfill, medición en `T04`, notas documentales), sin `RIESGO ACEPTADO` y sin `G-10`.

### §9.1.1 Tabla de remediaciones Loop 2

| ID | Estado | Evidencia verificada |
|---|---|---|
| `N-01` | **RESUELTO** | `embedding_index.py:73-82` envuelve conversión, validación de 384/finitud y conversión a `float` en `try/except Exception`; `safe_embed` (`:85-98`) contiene fallos del adaptador y desajustes de cantidad. `ingestion/routes.py:366-391` ejecuta la vectorización **dentro** del `try` que hace `session.rollback()` y `storage.delete(stored.object_key)`. Pruebas: `test_safe_embed_contains_overflow_and_non_numeric_vectors` y `test_invalid_vectors_are_discarded_without_rollback[10**400]` con `201`, documento persistido y archivo presente. Adaptador que lanza cubierto por `test_raising_adapter_never_loses_document_or_file`. **Reproducción independiente de solo lectura:** `safe_embed` con `[[10**400] * 384]` devuelve `[None]` y un adaptador que lanza devuelve `[None, None]` |
| `N-02` | **RESUELTO** | `_vectorize_upload_chunks()` (`ingestion/routes.py:113-120`) resuelve el adaptador y llama `assign_embeddings` desde `await run_in_threadpool(...)` (`:367-372`). Prueba `test_upload_vectorizes_outside_the_event_loop`: el adaptador registra `asyncio.get_running_loop()` y todas las observaciones son `False`; los vectores quedan indexados. Medición fría/caliente sigue en `T04` (declarado) |
| `N-03` | **RESUELTO (con nota documental)** | `search/service.py:142-197` (`summary_recall_candidates`) resuelve una coincidencia del resumen al **primer chunk real** del documento (menor `page_number`, menor `chunk_index`), con `page`, `chunk_index`, offsets y snippet reales; `_dedupe_candidates` (`:128-139`) deduplica por `(documento, página, chunk)` y nunca emite `1_000_000`. `query_service.py:245-261` reutiliza la pasada y `_authoritative` valida la cita contra el chunk real. Prueba `test_edited_header_is_recalled_through_a_real_chunk`: emisor `ZETA-9000` solo en cabecera aparece en búsqueda y consulta con `page=2`, `chunk_index=0` y snippet OCR real. **Limitación semántica declarada** en `IMP5-T01-developer.md §9.3` y §9.7: el resumen no se vectoriza; el recall de cabecera editada es léxico (no silenciado) |
| `N-05` | **RESUELTO** | Gate único `search/semantic_gate.py`; `query_service.py:437-445` solo ejecuta `_semantic_hits` si `semantic_enabled_for_session(session)`; `search/service.py:294-298` usa el mismo gate. Prueba `test_query_respects_semantic_disabled_without_calling_embeddings`: `calls == 0`, citas léxicas presentes |

### §9.1.2 LOW atendidos

| ID | Estado | Evidencia |
|---|---|---|
| `N-04` | **RESUELTO** | `domain/quota.py:89` usa `WARNING_PERCENT`; `test_assess_storage_and_quota_snapshot_share_the_warning_threshold` compara ambas rutas al 85 % |
| `N-06` | **RESUELTO** | `semantic_gate.py` unifica la lectura; se eliminó `semantic_enabled_for_session` de `embedding_index.py`. La ingesta sigue leyendo `row.semantic_enabled` directamente (equivalente funcional), no el helper compartido; ver nota `L2-04` |
| `N-07` | **RESUELTO** | `main.py:71-76` usa `SESSION_COOKIE` y `Settings.api_prefix`; `test_csrf_middleware_config.py` verifica `403` sin `Origin` y `200` con origen permitido bajo prefijo `/custom` |
| `N-08` | **RESUELTO** | `test_search_citation_consistency.py:23-58` añade un chunk real de control con el mismo texto; las pruebas de resumen exigen resultados no vacíos y la presencia del chunk real `("doc-b", 1, 0)`, además de la ausencia del resumen |
| `N-09` | **RESUELTO** | `test_logout_revokes_every_token_of_the_same_user` prueba dos tokens (`401` ambos); `docs/architecture/04-api-and-component-contract.md` documenta la revocación global por `session_version` y la ausencia de denylist por `jti` |
| `N-13` | **RESUELTO** | `test_csrf_cookie_writes.py:47-136` usa códigos explícitos por endpoint (`201/200/204/404/422`) en lugar de `!= 403`; la matriz negativa sigue exigiendo `403 ORIGIN_NOT_ALLOWED` |

**Observaciones nuevas (no bloqueantes):**

- **`L2-01` · LOW/UX** — El recall de cabecera resuelve a un chunk real cuyo snippet puede no contener el valor editado (el test espera `texto OCR base sin el dato corregido` para `ZETA-9000`). La cita es verificable y el requisito se cumple, pero la UI de `T02` debería explicar que el término proviene de la cabecera editada; de lo contrario el usuario puede percibirlo como un falso positivo.
- **`L2-02` · LOW/PRUEBA** — La deduplicación está implementada (`_dedupe_candidates`), pero la prueba de cabecera no verifica que, cuando el resumen y un chunk real coinciden, se devuelva **una sola** entrada por documento/página/chunk. Añadir esa aserción.
- **`L2-03` · LOW/RENDIMIENTO** — Cada búsqueda/consulta léxica ejecuta ahora una segunda consulta FTS (`_SUMMARY_RECALL_SQL`) y, si hay coincidencias, una consulta de chunks reales. Es aceptable para el corpus local, pero conviene medirlo en `T04` y/o cachear por request.
- **`L2-04` · INFO/DOCUMENTACIÓN** — La limitación semántica del resumen está declarada en el reporte del Developer (§9.3/§9.7), no en la documentación arquitectónica canónica; conviene trasladarla a `docs/architecture/04-api-and-component-contract.md` o a la nota de búsqueda de `T02` para que no dependa de un reporte de tarea.
- **`L2-05` · INFO** — El reporte §9.4 afirma que el gate se usa también en la ingesta; en el código la ingesta usa `row.semantic_enabled` directamente. El comportamiento es equivalente, pero la afirmación debe precisarse.
- **`L2-06` · INFO (preexistente, no regresión de Loop 2)** — `query_service._semantic_hits` no captura excepciones del adaptador (`query_service.py:276-283`), mientras `search` verifica `_adapter_available` antes de usarlo (`search/service.py:281-298`). Si el modelo local no está disponible y `semantic_enabled=true`, `/api/v1/query` podría responder `500` en lugar de degradar a léxico. No se reprodujo en este entorno (caché local disponible); conviene alinearlo en `T02`/`T04`.

### §9.1.3 Seguridad, contratos y regresiones

| Comprobación | Resultado |
|---|---|
| `export-contracts.py --check` | **0 drift**, hashes válidos; guardia `4/4` (evidencia Loop 2) |
| OpenAPI congelado | 26 paths · 32 operaciones · 32 `operationId` únicos · **0 duplicados**; **1** sola `DELETE /api/v1/documents/{document_id}`; 30 operaciones autenticadas con `bearerAuth`+`sessionCookie`; `health`/`login` públicos |
| CSRF | Middleware con `SESSION_COOKIE`/`api_prefix`; matriz por endpoint con códigos explícitos; `require_cookie_write_origin` intacto en todas las escrituras |
| Cookie / Bearer | Sin cambios en `auth/routes.py` (cookie `HttpOnly`, `SameSite=Lax`, `path=/api/v1`, revocación y limpieza); Bearer sigue funcionando para API/CLI |
| `confirm-batch` | Sin cambios; propiedad, `draft`, `Receipt`, deduplicación e `ignored_ids` conservados |
| Contratos/DTO | Sin cambios de DTO; `frontend/src/shared/api/schema.ts` no se tocó en Loop 2 |
| Suite | Evidencia Loop 2: **626 passed / 3 skipped / 0 failed** en orden canónico e invertido; focalizadas **17 + 18 + 19 + 30** en verde |
| `check-hygiene.py` | **0 findings (P4 = 0)** verificado independientemente sobre `64d8645` |

**Alcance del diff `d980426..64d8645`:** solo backend (`domain/quota.py`, `main.py`, `ingestion/routes.py`, `search/embedding_index.py`, `query_service.py`, `semantic_gate.py`, `service.py`), tests, contratos/documentación y evidencias. **Sin** `frontend/`, **sin** `tests/e2e/`, **sin** `docs/images/`, **sin** `STATE.md`, **sin** `docs/sdd/tasks.md`, **sin** `IMP/`/`IMP2/`, **sin** dependencias nuevas, **sin** remoto ni `push`. Se modificó `docs/architecture/04-api-and-component-contract.md` (nota de revocación de sesión); es documentación no productiva y está justificada por `N-09`, aunque no figuraba en la lista original de archivos del task packet.

### §9.1.4 Riesgos residuales Loop 2

| ID | Riesgo | Estado |
|---|---|---|
| `R-01` | `access_token` en el cuerpo del login y sesión en `localStorage` del navegador | **Abierto — `IMP5-T02`** (Opción B), no aceptado |
| `R-02` | Sin benchmark de latencia de ingesta fría/caliente | **Abierto — `T04`**; `N-02` eliminó el bloqueo del event loop |
| `R-03` | Sin backfill de embeddings para documentos previos | **Abierto — decisión CTO/Lino**; no aceptado |
| `R-04` | Recall semántico de cabecera editada fuera de alcance (solo léxico) | **Declarado y no silenciado**; trasladar a documentación canónica (`L2-04`) |
| `R-05` | Snippet de cabecera puede no contener el término editado | **Observación de UX `T02`** (`L2-01`); no aceptado como riesgo |
| `R-06` | Coste extra de la pasada de recall de resumen | **Diferido a `T04`** (`L2-03`) |
| `R-07` | `N-10`/`N-11`/`N-12` (OpenAPI de logout, coste de cuota, doble adaptador) | **Diferidos a `T02`/`T04`**; no aceptados |
| `R-08` | Gobernanza (paquete, task, auditoría) y `STATE.md`/`tasks.md` siguen fuera de `64d8645` | **Pendiente del Architect** para el commit de cierre |

**Ningún riesgo se marca como `RIESGO ACEPTADO`.** No existe `G-10`; las recomendaciones son `REMEDIATE`, `PROPONER_G10` o `DEFER` con tarea asignada.

### §9.1.5 Conclusión Loop 2

Los cuatro hallazgos `MEDIUM` del POST anterior están cerrados con código y prueba verificables: `N-01` contiene excepciones de vector y evita el archivo huérfano; `N-02` mueve la vectorización del upload a `run_in_threadpool` con prueba de hilo; `N-03` recupera la cabecera editada mediante un chunk real, deduplicado y citable, y declara la limitación semántica; `N-05` aplica un gate semántico único y no invoca el adaptador con el toggle apagado. Los seis `LOW` están atendidos y no se detectaron regresiones de seguridad, contratos, CSRF, cookie/Bearer ni `confirm-batch`.

**Dictamen final:** `READY_WITH_CONCERNS` — `T01` queda lista para el cierre técnico y el Tester, con los residuales `R-01`..`R-08` transferidos explícitamente a `T02`/`T04` y a decisión CTO/Lino; no hay bloqueantes abiertos ni `RIESGO ACEPTADO` sin `G-10`. **Cobertura:** `SUFFICIENT` (estática + evidencias + verificación independiente de contratos/higiene/OpenAPI) / `LIMITED` (sin ejecutar suites ni navegador). **P4 = 0.**

- **Auditor:** `auditor` (sesión hija independiente, OpenCode Harness)
- **Fecha:** `2026-11-28`
- **Base:** `HEAD 64d8645`
- **Datos:** 100 % sintéticos · Sin Docker · Sin LLM reales · Sin dependencias nuevas · Sin `%TEMP%` · `temporary/` intacto · 0 `git push`
