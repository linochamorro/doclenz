# F03-T03 — Tester independiente: dictamen final

- **Fase / tarea:** `F03` / `F03-T03` · **Criterios:** `CA-06`, `CA-07`
- **Fecha:** `2026-11-22` · **Rol:** Tester independiente (único emisor de dictamen `PASSED`/`NO-PASSED`)
- **Evidencias:** `reports/implementation/F03/evidence/F03-T03-tester-*.txt` (5 archivos)
- **P4 = 0** en todos los archivos escritos; higiene `0 findings` tras cada escritura.

---

## 1. Dictamen

# `PASSED` — `F03-T03` (CA-06 y CA-07)

No se emite `PASSED` sobre aserciones de ausencia: la persistencia, los tres
endpoints y las cuatro familias de métricas se verifican por efectos reales
(filas en `eval_runs`/`eval_case_results`, respuestas HTTP y corrida ejecutada).

---

## 2. Desglose aritmético verificado por re-collect independiente

| Criterio | Archivos (conteo real re-colectado) | Suma | Umbral | Resultado |
|---|---|---:|---:|---|
| `CA-06` | `test_eval_metrics.py` = 11 + `test_eval_harness.py` = 10 | **21** | ≥ 8 | 21 ≥ 8 ✔ |
| `CA-07` | `test_evals_api.py` = 10 (integración HTTP) | **10** | ≥ 6 | 10 ≥ 6 ✔ |
| Total `F03-T03` | 21 + 10 | **31** | — | 31 recolectadas, 31 ejecutadas, 0 fallos |

La aritmética declarada por el Developer (11 + 10 = 21; 10) se confirma con
`pytest --collect-only -q` propio del Tester (`31 tests collected`). Sin
discrepancias. Evidencia: `F03-T03-tester-recollect.txt`.

---

## 3. Reejecución independiente

| Verificación | Comando (workdir indicado) | Resultado |
|---|---|---|
| Unit + integración | `backend/`: `uv run python -m pytest ../tests/unit ../tests/integration -q` | **275 passed, 3 skipped, 0 failed** (EXIT=0) |
| Evals | `backend/`: `uv run python -m pytest ../tests/evals -q` | **31 passed, 0 failed** (EXIT=0) |
| Lint | `backend/`: `uv run ruff check .` | `All checks passed!` (EXIT=0) |
| Tipado | `backend/`: `uv run mypy --strict` | `Success: no issues found in 64 source files` (EXIT=0) |
| Contrato congelado | `backend/`: `uv run python -m pytest ../tests/unit/test_contract_guard.py -q` | **4 passed** (EXIT=0) |
| Auditoría dependencias | raíz: `uv audit --project backend` | 0 vulnerabilidades / 0 estados adversos (EXIT=0) |
| Higiene | raíz: `uv run --project backend python tools/scripts/check-hygiene.py` | **0 findings (P4=0)** (EXIT=0) |

Orden canónico unit → integration → evals respetado (precaución de estado global
OCR ya documentada en `F03-T02`/OBS-01). Evidencias: `F03-T03-tester-suites.txt`
y `F03-T03-tester-checks.txt`.

---

## 4. Scrutinio especial: métricas reales y reproducibles

### 4.1 `citation_accuracy` refleja el ground truth (no descuenta citas válidas)

Repetí el cálculo caso por caso contra el mapa autoritativo de 12 chunks reales
sembrados en SQLite en memoria, aplicando `build_citation` + `_tamper` y pasando
cada candidato por el validador de dominio `validate_grounding`:

- `cit-es-01`: 3 válidas (`none`) + 2 manipuladas (`snippet`, `page`) → 3/5 = 0.600000.
- `cit-en-01`: 2 válidas (`none`) + 1 manipulada (`range`) → 2/3 = 0.666667.
- Media = 0.633333 = `citation_expected_accuracy` = valor de la corrida.

Resultado: **5/5 citas válidas aceptadas, 3/3 manipuladas rechazadas, 0
desajustes** frente al ground truth. Los códigos de rechazo son reales
(`SNIPPET_MISMATCH`, `UNKNOWN_PAGE`+`UNKNOWN_CHUNK`, `CHAR_RANGE_MISMATCH`).
No hay bug que descuente citas válidas. Evidencia: `F03-T03-tester-citation-ocr.txt`.

### 4.2 CER/WER sobre OCR real con imágenes renderizadas

Trazabilidad confirmada en código: `render_text_image()` produce PNG con Pillow →
`_ocr_cases()` lo pasa a `LocalOcrAdapter.extract_text(..., "image/png")` →
`_recognize()` → `RapidOCR(rec_model_path=ensure_ppocrv6_model(),
rec_keys_path=ensure_ppocrv6_dictionary())`, modelo `PP-OCRv6_rec_small`
verificado por SHA-256. `grep` en `tests/evals/` da **0 coincidencias** de
`mock`/`monkeypatch`/`patch`, y `run_evals.py` es un script sin `conftest`: la
corrida no puede estar simulada.

Corrida real independiente: `cases=18`, `ocr_engine_loaded=True ocr_used=True`,
huella `0f9b4ef2…9fd` y seis métricas **idénticas** a las declaradas:
`ocr_cer=0`, `ocr_wer=0`, `extraction_accuracy=0.880952`,
`recall_at_k=0.95`, `mrr=1.0`, `citation_accuracy=0.633333`. La prueba
`test_harness_summary_is_reproducible_across_runs` (en verde) confirma la
estabilidad entre corridas, y `test_extraction_and_retrieval_metrics_are_not_trivially_perfect`
garantiza que no todo el corpus es artificialmente perfecto. Evidencias:
`F03-T03-tester-rerun.txt` y `F03-T03-tester-citation-ocr.txt`.

---

## 5. Contratos, separación de activos y teardown

- **DTO 1:1:** `EvalsMetrics`, `EvalsRun`, `EvalsRunCreate` y `EvalsRunList` en
  `app/modules/evals/schemas.py` coinciden campo por campo con el bloque Evals
  de `v1-planned-types.ts`; respaldado por `test_eval_dtos_match_planned_types`.
- **Congelados:** `git status --porcelain` + `git diff HEAD` (solo lectura) sobre
  `backend/app/main.py`, `openapi-v1.json`, `contracts-manifest.json` y
  `schema.ts` → **0 entradas, 0 líneas de diff**.
- **`tests/.tmp/`:** sin directorios residuales `evals-api-*`; limpieza con
  aserción de borrado en el fixture.
- **Teardown:** puertos 8000 y 5173 libres; **0 procesos** propios activos.
- Sin Git de escritura, sin `%TEMP%`, sin rutas absolutas en disco, sin Docker,
  sin secretos y sin llamadas LLM/red (`G-5`). Evidencia: `F03-T03-tester-checks.txt`.

---

## 6. Hallazgos (append-only, 7 campos)

Ninguno. Todos los criterios verificados en verde sin fallos, regresiones,
aserciones de ausencia, métricas no demostradas ni aritmética sin comprobar.
Sección reservada para addenda futura.

| Comportamiento / reproducción | Causa | Impacto | Corrección | Verificación | Superficie | Incertidumbre pendiente |
|---|---|---|---|---|---|---|
| *(sin hallazgos)* | — | — | — | — | — | — |

---

## 7. Alcance del dictamen

`PASSED` cubre **CA-06 y CA-07** de `F03-T03`. No cubre `CA-08`..`CA-10`
(adaptadores LLM, Auditor y cierre de fase), que corresponden a `F03-T04` y al
Architect. No modifiqué código, pruebas, reportes ajenos ni `STATE.md`/
`docs/sdd/tasks.md`; solo este reporte y las 5 evidencias `F03-T03-tester-*.txt`.
