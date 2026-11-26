# IMP3-T01 — Backend: fix `IGV(18.00)` + `OBS-01` (`TOTAL DESCUENTOS`) + `imported_items` en `FolderImportResponse`

- **Bloque:** `P-05-IMP3` (autorizado en Pi Harness, 2026-11-25) · **Riesgo:** 2
- **Paquete:** `docs/sdd/packages/P-05-IMP3-batch-review-igv-limits.md` · **Criterios:** `CA-01` (≥ 6 pruebas), `CA-02` (≥ 4 pruebas nuevas)
- **Rol:** Developer (implementador) · Tester verifica independiente → `IMP3-T01-tester.md`
- **Estado:** `EN CURSO — Paso 0 verificado` · **Fecha:** `2026-11-25`
- **P4 = 0** (ruta exacta del proyecto solo en prompts en memoria; datos 100 % sintéticos)

---

## 1. Paso 0 — Verificación obligatoria

### 1.1 Contratos y skills
Leídos íntegramente los contratos de rol (`architect.md`, `developer.md`, `tester.md`, `auditor.md`) en `.agents/roles/` y las skills `browser-qa`, `impeccable`, `root-cause-diagnosis`, `performance-review` en `.agents/skills/`. Pi Harness tiene acceso operativo real a los contratos y a invocación de subagentes independientes (sin suplantar a Tester).

### 1.2 Ámbito de escritura exclusivo (T01)
- `backend/app/domain/receipts.py`
- `backend/app/modules/ingestion/schemas.py`
- `backend/app/modules/ingestion/folder_import.py`
- `tests/unit/` y `tests/integration/` (pruebas nuevas TDD)

### 1.3 Línea base
- Git: 23 commits limpios en `main` hasta `300a7c7`, sin push ni remoto (G-12).
- `check-hygiene.py = 0 findings`; `temporary/` intacto (G-11); sin Docker (G-7), LLM reales (G-5), dependencias nuevas (G-8) ni `%TEMP%`.
- Suite backend línea base: 522 passed / 3 skipped / 0 failed en orden canónico e invertido (IMP2-T01..T03 cerrado, PASSED).

---

## 2. Alcance (CA-01 y CA-02)

### 2.1 Fix `_amount_from_line()` en `backend/app/domain/receipts.py` (CA-01)
Corregir la limpieza de tasas porcentuales entre paréntesis para que elimine tanto `(18%)` / `18%` como `(18.00)` / `(18)` **sin símbolo `%`** antes de buscar importes:

- Reemplazar `re.sub(r"\(?\s*\d{1,3}(?:\.\d+)?\s*%\)?", " ", tail, flags=re.I)` por el equivalente verificado que cubra `(18.00)` sin `%` (p. ej. `re.sub(r"\(\s*\d{1,3}(?:\.\d+)?\s*%?\s*\)|\b\d{1,3}(?:\.\d+)?\s*%", " ", tail, flags=re.I)`).
- Caso exacto sintético: `Gravada: S/ 233.73`, `IGV(18.00): S/ 42.07`, `TOTAL A PAGAR: S/ 275.80` → `subtotal = 233.73`, `tax_igv = 42.07`, `total_amount = 275.80`, **0 warnings** `TOTAL_MISMATCH`.
- Casos adicionales: `IGV (18.00): 42.07` y `IGV(18%): S/ 42.07` deben seguir funcionando.

### 2.2 Atender `OBS-01` en `receipts.py` (CA-01)
Añadir `r"^TOTAL\s+DESCUENTOS\b"` a `_DISCOUNT_LABELS`.

### 2.3 `FolderImportResponse.imported_items` (CA-02)
- Añadir modelo `FolderImportSuccessItem` en `backend/app/modules/ingestion/schemas.py` con: `document_id: str`, `name: str`, `receipt_type: ReceiptType`, `receipt_number: str | None = None`, `validation_warnings: list[str] = Field(default_factory=list)`.
- Añadir `imported_items: list[FolderImportSuccessItem] = Field(default_factory=list)` a `FolderImportResponse`, conservando `imported`, `total_found`, `imported_documents`, `skipped` y `failed` intactos (retrocompatibilidad).
- Poblar `imported_items` en `run_folder_import()` (`folder_import.py`) con el `receipt_data` ya extraído (sin consultas extra innecesarias): `document_id`, `name`, `receipt_type`, `receipt_number`, `validation_warnings` (de `receipt_data.validation_warnings_json`).

### 2.4 Pruebas TDD sintéticas (RED → GREEN → REFACTOR)
- Unitarias en `tests/unit/`: `IGV(18.00): S/ 42.07`, `IGV (18.00): 42.07`, `IGV(18%): S/ 42.07`, `TOTAL DESCUENTOS` descuento, y `recompute_warnings` sin falso `TOTAL_MISMATCH` en el caso exacto (≥ 6 pruebas en total para CA-01).
- Integración en `tests/integration/ingestion/test_folder_import_api.py`: `run_folder_import` / `POST /api/v1/documents/import-folder` verificando que `imported_items` incluye `document_id`, `name`, `receipt_type`, `receipt_number` y `validation_warnings` para comprobantes limpios y con alertas (≥ 4 pruebas nuevas para CA-02).
- Todo con datos 100 % sintéticos (RUCs válidos módulo 11; sin archivos reales ni privados).

---

## 3. Límites (PROHIBIDO en P-05-IMP3)
100 % datos sintéticos; NO `F05-T05`; NO borrar `temporary/` (G-11); NO `git push` ni remoto (G-12); NO dependencias nuevas (G-8); NO Docker (G-7); NO APIs LLM reales (G-5); NO `%TEMP%`; NO rutas de host absolutas en código/reportes/evidencias (usar `<PROJECT_ROOT>` / `<VENV>`); NO `RIESGO ACEPTADO` sin `G-10`; commits solo con reportes completos y `check-hygiene = 0`.

---

## 4. Criterios de aceptación (CA)
| ID | Criterio | Verifica | Reporte |
|---|---|---|---|
| `CA-01` | Fix `IGV(18.00): S/ 42.07` + `OBS-01` sin falso `TOTAL_MISMATCH` (≥ 6 pruebas) | Tester | `IMP3-T01-tester.md` |
| `CA-02` | `imported_items` con `document_id`, `name`, `receipt_type`, `receipt_number`, `validation_warnings` + compatibilidad; suite backend ambos órdenes `0 failed` (≥ 4 pruebas nuevas) | Tester | `IMP3-T01-tester.md` |

---

## 5. DoD de la tarea (cierre Architect)
- Tester `PASSED` en `IMP3-T01-tester.md` (re-collect y reejecución, aritmética real).
- `reports/implementation/IMP3/IMP3-T01-developer.md` completo con evidencias en `evidence/`.
- `check-hygiene.py = 0` tras cada escritura; `ruff`, `mypy --strict`, `uv audit` en 0.
- Commit local en `main` (sin push) tras reportes completos.
- Actualizar `docs/sdd/tasks.md` y `STATE.md`; pasar a `IMP3-T02`.
