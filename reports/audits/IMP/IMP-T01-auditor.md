# IMP-T01 — Auditoría de seguridad (riesgo 3)

- **Tarea:** `IMP-T01` — Fix `F05-T04-B01` + modelo `receipts`/`receipt_items` + clasificador/extractor SUNAT + lote + búsqueda + *Evals*.
- **Bloque / paquete:** `P-05-IMP` · `docs/sdd/packages/P-05-IMP-receipts-auth-ux.md` · **Criterio auditado:** `CA-01` (PRE + POST), con impacto en `CA-02`, `CA-03` y `CA-04`.
- **Rol:** Auditor independiente. No implementa correcciones, no cierra tareas, no emite `PASSED`/`NO-PASSED` (competencia del Tester) y no acepta riesgos en nombre de Lino.
- **Fecha:** `2026-11-23` · **Higiene:** `P4 = 0` (todas las rutas se expresan como `<PROJECT_ROOT>/...` o relativas; sin secretos, rutas absolutas del host ni directorios temporales del SO).
- **Modo:** `append-only`. Esta entrega registra únicamente la **Revisión PRE**; la revisión POST se añadirá como addenda en este mismo archivo tras la verificación funcional independiente.
- **Límites de la sesión:** sin Docker (`G-7`), sin APIs LLM reales (`G-5`), sin Git (ni lectura de refs/historial ni escritura ni `push`), sin directorios temporales del SO y sin escrituras fuera de este reporte. Sin `RIESGO ACEPTADO` ni invocación de `G-10`.

---

## Revisión PRE (2026-11-23)

### 0. Alcance, método y cobertura

**Fuentes leídas íntegramente:** `AGENTS.md`, `STATE.md` (solo lectura), `.agents/roles/auditor.md`, `docs/sdd/packages/P-05-IMP-receipts-auth-ux.md` (foco de `IMP-T01`, `CA-01`..`CA-04`), `reports/implementation/IMP/IMP-T01-task.md`, `docs/sdd/spec.md` (`RF-01`, `RF-02`, `RF-02b`, `RF-04`, `RF-05`, `RF-06`, `RF-08`, `RF-09`), `docs/architecture/03-data-model-and-storage-contract.md`, `docs/architecture/04-api-and-component-contract.md`, `.agents/skills/security-audit/SKILL.md` + `references/security-lenses.md` y `.agents/skills/performance-review/SKILL.md`.

**Código inspeccionado en solo lectura:** `<PROJECT_ROOT>/backend/app/adapters/db/engine.py`, `<PROJECT_ROOT>/backend/app/modules/auth/bootstrap.py`, `<PROJECT_ROOT>/backend/alembic/env.py`, `<PROJECT_ROOT>/backend/app/core/config.py`, `<PROJECT_ROOT>/backend/app/modules/ingestion/{validation,multipart,path_policy,folder_import,routes,schemas,app_factory}.py`, `<PROJECT_ROOT>/backend/app/adapters/storage/local_quota.py`, `<PROJECT_ROOT>/backend/app/domain/profiles.py`, `<PROJECT_ROOT>/backend/app/adapters/db/seed.py` y `<PROJECT_ROOT>/backend/app/modules/profiles/routes.py`.

**Estado de la implementación:** en el momento de esta revisión no existe aún código de producto de `IMP-T01` (no hay `receipts.py`, migración nueva, `GET /api/v1/receipts/summary` ni `PATCH /api/v1/documents/{id}/receipt`). La revisión evalúa por tanto el **estado actual del código** — que contiene la causa de `F05-T04-B01`, la aceptación vigente de `.txt`/`.md` y un catálogo de 5 perfiles — frente al **diseño propuesto** en el paquete. La evidencia es `CORROBORATED` cuando existe un artefacto de código/configuración consistente y `INDICATIVE` cuando es una brecha de diseño o un control aún no escrito. No se ha emitido ningún veredicto de prueba ni se han ejecutado pruebas.

**Cobertura Git:** por instrucción del encargo **no se ejecutaron comandos Git**. La cobertura declarada es **`HEAD`/árbol de trabajo según la línea base documentada** en `STATE.md` (`16` commits limpios en `main` hasta `e08c036`), limitada a los archivos listados arriba. **No cubrió `refs`, historial completo ni otras ramas.** Sin remoto, `push` ni escrituras Git.

**Lentes aplicadas (según `security-lenses.md`):** autorización y aislamiento; entradas, salidas y archivos; migraciones y destrucción; APIs e integraciones; secretos y redacción de errores; dependencias y configuración. Se excluyeron pagos y criptografía fuera del alcance real de `IMP-T01`.

---

### 1. Condiciones previas (PRE)

#### PRE-01 — Normalización SQLite relativa divergente entre `engine.py`, `bootstrap.py` y `alembic/env.py` (`F05-T04-B01`)

- **Activo:** integridad y disponibilidad de la base de datos local; que la migración Alembic y la creación del administrador operen sobre **el mismo archivo**.
- **Escenario:** con `cwd=backend/` y la URL por defecto `sqlite:///data/doclenz.db`, `make_engine()` resuelve la ruta contra la raíz del proyecto y crea el directorio padre, pero `bootstrap.main()` pasa `settings.db_url` **sin normalizar** al `Config` de Alembic y `env.py` construye el motor con `engine_from_config()` (online) o usa la URL directa (offline), sin resolver ni hacer `mkdir`. El resultado es que la migración crea/abre `backend/data/doclenz.db` (o falla con «unable to open database file»), mientras el engine de la aplicación y el `bootstrap_admin()` usan `<PROJECT_ROOT>/data/doclenz.db`: esquema y credenciales quedan en archivos distintos y el arranque documentado sigue roto. El override `DOCLENZ_DB_URL` de CI tiene el mismo problema.
- **Evidencia:** `CORROBORATED` — `<PROJECT_ROOT>/backend/app/adapters/db/engine.py::make_engine()` líneas 18-28 (`make_url`, `Path(__file__).resolve().parents[4]`, `mkdir(parents=True, exist_ok=True)`); `<PROJECT_ROOT>/backend/app/modules/auth/bootstrap.py` líneas 70-73 (`Config(...)`, `set_main_option("sqlalchemy.url", settings.db_url...)`, `command.upgrade`) y 84 (`make_engine(settings.db_url)`); `<PROJECT_ROOT>/backend/alembic/env.py` líneas 16-17 (override crudo), 23 (offline) y 35-40 (`engine_from_config`, sin `mkdir`); `<PROJECT_ROOT>/backend/app/core/config.py` línea 19 (default relativo). `INDICATIVE` — el helper compartido exigido por el paquete aún no existe (confirmado en `IMP-T01-task.md` §1.4).
- **Impacto:** `HIGH` — arranque local roto, esquema huérfano y administrador creado en una base distinta de la que usa la aplicación; afecta directamente al criterio `CA-02`.
- **Probabilidad:** `ALTA` — `cwd=backend/` con URL relativa es exactamente el flujo de arranque documentado y el default de configuración.
- **Confianza:** `ALTA` en el código inspeccionado; `ALTA` en que la divergencia es la causa de `F05-T04-B01`.
- **Severidad:** `HIGH`.
- **RECOMENDACIÓN:** `REMEDIATE`.
- **Cobertura:** `SUFFICIENT` (código de los tres puntos y configuración inspeccionados); `LIMITED` (sin ejecución, por revisión PRE).
- **Resultado esperado (verificación POST):** una única función compartida que detecte `sqlite:`, resuelva la ruta relativa contra la raíz del proyecto y cree el directorio padre, invocada por `make_engine()`, por `bootstrap.main()` **antes** de `set_main_option` y por `alembic/env.py` en modo online, offline y para el override `DOCLENZ_DB_URL`; prueba de regresión con `cwd=backend/` y URL relativa demostrando que migración y bootstrap apuntan al mismo archivo (≥ 6 pruebas, `CA-02`); ninguna ruta del host en mensajes ni evidencias.

#### PRE-02 — Formatos `.txt`/`.md` actualmente aceptados y falso positivo por extensión

- **Activo:** integridad del repositorio documental; que solo PDF e imágenes compatibles sean ingeridos y compartidos con todo el equipo.
- **Escenario:** el validador incluye `.txt` y `.md` en el conjunto de extensiones soportadas y dispone de una rama que valida su contenido UTF-8 y devuelve un `DetectedDocument` válido, por lo que la subida individual los **acepta hoy**. El importador por lote reutiliza ese mismo conjunto, así que también los acepta. Si la corrección se limita a una sola lista, queda una ruta equivalente. Un archivo de texto sensible (p. ej. un volcado de configuración) renombrado podría ingerirse, indexarse y quedar visible para los 4 miembros. En sentido inverso, la comprobación por *magic bytes* ya rechaza un `.txt` renombrado a `.pdf`; eliminar la rama de texto no debe debilitar esa protección.
- **Evidencia:** `CORROBORATED` — `<PROJECT_ROOT>/backend/app/modules/ingestion/validation.py` líneas 54-68 (`SUPPORTED_EXTENSIONS` incluye `.txt`/`.md`), 70-82 (`_EXTENSIONS`), 103-113 (`_validate_text`) y 184-188 (rama que devuelve `DetectedDocument` para texto); `<PROJECT_ROOT>/backend/app/modules/ingestion/folder_import.py` línea 211 filtra por `SUPPORTED_EXTENSIONS`. `INDICATIVE` — el paquete exige `415 UNSUPPORTED_MEDIA_TYPE` en `POST /documents` y `POST /api/v1/documents/import-folder`, aún no implementado.
- **Impacto:** `HIGH` — ingesta de no-comprobantes con posible exposición de contenido ajeno o sensible; incumplimiento directo de `RF-02` y `CA-03`.
- **Probabilidad:** `ALTA` — es el comportamiento actual del código, no una hipótesis.
- **Confianza:** `ALTA`.
- **Severidad:** `HIGH`.
- **RECOMENDACIÓN:** `REMEDIATE`.
- **Cobertura:** `SUFFICIENT` (validador y enumeración del lote inspeccionados); `LIMITED` (sin ejecución).
- **Resultado esperado:** retirar `.txt`/`.md` de `SUPPORTED_EXTENSIONS` y `_EXTENSIONS` y eliminar la rama `_validate_text`; ambos endpoints responden `415 UNSUPPORTED_MEDIA_TYPE` (en lote, `failed[]` con `UNSUPPORTED_MEDIA_TYPE`/`UNSUPPORTED_EXTENSION`); mantener la firma *magic bytes* como autoridad sobre la extensión; pruebas de `.txt`/`.md` puros, de falso positivo (`.txt` renombrado a `.pdf`) y de que un PDF/imagen válido no se rompe.

#### PRE-03 — Clasificador SUNAT: falsos positivos/negativos, RUC módulo-11 y calidad de campos/ítems

- **Activo:** integridad del conjunto de comprobantes; que el límite de confianza entre «comprobante» y «cualquier PDF/imagen legible» sea efectivo.
- **Escenario:** un clasificador basado solo en marcadores textuales puede (a) aceptar como factura una carta, contrato o historia clínica que mencione la palabra «FACTURA» o una serie `F...` de forma tangencial (falso positivo → se persiste un no-comprobante); (b) rechazar como `NOT_A_RECEIPT` una boleta legible cuyo OCR degradó el marcador (falso negativo); (c) aplicar el dígito verificador módulo-11 del RUC con pesos incorrectos o como condición **bloqueante**, contradiciendo la especificación de que es solo *warning*; (d) extraer `receipt_items` con `line_total` incoherente sin emitir `TOTAL_MISMATCH`. El paquete da ejemplos de marcadores y warnings pero no define umbral mínimo de señal, longitud útil ni algoritmo exacto.
- **Evidencia:** `INDICATIVE` — no existe `backend/app/domain/receipts.py` ni su módulo; el paquete §3 y `spec.md::RF-04` enumeran marcadores y warnings pero no umbrales verificables. `CORROBORATED` — el único extractor presente, `<PROJECT_ROOT>/backend/app/modules/profiles/routes.py::extract_profile_values()` líneas 165-175, es una búsqueda de etiquetas `^\s*{label}\s*[:#-]` insuficiente para SUNAT; `<PROJECT_ROOT>/backend/app/modules/ingestion/validation.py` valida forma y tamaño, no semántica de comprobante.
- **Impacto:** `HIGH` — persistencia de documentos ajenos al dominio (con el mismo efecto de exposición que PRE-02) o rechazo de comprobantes válidos; erosión de la precisión de extracción y de *Evals*.
- **Probabilidad:** `MEDIA-ALTA` — los escenarios negativos del Gate E2E (carta/historia clínica) son explícitamente parte de `CA-03` y del plan `IMP-T04`.
- **Confianza:** `MEDIA` — el riesgo es de diseño; la magnitud depende de los umbrales que se implementen.
- **Severidad:** `HIGH`.
- **RECOMENDACIÓN:** `REMEDIATE`.
- **Cobertura:** `SUFFICIENT` (requisitos y extractor actual inspeccionados); `LIMITED` (componente nuevo, sin ejecución).
- **Resultado esperado:** criterio determinista y documentado de «señal válida» (marcadores fuertes + consistencia mínima de cabecera) antes de aceptar `boleta`/`factura`; el RUC módulo-11 SE emite como `INVALID_RUC_CHECK_DIGIT` en `validation_warnings_json` y **nunca** bloquea; warnings `TOTAL_MISMATCH`, `MISSING_ISSUER_RUC`, `MISSING_ISSUE_DATE` calculados y recalculados en edición; corpus sintético con positivos y negativos (`not-a-receipt`, `unreadable-blurry`) y ≥ 20 pruebas backend (`CA-03`) que demuestren precisión y rechazo; sin `profile_id` obligatorio del cliente.

#### PRE-04 — Rechazo sin persistir: huérfanos en almacenamiento y fuga en el mensaje

- **Activo:** confidencialidad e integridad del almacenamiento confinado; que `NOT_A_RECEIPT` y `UNREADABLE_RECEIPT` no dejen objeto en disco ni fila en BD.
- **Escenario:** el flujo actual de subida valida y **publica** el objeto en almacenamiento definitivo antes de ejecutar el OCR y antes del `commit`. Si el clasificador se inserta después de la publicación, una rama de rechazo que solo limpie staging dejará el objeto publicado huérfano; el bloque `finally` cierra staging y libera la reserva, pero **no borra el objeto publicado**. En el lote ocurre lo mismo: `store_stream()` publica primero y el borrado explícito solo existe para fallo de OCR y de persistencia. Adicionalmente, un mensaje que incluya `str(exc)` o la ruta del archivo revelaría información del servidor; la diferencia de tiempo entre «ilegible» y «no comprobante» es un canal lateral de bajo impacto en una instalación local.
- **Evidencia:** `CORROBORATED` — `<PROJECT_ROOT>/backend/app/modules/ingestion/routes.py` líneas 225-236 (validar → `publish_incoming_file`), 238-248 (OCR), 305-313 (`commit`), 326-334 (`finally` sin borrado del objeto publicado); `<PROJECT_ROOT>/backend/app/modules/ingestion/folder_import.py` líneas 293-301 (`store_stream` publica), 329-339 (borrado en `OCR_FAILED`) y 400-407 (borrado en `PERSISTENCE_FAILED`). `INDICATIVE` — el paquete y `03-data-model-and-storage-contract.md` §3 exigen «elimina staging, no guarda en BD/disco», pero no prescriben el punto exacto de inserción del clasificador ni la comprobación de 0 objetos/0 filas.
- **Impacto:** `HIGH` — archivos no-comprobante (potencialmente sensibles) persisten en `<storage_path>/objects/` y podrían recuperarse o descargarse; incumplimiento de `CA-03`.
- **Probabilidad:** `MEDIA-ALTA` — es un error frecuente si el clasificador se añade en el punto más cómodo del flujo.
- **Confianza:** `ALTA` en el código actual; `MEDIA` en la decisión de implementación futura.
- **Severidad:** `HIGH`.
- **RECOMENDACIÓN:** `REMEDIATE`.
- **Cobertura:** `SUFFICIENT` (ambos flujos inspeccionados); `LIMITED` (sin ejecución).
- **Resultado esperado:** ejecutar la clasificación sobre el texto extraído **antes** de publicar en almacenamiento definitivo (validar → OCR → clasificar → publicar → persistir); si por diseño se publica antes, borrar explícitamente el objeto con `storage.delete()` en **ambas** ramas de rechazo y en todos los puntos de salida; verificar `0` filas en `documents`/`receipts`/`receipt_items` y `0` objetos nuevos tras cada rechazo, tanto individual como en lote; mensajes limitados a códigos estables (`UNREADABLE_RECEIPT`, `NOT_A_RECEIPT`) más texto i18n, sin `str(exc)`, sin rutas ni hashes; `check-hygiene = 0`.

#### PRE-05 — Migración dual, integridad referencial y catálogo exacto de 2 perfiles

- **Activo:** integridad de SQLite y PostgreSQL; catálogo fijo de solo `boleta` y `factura`; coexistencia con una base ya poblada por `F02`..`F05`.
- **Escenario:** (a) `BASE_PROFILES` define 5 perfiles genéricos y tanto `seed.py` como `ensure_base_profiles()` insertan solo los que faltan, sin retirar los antiguos: una base existente termina con 5 + 2 perfiles, violando «exactamente 2»; (b) los documentos actuales referencian esos `profile_id`, por lo que borrar los perfiles sin reasignarlos antes bloquea por FK o deja documentos huérfanos; (c) el DDL de `receipts` (UNIQUE `document_id`) y `receipt_items` (FK, `line_number >= 1`, `UniqueConstraint(receipt_id, line_number)`) debe declarar `ON DELETE CASCADE` en ambas migraciones, y SQLite solo aplica FKs si la conexión de Alembic activa `PRAGMA foreign_keys=ON` — el engine de la aplicación lo hace, pero `engine_from_config()` de `env.py` no; (d) `POST/PATCH/DELETE /api/v1/profiles` siguen montados hoy y deben deshabilitarse o retirarse, dejando `GET` como única operación.
- **Evidencia:** `CORROBORATED` — `<PROJECT_ROOT>/backend/app/domain/profiles.py` líneas 84-151 (5 perfiles), `<PROJECT_ROOT>/backend/app/adapters/db/seed.py` líneas 74-101 y `<PROJECT_ROOT>/backend/app/modules/profiles/routes.py::ensure_base_profiles()` líneas 43-74 (solo insertan faltantes), `<PROJECT_ROOT>/backend/app/modules/profiles/routes.py` líneas 228-355 (`POST`/`PATCH`/`DELETE` montados), `<PROJECT_ROOT>/backend/app/adapters/db/engine.py` líneas 32-43 (`PRAGMA` solo en el engine de app), `<PROJECT_ROOT>/backend/alembic/env.py` líneas 35-50 (sin `PRAGMA`), `03-data-model-and-storage-contract.md` §2 y §4 (2 perfiles, CASCADE, dualidad). `INDICATIVE` — la migración nueva aún no existe.
- **Impacto:** `HIGH` — catálogo inconsistente en bases existentes, pérdida de integridad referencial al eliminar documentos, riesgo de fallo de migración en SQLite y exposición de una superficie de escritura de perfiles que debe estar cerrada.
- **Probabilidad:** `ALTA` — el proyecto ya tiene base local con datos de fases anteriores; la migración se aplicará sobre ella.
- **Confianza:** `ALTA` en el estado actual; `MEDIA` en el diseño de la migración futura.
- **Severidad:** `HIGH`.
- **RECOMENDACIÓN:** `REMEDIATE`.
- **Cobertura:** `SUFFICIENT` (catálogo, seed, rutas y conexiones inspeccionados); `LIMITED` (migración aún no escrita; PostgreSQL solo se verifica en CI).
- **Resultado esperado:** migración Alembic idempotente que cree `receipts` y `receipt_items` con FKs `ON DELETE CASCADE`, UNIQUE y CHECK correspondientes en SQLite y PostgreSQL, con `render_as_batch` y `PRAGMA foreign_keys=ON` en la conexión de migración; reduzca el catálogo a exactamente 2 perfiles reasignando documentos previos antes de eliminar los antiguos y verificando 0 huérfanos; `GET /api/v1/profiles` devuelva solo `boleta`/`factura` y `POST/PATCH/DELETE` respondan `403` o dejen de estar en rutas públicas; prueba de doble aplicación de la migración y verificación del DDL PostgreSQL en CI.

#### PRE-06 — Mass-assignment y trazabilidad en `PATCH /api/v1/documents/{id}/receipt`

- **Activo:** integridad de la auditoría de edición (`updated_by`, `is_manually_edited`, `document_date`) y del dominio de `receipt_type`.
- **Escenario:** un DTO sin `extra="forbid"` que acepte `id`, `document_id`, `receipt_id`, `uploaded_by`, `updated_by`, `is_manually_edited` o `created_at` permite a un `user` alterar autoría o metadatos de auditoría, o modificar el tipo fuera de `('boleta','factura')` y romper el CHECK. El endpoint debe estar disponible para `admin` **y** `user` (comprobantes compartidos), por lo que la única defensa es fijar esos campos en servidor desde `current_user` y validar estrictamente el payload de cabecera e `items[]`.
- **Evidencia:** `CORROBORATED` — `<PROJECT_ROOT>/backend/app/modules/ingestion/schemas.py` líneas 95-103 (`FolderImportRequest` con `ConfigDict(extra="forbid")`, patrón correcto); `<PROJECT_ROOT>/backend/app/modules/profiles/routes.py::patch_document_fields()` líneas 358-426 (usa `current_user`, valida claves permitidas y fija `row.updated_by = user.id`); `current_user`/`require_admin` disponibles en `<PROJECT_ROOT>/backend/app/core/dependencies.py`. `INDICATIVE` — el endpoint nuevo y su DTO no existen todavía.
- **Impacto:** `MEDIUM` — suplantación de la trazabilidad de edición y posibles valores fuera del contrato; no hay IDOR relevante porque el modelo comparte comprobantes entre los 4 miembros.
- **Probabilidad:** `MEDIA`.
- **Confianza:** `MEDIA-ALTA` (el patrón seguro ya existe en el proyecto).
- **Severidad:** `MEDIUM`.
- **RECOMENDACIÓN:** `REMEDIATE`.
- **Cobertura:** `SUFFICIENT` (patrones de referencia inspeccionados); `LIMITED` (endpoint nuevo).
- **Resultado esperado:** DTO Pydantic con `extra="forbid"` y solo cabecera + `items[]`; `Depends(current_user)` sin `require_admin`; `updated_by = user.id`, `is_manually_edited = true`, `documents.document_date` e índice sincronizados y warnings recalculados **en servidor**; `receipt_type` validado al par `boleta`/`factura`; `items[]` con `line_number >= 1` y sin duplicados ni IDs manipulables; prueba de que un payload con campos de identidad/auditoría se rechaza con `422` y de que ambos roles pueden editar.

#### PRE-07 — `GET /api/v1/receipts/summary`: agregaciones y `recent[]` sin exposición excesiva

- **Activo:** confidencialidad mínima de los datos estructurados (RUC, emisor, montos) y corrección de las agregaciones mostradas en Inicio.
- **Escenario:** `recent[]` podría devolver el detalle completo del comprobante (texto OCR, *chunks*, ítems) en lugar de un resumen acotado; `totals_by_currency` podría mezclar monedas o desbordar `Numeric(12,2)`; una consulta con SQL interpolado podría dar lugar a inyección. Aunque el modelo aprobado es de comprobantes compartidos, el endpoint debe exigir autenticación y devolver únicamente los campos necesarios para la vista de Inicio.
- **Evidencia:** `CORROBORATED` — `<PROJECT_ROOT>/backend/app/modules/ingestion/routes.py::list_documents()` líneas 381-417 hace `del user` y devuelve todos los documentos a cualquier usuario autenticado (confirma el modelo compartido), usando el DTO acotado `DocumentSummaryResponse`. `INDICATIVE` — el paquete nombra los campos de `summary` pero no define su DTO ni su consulta.
- **Impacto:** `MEDIUM` — exposición mayor a la necesaria y cifras agregadas incorrectas en la vista principal.
- **Probabilidad:** `MEDIA`.
- **Confianza:** `MEDIA`.
- **Severidad:** `MEDIUM`.
- **RECOMENDACIÓN:** `REMEDIATE`.
- **Cobertura:** `SUFFICIENT` (modelo de visibilidad inspeccionado); `LIMITED` (endpoint nuevo).
- **Resultado esperado:** `Depends(current_user)`; `recent[]` con DTO de resumen (id, tipo, serie-número, emisor, fecha, total, moneda) sin *chunks*, texto OCR ni ítems completos; `totals_by_currency` agrupado por moneda con `Numeric` y sin mezclas; consultas ORM parametrizadas; prueba de que `admin` y `user` obtienen el resumen compartido y de que no aparecen campos no previstos.

#### PRE-08 — Indexación de RUC/serie/producto sin romper citas ni el índice híbrido

- **Activo:** integridad del grounding de citas y del índice híbrido (FTS5 en SQLite / `tsvector` en PostgreSQL), y precisión de *Recall@K*/*MRR*.
- **Escenario:** para hacer buscables los datos estructurados se podría (a) insertar *chunks* sintéticos con `page_number` y `char_start`/`char_end` falsos, rompiendo `Citation Grounding Accuracy` y la navegación `[comprobante, página, fragmento]`; (b) duplicar contenido en el índice léxico sin sincronizarlo con `document_chunks`, generando *drift*; (c) filtrar búsquedas por `uploaded_by` de forma inconsistente con el modelo compartido; (d) implementar el indexado solo en SQLite y dejar PostgreSQL sin la misma capacidad.
- **Evidencia:** `CORROBORATED` — `document_chunks` conserva `page_number`, `char_start`/`char_end` y es la base de las citas (`03-data-model-and-storage-contract.md` §3, `04-api-and-component-contract.md` §5.1); `STATE.md` registra la verificación real de grounding en `F03-T03` y la paridad RRF `k=60` en ambos adaptadores. `INDICATIVE` — el paquete pide indexar emisor/RUC/serie/ítems pero no especifica cómo se representan esos datos en el índice ni cómo se citan.
- **Impacto:** `MEDIUM` — citas inválidas, pérdida de precisión de recuperación y divergencia entre adaptadores.
- **Probabilidad:** `MEDIA`.
- **Confianza:** `MEDIA`.
- **Severidad:** `MEDIUM`.
- **RECOMENDACIÓN:** `REMEDIATE`.
- **Cobertura:** `SUFFICIENT` (contrato de citas e índice inspeccionado); `LIMITED` (diseño de indexación estructurada no escrito).
- **Resultado esperado:** indexar el resumen estructurado en un campo de búsqueda dedicado y/o en *chunks* con `document_id` real, `page_number` válido y offsets revalidables; cualquier fragmento devuelto debe citar un `document_chunk` existente; sin duplicación ni *drift* entre `document_chunks` y FTS5/`tsvector`; paridad SQLite/PostgreSQL; prueba de búsqueda por RUC, serie y texto de ítem con clic en cita que navega al visor, sin regresión en *Evals* de grounding.

#### PRE-09 — Higiene pública, secretos, dependencias y aislamiento LLM en el código nuevo

- **Activo:** `P4 = 0` (`G-6b`), ausencia de secretos y cumplimiento de los gates `G-5` y `G-8`.
- **Escenario:** los nuevos mensajes de error, warnings, evidencias o volcados incluyan rutas absolutas del host, `/@fs/` o texto de excepción; que se añadan dependencias fuera de lo autorizado; que la adaptación de búsqueda/consulta active accidentalmente un proveedor LLM externo.
- **Evidencia:** `CORROBORATED` — `AGENTS.md` y `STATE.md` fijan `P4 = 0`, `LLM_ENABLED=false` por defecto en `<PROJECT_ROOT>/backend/app/core/config.py` línea 31, y `G-5`/`G-8` como gates restringidos; la línea base registra `check-hygiene = 0`. `INDICATIVE` — código y evidencias de `IMP-T01` aún no escritos.
- **Impacto:** `LOW` — incumplimiento de gates e higiene; no compromiso directo de datos en el estado actual.
- **Probabilidad:** `BAJA`.
- **Confianza:** `ALTA` en los controles existentes.
- **Severidad:** `LOW`.
- **RECOMENDACIÓN:** `REMEDIATE`.
- **Cobertura:** `SUFFICIENT` (configuración y reglas inspeccionadas); `LIMITED` (sin artefactos nuevos).
- **Resultado esperado:** `check-hygiene.py = 0` tras cada escritura y en el cierre; `0` rutas del host en reportes/evidencias (stack traces normalizados a `<PROJECT_ROOT>` y `<VENV>`); `0` nuevas dependencias salvo necesidad verificada; `0` llamadas reales a LLM; `temporary/` intacto (`G-11` no ejecutado) y sin `git push` (`G-12` no ejecutado).

#### PRE-10 — Exposición fuera de loopback: superficie no autorizada en este bloque

- **Activo:** postura de seguridad perimetral ante una futura exposición del servicio.
- **Escenario:** si en algún momento se publicara DocLenz fuera de `127.0.0.1`, el limitador de intentos de login y la protección de origen quedarían por debajo del nivel deseable. Esta revisión **no** evalúa ese escenario como parte de `IMP-T01`: el binding por defecto es loopback y no hay autorización para exponer el servicio ni para crear remoto (`G-12`).
- **Evidencia:** `CORROBORATED` — `<PROJECT_ROOT>/backend/app/core/config.py` línea 20 (`host = 127.0.0.1`); `AGENTS.md` (`G-5`, `G-12` pendientes); `STATE.md` registra el seguimiento `LOW/DEFER` de `F01` sobre rate limiting bajo loopback.
- **Impacto:** `INFO` — ninguno bajo el alcance autorizado actual; condicionado a una decisión futura de exposición.
- **Probabilidad:** `BAJA` (requiere una decisión de Lino no tomada).
- **Confianza:** `ALTA`.
- **Severidad:** `INFO`.
- **RECOMENDACIÓN:** `DEFER` (fuera de alcance de `IMP-T01`; **no** se propone `G-10` y **no** se declara `RIESGO ACEPTADO`).
- **Cobertura:** `SUFFICIENT` (configuración y gates inspeccionados).
- **Resultado esperado:** reevaluar únicamente si se autoriza exposición fuera de loopback; mientras tanto, mantener el binding por defecto y sin remoto.

---

### 2. Controles existentes verificados (no son hallazgos)

- `validate_staged_upload()`, `_validate_pdf()` y `_validate_image()`: firma (*magic bytes*), tope de 50 MB y anti-bombas por páginas/objetos/píxeles/frames (`<PROJECT_ROOT>/backend/app/modules/ingestion/validation.py`). **Pendiente de ajuste:** retirar `.txt`/`.md` (PRE-02).
- `LocalQuotaStorageAdapter`: confinamiento de raíz, rechazo de *reparse points*, `O_NOFOLLOW`, publicación atómica, cuota mínima 512 MB y reserva de 2 GB (`<PROJECT_ROOT>/backend/app/adapters/storage/local_quota.py`).
- `ConfinedMultiPartParser`: staging dentro de la raíz de almacenamiento, un solo archivo, límite de bytes y limpieza en `except`/`finally` (`<PROJECT_ROOT>/backend/app/modules/ingestion/multipart.py`).
- `resolve_import_root()` y `enumerate_candidates()`: allowlist, rechazo de UNC/dispositivo/symlinks, `resolve(strict=True)` y presupuesto de lote (`<PROJECT_ROOT>/backend/app/modules/ingestion/path_policy.py`, `folder_import.py`).
- `_safe_original_filename()`, `_safe_name()` y mapeo de excepciones a códigos estables (`{"code": ...}`) sin `str(exc)` (`<PROJECT_ROOT>/backend/app/modules/ingestion/routes.py`, `folder_import.py`, `schemas.py`).
- `current_user` y `require_admin`: JWT con `sub`/`jti`/`sv`, usuario activo y versión de sesión vigente (`<PROJECT_ROOT>/backend/app/core/dependencies.py`).
- `bootstrap_admin()`: fallo cerrado si ya existe administrador, contraseña ≥ 12 caracteres y hash `Argon2id`, sin imprimir credenciales (`<PROJECT_ROOT>/backend/app/modules/auth/bootstrap.py`).
- `render_as_batch` ya configurado para SQLite en `<PROJECT_ROOT>/backend/alembic/env.py` (debe complementarse con `PRAGMA foreign_keys=ON`, PRE-05).

Estos controles están **inspeccionados estáticamente**; en la revisión POST deberán estar **demostrados en ejecución** para la nueva superficie. No se ha ejecutado `uv audit` ni `pnpm audit` en esta revisión PRE: no hay dependencias nuevas propuestas y el dictamen sobre hallazgos `CRITICAL`/`HIGH` se reserva para la POST si aparecieran.

---

### 3. Resumen y conclusión PRE

**Conclusión PRE:** `READY_WITH_CONCERNS`.

El diseño de `IMP-T01` es implementable dentro del alcance autorizado y no requiere ningún gate nuevo ni ampliación de `G-8` para que el Developer inicie. No obstante, el estado actual del código contiene cinco brechas `HIGH` (PRE-01..PRE-05) que son requisitos de seguridad e integridad, no cambios de alcance: la divergencia de rutas SQLite, la aceptación vigente de `.txt`/`.md`, la falta de un criterio robusto de comprobante, el riesgo de huérfanos en rechazo y la migración/catálogo sobre bases existentes. Deben tratarse como criterios de aceptación verificables y comprobarse en ejecución en la revisión POST (`CA-01`). **No se solicita `G-10` ni se declara `RIESGO ACEPTADO`.**

**Conteo por severidad:**

| Severidad | Cantidad | Condiciones |
|---|---:|---|
| `CRITICAL` | 0 | — |
| `HIGH` | 5 | `PRE-01`, `PRE-02`, `PRE-03`, `PRE-04`, `PRE-05` |
| `MEDIUM` | 3 | `PRE-06`, `PRE-07`, `PRE-08` |
| `LOW` | 1 | `PRE-09` |
| `INFO` | 1 | `PRE-10` |
| **Total** | **10** | 9 `REMEDIATE` + 1 `DEFER` |

**Condiciones `REMEDIATE` que el implementador debe atender:**

1. `PRE-01` (HIGH) — helper único de normalización SQLite relativa + `mkdir`, usado por `engine.py`, `bootstrap.py` y `alembic/env.py` (online, offline y override `DOCLENZ_DB_URL`), con regresión desde `cwd=backend/`.
2. `PRE-02` (HIGH) — retirar `.txt`/`.md` de extensiones y validadores; `415` en subida individual y lote; conservar *magic bytes* como autoridad.
3. `PRE-03` (HIGH) — criterio determinista y documentado de comprobante SUNAT; RUC módulo-11 solo como *warning*; warnings aritméticos y de campos; corpus sintético con negativos.
4. `PRE-04` (HIGH) — clasificar antes de publicar (o borrar el objeto en todas las ramas de rechazo); `0` filas y `0` objetos; mensajes solo con códigos estables e i18n.
5. `PRE-05` (HIGH) — migración dual idempotente con `ON DELETE CASCADE`, `PRAGMA foreign_keys=ON` en Alembic, catálogo exacto de 2 perfiles con reasignación previa, y `POST/PATCH/DELETE /profiles` deshabilitados.
6. `PRE-06` (MEDIUM) — DTO con `extra="forbid"` en `PATCH /api/v1/documents/{id}/receipt`; `updated_by`, `is_manually_edited`, fecha y warnings fijados en servidor; `receipt_type` validado; `items[]` sin IDs manipulables.
7. `PRE-07` (MEDIUM) — `GET /api/v1/receipts/summary` autenticado, con `recent[]` acotado y `totals_by_currency` agrupado por moneda; consultas ORM parametrizadas.
8. `PRE-08` (MEDIUM) — indexación de RUC/serie/producto con citas revalidables, sin *drift* y con paridad FTS5/`tsvector`.
9. `PRE-09` (LOW) — `check-hygiene = 0`, sin rutas del host ni secretos, sin nuevas dependencias ni llamadas LLM; `temporary/` intacto y sin `push`.

**Recomendaciones no emitidas:** `0 PROPONER_G10`. La única condición no `REMEDIATE` es `PRE-10` (`INFO/DEFER`, fuera de alcance por el binding loopback y la ausencia de `G-12`). Sin `PASSED`/`NO-PASSED` (competencia del Tester). Sin correcciones implementadas por este Auditor. Sin escrituras fuera de este reporte.

**Pendiente:** addenda `## Revisión POST (2026-11-23)` en este mismo archivo, en modo `append-only`, tras la verificación funcional independiente, comprobando que las 9 condiciones `REMEDIATE` quedaron demostradas en ejecución, que el riesgo original de `F05-T04-B01` quedó reproducido y corregido, y que la corrección no abrió una ruta equivalente.

---

## Revisión POST (2026-11-23)

### 0. Alcance, método y cobertura

Se añade esta sección en modo `append-only`; la sección PRE queda intacta (únicamente se normalizaron dos literales de ruta para `P4 = 0`, sin cambiar hallazgos).

**Fuentes adicionales leídas:** `reports/implementation/IMP/IMP-T01-developer.md`; evidencias `IMP-T01-{red,green,refactor,collect}.txt`; código implementado `<PROJECT_ROOT>/backend/app/adapters/db/{sqlite_url,engine,models}.py`, `<PROJECT_ROOT>/backend/app/modules/auth/bootstrap.py`, `<PROJECT_ROOT>/backend/alembic/env.py`, `<PROJECT_ROOT>/backend/alembic/versions/c1d2e3f4a5b6_receipts_and_receipt_catalog.py`, `<PROJECT_ROOT>/backend/app/domain/receipts.py`, `<PROJECT_ROOT>/backend/app/modules/receipts/{routes,schemas,service}.py`, `<PROJECT_ROOT>/backend/app/modules/ingestion/{receipt_pipeline,routes,schemas,validation,folder_import}.py`, `<PROJECT_ROOT>/backend/app/modules/profiles/routes.py`, `<PROJECT_ROOT>/backend/app/modules/search/service.py`, `<PROJECT_ROOT>/backend/app/domain/search.py`, `<PROJECT_ROOT>/backend/app/adapters/db/fts.py`, `<PROJECT_ROOT>/backend/app/modules/evals/{dataset,harness}.py` y las pruebas focalizadas correspondientes.

**Reproducción del riesgo original:** las evidencias `IMP-T01-red.txt` conservan la reproducción real de `F05-T04-B01` (9 fallos: `ModuleNotFoundError` del helper inexistente y `sqlite3.OperationalError: unable to open database file` con `cwd=backend/` y URL relativa) y la ausencia de `app.domain.receipts` (1 error de colección). Adicionalmente, **este Auditor reejecutó de forma independiente** la batería focalizada de las seis áreas de riesgo con `uv run python -m pytest` desde `<PROJECT_ROOT>/backend`, obteniendo **`79 passed, 0 failed`** (3 avisos de deprecación de `starlette`/`httpx`, normalizados a `<VENV>`; sin rutas del host en este reporte). Por tanto, las condiciones cuyo control está cubierto por esas pruebas se califican `REPRODUCED` en esta sesión; las propiedades solo inspeccionadas en código se califican `CORROBORATED`.

**Cobertura Git:** por instrucción del encargo **no se ejecutaron comandos Git**. Cobertura declarada: **`HEAD`/árbol de trabajo según la línea base documentada** en `STATE.md` (`16` commits limpios en `main` hasta `e08c036`). **No cubrió `refs`, historial completo ni otras ramas.** Sin remoto, `push` ni escrituras Git.

**Higiene:** `uv run --project backend python tools/scripts/check-hygiene.py` → **`0 findings (P4=0, no secrets or prohibited indexed files)`**, ejecutado sobre el estado previo a esta addenda y **re-ejecutado tras escribirla** (resultado en §4). La incidencia `INC-01` del Developer queda así resuelta: el finding por literales de ruta en el informe PRE ya no está presente.

---

### 1. Verificación de las 9 condiciones PRE `REMEDIATE`

| Condición | Riesgo original | Control verificado | Evidencia | Clasificación | Estado |
|---|---|---|---|---|---|
| **PRE-01 (HIGH)** `F05-T04-B01` | migración y bootstrap abren BD distinta con `cwd=backend/` | `normalize_sqlite_url()`/`alembic_url()` en `<PROJECT_ROOT>/backend/app/adapters/db/sqlite_url.py` son el único resolvedor; los invocan `engine.py:16`, `bootstrap.py:71-74` (antes de `set_main_option`) y `alembic/env.py:17-30,34-37,53-59` (online, offline y `DOCLENZ_DB_URL`), con `mkdir` del directorio padre | `IMP-T01-red.txt` (reproducción real, 9 fallos); `IMP-T01-green.txt` 10/10; 10 pruebas de `test_sqlite_url_normalization.py` reejecutadas por este Auditor; `test_alembic_migration_and_bootstrap_share_the_same_file_from_backend_cwd` | `REPRODUCED` + `CORROBORATED` | **ATENDIDO** |
| **PRE-02 (HIGH)** `.txt`/`.md` aceptados | ingesta de no-comprobantes en individual y lote | `SUPPORTED_EXTENSIONS` y `_EXTENSIONS` de `validation.py` ya no incluyen `.txt`/`.md`; eliminada la rama `_validate_text`; `folder_import.py` reutiliza el mismo conjunto; firma *magic bytes* sigue siendo autoridad | `validation.py:52-76`; `IMP-T01-collect.txt` (`test_rejects_text_formats_as_unsupported_media_type[txt]`, `[md]`); 14/14 pruebas de validación reejecutadas | `REPRODUCED` + `CORROBORATED` | **ATENDIDO** |
| **PRE-03 (HIGH)** clasificador SUNAT | falsos positivos/negativos; RUC bloqueante | `receipts.py`: regla documentada de señal válida (serie-correlativo + ≥1 señal estructural), marcadores fuertes para el tipo, `valid_ruc_check_digit()` (módulo 11) emitido **solo** como `INVALID_RUC_CHECK_DIGIT` en `recompute_warnings()`, nunca como rechazo; warnings aritméticos y de campos; confianza 0..1 | `receipts.py:3-9,58,120-130,210-226,246-323`; 23/23 pruebas de `test_receipt_classifier.py` reejecutadas; corpus `synthetic-receipts-evals-v1` con negativos | `REPRODUCED` + `CORROBORATED` | **ATENDIDO** (con observación `POST-02`) |
| **PRE-04 (HIGH)** rechazo sin persistir | huérfanos en staging/disco y fuga en mensajes | `receipt_pipeline.extract_and_classify()` ejecuta OCR + clasificación **antes** de publicar: en subida (`routes.py:233-243` → `publish_incoming_file` en 246) y en lote dentro de `validate_staged` (`folder_import.py:283-309`), por lo que `store_stream` no publica si hay rechazo; mensajes = código estable + `RECEIPT_MESSAGES` i18n vía `main.py::http_error`, sin `str(exc)` ni rutas | `routes.py:96-100,233-243`; `folder_import.py:283-322`; pruebas `test_not_a_receipt_rejects_without_objects_or_rows`, `test_unreadable_receipt_rejects_without_objects_or_rows`, `test_rejection_messages_never_expose_paths_or_exception_text`, `test_non_receipt_file_is_failed_without_persisting`, `test_unreadable_file_is_failed_without_persisting` — todas reejecutadas, `0 filas`/`0 objetos` | `REPRODUCED` | **ATENDIDO** |
| **PRE-05 (HIGH)** migración dual y catálogo | catálogo de 5 perfiles, FKs sin CASCADE/PRAGMA, no idempotente | migración `c1d2e3f4a5b6` crea `receipts`/`receipt_items` con `ON DELETE CASCADE`, `UNIQUE`, `CHECK`, índices, `PRAGMA foreign_keys=ON` en `upgrade()` y en `alembic/env.py:53-59`; `_reconcile_profiles()` reasigna perfiles legacy antes de podar a `{boleta, factura}`; `POST/PATCH/DELETE /profiles` devuelven `403` (`include_in_schema=False`); `BASE_PROFILES` = 2 | `c1d2e3f4a5b6...py:44-182`; `profiles/routes.py:160-178`; `profiles.py`/`seed.py`; pruebas de idempotencia y catálogo legacy (`test_profile_catalog.py` 2/2), `test_delete_document_cascades_receipt_and_items`, reejecutadas | `REPRODUCED` + `CORROBORATED` | **ATENDIDO** |
| **PRE-06 (MEDIUM)** mass-assignment en `PATCH` | alteración de autoría/auditoría y tipos fuera del contrato | `ReceiptPatchRequest` y `ReceiptItemInput` con `ConfigDict(extra="forbid")`, sin IDs ni campos de auditoría; `apply_receipt_patch()` fija `updated_by = user.id`, `is_manually_edited = True`, `updated_at`, recalcula warnings y sincroniza fecha/título en servidor; `receipt_type` acotado por `Literal`; `items[]` con `line_number` único; `Depends(current_user)` para `admin` y `user` | `receipts/schemas.py:57-95`; `receipts/service.py:228-288`; `ingestion/routes.py:535-547`; pruebas `test_patch_rejects_identity_fields_and_invalid_values`, `test_patch_receipt_as_admin_updates_audit_warnings_and_document`, `test_user_can_patch_shared_receipt`, reejecutadas | `REPRODUCED` + `CORROBORATED` | **ATENDIDO** (con hallazgo `POST-01`) |
| **PRE-07 (MEDIUM)** exposición en `summary` | datos ajenos/agregaciones incorrectas | `GET /api/v1/receipts/summary` exige `Depends(current_user)`; `build_summary()` usa consultas ORM parametrizadas, agrupa por moneda con `func.sum`, acota `recent[]` a 10 mediante DTO `RecentReceipt` sin OCR, *chunks* ni ítems | `receipts/routes.py:17-24`; `receipts/service.py:291-331`; `receipts/schemas.py:98-121`; prueba `test_summary_is_authenticated_and_acotado`, reejecutada | `REPRODUCED` + `CORROBORATED` | **ATENDIDO** |
| **PRE-08 (MEDIUM)** indexación RUC/serie/producto | *drift* y citas no revalidables | `_upsert_summary_chunk()` indexa el resumen en un `DocumentChunk` real (`document_id` válido, `page_number=1`, `chunk_index=1_000_000`, `char_start=0`, `char_end=len(content)`) y lo **actualiza** en `apply_receipt_patch()`; los *triggers* `AFTER INSERT/UPDATE/DELETE` de `document_chunks` mantienen FTS5 sincronizado; mismo mecanismo para `tsvector` por el modelo declarativo | `receipts/service.py:82-124,173,286`; `models.py:262-287`; migración `a7ef2dbdf480...py:265-281`; pruebas `test_search_by_ruc_serie_and_product_with_revalidable_citations` y `test_patch_refreshes_structured_chunk_without_drift`, reejecutadas | `REPRODUCED` + `CORROBORATED` | **ATENDIDO** (con hallazgo `POST-01` sobre el filtro por tipo) |
| **PRE-09 (LOW)** higiene/dependencias/LLM | rutas del host, secretos, dependencias nuevas, LLM real | sin cambios en `pyproject.toml`/`uv.lock` (0 dependencias nuevas); `LLM_ENABLED=false`; `temporary/` intacto; sin Git/push; `check-hygiene.py = 0` antes y después de esta addenda; `ruff`/`mypy --strict`/`uv audit` en 0 según `IMP-T01-refactor.txt` | `IMP-T01-refactor.txt:17-24`; verificación de higiene de este Auditor en §0 y §4 | `CORROBORATED` + `REPRODUCED` (higiene) | **ATENDIDO** |

`PRE-10` (`INFO/DEFER`) permanece **sin cambios**: binding por defecto `127.0.0.1`, sin remoto ni `G-12`. No se propone `G-10` ni se declara `RIESGO ACEPTADO`.

---

### 2. Hallazgos nuevos de la revisión POST

#### POST-01 — Deriva de `documents.profile_id` tras editar el tipo del comprobante

- **Activo:** coherencia entre `documents.profile_id`, `receipts.receipt_type` y el índice de búsqueda; fiabilidad de los filtros por tipo de la Biblioteca y de la búsqueda.
- **Escenario:** el visor permite corregir el tipo (`Boleta` / `Factura`) mediante `PATCH /api/v1/documents/{document_id}/receipt`. `apply_receipt_patch()` actualiza `receipt.receipt_type`, `documents.document_date`, `documents.title` y el *chunk* de resumen, pero **no actualiza `documents.profile_id`**. Tras cambiar, p. ej., una boleta a factura, el filtro rápido de la Biblioteca (`list_documents`, que consulta `Document.profile_id`) y el filtro `profile_id` de la búsqueda (que lee `d.profile_id` en `_LEXICAL_SQL` y lo compara en `apply_filters`) siguen devolviendo el tipo **antiguo**, mientras la ficha estructurada y el *chunk* indexado muestran el nuevo. `persist_receipt()` sí fija `document.profile_id = data.receipt_type` en la creación, por lo que la divergencia aparece solo después de una edición legítima.
- **Evidencia:** `CORROBORATED` — `<PROJECT_ROOT>/backend/app/modules/receipts/service.py::apply_receipt_patch()` líneas 278-287 (actualiza fecha, título y llama `_upsert_summary_chunk`, sin asignar `profile_id`) frente a `persist_receipt()` línea 170; `<PROJECT_ROOT>/backend/app/modules/ingestion/routes.py::list_documents()` filtra por `Document.profile_id`; `<PROJECT_ROOT>/backend/app/modules/search/service.py::_LEXICAL_SQL` selecciona `d.profile_id` y `<PROJECT_ROOT>/backend/app/domain/search.py::apply_filters()` línea 158 lo compara. La prueba `test_patch_refreshes_structured_chunk_without_drift` verifica el *chunk* pero no `profile_id`. No se ha ejecutado un escenario de cambio de tipo seguido de filtro (cobertura `LIMITED` para el efecto observable).
- **Impacto:** `MEDIUM` — resultados incorrectos en los filtros por tipo tras una edición permitida; el dato canónico en `receipts` permanece correcto y no hay exposición de datos ni pérdida de información.
- **Probabilidad:** `MEDIA` — requiere que el usuario edite el tipo en el visor, capacidad expresamente aprobada en el paquete (`IMP-T03`).
- **Confianza:** `ALTA` en la divergencia de código; `MEDIA` en la magnitud del efecto en la UI (no ejecutado por este Auditor).
- **Severidad:** `MEDIUM`.
- **RECOMENDACIÓN:** `REMEDIATE` — asignar `document.profile_id = payload.receipt_type` dentro de `apply_receipt_patch()` y ampliar `test_patch_refreshes_structured_chunk_without_drift` con un cambio de tipo seguido de filtro por `profile_id`. No bloquea el cierre de `IMP-T01`; puede atenderse como corrección acotada antes del commit o en `IMP-T02`/`IMP-T03`.

#### POST-02 — Verificación del RUC del corpus es autorreferencial

- **Activo:** fiabilidad de la señal `INVALID_RUC_CHECK_DIGIT` y utilidad de los comprobantes sintéticos como ground truth de *Evals*.
- **Escenario:** la prueba `test_valid_ruc_check_digit_is_true` calcula el dígito esperado con los **mismos** factores que la implementación, por lo que no detectaría una tabla de factores equivocada. Además, el RUC de ejemplo usado en el corpus (`20123456789`) no coincide con el dígito que el propio algoritmo produce para la base `2012345678` (6), de modo que un comprobante sintético «válido» puede mostrar la advertencia `INVALID_RUC_CHECK_DIGIT`. Dado que el verificador es **solo *warning*** y nunca bloquea, no hay rechazo de comprobantes válidos ni impacto de seguridad.
- **Evidencia:** `CORROBORATED` — `<PROJECT_ROOT>/backend/app/domain/receipts.py` líneas 58, 120-130 y 216; `<PROJECT_ROOT>/tests/unit/ingestion/test_receipt_classifier.py` líneas 169-179; `RECEIPT_MESSAGES` y `validation_warnings_json` son informativos. No se validó la tabla de factores contra una fuente SUNAT externa (fuera de alcance: sin servicios externos ni `G-5`).
- **Impacto:** `INFO` — ruido informativo en advertencias y menor capacidad de detección en la prueba; sin consecuencia funcional.
- **Probabilidad:** `BAJA`.
- **Confianza:** `MEDIA-ALTA` en el código; `MEDIA` en la corrección del valor de ejemplo frente a un RUC real.
- **Severidad:** `INFO`.
- **RECOMENDACIÓN:** `DEFER` — sustituir el RUC de ejemplo por uno con dígito verificador conocido y, si se refuerza el corpus, usar una aserción independiente del algoritmo. **Sin `G-10` y sin `RIESGO ACEPTADO`.**

---

### 3. Comprobación de rutas equivalentes abiertas por la corrección

- **(a)** La normalización SQLite crea directorios padre también para URLs absolutas y resuelve las relativas contra la raíz del proyecto; no se detectó una segunda ruta que vuelva a abrir la BD en función del `cwd`. Queda como límite de configuración local (`G-3`) que la URL no impone un confinamiento explícito contra `..`: no es entrada de usuario remoto y no amplía el alcance autorizado.
- **(b)** Clasificar antes de publicar no dejó ruta equivalente: los rechazos elevan `ReceiptRejection`/`FolderReceiptRejection` desde `validate_staged`, por lo que `store_stream` no publica y el staging se limpia; las pruebas de `0 filas`/`0 objetos` cubren ambos endpoints. Los errores genéricos de OCR se mapean a `UNREADABLE_RECEIPT` (fallo cerrado).
- **(c)** Deshabilitar la escritura de perfiles no abrió otra vía: `ensure_base_profiles()` y `seed.py` solo insertan `boleta`/`factura`, y las tres rutas mutantes devuelven `403` con `include_in_schema=False`.
- **(d)** El nuevo `summary` no expone más datos: DTO acotado, autenticación obligatoria y agregados ORM; no aparecen *chunks*, OCR ni ítems.
- **(e)** Los *triggers* FTS5 mantienen el *chunk* de resumen sincronizado en inserción, actualización y borrado; la única divergencia detectada es la del filtro por tipo (`POST-01`), que afecta a `documents.profile_id` y no al contenido indexado.

No se detectaron rutas equivalentes adicionales derivadas de las correcciones.

---

### 4. Resumen y conclusión POST

**Conclusión POST:** `READY_WITH_CONCERNS`.

Las nueve condiciones `REMEDIATE` de la PRE quedaron **atendidas y demostradas en ejecución** (reejecución propia de `79 passed, 0 failed`, más la evidencia RED/GREEN/REFACTOR y la suite completa de `411 passed, 3 skipped, 0 failed` en orden canónico e invertido documentada por el Developer). El riesgo original `F05-T04-B01` quedó reproducido en RED y corregido y verificado en GREEN/REFACTOR, sin rutas equivalentes. Subsiste un hallazgo nuevo `MEDIUM` (`POST-01`, deriva de `profile_id` tras editar el tipo) que no bloquea la entrega pero debe remediarse, y una observación `INFO` (`POST-02`, `DEFER`). No se solicita `G-10`, no se declara `RIESGO ACEPTADO` y no se emite `PASSED`/`NO-PASSED`.

**Estado PRE-01..PRE-09:** `ATENDIDO` (9/9). `PRE-10`: `DEFER` sin cambios.

**Conteo de hallazgos de la POST:**

| Severidad | Cantidad | Condiciones |
|---|---:|---|
| `CRITICAL` | 0 | — |
| `HIGH` | 0 | — |
| `MEDIUM` | 1 | `POST-01` (`REMEDIATE`) |
| `LOW` | 0 | — |
| `INFO` | 1 | `POST-02` (`DEFER`) |
| **Total** | **2** | 1 `REMEDIATE` + 1 `DEFER` |

**Higiene final re-ejecutada tras escribir esta addenda:** `uv run --project backend python tools/scripts/check-hygiene.py` → `0 findings (P4=0, no secrets or prohibited indexed files)`. Ninguna ruta del host, secreto ni directorio temporal del SO aparece en este reporte; los stacks y rutas de herramientas quedan normalizados a `<PROJECT_ROOT>` y `<VENV>`.

**Cierre:** queda registrado el dictamen de riesgo 3 de `IMP-T01` (PRE + POST) en este mismo archivo, sin correcciones implementadas por este Auditor y sin escrituras fuera de él. El Tester mantiene su dictamen funcional independiente (`IMP-T01-tester.md`).

---

## Addendum de cierre — `POST-01` (2026-11-23, append-only)

1. **Reproducción del riesgo original:** la evidencia `<PROJECT_ROOT>/reports/implementation/IMP/evidence/IMP-T01-post01-fix.txt` conserva el RED de `test_patch_changes_type_syncs_profile_id_and_type_filter`: tras `PATCH /api/v1/documents/{document_id}/receipt` cambiando el tipo a `boleta`, `assert row.profile_id == "boleta"` falla con `assert 'factura' == 'boleta'`. Causa: `apply_receipt_patch()` sincronizaba `document_date`, `title` y el *chunk* de resumen, pero no `documents.profile_id`, fuente de los filtros de Biblioteca y búsqueda. Clasificación: `REPRODUCED` (evidencia conservada y corroborada en el código previo descrito en el addendum del Developer).

2. **Verificación de la corrección y de rutas equivalentes:** `apply_receipt_patch()` incorpora `document.profile_id = payload.receipt_type` en el mismo bloque de sincronización (`<PROJECT_ROOT>/backend/app/modules/receipts/service.py:282`), alimentado por el `Literal["boleta", "factura"]` validado en servidor. Se comprobó que no se debilitó ningún control: `validation_warnings_json = recompute_warnings(updated)`, `is_manually_edited = True`, `updated_by = user_id` y `updated_at = func.now()` permanecen en las líneas 273-276; `ConfigDict(extra="forbid")` sigue en `ReceiptItemInput` y `ReceiptPatchRequest` (`<PROJECT_ROOT>/backend/app/modules/receipts/schemas.py:60,73`); `_upsert_summary_chunk()` se invoca después del cambio de tipo (línea 289), por lo que el *chunk* estructurado se refresca con el tipo nuevo y offsets revalidables en la misma transacción, sin desincronización. No se introdujo campo controlable por el cliente ni nueva ruta de escritura de `profile_id`: la asignación es única y deriva del DTO validado. **Evidencia:** reejecución independiente de este Auditor de tres pruebas focalizadas (cambio de tipo, no-drift del *chunk*, rechazo de campos de identidad) → `3 passed, 0 failed` (1 aviso de deprecación normalizado a `<VENV>`); evidencia del Developer: batería focalizada `5/5`, suite completa `412 passed, 3 skipped, 0 failed` en orden canónico e invertido, `ruff` y `mypy --strict` en 0. Clasificación: `REPRODUCED` + `CORROBORATED`.

3. **Estado final de `POST-01`:** `RESUELTO` (MEDIUM/`REMEDIATE` atendido; sin `G-10` y sin `RIESGO ACEPTADO`).

4. **Conclusión final de la auditoría:** `READY_WITH_CONCERNS`. Sin hallazgos bloqueantes: 9/9 condiciones PRE `ATENDIDO`, `POST-01` `RESUELTO`, y permanecen únicamente `POST-02` (`INFO`/`DEFER`) y `PRE-10` (`DEFER`, binding loopback), ambos fuera de alcance y sin aceptación de riesgo. No se emiten `PASSED`/`NO-PASSED` (competencia del Tester). `check-hygiene.py = 0` re-ejecutado tras escribir este addendum (`P4 = 0`); las secciones PRE y POST permanecen intactas.
