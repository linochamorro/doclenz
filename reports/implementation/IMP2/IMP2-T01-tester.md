# IMP2-T01 — Dictamen del Tester independiente

- **Tarea / bloque:** `IMP2-T01` · `P-05-IMP2` (`CA-01`, `CA-02`, `CA-03`).
- **Paquete:** `docs/sdd/packages/P-05-IMP2-sunat-parser-viewer.md` (§3, §4 y §5).
- **Entrada leída:** contrato `.agents/roles/tester.md`, `AGENTS.md`, `STATE.md`, `IMP2-T01-task.md`, `IMP2-T01-developer.md`, evidencias `IMP2-T01-{red,green,refactor,collect}.txt`, código `backend/app/adapters/ocr/local_ocr.py`, `backend/app/domain/receipts.py`, `backend/app/modules/receipts/service.py`, `backend/app/modules/ingestion/routes.py`, `backend/app/modules/evals/dataset.py` y `tests/**` implicadas.
- **Fecha:** `2026-11-24` · **Tooling:** `workdir = <PROJECT_ROOT>/backend`, `uv run python -m pytest`.
- **Higiene:** `check-hygiene.py = 0 findings` tras cada escritura de evidencia; **P4 = 0** (rutas normalizadas a `<PROJECT_ROOT>` / `<VENV>`).

---

## DICTAMEN FINAL: `PASSED`

`CA-01` `16/16` (≥ 8) · `CA-02` `85/85` (≥ 20) · `CA-03` `11/11` (≥ 6) · suite backend **522 passed, 3 skipped, 0 failed** en orden canónico **e invertido**. Sin fallos, sin regresiones, aritmética verificada por re-collect sin duplicados, sin aserciones de ausencia usadas como `PASSED`.

---

## 1. TDD cronológico (verificado en evidencia del Developer)

| Fase | CA-01 | CA-02 | CA-03 | Evidencia |
|---|---|---|---|---|
| `RED` | `ImportError: reconstruct_ocr_lines` (1 error de collection) | `53 failed, 24 passed` | `9 failed` | `evidence/IMP2-T01-red.txt` |
| `GREEN` | `116 passed` (CA-01 + CA-02 + regresión clasificador) | — | `24 passed` (CA-03 + edición) | `evidence/IMP2-T01-green.txt` |
| `REFACTOR` | `522 passed, 3 skipped` ambos órdenes | — | — | `evidence/IMP2-T01-refactor.txt` |

Secuencia `RED → GREEN → REFACTOR` real y cronológica; sin excepción `G-9` ni registro de salto.

## 2. Re-collect independiente (sin duplicar node IDs)

| Criterio | Archivo | Tests | Umbral |
|---|---|---:|---:|
| `CA-01` | `tests/unit/ingestion/test_visual_reconstruction.py` | 16 | ≥ 8 |
| `CA-02` | `tests/unit/ingestion/test_sunat_multilayout.py` | 77 | ≥ 20 (conjunto) |
| `CA-02` | `tests/evals/test_synthetic_receipt_fixtures.py` | 8 | ≥ 20 (conjunto) |
| `CA-03` | `tests/integration/ingestion/test_reextract_api.py` | 9 | ≥ 6 (conjunto) |
| `CA-03` | `tests/evals/test_eval_harness.py` (2 seleccionados) | 2 | ≥ 6 (conjunto) |

**Totales verificados:** `CA-01 = 16 ≥ 8` · `CA-02 = 77 + 8 = 85 ≥ 20` · `CA-03 = 9 + 2 = 11 ≥ 6`.
Desglose `archivo::test` completo en `evidence/IMP2-T01-tester-collect.txt`.

### CA-01 — desglose `archivo::test` (16/16, 0 fallos)

`tests/unit/ingestion/test_visual_reconstruction.py::`:
`test_reconstruct_ocr_lines_sorts_tokens_by_x_inside_a_line`, `test_reconstruct_ocr_lines_orders_lines_top_to_bottom`, `test_reconstruct_ocr_lines_groups_with_tolerance_proportional_to_height`, `test_reconstruct_ocr_lines_ignores_empty_or_malformed_items`, `test_reconstruct_ocr_lines_keeps_column_separator_for_wide_gaps`, `test_reconstruct_ocr_lines_returns_empty_for_no_items`, `test_recognize_uses_rapidocr_bbox_instead_of_only_item_text`, `test_pdf_uses_visual_word_order_header_before_rows`, `test_pdf_visual_words_keep_columns_in_the_same_line`, `test_pdf_falls_back_to_ocr_when_no_text_layer`, `test_ruc_check_digit_uses_official_weights`, `test_ruc_check_digit_rejects_the_old_weights_result`, `test_ruc_check_digit_rule_ten_becomes_zero`, `test_ruc_check_digit_rule_eleven_becomes_one`, `test_ruc_check_digit_is_only_a_warning_in_the_extractor`, `test_ruc_check_digit_never_blocks_a_valid_document`.

**Verificación de fondo (no solo conteo):** `_render_visual_tokens()` calcula `median_height` y `tolerance = max(1.0, 0.6 × median_height)` (constante `_LINE_TOLERANCE_FACTOR = 0.6`), ordena líneas por `(y_mid, x_min)` y tokens por `x_min`; `_recognize()` pasa de `item[1]` a `reconstruct_ocr_lines(result)` sobre `bbox`; `_extract_pdf()` usa `page.get_text("words")` vía `_visual_words_text()` con fallback OCR cuando no hay capa de texto. En `receipts.py`: `_FACTOR_WEIGHTS = (5,4,3,2,7,6,5,4,3,2)`, `diff = 11 - (weighted % 11)`, `10 → 0 / 11 → 1`, y `recompute_warnings()` emite `INVALID_RUC_CHECK_DIGIT` sin rechazar. Aritmética comprobada: `20123456786 → 12 mod 11 = 1 → diff 10 → 0` ✓; `20000000010 → 12 → 1 → 10 → 0` ✓; `20000000061 → 22 → 0 → 11 → 1` ✓; `20000000018 → esperado 0, dígito 8 → inválido` ✓.

### CA-02 — desglose `archivo::test` (85/85, 0 fallos)

`tests/unit/ingestion/test_sunat_multilayout.py::` (77): `test_thermal_header_and_series`, `test_thermal_issuer_name_without_label`, `test_thermal_issuer_address_joins_multiline_continuation`, `test_thermal_date_and_12h_time_converted`, `test_thermal_customer_label_on_its_own_line_takes_next_value`, `test_thermal_amounts_tolerate_si_ocr_noise_and_percentage_parentheses`, `test_thermal_payment_method`, `test_thermal_items_merge_description_continuation_and_skip_header`, `test_ose_header_and_alphanumeric_series_e001`, `test_ose_issuer_from_label_and_address`, `test_ose_customer_from_type_label_and_second_ruc`, `test_ose_customer_address_only_from_customer_zone`, `test_ose_currency_dollars_and_credit_due_date`, `test_ose_amounts_and_columnar_items`, `test_retail_alphanumeric_series_bh37_short_correlative`, `test_retail_issuer_and_customer_second_ruc`, `test_retail_items_with_leading_product_code`, `test_retail_amounts_and_no_customer_address_from_product_header`, `test_a4_two_rucs_and_series_e001_short_correlative`, `test_a4_preserves_accents_in_issuer_and_address`, `test_a4_issue_time_with_seconds_and_credit_terms`, `test_a4_igv_with_percentage_parentheses_and_totals`, `test_a4_items_with_accented_description_continuation`, `test_payment_gateway_receipt_is_rejected[text0]`, `test_payment_gateway_receipt_is_rejected[text1]`, `test_official_series_variants_are_accepted[F001-00012345]`, `[FA01-00000001]`, `[FE01-00000001]`, `[E001-00000042]`, `[B001-00000001]`, `[B202-00000001]`, `[BH37-12345]`, `[BA01-00000001]`, `[EB01-00000123]`, `[E001-1472]`, `[F001 - 1]`, `test_invalid_series_or_correlative_is_not_a_receipt[X001-00000001]`, `[F001-000000001]`, `[F001-]`, `test_amount_prefixes_and_ocr_noise[S/ -expected0]`, `[S/. -expected1]`, `[US$ -expected2]`, `[$ -expected3]`, `[Si -expected4]`, `test_thousands_separators[1,000.00-expected0]`, `[1.000,00-expected1]`, `test_date_formats[2026-05-14-expected0]`, `[14/05/2026-expected1]`, `[14-05-2026-expected2]`, `test_time_formats[10:35-10:35]`, `[10:35:20-10:35:20]`, `[01:04 PM-13:04]`, `[12:05 AM-00:05]`, `test_currency_labels[SOLES-PEN]`, `[NUEVOS SOLES-PEN]`, `[PEN-PEN]`, `[DOLARES-USD]`, `[USD-USD]`, `[EUROS-EUR]`, `test_payment_methods[Contado-Contado]`, `[Crédito-Crédito]`, `[Credito-Crédito]`, `[Efectivo-Efectivo]`, `[Tarjeta-Tarjeta]`, `[Yape-Yape]`, `[Plin-Plin]`, `test_customer_document_type_mapping[DNI-87654321-DNI]`, `[RUC-20987654326-RUC]`, `[CE-1234567-CE]`, `[CARNET-1234567-CE]`, `[PASAPORTE-AB123456-PASAPORTE]`, `[DOC. NACIONAL DE IDENTIDAD-87654321-DNI]`, `test_customer_address_never_captures_product_header`, `test_items_never_capture_one_letter_noise_or_headers`, `test_title_uses_type_number_and_issuer`, `test_confidence_stays_in_unit_interval_for_all_four_layouts`, `test_layout_helper_types_are_synthetic`.

`tests/evals/test_synthetic_receipt_fixtures.py::` (8): `test_all_four_binary_fixtures_are_generated_in_memory`, `test_thermal_png_fixture_has_valid_signature`, `test_pdf_fixtures_have_valid_signature`, `test_pdf_visual_order_keeps_header_before_rows`, `test_retail_pdf_text_classifies_with_alphanumeric_series`, `test_ose_pdf_text_classifies_customer_second_ruc`, `test_a4_pdf_text_classifies_credit_terms`, `test_thermal_png_fixture_is_readable_by_the_local_ocr`.

**Verificación de fondo:** serie `([FB][A-Z0-9]{3}|E[B0-9][0-9]{2})` + separador + `\d{1,8}` con señal estructural fuerte (marcador tipo / RUC / etiqueta de importe); regla de pasarela `_GATEWAY_MARKERS` sin `type_marker` → `422 NOT_A_RECEIPT` (incluye el caso con serie falsa `B001-12345678`); zonas emisor/cliente separadas por `_CUSTOMER_START`, segundo RUC del cliente en facturas, mapeo `DNI`/`RUC`/`CE`/`PASAPORTE`, fecha/hora (12 h → 24 h), moneda y forma de pago, montos multilínea con `S/`, `S/.`, `US$`, `$`, ruido `Si`, porcentajes entre paréntesis y miles, e ítems en los 4 layouts (`THERMAL_POS`, `OSE_EFACT`, `RETAIL_BH37`, `A4_SUNAT_SOL`). Los 4 RUCs sintéticos válidos cumplen módulo 11 (tabla en `evidence/IMP2-T01-tester-governance.txt`); los 2 RUCs inválidos presentes son valores deliberados para el warning y la edición manual, no datos de fixture. `tests/evals/synthetic_receipts.py` genera los binarios **en memoria** (`io.BytesIO`, sin rutas ni disco); 0 datos reales.

### CA-03 — desglose `archivo::test` (11/11, 0 fallos)

`tests/integration/ingestion/test_reextract_api.py::` (9): `test_admin_can_reextract_and_get_document_detail`, `test_user_can_reextract_shared_receipt`, `test_reextract_restores_manual_edit_and_clears_flag`, `test_reextract_refreshes_title_date_and_summary_chunk`, `test_reextract_does_not_leave_orphan_receipt_or_items`, `test_reextract_missing_document_is_404`, `test_reextract_requires_authentication`, `test_reextract_rejection_keeps_existing_data_untouched`, `test_reextract_from_image_upload_uses_stored_file`.

`tests/evals/test_eval_harness.py::` (2): `test_receipt_cases_measure_classification_rejection_and_items`, `test_harness_summary_is_reproducible_across_runs`.

**Verificación de fondo (efectos reales, no aserciones de ausencia):** el endpoint valida `require_cookie_write_origin`, exige autenticación (401), 404 si no hay documento/receipt, extrae desde `StoragePort` **antes** de mutar, y ante `ReceiptRejection` devuelve `422` estable conservando receipt/ítems (comprobado por recarga y conteo en BD). Las pruebas comprueban por efecto: `updated_by = user.id`, `is_manually_edited = False` tras editar a mano (con restauración de valores originales), `profile_id`/`document_date`/`title` y chunk de resumen refrescados con `chunk_index = 1000000`, y tras dos re-extracciones **1** receipt y **2** ítems (sin huérfanos). Evals verifican precisión y reproducibilidad sin regresión.

## 3. Suite backend completa y checks

| Verificación | Resultado |
|---|---|
| `pytest -q ../tests/unit ../tests/integration ../tests/evals` (canónico) | **522 passed, 3 skipped, 0 failed** (208.62 s) |
| `pytest -q ../tests/evals ../tests/integration ../tests/unit` (invertido) | **522 passed, 3 skipped, 0 failed** (248.72 s) |
| `uv run ruff check app` | `All checks passed!` |
| `uv run mypy app` (strict) | `Success: no issues found in 82 source files` |
| `uv audit` | 72 paquetes, 0 vulnerabilidades |
| `check-hygiene.py` (tras cada escritura) | `0 findings` (P4 = 0) |

Aritmética del incremento: `522 − 412 = 110 = 16 + 77 + 8 + 9` (los 2 tests de harness están dentro del total). Coincide con lo declarado.

## 4. Gobernanza y límites

- **Contratos y `frontend/**` intactos:** ausentes de `git status` (`openapi-v1.json`, `contracts-manifest.json`, `schema.ts`, todo `frontend/**`). Pertenecen a `IMP2-T02`.
- **`temporary/` intacto:** presente, sin entradas en `git status --porcelain -- temporary`; borrado físico diferido a `P-05b` (`G-11`).
- **0 push:** `git remote -v` sin salida, HEAD sigue en `b07ffee` (el Developer no hizo commits; cierre del Architect).
- **0 dependencias nuevas:** `backend/pyproject.toml` y `backend/uv.lock` sin modificaciones (`G-8`).
- **0 llamadas LLM:** sin coincidencias de `LlmProvider`/`httpx.`/`OpenAI`/`Gemini`/`DeepSeek`/`MockTransport` en la ruta de `reextract`; solo OCR local + clasificador determinista (`G-5`).
- **Sin Docker, `%TEMP%` ni rutas de host** en código, pruebas ni evidencias.

## 5. Observaciones (no bloqueantes para este dictamen)

- **OBS-01 (seguimiento táctico, LOW):** la expresión `discount_amount` incluye `^TOTALES\s+DESCUENTOS\b` pero no el alias `Total Descuentos` literal listado en §3 del paquete. Comprobado por ejecución directa: `Descuento Global`, `Descuento`, `Dscto` y `TOTALES DESCUENTOS` → `5.00`; `Total Descuentos` → `None`. Ninguno de los 4 layouts sintéticos ni de los CAs usa esa etiqueta, por lo que no hay fallo ni regresión; recomendar al Architect añadir el alias `^TOTAL\s+DESCUENTOS\b` en una corrección de higiene de `IMP2-T02`/`P-05b` con su prueba TDD. No se editó código (competencia del Tester).
- **OBS-02 (tooling):** ejecutar `test_reextract_api.py` y `test_eval_harness.py` en una **misma** invocación de pytest provoca colisión de módulos `conftest` (`ImportError F02ApiContext`). Por separado, y en la suite completa por directorios, pasan. No es defecto de producto; documentado en `evidence/IMP2-T01-tester-rerun.txt`.
- **OBS-03 (preexistente, INC-03 del Developer):** `UserWarning` de *operation ID* duplicado en `test_full_api_mount.py`; presente en línea base, `0 failed` en ambos órdenes.

## 6. Evidencias propias del Tester

- `reports/implementation/IMP2/evidence/IMP2-T01-tester-collect.txt` — re-collect `archivo::test` y aritmética.
- `reports/implementation/IMP2/evidence/IMP2-T01-tester-rerun.txt` — reejecución por criterio + nota de tooling.
- `reports/implementation/IMP2/evidence/IMP2-T01-tester-suite.txt` — suite en ambos órdenes + ruff/mypy/audit.
- `reports/implementation/IMP2/evidence/IMP2-T01-tester-governance.txt` — git, contratos, dependencias, RUCs módulo 11, datos sintéticos.

---

**Firma:** Tester independiente `IMP2-T01` — dictamen **`PASSED`** para `CA-01`, `CA-02` y `CA-03`. No se emitieron `PASSED` por ausencia, ni con fallos, regresiones o conteos sin verificar. No se editó código, pruebas, reportes ajenos ni `STATE.md`/`tasks.md`. Higiene final `0 findings`.
