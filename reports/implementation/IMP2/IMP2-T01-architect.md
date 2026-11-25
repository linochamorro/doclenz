# IMP2-T01 — Cierre del Architect

- **Bloque:** `P-05-IMP2` / `IMP2-T01` · **Riesgo:** 2 · **Estado:** `PASSED` · **Fecha:** `2026-11-24`
- **Criterios:** `CA-01..CA-03 PASSED` · **Tester:** `reports/implementation/IMP2/IMP2-T01-tester.md`

## 1. Revisión y verificación
Revisión directa del algoritmo RUC (`_FACTOR_WEIGHTS = (5,4,3,2,7,6,5,4,3,2)`, `diff = 11 - (weighted % 11)`, `10→0 / 11→1`, warning `INVALID_RUC_CHECK_DIGIT` no bloqueante) y de la reconstrucción visual (`reconstruct_ocr_lines`, tolerancia `0.6 × altura_mediana`, `get_text("words")` con fallback OCR).

El Tester verificó por re-collect `archivo::test` sin duplicar: **CA-01 16 ≥ 8**, **CA-02 85 ≥ 20** (77 unit + 8 evals), **CA-03 11 ≥ 6** (9 integración + 2 evals), 0 fallos. Suite backend **522 passed, 3 skipped, 0 failed** en orden canónico e invertido. Comprobó efectos reales: 4 layouts sintéticos, 2 RUCs en facturas, pasarela rechazada como `422 NOT_A_RECEIPT`, RUCs de fixture válidos módulo 11, `reextract` sin huérfanos y 0 datos reales.

## 2. Verificación consolidada
ruff 0, mypy --strict 0 (82 archivos), uv audit 0 (72 paquetes), higiene 0 tras cada escritura, contratos y `frontend/**` intactos, `temporary/` intacto, 0 push, 0 dependencias nuevas, 0 llamadas LLM, teardown 0 listeners en 8000/5173.

## 3. Observaciones no bloqueantes
- **OBS-01 (LOW):** falta el alias `Total Descuentos` para `discount_amount` (funciona `TOTALES DESCUENTOS`). No afecta CAs ni los 4 layouts; recomendación TDD para P-05b.
- **OBS-02:** colisión de `conftest` al mezclar integración y evals en una sola invocación (tooling, no producto).
- **OBS-03:** `UserWarning` preexistente de operation ID duplicado.

## 4. Commit
Commit local de T01 con backend, fixtures sintéticos, pruebas, reportes y evidencias, `check-hygiene = 0` verificado antes del commit, sin push. **Siguiente:** `IMP2-T02` — contratos regenerados y Visor limpio con botón «Re-extraer datos».
