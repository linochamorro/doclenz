# IMP4-T01 — Backend: Estado `draft`/`confirmed`, `/preview` visual y `confirm-batch` (+ Auditor PRE/POST)

- **Bloque:** `P-05-IMP4` (autorizado en Pi Harness, 2026-11-26) · **Riesgo:** 3 (Auditor PRE/POST obligatorio en T01)
- **Paquete:** `docs/sdd/packages/P-05-IMP4-ux-draft-preview-batch.md` · **Criterios:** `CA-01` (Auditor PRE/POST), `CA-02` (≥ 8 pruebas), `CA-03` (≥ 6 pruebas)
- **Roles:** Developer + Auditor (PRE/POST) · Tester verifica independiente → `IMP4-T01-tester.md`
- **Estado:** `EN CURSO — Paso 0 verificado · Esperando Auditor PRE` · **Fecha:** `2026-11-26`
- **P4 = 0** (ruta exacta del proyecto solo en prompts en memoria; datos 100 % sintéticos)

---

## 1. Paso 0 — Verificación obligatoria

### 1.1 Contratos, roles y skills
Leídos íntegramente los contratos de rol (`architect.md`, `developer.md`, `designer.md`, `tester.md`, `auditor.md`) en `.agents/roles/` y las skills `security-audit`, `browser-qa`, `ui-ux-pro-max`, `impeccable`, `root-cause-diagnosis`, `performance-review` en `.agents/skills/`. Pi Harness tiene acceso operativo real a los 4 agentes locales (developer, designer, tester, auditor) invocados con `agentScope: "project"`.

### 1.2 Ámbito de escritura exclusivo (T01)
- `backend/alembic/versions/` (nueva migración `review_status`)
- `backend/app/adapters/db/models.py`
- `backend/app/modules/{ingestion,receipts,search}/`
- `tests/{unit,integration}/` (pruebas nuevas TDD, escritas por Developer; Tester solo verifica)
- `reports/audits/IMP4/IMP4-T01-auditor.md` (Auditor PRE y POST)

### 1.3 Línea base
- Git: 26 commits limpios en `main` (hasta `ea040b4`, cierre P-05-IMP3), sin push ni remoto (G-12).
- `check-hygiene.py = 0 findings`; `temporary/` intacto (G-11); sin Docker (G-7), LLM reales (G-5), dependencias nuevas (G-8) ni `%TEMP%`.
- Suite backend: 537 passed / 3 skipped / 0 failed en ambos órdenes (IMP3-T03 cerrado).

---

## 2. Alcance (CA-02 y CA-03)

### 2.1 Auditor PRE (antes de escribir código) — CA-01 parte 1
El Auditor revisa y dicta PRE sobre:
- Migración dual `documents.review_status` (SQLite + PostgreSQL).
- Control de acceso y límites anti-DoS de `GET /api/v1/documents/{document_id}/preview` (renderizado seguro de página PDF con PyMuPDF, redimensionado de miniatura con Pillow, `X-Content-Type-Options: nosniff`, sin fuga de rutas ni memoria).
- Validación RBAC/integridad de `POST /api/v1/documents/confirm-batch`.
- Dictamen: `READY_WITH_CONCERNS` o `BLOCKED` (sin `RIESGO ACEPTADO` sin G-10).

### 2.2 Migración Alembic dual `documents.review_status` (CA-02)
- Nueva revisión Alembic en `backend/alembic/versions/` compatible con SQLite y PostgreSQL.
- Columna `review_status`: `String(16)`, no nula, `server_default="confirmed"`, valores válidos `"draft"` | `"confirmed"`.
- `DocumentSummaryResponse` y `DocumentDetailResponse` exponen `review_status: Literal["draft", "confirmed"]`.

### 2.3 Aceptación de `review_status` en ingestión (CA-02)
- `POST /api/v1/documents`: campo de formulario opcional `review_status` (`"draft"` | `"confirmed"`, default `"confirmed"` para retrocompatibilidad; la UI enviará `"draft"`).
- `POST /api/v1/documents/import-folder`: campo opcional `as_draft: bool = False` en `FolderImportRequest` (UI enviará `True`).

### 2.4 Aislamiento de borradores `draft` (CA-02)
- `GET /api/v1/documents`, `GET /api/v1/receipts/summary`, `POST /api/v1/search`, `POST /api/v1/query` filtran exclusivamente `review_status == "confirmed"`.
- `GET /api/v1/documents/{id}`, `GET /api/v1/documents/{id}/preview`, `PATCH /api/v1/documents/{id}/receipt`, `POST /api/v1/documents/{id}/reextract`, `DELETE /api/v1/documents/{id}` operan sobre `draft` y `confirmed`.
- `PATCH /api/v1/documents/{id}/receipt` con éxito → `document.review_status = "confirmed"` automático.
- `POST /api/v1/documents/confirm-batch` (autenticado, origen protegido, `document_ids: list[str]`): confirma todos en una transacción, devuelve `{ confirmed: int, document_ids: list[str] }`.

### 2.5 Endpoint de vista previa `/preview` (CA-03)
- `GET /api/v1/documents/{document_id}/preview`: parámetros `page: int = Query(1, ge=1)` y `thumbnail: bool = Query(False)`.
- Autenticado (`Depends(current_user)`).
- Imagen (`image/*`): devuelve la imagen; si `thumbnail=True`, redimensionada con Pillow (máx. 240x240, PNG).
- PDF (`application/pdf`): valida `1 <= page <= len(pdf)` (404/422 si fuera de rango), renderiza página con PyMuPDF (dpi=144 normal; dpi=72 y máx 240px si `thumbnail=True`), devuelve `image/png` con `Content-Disposition: inline` y `X-Content-Type-Options: nosniff`.

### 2.6 Pruebas TDD sintéticas (RED → GREEN → REFACTOR), 100 % datos sintéticos
- Unitarias/Integración: aislamiento de `draft` en `list_documents`, `receipts/summary`, `search`, `query` hasta confirmar vía `PATCH .../receipt` o `confirm-batch` (≥ 8 pruebas CA-02).
- `/preview` real sobre imagen PNG y PDF (normal y `thumbnail=true`, página inválida, `401` sin sesión) (≥ 6 pruebas CA-03).
- Suite backend en orden canónico e invertido: `0 failed`.

### 2.7 Auditor POST — CA-01 parte 2
Tras completar el código y pruebas, el Auditor revisa POST y dicta veredicto final (sin bloqueantes, sin `RIESGO ACEPTADO` sin G-10).

---

## 3. Límites (PROHIBIDO en P-05-IMP4)
100 % datos sintéticos; NO `F05-T05`; NO borrar `temporary/` (G-11); NO `git push` ni remoto (G-12); NO dependencias nuevas (G-8); NO Docker (G-7); NO APIs LLM reales (G-5); NO `%TEMP%`; NO rutas de host absolutas (usar `<PROJECT_ROOT>` / `<VENV>`); NO `RIESGO ACEPTADO` sin `G-10`; el `tester` NUNCA edita `backend/`, `frontend/` ni `tests/`; commits solo con reportes completos y `check-hygiene = 0`; NO sobreescribir `reports/implementation/IMP2/evidence/`.

---

## 4. Criterios de aceptación (CA)
| ID | Criterio | Verifica | Reporte |
|---|---|---|---|
| `CA-01` | Auditor PRE y POST completos sin bloqueantes ni `RIESGO ACEPTADO` sin G-10 | Auditor | `reports/audits/IMP4/IMP4-T01-auditor.md` |
| `CA-02` | Migración dual `review_status` (`draft`/`confirmed`), aislamiento de `draft`, confirmación en `PATCH .../receipt` y `confirm-batch` (≥ 8 pruebas) | Tester | `IMP4-T01-tester.md` |
| `CA-03` | `GET /api/v1/documents/{id}/preview` imagen y PDF (normal + `thumbnail=true`) con auth y cabeceras seguras + suite backend ambos órdenes `0 failed` (≥ 6 pruebas) | Tester | `IMP4-T01-tester.md` |

---

## 5. DoD de la tarea (cierre Architect)
- Auditor PRE dictado antes de escribir código (`reports/audits/IMP4/IMP4-T01-auditor.md`).
- Tester `PASSED` en `IMP4-T01-tester.md` (re-collect y reejecución, aritmética real).
- `reports/implementation/IMP4/IMP4-T01-developer.md` completo con evidencias en `evidence/`.
- `check-hygiene.py = 0` tras cada escritura; `ruff`, `mypy --strict`, `uv audit` en 0.
- Suite backend en orden canónico e invertido: `0 failed`.
- Auditor POST dictado (`reports/audits/IMP4/IMP4-T01-auditor.md`).
- Commit local en `main` (sin push) tras reportes completos.
- Actualizar `docs/sdd/tasks.md` y `STATE.md`; pasar a `IMP4-T02`.
