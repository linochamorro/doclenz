# F03 — Informe de verificación y retorno al CTO

- **Fase:** `F03` (Fase 3 — búsqueda híbrida RRF, citas, Evals y adaptadores LLM opcionales) · **Harness:** `OpenCode` (exclusivo en `backend/` tras `F02`)
- **Paquete:** `docs/sdd/packages/P-03-search-evals-llm.md` · **Ejecutado:** `2026-11-22`
- **Estado:** **`F03 COMPLETADA CONFORME / PASSED`** · lista para consolidación en `F05`
- **Gates:** G-1 aprobado · G-2 F03 resuelto · G-4 SQLite aislado en `tests/.tmp/` limpiado · G-6 local en `main` **sin push** · G-6b abierto con P4=0 · G-8 `fastembed` auditado · G-5 y G-7 no autorizados y respetados

---

## 1. Resultado por tarea

| Tarea | Criterios | Veredicto | Aritmética verificada | Commit |
|---|---|---|---|---|
| `F03-T01` | CA-01/02/03 | `PASSED` | 19 ≥ 10 + 17 ≥ 10 | `fa1d6e1` |
| `F03-T02` | CA-04/05 | `PASSED` | 17 ≥ 8 + 7 ≥ 4 | `e201ad7` |
| `F03-T03` | CA-06/07 | `PASSED` | 21 ≥ 8 + 10 ≥ 6 | `4bb0052` |
| `F03-T04` | CA-08/09/10 | `PASSED` | 26 ≥ 12 + Auditor `READY_WITH_CONCERNS` + DoD | (commit de cierre) |

Todos los conteos fueron **recolectados y reejecutados por un Tester independiente distinto en cada tarea**, con desglose numérico en los reports `-tester.md` y evidencia cronológica `RED → GREEN → REFACTOR` en `reports/implementation/F03/evidence/`.

## 2. Verificación técnica consolidada

| Check | Resultado |
|---|---|
| `ruff` | 0 errores |
| `mypy --strict` | 0 errores (72 archivos) |
| Suite backend completa (F00+F01+F02+F03, orden canónico) | **332 passed, 3 skipped, 0 failed** |
| `test_contract_guard.py` | **4/4** verdes; 4 contratos congelados sin diff |
| `uv audit --project backend` | 0 vulnerabilidades y 0 estados adversos (72 paquetes) |
| `check-hygiene.py` | **0 findings (P4=0)**, ejecutado tras cada escritura de evidencia |
| Teardown | 0 procesos/puertos propios, 0 archivos en `%TEMP%`, `tests/.tmp/` sin residuos |
| Llamadas LLM reales | **0** (`G-5` intacto; todo vía `httpx.MockTransport`) |

## 3. Consolidación Git (G-6 local, sin push)
Commits en `main`: los 6 iniciales más `e56f10a` (F02), `4799b79` (F04), `fa1d6e1` (F03-T01), `e201ad7` (F03-T02), `4bb0052` (F03-T03) y el commit de cierre de F03-T04. **Sin `git push`, sin remoto.** Verificado `check-hygiene = 0` antes de cada commit y existencia física de todos los reportes oficiales (regla «sin reportes, no hay commit»).

## 4. Entregables funcionales
1. **Búsqueda híbrida RRF 100 % local**: `FastEmbedAdapter` lazy-load (modelo `paraphrase-multilingual-MiniLM-L12-v2`, 384 dims, apache-2.0, ~224 MiB en `data/models/embeddings/` ignorado por Git) y `NullEmbeddingAdapter` de degradación léxica; RRF `k=60` determinista, filtros combinables, frase exacta `"Suiza Labs"`, modos y paginación exhaustiva. ADR-002 y runbook documentan modelo, licencia y tamaño.
2. **Citas verificables y consulta determinista**: 8 campos de grounding validados contra `DocumentChunk` reales; `POST /api/v1/query` local por defecto, sin red, `provider=null`, síntesis reproducible. Cero citas huérfanas.
3. **Evals reales**: corpus sintético ES/EN sin datos privados; CER/WER con OCR real `PP-OCRv6_rec_small` (0 mocks), precisión/recall, Recall@K/MRR y Citation Grounding Accuracy; persistencia en `eval_runs`/`eval_case_results`; API con ejecución solo `admin` (403 a `user`). Corrida real reproducible verificada caso por caso.
4. **LLM opcional y privado**: cuatro adaptadores con consentimiento obligatorio, payload de solo fragmentos y citas revalidadas; 0 llamadas pagas. Auditor sin bloqueantes.

## 5. Decisiones y observaciones para el CTO
1. **DTO 1:1 con F04:** los schemas Pydantic de F03 se alinearon con `frontend/src/shared/api/v1-planned-types.ts` (autoridad JSON por mandato de P-03 §2); el grounding rico se serializa en el campo `citation`. Sin tocar `frontend/`.
2. **Aislamiento de estado global en F02 (recomendación, no bloqueante):** el orden no canónico de pytest expone 2 fallos de `test_ocr_adapter.py`; el Tester demostró que reproducen sin los archivos de F03 y que el orden canónico está en verde. Sugerir una tarea de aislamiento en F02. No se modifica F02 desde F03.
3. **Prompt injection residual (`LOW`/`DEFER` del Auditor):** los fragmentos están delimitados y las citas validadas, pero no hay mensaje `system` que los declare datos no confiables. Sin tools/functions ni ejecución de contenido. Proponer como mejora futura; **no se declara `RIESGO ACEPTADO`** ni se invoca `G-10`.
4. **Higiene continua:** el gate detectó y permitió corregir de inmediato una ruta de endpoint mal calificada en `STATE.md` (reemplazada por su forma completa con prefijo de API v1); evidencia de que la regla nueva funciona.

## 6. Confianza de alcance
No se tocó `frontend/**`, `backend/app/main.py`, `openapi-v1.json`, `contracts-manifest.json` ni `frontend/src/shared/api/schema.ts`. No se implementó RF-02b (`F05-T00`). No se usaron Docker, APIs LLM reales, `%TEMP%`, rutas de host en disco ni `RIESGO ACEPTADO` sin `G-10`. `docs/sdd/tasks.md` y `STATE.md` quedan actualizados con el resultado final.

---

**Retorno:** F03 está terminada, verificada con evidencia independiente y con commits locales limpios. Queda lista para la integración final `F05-T01` (montaje unificado y regeneración de OpenAPI) y para la decisión de Lino sobre el permiso de rol de `RF-02b`.
