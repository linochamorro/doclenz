# Tester independiente — IMP4-T01 (P-05-IMP4)

**Tarea:** `IMP4-T01` — Backend: Estado `draft`/`confirmed`, `/preview` visual y `confirm-batch`  
**Bloque:** `P-05-IMP4` (riesgo 3 — Auditor PRE/POST) · **Harness:** Pi Harness  
**Criterios verificados:** `CA-02` (≥ 8 pruebas backend) y `CA-03` (≥ 6 pruebas backend)  
**Fecha:** `2026-11-26` · **Datos:** 100 % sintéticos · **Rol:** Tester (sin edición de `backend/`, `frontend/` ni `tests/`)

---

## 1. Veredicto por criterio

| Criterio | Requisito | Resultado | Veredicto |
|---|---|---|---|
| `CA-02` | Migración dual `documents.review_status` (`draft`/`confirmed`), aislamiento de `draft` en listado/resumen/búsqueda/consulta, confirmación en `PATCH .../receipt` y `POST /api/v1/documents/confirm-batch` (≥ 8 pruebas backend) | 13 pruebas recogidas y reejecutadas, 13 passed / 0 failed | **PASSED** |
| `CA-03` | `GET /api/v1/documents/{id}/preview` renderiza imagen y página PDF (normal y `thumbnail=true`) con autenticación y cabeceras seguras + suite backend en ambos órdenes `0 failed` (≥ 6 pruebas backend) | 6 pruebas recogidas y reejecutadas, 6 passed / 0 failed; suite 556 passed / 3 skipped / 0 failed en ambos órdenes | **PASSED** |

**Dictamen global:** `PASSED` (ambos criterios `PASSED`).

---

## 2. Metodología aplicada

- Verificación aritmética real por **re-collect y reejecución** (`archivo::test`, sin duplicar conteos).
- Ejecución de la suite backend en **orden canónico** (`unit → integration → evals`) y **orden invertido** (`evals → integration → unit`).
- Re-ejecución de las pruebas nuevas de IMP4-T01 por `archivo::test` (cada archivo de prueba como unidad de recolección).
- Todo con datos **100 % sintéticos** (fixtures `StaticOcrAdapter`, PDF/imagen generados en memoria, usuarios `admin-test` sintéticos).
- Ninguna aserción de ausencia usada como `PASSED`; todas las aserciones validan efecto positivo (presencia en listado tras confirmar, contenido de respuesta, cabeceras de seguridad, bytes de imagen válidos).
- Rutas de host normalizadas a `<PROJECT_ROOT>` en todas las evidencias (`P4 = 0`).
- `check-hygiene.py = 0 findings` tras la escritura de evidencias.

---

## 3. Evidencia de re-collect (`archivo::test`)

### CA-02 — `tests/integration/ingestion/test_review_status.py` (13 pruebas, ≥ 8 requeridas)

Recolección: **13 tests collected** (únicos, sin duplicados).

| `#` | Prueba (`archivo::test`) | Resultado |
|---|---|---|
| 1 | `test_review_status.py::test_list_documents_excludes_draft_until_confirmed` | PASSED |
| 2 | `test_review_status.py::test_list_documents_includes_review_status_confirmed` | PASSED |
| 3 | `test_review_status.py::test_patch_receipt_confirms_draft_and_appears_in_list` | PASSED |
| 4 | `test_review_status.py::test_get_document_operates_on_draft` | PASSED |
| 5 | `test_review_status.py::test_delete_document_operates_on_draft` | PASSED |
| 6 | `test_review_status.py::test_receipts_summary_excludes_draft` | PASSED |
| 7 | `test_review_status.py::test_search_excludes_draft_until_confirmed` | PASSED |
| 8 | `test_review_status.py::test_search_returns_confirmed_after_patch_receipt` | PASSED |
| 9 | `test_review_status.py::test_query_excludes_draft` | PASSED |
| 10 | `test_review_status.py::test_confirm_batch_confirms_drafts_in_transaction` | PASSED |
| 11 | `test_review_status.py::test_confirm_batch_ignores_unknown_ids` | PASSED |
| 12 | `test_review_status.py::test_confirm_batch_requires_auth` | PASSED |
| 13 | `test_review_status.py::test_import_folder_as_draft_creates_draft_documents` | PASSED |

**Aritmética CA-02:** 13 ≥ 8 ✓ · 13 passed / 0 failed.

Cobertura verificada contra el SDD:
- `GET /api/v1/documents` filtra `review_status == "confirmed"` (pruebas 1, 2, 3).
- `GET /api/v1/receipts/summary` filtra `confirmed` (prueba 6).
- `POST /api/v1/search` filtra `confirmed` y aparece tras `PATCH .../receipt` (pruebas 7, 8).
- `POST /api/v1/query` filtra `confirmed` (prueba 9).
- `GET /api/v1/documents/{id}` y `DELETE` operan sobre `draft` (pruebas 4, 5).
- `PATCH /api/v1/documents/{id}/receipt` → `review_status = "confirmed"` (prueba 3).
- `POST /api/v1/documents/confirm-batch`: transacción, ignores IDs desconocidos, requiere auth (pruebas 10, 11, 12).
- `POST /api/v1/documents/import-folder` con `as_draft=True` → `review_status = "draft"` (prueba 13).

### CA-03 — `tests/integration/ingestion/test_preview.py` (6 pruebas, ≥ 6 requeridas)

Recolección: **6 tests collected** (únicos, sin duplicados).

| `#` | Prueba (`archivo::test`) | Resultado |
|---|---|---|
| 1 | `test_preview.py::test_preview_image_returns_png` | PASSED |
| 2 | `test_preview.py::test_preview_image_thumbnail_resized` | PASSED |
| 3 | `test_preview.py::test_preview_pdf_returns_page` | PASSED |
| 4 | `test_preview.py::test_preview_pdf_thumbnail_smaller` | PASSED |
| 5 | `test_preview.py::test_preview_pdf_invalid_page_returns_404` | PASSED |
| 6 | `test_preview.py::test_preview_requires_authentication` | PASSED |

**Aritmética CA-03:** 6 ≥ 6 ✓ · 6 passed / 0 failed.

Cobertura verificada contra el SDD:
- Imagen `image/*` → `image/png`, `Content-Disposition: inline`, `X-Content-Type-Options: nosniff` (prueba 1).
- `thumbnail=true` → redimensionada con Pillow máx. 240x240 (prueba 2).
- PDF `application/pdf` → renderiza página con PyMuPDF, cabeceras seguras (prueba 3).
- `thumbnail=true` en PDF → miniatura igual o menor que la normal (prueba 4).
- Página fuera de rango → 404; `page=0` → 422 (FastAPI `ge=1`) (prueba 5).
- Sin sesión → 401 (prueba 6).

### Evidencia de re-ejecución por `archivo::test`

```
<PROJECT_ROOT>\reports\implementation\IMP4\evidence\IMP4-T01-ca02-ca03-tests.txt
============================= test session starts =============================
...
collected 19 items
...
test_review_status.py::test_list_documents_excludes_draft_until_confirmed PASSED
...
test_preview.py::test_preview_requires_authentication PASSED
...
======================= 19 passed, 1 warning in 15.30s ========================
```

**Resultado:** 19 passed / 0 failed (13 CA-02 + 6 CA-03).

---

## 4. Suite backend en ambos órdenes

### Orden canónico (`unit → integration → evals`)

```
<PROJECT_ROOT>\reports\implementation\IMP4\evidence\IMP4-T01-full-suite-canonical.txt
...
556 passed, 3 skipped, 4 warnings in 303.12s (0:05:03)
```

**Resultado canónico:** 556 passed / 3 skipped / **0 failed** ✓

### Orden invertido (`evals → integration → unit`)

```
<PROJECT_ROOT>\reports\implementation\IMP4\evidence\IMP4-T01-full-suite-inverted.txt
...
556 passed, 3 skipped, 4 warnings in 312.11s (0:05:12)
```

**Resultado invertido:** 556 passed / 3 skipped / **0 failed** ✓

**Ambos órdenes:** `0 failed` — requisito de CA-03 cumplido.

---

## 5. Calidad de código e higiene

```
<PROJECT_ROOT>\reports\implementation\IMP4\evidence\IMP4-T01-quality-checks.txt
```

| Herramienta | Resultado | Hallazgos |
|---|---|---|
| `uv run ruff check .` (desde `backend/`) | `All checks passed!` | 0 |
| `uv run mypy --strict` (desde `backend/`) | `Success: no issues found in 82 source files` | 0 |
| `uv audit` (desde `backend/`) | `Found no known vulnerabilities ... in 73 packages` | 0 |
| `python tools/scripts/check-hygiene.py` (desde `<PROJECT_ROOT>`) | `check-hygiene: 0 findings (P4=0 ...)` | 0 |

**Calidad:** ruff 0 · mypy --strict 0 · uv audit 0 · check-hygiene 0 (P4 = 0).

---

## 6. Separación de activos y límites respetados

- No se editó código de producto (`backend/`, `frontend/`).
- No se editó ni borró pruebas permanentes en `tests/` (solo se verificaron).
- No se escribió en `%TEMP%`; las evidencias residen exclusivamente en `reports/implementation/IMP4/evidence/`.
- No se tocó `temporary/` (G-11 intacto); no `git push` ni remoto (G-12).
- No se usaron APIs LLM reales (G-5); no Docker (G-7); no dependencias nuevas (G-8).
- Rutas de host normalizadas a `<PROJECT_ROOT>` en todos los volcados (P4 = 0).

---

## 7. Dictamen final

| Criterio | Veredicto |
|---|---|
| `CA-02` (≥ 8 pruebas backend: migración dual `review_status`, aislamiento `draft`, `PATCH .../receipt`, `confirm-batch`) | **PASSED** (13 ≥ 8, 13 passed / 0 failed) |
| `CA-03` (≥ 6 pruebas backend: `/preview` imagen/PDF normal + `thumbnail=true`, auth, cabeceras seguras, suite ambos órdenes `0 failed`) | **PASSED** (6 ≥ 6, 6 passed / 0 failed; suite 556/3/0 en ambos órdenes) |

**Veredicto general de IMP4-T01 (tester independiente):** `PASSED`

**Ruta del reporte:** `reports/implementation/IMP4/IMP4-T01-tester.md`  
**Evidencias:** `reports/implementation/IMP4/evidence/IMP4-T01-ca02-ca03-tests.txt`, `IMP4-T01-full-suite-canonical.txt`, `IMP4-T01-full-suite-inverted.txt`, `IMP4-T01-quality-checks.txt`

---

> Nota: `CA-01` (Auditor PRE y POST completos sin bloqueantes) es verificada por el Auditor en `reports/audits/IMP4/IMP4-T01-auditor.md`; el Tester no emite veredicto sobre `CA-01`. El Developer ya recibió el dictamen PRE `READY_WITH_CONCERNS` (condiciones remediables, no bloqueantes) antes de escribir código.
