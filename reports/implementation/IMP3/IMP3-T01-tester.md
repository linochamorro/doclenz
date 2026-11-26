# IMP3-T01 — Tester independiente (veredicto)

**Bloque:** `P-05-IMP3` · **Tarea:** `IMP3-T01` — Fix `IGV(18.00)` + `OBS-01` (`TOTAL DESCUENTOS`) + `imported_items` en `FolderImportResponse` · **Rol:** Tester independiente · **Harness:** Pi Harness  
**Fecha:** `2026-11-25` · **Datos:** 100 % sintéticos (RUC `20123456786` válido por módulo 11) · **P4 = 0**

## Veredicto por criterio

| Criterio | Veredicto | Pruebas (re-colect, sin duplicar) |
|---|---|---|
| **CA-01** — Fix `IGV(18.00): S/ 42.07` + `OBS-01` sin falso `TOTAL_MISMATCH` | `PASSED` | 10 nodos (7 funciones; 3 de ellas parametrizadas) ≥ 6 |
| **CA-02** — `FolderImportResponse.imported_items` + compatibilidad + suite backend ambos órdenes `0 failed` | `PASSED` | 5 pruebas nuevas ≥ 4; suite 497 passed / 3 skipped / 0 failed (canónico e invertido) |

**Dictamen global:** `IMP3-T01` `PASSED` (CA-01 y CA-02).

---

## 1. Alcance verificado

Commit bajo verificación: `71b58c8 feat: IMP3-T01 fix IGV(18.00), OBS-01 TOTAL DESCUENTOS e imported_items en FolderImportResponse` (local, sin push).

Archivos de producto tocados (ámbito exclusivo T01):
- `backend/app/domain/receipts.py`
- `backend/app/modules/ingestion/schemas.py`
- `backend/app/modules/ingestion/folder_import.py`

Archivos de prueba:
- `tests/unit/ingestion/test_receipts_igv_limits.py` (nueva, CA-01)
- `tests/integration/ingestion/test_folder_import_api.py` (5 pruebas nuevas, CA-02)

Comandos de ejecución (workdir `<PROJECT_ROOT>`, venv `<VENV>`):
```
uv run --project backend pytest --config-file backend/pyproject.toml <archivo>::<test> [...]
```

---

## 2. CA-01 — Fix `IGV(18.00)` + `OBS-01` (≥ 6 pruebas) → `PASSED`

### 2.1 Verificación aritmética (caso exacto sintético)
`tests/unit/ingestion/test_receipts_igv_limits.py::test_igv_tasa_entre_parentesis_sin_simbolo_porcentaje` (y variantes `IGV (18.00)` / `IGV(18%)`):

Entrada sintética:
```
Gravada: S/ 233.73
IGV(18.00): S/ 42.07
TOTAL A PAGAR: S/ 275.80
```
Resultado verificado: `subtotal = 233.73`, `tax_igv = 42.07`, `total_amount = 275.80`, **0 warnings `TOTAL_MISMATCH`** (antes del fix extraía `tax_igv = 18.00` y emitía falso `TOTAL_MISMATCH`).

### 2.2 OBS-01 (`TOTAL DESCUENTOS`)
`test_total_descuentos_se_extrae_como_descuento_obs_01`: `TOTAL DESCUENTOS: S/ 10.00` → `discount_amount = 10.00` mediante `r"^TOTAL\s+DESCUENTOS\b"` añadido a `_DISCOUNT_LABELS`.

### 2.3 Regresión (no aserción de ausencia)
`test_total_mismatch_sigue_detectandose_quando_es_real`: total incoerente (`S/ 999.00`) sigue emitiendo `TOTAL_MISMATCH` — el detector de mismatch real se conserva.

### 2.4 RED → GREEN verificado independientemente
Saqué temporalmente `backend/app/domain/receipts.py` al estado del commit padre `300a7c7`, re-colecté y reejecuté, y restauré (`git checkout`; árbol de `backend/` limpio tras la restauración):

| Estado | Resultado |
|---|---|
| RED (código pre-fix) | **7 failed / 3 passed** (`tax_igv = 18.00`, falso `TOTAL_MISMATCH`, `discount_amount = None`) |
| GREEN (fix aplicado) | **10 passed / 0 failed** |

Evidencia de re-colect por `archivo::test` (10 nodos, 0 fallos, código fijado):
- `reports/implementation/IMP3/evidence/IMP3-T01-tester-evidence-ca01-red.txt` (7 failed / 3 passed)
- `reports/implementation/IMP3/evidence/IMP3-T01-tester-evidence-ca01-green.txt` (10 passed)

### 2.5 Conteo aritmético CA-01
7 funciones de prueba, de las cuales 3 parametrizadas → 10 nodos colectados; 10 pasados. Criterio `≥ 6` cubierto con margen. No se duplica el conteo entre `test_*` y nodos parametrizados.

---

## 3. CA-02 — `imported_items` en `FolderImportResponse` (≥ 4 pruebas nuevas) → `PASSED`

### 3.1 Pruebas nuevas re-colectadas por `archivo::test`
Todas las 5 pruebas nuevas de `tests/integration/ingestion/test_folder_import_api.py` re-colectadas y reejecutadas individualmente, 5 passed / 0 failed:

1. `test_imported_items_documento_limpio` — `imported_items[0]` con `document_id == imported_documents[0]`, `name = "factura.pdf"`, `receipt_type = "factura"`, `receipt_number = "F001-00012345"`, `validation_warnings == []`.
2. `test_imported_items_con_advertencias_de_validacion` — OCR sin RUC → `MISSING_ISSUER_RUC` en `validation_warnings`, resto de campos intactos.
3. `test_imported_items_varios_documentos` — 2 PDFs → 2 ítems con `document_id` distintos y esquema completo (`{document_id, name, receipt_type, receipt_number, validation_warnings}`).
4. `test_respuesta_import_folder_conserva_campos_heredados` — respuesta conserva `imported`, `total_found`, `imported_documents`, `skipped`, `failed` + `imported_items` (retrocompatibilidad; `set(body)` exacto).
5. `test_imported_items_vacío_cuando_no_se_importa_nada` — sin importados → `imported_items == []`.

Evidencia: `reports/implementation/IMP3/evidence/IMP3-T01-tester-evidence-ca02-new.txt` (5 passed).  
Evidencia de archivo completo: `reports/implementation/IMP3/evidence/IMP3-T01-tester-evidence-ca02-file.txt` (21 passed, 0 failed).

### 3.2 Suite backend en orden canónico e invertido
`0 failed` en ambos órdenes (recolección 500 ítems; 3 skips pre-existentes de pgvector/PostgreSQL):

| Orden | Resultado |
|---|---|
| Canónico `tests/unit tests/integration` | **497 passed, 3 skipped, 0 failed** |
| Invertido `tests/integration tests/unit` | **497 passed, 3 skipped, 0 failed** |

Evidencia:
- `reports/implementation/IMP3/evidence/IMP3-T01-tester-evidence-suite-canonical.txt`
- `reports/implementation/IMP3/evidence/IMP3-T01-tester-evidence-suite-inverted.txt`

### 3.3 Conteo aritmético CA-02
Pruebas nuevas: 5 funciones, 0 parametrizadas → 5 nodos ≥ 4. Suite completa sin duplicados entre órdenes (mismos 500 ítems colectados, mismos 497 passed / 3 skipped).

---

## 4. Calidad e higiene continua

Ejecutado tras cada escritura de evidencia; rutas normalizadas a `<PROJECT_ROOT>` / `<VENV>` (sin rutas absolutas de host, sin `/@fs/`, sin secretos):

| Comando | Resultado |
|---|---|
| `uv run --project backend ruff check <4 archivos de producto + 2 archivos de prueba>` | 0 errores en archivos de T01 (los 3 I001 de `test_folder_import_api.py` son **pre-existentes**: idénticos en el commit padre `300a7c7`; el desarrollador no introdujo hallazgos nuevos) |
| `uv run --project backend mypy --strict backend/app` | Success: no issues found (82 archivos) |
| `uv --project backend audit --preview-features audit-command` | Found no known vulnerabilities (73 paquetes) |
| `uv run --project backend python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** |

Evidencia:
- `reports/implementation/IMP3/evidence/IMP3-T01-tester-evidence-ruff.txt`
- `reports/implementation/IMP3/evidence/IMP3-T01-tester-evidence-mypy.txt`
- `reports/implementation/IMP3/evidence/IMP3-T01-tester-evidence-check-hygiene.txt`

Límites respetados: sin `git push` (G-12), sin borrado de `temporary/` (G-11), sin Docker (G-7), sin APIs LLM reales (G-5), sin `%TEMP%`, sin dependencias nuevas (G-8), sin rutas absolutas de host en código/reportes/evidencias.

---

## 5. Evidencias del tester (`reports/implementation/IMP3/evidence/`)

| Archivo | Contenido |
|---|---|
| `IMP3-T01-tester-evidence-ca01-red.txt` | RED: código pre-fix `300a7c7`, 7 failed / 3 passed |
| `IMP3-T01-tester-evidence-ca01-green.txt` | GREEN: fix aplicado, 10 passed / 0 failed |
| `IMP3-T01-tester-evidence-ca02-new.txt` | 5 pruebas nuevas de CA-02 por `archivo::test`, 5 passed |
| `IMP3-T01-tester-evidence-ca02-file.txt` | `test_folder_import_api.py` completo, 21 passed |
| `IMP3-T01-tester-evidence-suite-canonical.txt` | Suite canónica: 497 passed / 3 skipped / 0 failed |
| `IMP3-T01-tester-evidence-suite-inverted.txt` | Suite invertida: 497 passed / 3 skipped / 0 failed |
| `IMP3-T01-tester-evidence-ruff.txt` | Ruff archivos cambiados: 0 nuevos |
| `IMP3-T01-tester-evidence-mypy.txt` | `mypy --strict backend/app`: limpio |
| `IMP3-T01-tester-evidence-check-hygiene.txt` | `check-hygiene.py`: 0 findings |

---

## 6. Dictamen

- **CA-01: `PASSED`** — fix `IGV(18.00): S/ 42.07` sin falso `TOTAL_MISMATCH`, `OBS-01` (`TOTAL DESCUENTOS`) atañendo `_DISCOUNT_LABELS`, regresión del mismatch real conservada, RED→GREEN verificado independientemente, 10 ≥ 6 pruebas.
- **CA-02: `PASSED`** — `FolderImportResponse.imported_items` devuelve `document_id`, `name`, `receipt_type`, `receipt_number` y `validation_warnings` para comprobantes limpios y con advertencias, conserva los campos heredados (`imported`, `total_found`, `imported_documents`, `skipped`, `failed`), 5 ≥ 4 pruebas nuevas, suite backend `0 failed` en orden canónico e invertido.

**Resultado:** `IMP3-T01` verificado como `PASSED` en ambos criterios de aceptación. Listo para continuar con `IMP3-T02` (contratos + notificaciones de tope + página `/import-review`).
