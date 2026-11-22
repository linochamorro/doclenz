# P-02 — Fase 2: Ingesta multimodal (50 MB), OCR local, perfiles y almacenamiento (Harness 1 — Backend)

- **Estado:** `LISTO PARA DESPACHO EN PARALELO CON P-04 (AUTORIZADO POR LINO EL 2026-11-21)`
- **Fase del roadmap:** Fase 2 (`F02` en [docs/sdd/tasks.md](../tasks.md))
- **Prioridad:** `P0`
- **Harness asignado:** `Codex` (`Harness 1 — Backend`, en paralelo con `OpenCode / P-04`)
- **Coordinación:** Architect de `F02` (retorna al CTO) · Roles autorizados: `Developer`, `Tester`, `Auditor` (**riesgo 3: Auditor obligatorio antes y después en `F02-T01` y `F02-T02`**; `Designer` no participa en `F02`).

---

## 0. Paso previo obligatorio — Verificación de acceso, proactividad y reglas anti-colisión multi-harness

1. **Verificación de agentes y skills (Paso 0):** antes de `F02-T01`, confirmar y registrar en `reports/implementation/F02/F02-T01-task.md` el acceso operativo a `.agents/roles/{architect,developer,tester,auditor}.md`, invocación independiente de subagentes pasando **siempre** la ruta exacta del proyecto en memoria (`projects/portfolio/doclenz` o su ruta absoluta; `P4 = 0` aplica solo a archivos/reportes en disco), y acceso a `.agents/skills/{security-audit,root-cause-diagnosis,performance-review}/`.
2. **Protocolo de Proactividad Obligatoria (`2026-11-21`):** prohibido detenerse o escalar `NEEDS_CONTEXT` al primer `CommandNotFound` u obstáculo operativo. Agotar primero equivalentes ya presentes (`uv audit`, `python -m`, paquetes en `.venv`) sin ampliar `G-8`, corregir autónomamente errores propios de ruta/prompt y resolver ajustes tácticos de tooling/lint/P4 con el equipo.
3. **Reglas estrictas anti-colisión (paralelismo activo con `Harness 2 / F04`):**
   - **PROHIBIDO tocar:** `frontend/**`, `backend/app/main.py`, `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json`, `STATE.md`, `docs/sdd/tasks.md` y cualquier operación de escritura en `.git/` (`git add` / `git commit` quedan **pausados** durante el paralelismo para no colisionar con `Harness 2`; el commit local limpio se ejecuta en la consolidación al cierre).
   - **Montaje desacoplado de routers `F02`:** exponer `ingestion_router`, `profiles_router` y `settings_router` + una factoría dedicada `backend/app/modules/ingestion/app_factory.py` (`create_f02_app()` que envuelve `create_app()` de `F01` e incluye los routers `F02`) para probar toda la superficie HTTP de `F02` de punta a punta con `TestClient` y `SQLite` real **sin alterar `main.py` ni romper `test_contract_guard.py` de `F01` mientras `F04` corre en paralelo**.

---

## 1. Objetivo y resultado verificable

Implementar y verificar bajo SDD + TDD toda la capa backend de almacenamiento confinado, ingesta multimodal (≤ 50 MB), OCR local CPU y perfiles documentales extensibles:
1. **Almacenamiento confinado y cuotas (`StoragePort`):** `LocalQuotaStorageAdapter` con ruta configurable (default `data/documents`), protección anti-path-traversal, cálculo de espacio libre real en disco, cuota mínima 512 MB, alerta al 85 %, reserva obligatoria de 2 GB libres en el volumen destino, bloqueo `413` al 100 % y respaldo/verificación de integridad local.
2. **Ingesta multimodal hasta 50 MB:** validación en streaming del tamaño (máx. 50 MB) y detección real por *magic bytes* (`.pdf`, `.txt`, `.md`, `.png`, `.jpg`/`.jpeg`, `.webp`, `.bmp`, `.tif`/`.tiff`, `.gif` primer frame y `.heic`/`.heif` si `pillow-heif` tiene wheel Windows compatible, o `415` descriptivo), protecciones contra PDF/image bombs (p. ej. límite de píxeles Pillow y páginas) y descarga segura del original.
3. **OCR local real CPU (`OcrPort`, `ADR-002`):** `PyMuPDF` para extracción directa de texto en PDFs digitales + `RapidOCR` (`rapidocr-onnxruntime`, lazy-loaded en CPU, soporte ES/EN con tildes y `ñ`) para imágenes y páginas escaneadas, guardando páginas y fragmentos (`document_pages`, `document_chunks`) con offsets/trazabilidad y sincronización `FTS5` en SQLite.
4. **Perfiles documentales extensibles y corrección de campos:** CRUD de perfiles (`admin` escribe, `user` lee, `409 PROFILE_IN_USE` al intentar borrar perfil en uso), motor de extracción heurística local + validaciones generales y específicas aisladas por perfil, y edición/corrección completa de todos los campos (`document_field_values`) con auditoría de usuario/fecha.

---

## 2. Contrato de endpoints `F02` (alineado 1:1 con `P-04 Frontend`)

Los routers `F02` deben respetar exactamente estas rutas, permisos y códigos de error:
- `GET /api/v1/documents` (`?profile_id=&page=1&page_size=20`, auth `admin|user`) → `{items, total, page, page_size}`
- `POST /api/v1/documents` (`multipart/form-data`: `file`, `profile_id`, `title?`, `document_date?`, auth `admin|user`) → `201 DocumentDetail` · Errores: `413 FILE_TOO_LARGE`, `413 STORAGE_QUOTA_EXCEEDED`, `413 DISK_RESERVE_PROTECTED`, `415 UNSUPPORTED_MEDIA_TYPE`, `422`
- `GET /api/v1/documents/{document_id}` (auth `admin|user`) → `DocumentDetail` (`id`, `profile_id`, `uploaded_by`, `can_delete`, `title`, `original_filename`, `mime_type`, `detected_format`, `size_bytes`, `document_date`, `ocr_status`, `ocr_engine`, `page_count`, `pages[]`, `chunks[]`, `fields[]`, `created_at`, `updated_at`)
- `GET /api/v1/documents/{document_id}/download` (auth `admin|user`) → descarga segura `Content-Disposition: attachment`
- `PATCH /api/v1/documents/{document_id}/fields` (`{fields: [{key, corrected_value}], title?, document_date?}`, auth `admin|user`) → `DocumentDetail` actualizado con `validation_status` y `validation_errors`
- `DELETE /api/v1/documents/{document_id}` (auth `admin`: cualquiera; `user`: solo `uploaded_by == current_user.id`, else `403`; elimina archivo en disco y libera cuota)
- `GET /api/v1/profiles` | `GET /api/v1/profiles/{profile_id}` (auth `admin|user`)
- `POST /api/v1/profiles` | `PATCH /api/v1/profiles/{profile_id}` | `DELETE /api/v1/profiles/{profile_id}` (auth **solo `admin`**, `409 PROFILE_IN_USE` si hay documentos asociados)
- `GET /api/v1/settings/system` | `PATCH /api/v1/settings/system` (auth **solo `admin`**, devuelve y actualiza `storage_path`, `quota_mb`, `semantic_enabled`, `llm_enabled`, `llm_provider` + métricas en vivo `used_bytes`, `quota_bytes`, `usage_ratio`, `warning_active`, `disk_free_bytes`, `reserve_bytes`)
- `POST /api/v1/settings/backup` (auth **solo `admin`**, genera exportación consistente local de metadatos/perfiles y verifica integridad de archivos presentes)

---

## 3. Dependencias y gates de entrada

- **Precondición cerrada:** `F01` aprobada por CTO (commit `99de5fd`), `backend/app/ports/__init__.py` y modelos SQLAlchemy 2.0 congelados.
- **G-2 (`F02`):** `RESUELTO` (2026-11-21).
- **G-4 (BD SQLite local):** `RESUELTO` — usar BD temporales aisladas en `tests/.tmp/` (limpiadas al terminar, nunca en `%TEMP%`).
- **G-5 (APIs LLM reales) y G-7 (Docker):** `NO AUTORIZADOS`.
- **G-6 (Git):** **PAUSADO EN ESCRITURA DURANTE PARALELISMO** (solo lectura `git status`/`git diff`; sin `git add`/`git commit`/`git push`).
- **G-8 (`F02`):** `AUTORIZADO PARA F02` — `rapidocr-onnxruntime`, `pymupdf`, `pillow` (y `pillow-heif` solo si instala wheel limpio en Windows Python 3.12 sin compilar C++ ni introducir vulnerabilidades `CRITICAL`/`HIGH`). **Ampliación puntual aprobada por Lino (`2026-11-22`):** autorizado exclusivamente el artefacto oficial de RapidOCR `latin_PP-OCRv3_rec_mobile` (más su diccionario Latin oficial correspondiente), verificando SHA-256 y licencia oficial, almacenado en ruta local ignorada por Git (`data/models/ocr/`) mediante mecanismo reproducible de descarga verificada por hash (sin subir binarios de modelos al repositorio ni depender de APIs). No instalar aún `fastembed` (corresponde a `F03`).

---

## 4. Ámbito exclusivo de archivos (`Harness 1 — Backend`)

| Área | Rutas de escritura exclusivas | Rol propietario | ¿Compartido? |
|---|---|---|---|
| Adaptadores `F02` | `backend/app/adapters/storage/**`, `backend/app/adapters/ocr/**` | Developer | No |
| Módulos `F02` | `backend/app/modules/ingestion/**`, `backend/app/modules/profiles/**`, `backend/app/modules/settings/**` | Developer | No |
| Dependencias backend | `backend/pyproject.toml`, `backend/uv.lock` | Developer | No |
| Pruebas `F02` | `tests/unit/ingestion/**`, `tests/integration/ingestion/**` | Developer | No |
| Reportes `F02` | `reports/implementation/F02/**`, `reports/audits/F02/**`, `reports/verification/F02-architect.md` | Roles de `F02` | No |

---

## 5. Tareas de la fase (avanza autónomamente tras cada `PASSED`)

| ID | Tarea | Depende de | Rol | Riesgo | Criterios |
|---|---|---|---|---:|---|
| `F02-T01` | Almacenamiento local confinado (`LocalQuotaStorageAdapter` + `settings/routes.py`): ruta configurable, anti-path-traversal, cálculo de espacio libre real, alerta 85 %, bloqueo 100 %, reserva 2 GB, respaldo/verificación de integridad + regresión negativa OpenAPI+host-path pendiente de `F01` en `tests/unit/ingestion/test_hygiene_openapi_regression.py` + **Auditor PRE y POST (riesgo 3)** | Paso 0 | Developer + Auditor | 3 | `CA-01`, `CA-02`, `CA-03` |
| `F02-T02` | Ingesta multimodal hasta 50 MB (`ingestion/validators.py`, `ingestion/routes.py`, `ingestion/app_factory.py`): streaming ≤ 50 MB, *magic bytes* para PDF/imágenes/`.txt`/`.md`, límites contra PDF/image bombs, descarga segura y borrado real de archivo+cuota (`user` solo propios) + **Auditor PRE y POST (riesgo 3)** | `F02-T01` | Developer + Auditor | 3 | `CA-04`, `CA-05`, `CA-06` |
| `F02-T03` | Motor OCR local real CPU (`adapters/ocr/`): `PyMuPDF` para PDFs digitales, `RapidOCR` ONNX CPU lazy-loaded para imágenes y PDFs escaneados ES/EN, extracción `.txt`/`.md`, segmentación en `document_pages` + `document_chunks` con offsets/coordenadas y sincronización `FTS5` | `F02-T02` | Developer | 2 | `CA-07`, `CA-08` |
| `F02-T04` | CRUD de perfiles documentales (5 base + creación ilimitada por `admin`, `409 PROFILE_IN_USE`), motor de extracción/validación condicional por perfil sin contaminación cruzada y `PATCH /api/v1/documents/{id}/fields` con auditoría de correcciones humanas | `F02-T03` | Developer | 2 | `CA-09`, `CA-10` |

---

## 6. Criterios de aceptación y verificación

| ID | Criterio verificable | Método | Verificador | Evidencia |
|---|---|---|---|---|
| `CA-01` | Paso 0 verificado (subagentes y skills con ruta exacta en memoria) + confirmación de no tocar archivos fuera de ámbito `F02` | Documental | Architect / Tester | `F02-T01-task.md` |
| `CA-02` | `LocalQuotaStorageAdapter` y `/api/v1/settings/*` validados bajo TDD (`≥ 10 pruebas, 0 fallos`): anti-path-traversal (`../`, rutas absolutas, symlinks), mínimo 512 MB, alerta 85 %, bloqueo `413` al 100 %, reserva 2 GB, RBAC solo `admin` y respaldo/integridad real | TDD + Integración | Tester | Evidencia `RED/GREEN` + `pytest` |
| `CA-03` | Auditor PRE y POST (riesgo 3) sobre almacenamiento, path traversal, cuota, respaldo y prueba de regresión OpenAPI+host-path sin bloqueantes | Auditoría | Auditor | `reports/audits/F02/F02-T01-auditor.md` |
| `CA-04` | Ingesta valida tamaño real ≤ 50 MB (`413 FILE_TOO_LARGE` en > 50 MB), valida *magic bytes* (rechaza archivo `.pdf`/`.png` falsificado con `415`), mitiga decompression/PDF bombs, soporta descarga segura y borrado real de disco (`user` borra solo propios → `403` en ajeno; `≥ 12 pruebas, 0 fallos`) | TDD + Integración | Tester | Evidencia `RED/GREEN` + `pytest` |
| `CA-05` | Auditor PRE y POST (riesgo 3) sobre ingesta 50 MB, *magic bytes*, anti-bomb, descarga/headers seguros, borrado en disco y `uv audit` sin `CRITICAL`/`HIGH` sin dictamen | Auditoría | Auditor | `reports/audits/F02/F02-T02-auditor.md` |
| `CA-06` | `test_contract_guard.py` y toda la suite previa de `F00`/`F01` siguen 100 % en verde (0 regresiones ni modificación de `main.py`/`openapi-v1.json`/`frontend/`) | Regresión | Tester | Salida `pytest tests/unit tests/integration` |
| `CA-07` | OCR local real probado con fixtures sintéticos generados en memoria/tests (imagen PNG con texto español con tildes/`ñ` y frase `"Suiza Labs"`, PDF digital multipágina, PDF escaneado basado en imagen, `.txt`, `.md`): texto extraído no vacío y verificable, páginas/chunks persistidos con offsets e indexados en `FTS5` (`≥ 8 pruebas, 0 fallos`) | TDD + Integración real | Tester | Evidencia `RED/GREEN` + salida OCR real |
| `CA-08` | Carga perezosa de `RapidOCR` verificada (no bloquea import ni arranque `/health`), sin GPU ni Docker ni APIs externas, tiempo/memoria observados registrados | Rendimiento / Integración | Tester | Evidencia en `reports/implementation/F02/evidence/` |
| `CA-09` | Perfiles documentales CRUD (5 iniciales + nuevos por `admin`, `403` a `user` al mutar, `409 PROFILE_IN_USE`), reglas específicas aplicadas **solo** a su perfil y corrección manual de cualquier campo persistida con `updated_by`/`updated_at` (`≥ 10 pruebas, 0 fallos`) | TDD + Integración | Tester | Evidencia `RED/GREEN` + `pytest` |
| `CA-10` | `ruff`, `mypy --strict`, `pytest` global backend, `uv audit` y `check-hygiene.py = 0` (`P4 = 0`), teardown limpio (`0` listeners/procesos, `0` archivos en `%TEMP%`), cero cambios fuera del ámbito `F02` y retorno en `reports/verification/F02-architect.md` | Higiene + DoD | Tester + Architect | `reports/verification/F02-architect.md` |

---

## 7. Condiciones de cierre de la fase (DoD)

- `F02-T01` a `F02-T04` en `PASSED` por Tester independiente; Auditor PRE+POST en `F02-T01` y `F02-T02` sin bloqueantes.
- `ruff`, `mypy --strict`, suite backend completa (`F00`+`F01`+`F02`), `uv audit` y `check-hygiene.py` en `0`; teardown en `0`.
- Verificación explícita de que no se tocó `frontend/`, `STATE.md`, `tasks.md`, `main.py`, `openapi-v1.json` ni `.git/` (sin commits).
- Informe consolidado de retorno en `reports/verification/F02-architect.md` listo para consolidación CTO.
