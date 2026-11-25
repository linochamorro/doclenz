# IMP2-T01 — Entrega del Developer

- **Tarea:** `IMP2-T01` — Reconstrucción visual OCR/PDF + fix RUC SUNAT + extractor multi-formato + endpoint `reextract`.
- **Bloque / paquete:** `P-05-IMP2` · `docs/sdd/packages/P-05-IMP2-sunat-parser-viewer.md` · **Criterios:** `CA-01` ≥ 8, `CA-02` ≥ 20, `CA-03` ≥ 6 + suite backend completa en orden canónico e invertido con `0 failed`.
- **Rol:** Developer (no emite `PASSED`/`NO-PASSED`; competencia del Tester). No edita `STATE.md`, `tasks.md`, contratos OpenAPI/TS, `frontend/` ni reportes ajenos.
- **Fecha:** `2026-11-24` · **Higiene:** rutas normalizadas a `<PROJECT_ROOT>` / `<VENV>` en toda evidencia; **P4 = 0** tras cada escritura (comprobado con `check-hygiene.py`).
- **Estado:** `DONE` — entregable funcional completo, con TDD **RED → GREEN → REFACTOR** real y evidencia aritmética por re-collect.

---

## 1. Resumen ejecutivo

1. **Reconstrucción visual `(y, x)`:** `reconstruct_ocr_lines()` agrupa las cajas `[bbox, text, score]` de RapidOCR por centro vertical con tolerancia `0.6 × altura_mediana`, ordena líneas arriba→abajo y tokens por `x_min`; `_recognize()` ya no usa solo `item[1]`. `_extract_pdf()` usa `page.get_text("words")` con el mismo criterio visual, conservando el fallback a OCR.
2. **RUC SUNAT:** pesos oficiales `(5,4,3,2,7,6,5,4,3,2)`, `diff = 11 - (weighted % 11)` y regla `10 → 0 / 11 → 1`; `INVALID_RUC_CHECK_DIGIT` permanece como warning **no bloqueante**.
3. **Series y rechazo estricto:** `([FB][A-Z0-9]{3}|E[B0-9][0-9]{2})` + `-` (espacios opcionales, o etiqueta `CORRELATIVO`) + `\d{1,8}`, con señal estructural fuerte; las constancias de pasarela sin tipo/serie SUNAT se rechazan con `422 NOT_A_RECEIPT` y las ilegibles con `422 UNREADABLE_RECEIPT`.
4. **Extractor multi-layout:** zonas emisor/cliente separadas, razón social por etiqueta o cabecera limpia, dirección fiscal multilínea, segundo RUC del cliente en facturas, mapeo `DNI`/`RUC`/`CE`/`PASAPORTE`, fechas/hora (12 h → 24 h), moneda, forma de pago, montos con `S/`, `S/.`, `US$`, `$`, ruido `Si`, porcentajes y miles, e ítems en los 4 layouts (POS térmico, OSE/efact, retail `BH37`, A4 SUNAT SOL `E001-1472`).
5. **`POST /api/v1/documents/{document_id}/reextract`:** autenticado (`admin` y `user`), con protección de origen equivalente a `PATCH`, re-ejecuta OCR desde `StoragePort`, repuebla `receipts` + `receipt_items` + `documents.title`/`document_date`/chunk de resumen + páginas/chunks de OCR, fija `is_manually_edited=False` y `updated_by`, y devuelve `DocumentDetailResponse`. Si no clasifica, devuelve `422` estable **sin mutar** los datos previos.
6. **Evals:** `synthetic-receipts-evals-v1` incorpora los 4 layouts y el negativo de pasarela; todos los RUCs sintéticos son válidos módulo 11.

**Suite completa:** `522 passed, 3 skipped, 0 failed` en **orden canónico** (`unit → integration → evals`) y en **orden invertido** (`evals → integration → unit`). El incremento respecto a la línea base (`412 passed, 3 skipped`) es de **+110 pruebas**, exactamente las 110 nuevas (`16 + 77 + 8 + 9`).

---

## 2. Archivos modificados / creados

### Producción (`backend/app/**`)
| Archivo | Cambio |
|---|---|
| `app/adapters/ocr/local_ocr.py` | **Nuevo** `reconstruct_ocr_lines()` + `_render_visual_tokens()` + `_token_from_ocr_item()`; `_recognize()` usa bboxes; `_extract_pdf()` usa `get_text("words")` ordenado visualmente con fallback OCR. |
| `app/domain/receipts.py` | Reescrito: pesos oficiales RUC, serie alfanumérica, regla de pasarela, extracción por zonas, montos multilínea, 4 parseadores de ítems (incluido bloque vertical con etiquetas `CANT`/`P.UN`/`IMP`) y continuación de descripción. |
| `app/modules/receipts/service.py` | **Nuevo** `overwrite_receipt()` (re-extracción sin borrar fila ni generar huérfanos). |
| `app/modules/ingestion/routes.py` | **Nuevo** `POST /{document_id}/reextract` + `_replace_pages_and_chunks()`; conserva el chunk de resumen (`chunk_index = 1000000`). |
| `app/modules/evals/dataset.py` | **Nuevas** constantes `THERMAL_POS`, `OSE_EFACT`, `RETAIL_BH37`, `A4_SUNAT_SOL`, `PAYMENT_GATEWAY_NOTICE` y 5 `ReceiptSample` adicionales. |

`backend/pyproject.toml` y `backend/uv.lock` **sin cambios** (0 dependencias nuevas, `G-8` intacto).

### Pruebas (`tests/**`)
- **Nuevos:** `tests/unit/ingestion/test_visual_reconstruction.py` (16), `tests/unit/ingestion/test_sunat_multilayout.py` (77), `tests/integration/ingestion/test_reextract_api.py` (9), `tests/evals/test_synthetic_receipt_fixtures.py` (8), `tests/evals/synthetic_receipts.py` (generadores en memoria; no es un test).
- **Adaptados:** `tests/evals/test_eval_harness.py` (nuevos casos del corpus), `tests/unit/ingestion/test_receipt_classifier.py`, `tests/integration/ingestion/{conftest,test_ingestion_api,test_folder_import_api}.py` (RUCs sintéticos ahora válidos módulo 11).

### Reportes y evidencia
- `reports/implementation/IMP2/IMP2-T01-developer.md` (este archivo).
- `reports/implementation/IMP2/evidence/IMP2-T01-{red,green,refactor,collect}.txt` (rutas normalizadas, `P4 = 0`).

---

## 3. Desglose aritmético por re-collect

Re-collect con `pytest --collect-only -q` y reejecución con `pytest -q`, sin duplicar conteos. El listado completo `archivo::test` está en `IMP2-T01-collect.txt`; los resultados en `IMP2-T01-green.txt`.

| Criterio | Archivo (`archivo::test`) | Tests | Resultado |
|---|---|---:|---|
| `CA-01` (≥ 8) | `tests/unit/ingestion/test_visual_reconstruction.py` | 16 | 16/16 |
| **CA-01 total** | | **16** | **16/16** |
| `CA-02` (≥ 20) | `tests/unit/ingestion/test_sunat_multilayout.py` | 77 | 77/77 |
| `CA-02` | `tests/evals/test_synthetic_receipt_fixtures.py` | 8 | 8/8 |
| **CA-02 total** | | **85** | **85/85** |
| `CA-03` (≥ 6) | `tests/integration/ingestion/test_reextract_api.py` | 9 | 9/9 |
| `CA-03` | `tests/evals/test_eval_harness.py` (2 seleccionados: casos de comprobante y reproducibilidad) | 2 | 2/2 |
| **CA-03 total** | | **11** | **11/11** |

**Suite completa, orden canónico:** `522 passed, 3 skipped, 0 failed` (`IMP2-T01-refactor.txt`).
**Suite completa, orden invertido:** `522 passed, 3 skipped, 0 failed` (`IMP2-T01-refactor.txt`).

### TDD
- **RED:** `IMP2-T01-red.txt` — `ImportError: reconstruct_ocr_lines` (CA-01), `53 failed, 24 passed` (CA-02 con el extractor antiguo) y `9 failed` (CA-03, endpoint inexistente).
- **GREEN:** `IMP2-T01-green.txt` — `116 passed` (CA-01 + CA-02 + regresión del clasificador), `24 passed` (CA-03 + edición previa) y `19 passed` (Evals + fixtures).
- **REFACTOR:** `IMP2-T01-refactor.txt` — precompilación de etiquetas de montos (`_compile_labels`) sin cambio de comportamiento; `ruff`, `mypy --strict`, `uv audit` y la suite completa en ambos órdenes.

---

## 4. Checks ejecutados

| Check | Resultado |
|---|---|
| `ruff check app` | `All checks passed!` |
| `mypy app` (`strict` según `pyproject.toml`) | `Success: no issues found in 82 source files` |
| `pytest ../tests/unit ../tests/integration ../tests/evals -q` | `522 passed, 3 skipped, 0 failed` |
| `pytest ../tests/evals ../tests/integration ../tests/unit -q` | `522 passed, 3 skipped, 0 failed` |
| `uv audit` | `Found no known vulnerabilities and no adverse project statuses in 72 packages` |
| `check-hygiene.py` tras cada escritura de evidencia | `0 findings` (P4 = 0) |

Tooling ejecutado con `workdir = <PROJECT_ROOT>/backend`; salidas volcadas a `evidence/` mediante `tests/_evidence.py` con normalización de rutas del host.

---

## 5. Incidencias (7 campos)

### INC-01
1. **ID:** `INC-01`.
2. **Severidad:** `INFO`.
3. **Descripción:** el nuevo endpoint aparece en el OpenAPI generado en memoria, pero los contratos congelados (`openapi-v1.json`, `contracts-manifest.json`, `schema.ts`) no se regeneraron.
4. **Causa raíz:** están fuera del ámbito exclusivo de `IMP2-T01` y pertenecen a `IMP2-T02`.
5. **Solución:** que `IMP2-T02` ejecute `export-contracts.py` y verifique `test_contract_guard.py` y `export-contracts.py --check = 0`.
6. **Verificación:** la guardia actual sigue en verde porque compara contra el archivo congelado sin modificar; la suite completa pasó en ambos órdenes.
7. **Alcance:** `docs/architecture/**` y `frontend/src/shared/api/schema.ts` — **no modificados**.

### INC-02
1. **ID:** `INC-02`.
2. **Severidad:** `INFO`.
3. **Descripción:** no se ejecutó el Gate E2E Human-Like ni se renovaron capturas del Visor.
4. **Causa raíz:** pertenecen a `IMP2-T03` y requieren el frontend de `IMP2-T02`.
5. **Solución:** que `IMP2-T03` use los cuatro fixtures sintéticos aquí generados (`tests/evals/synthetic_receipts.py`) como base de los escenarios reales en navegador.
6. **Verificación:** los generadores producen PNG/PDF válidos y el PDF conserva el orden visual verificado en `test_synthetic_receipt_fixtures.py`.
7. **Alcance:** `tests/e2e/**` y `docs/images/**` — **no modificados**.

### INC-03
1. **ID:** `INC-03`.
2. **Severidad:** `LOW` (preexistente, no funcional).
3. **Descripción:** `test_full_api_mount.py` emite un `UserWarning` por *operation ID* duplicado de `delete_document` (ruta F02 instalada dos veces).
4. **Causa raíz:** diseño previo de precedencia de rutas en `app_factory.py`; ajeno a este cambio y sin impacto en extracción ni en `reextract`.
5. **Solución:** si se decide corregir, dar un `operation_id` explícito a la copia oculta (`include_in_schema=False`) en una tarea de higiene de API.
6. **Verificación:** warning presente también en la línea base; `0 failed` en ambos órdenes.
7. **Alcance:** `app/modules/ingestion/app_factory.py` — **no modificado**.

---

## 6. Datos sintéticos y límites

- **0 datos reales:** todos los emisores, clientes, series, correlativos e importes son inventados. Los RUCs usados (`20123456786`, `20987654326`, `20000000010`, `20000000061`) son válidos módulo 11 con los pesos oficiales; no hay archivos, rutas ni credenciales del host en código, pruebas ni evidencias.
- Sin Docker (`G-7`), sin LLM reales (`G-5`), sin dependencias nuevas (`G-8`), sin `git push` (`G-12`), sin borrado de `temporary/` (`G-11`), sin `%TEMP%` y sin `RIESGO ACEPTADO` sin `G-10`.
- No se emiten `PASSED`/`NO-PASSED`: el dictamen corresponde al Tester en `IMP2-T01-tester.md`.
- Sin commits (requiere cierre formal del bloque y revisión del Architect).
