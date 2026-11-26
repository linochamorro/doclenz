# IMP3-T01 — Developer (report de entrega)

**Bloque:** `P-05-IMP3` · **Tarea:** `IMP3-T01` · **Rol:** Developer · **Estado:** `DONE`  
**Proyecto:** `<PROJECT_ROOT>` (backend en `<PROJECT_ROOT>/backend`, venv en `<VENV>`)  
**Fecha:** `2026-11-25` · **Datos:** 100 % sintéticos (RUC `20123456786` válido por módulo 11) · **P4 = 0**

## 1. Cambios realizados (ámbito exclusivo T01)

### `backend/app/domain/receipts.py` (CA-01)
- `_amount_from_line()`: se reemplazó `re.sub(r"\(?\s*\d{1,3}(?:\.\d+)?\s*%\)?", " ", tail, flags=re.I)` por
  `re.sub(r"\(\s*\d{1,3}(?:\.\d+)?\s*%?\s*\)|\b\d{1,3}(?:\.\d+)?\s*%", " ", tail, flags=re.I)`.
  Ahora elimina `(18.00)` y `(18)` (sin `%`) además de `(18%)` / `18%`.
- `_DISCOUNT_LABELS` (OBS-01): se añadió `r"^TOTAL\s+DESCUENTOS\b"` tras `r"^TOTALES\s+DESCUENTOS\b"`.

### `backend/app/modules/ingestion/schemas.py` (CA-02)
- Nuevo modelo `FolderImportSuccessItem`: `document_id: str`, `name: str`, `receipt_type: ReceiptType`, `receipt_number: str | None = None`, `validation_warnings: list[str] = Field(default_factory=list)`.
- `FolderImportResponse`: nuevo campo `imported_items: list[FolderImportSuccessItem] = Field(default_factory=list)`; se conservan `imported`, `total_found`, `imported_documents`, `skipped`, `failed` sin cambios (retrocompatibilidad).

### `backend/app/modules/ingestion/folder_import.py` (CA-02)
- `run_folder_import()` → `process()`: tras `session.commit()` / `session.refresh(document)`, se añade a `response.imported_items` un `FolderImportSuccessItem` con `document_id`, `name` (`candidate.name`), `receipt_type`, `receipt_number` y `validation_warnings` (de `receipt_data.validation_warnings_json`), sin consultas extra.

## 2. Pruebas TDD (RED → GREEN → REFACTOR)

### `tests/unit/ingestion/test_receipts_igv_limits.py` (nueva, CA-01 ≥ 6 → 10 nodos / 7 funciones)

RED (antes del fix): 7 fallados / 3 pasados (`tax_igv = 18.00` con falso `TOTAL_MISMATCH`, descuento `None`).
GREEN (después del fix): 10 pasados / 0 fallados.

1. `test_igv_tasa_entre_parentesis_sin_simbolo_porcentaje` — caso exacto sintético
   `Gravada: S/ 233.73 / IGV(18.00): S/ 42.07 / TOTAL A PAGAR: S/ 275.80` →
   `subtotal=233.73`, `tax_igv=42.07`, `total_amount=275.80`, 0 warnings `TOTAL_MISMATCH`.
2. `test_igv_con_espacio_y_tasa_parentesis_sin_porcentaje` — `IGV (18.00): 42.07` → `tax_igv=42.07`.
3. `test_igv_con_tasa_porcentaje_sigue_funcionando` — `IGV(18%): S/ 42.07` → `tax_igv=42.07`.
4. `test_total_descuentos_se_extrae_como_descuento_obs_01` — `TOTAL DESCUENTOS: S/ 10.00` → `discount_amount=10.00`.
5. `test_recompute_warnings_sin_falso_total_mismatch_caso_exacto` — `recompute_warnings()` sin `TOTAL_MISMATCH`.
6. `test_total_mismatch_sigue_detectandose_quando_es_real` — regresión: total incoherente sigue emitiendo `TOTAL_MISMATCH`.
7. `test_ruc_sintetico_es_valido_modulo_11` — RUC `20123456786` válido (módulo 11).
8-10. `test_igv_variantes_extraen_42_07` parametrizado (3 nodos): las tres variantes de IGV.

### `tests/integration/ingestion/test_folder_import_api.py` (CA-02 ≥ 4 → 5 pruebas nuevas)

- `test_imported_items_documento_limpio` — `imported_items[0]` con `document_id` == `imported_documents[0]`, `name`, `receipt_type="factura"`, `receipt_number="F001-00012345"`, `validation_warnings == []`.
- `test_imported_items_con_advertencias_de_validacion` — OCR sin RUC → `MISSING_ISSUER_RUC` en `validation_warnings`.
- `test_imported_items_varios_documentos` — 2 PDFs → 2 ítems con ids distintos y esquema completo.
- `test_respuesta_import_folder_conserva_campos_heredados` — respuesta conserva `imported`, `total_found`, `imported_documents`, `skipped`, `failed` + `imported_items`.
- `test_imported_items_vacío_cuando_no_se_importa_nada` — sin importados → `imported_items == []`.

Todas las pruebas nuevas pasan tras el fix (21 passed en `test_folder_import_api.py`).

## 3. Calidad e higiene

| Comando | Resultado |
|---|---|
| `uv run --project backend python tools/scripts/check-hygiene.py` | 0 findings (P4 = 0) |
| `uv run --project backend ruff check <archivos cambiados>` | 0 errors en los 4 archivos nuevos/modificados por T01 (el repo mantiene 25 hallazgos I001 pre-existentes en otros archivos de tests, no tocados por esta tarea) |
| `uv run --project backend mypy --strict backend/app tools/scripts` | Success: no issues found (86 archivos) |
| `uv run --project backend uv audit` | 0 vulnerabilidades (73 paquetes revisados) |

## 4. Suite backend (0 failed en ambos órdenes)

- Canónico `tests/unit tests/integration`: **497 passed, 3 skipped, 0 failed** → `reports/implementation/IMP3/evidence/IMP3-T01-evidence-suite-canonical.txt`
- Invertido `tests/integration tests/unit`: **497 passed, 3 skipped, 0 failed** → `reports/implementation/IMP3/evidence/IMP3-T01-evidence-suite-inverted.txt`

## 5. Evidencias (rutas normalizadas, `<PROJECT_ROOT>` / `<VENV>`, nada en `%TEMP%`)

- `reports/implementation/IMP3/evidence/IMP3-T01-evidence-check-hygiene.txt`
- `reports/implementation/IMP3/evidence/IMP3-T01-evidence-ruff-changed-files.txt`
- `reports/implementation/IMP3/evidence/IMP3-T01-evidence-mypy.txt`
- `reports/implementation/IMP3/evidence/IMP3-T01-evidence-uv-audit.txt`
- `reports/implementation/IMP3/evidence/IMP3-T01-evidence-unit-igv.txt`
- `reports/implementation/IMP3/evidence/IMP3-T01-evidence-integration-folder-import.txt`
- `reports/implementation/IMP3/evidence/IMP3-T01-evidence-suite-canonical.txt`
- `reports/implementation/IMP3/evidence/IMP3-T01-evidence-suite-inverted.txt`

## 6. Check-hygiene tras escritura de evidencias

Ejecutado `check-hygiene.py` después de escribir cada evidencia: **0 findings** (última ejecución posterior a todas las escrituras).

## 7. Commit

Commit local en `main` pendiente de este reporte (sin `git push`, sin tocar contratos OpenAPI/TS — esos son T02). Archivos a commitear:

- `backend/app/domain/receipts.py`
- `backend/app/modules/ingestion/schemas.py`
- `backend/app/modules/ingestion/folder_import.py`
- `tests/unit/ingestion/test_receipts_igv_limits.py` (nueva)
- `tests/integration/ingestion/test_folder_import_api.py`
- `reports/implementation/IMP3/IMP3-T01-developer.md`
- `reports/implementation/IMP3/evidence/*.txt`

No se modifican `STATE.md`, `docs/sdd/tasks.md`, `frontend/`, ni contratos OpenAPI/TS (pendiente T02). No se borra `temporary/` (G-11), sin Docker (G-7), sin APIs LLM reales (G-5), sin dependencias nuevas (G-8).
