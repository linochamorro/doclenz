# F03-T04 — Cierre del Architect

- **Fase / tarea:** `F03` / `F03-T04` · **Riesgo:** 2 · **Estado:** `PASSED` · **Fecha:** `2026-11-22`
- **Criterios:** `CA-08 PASSED` (26 ≥ 12), `CA-09 PASSED` (Auditor `READY_WITH_CONCERNS`), `CA-10 PASSED`
- **Dictámenes:** `reports/audits/F03/F03-T04-auditor.md` · `reports/implementation/F03/F03-T04-tester.md`

## 1. Revisión de Architect
- `backend/app/adapters/llm/`: `BaseHttpLlmAdapter` con transporte inyectable y timeout 5 s; los cuatro adaptadores (`Disabled`, `Gemini`, `OpenAI`, `DeepSeek`) implementan `LlmProviderPort`. `build_context`/`build_user_prompt` serializan **solo** los `RetrievedPassage` de la consulta; `validate_provider_citations` reutiliza `validate_grounding` y filtra citas huérfanas.
- `query_service.py`/`query_routes.py`: `llm_assisted` bloquea con `LLM_DISABLED`/`EXTERNAL_CONSENT_REQUIRED`, usa el proveedor configurado y devuelve `mode_used`/`provider`/citas revalidadas; `local_extractive` permanece intacto. DTO 1:1 con `v1-planned-types.ts`.
- Sin `main.py` ni contratos congelados modificados; sin llamadas reales (`G-5`).

## 2. Aritmética y verificación independiente
Re-collect del Tester: **CA-08 = 18 unitarias + 8 integración = 26 ≥ 12**, 0 fallos. Suite canónica **332 passed, 3 skipped, 0 failed** (orden unit→integration→evals), contract guard 4/4, ruff 0, mypy --strict 0 (72 archivos), uv audit 0, higiene 0 tras cada escritura, teardown 0.
El Tester inspeccionó el contenido real de `httpx.Request` en el mock: solo fragmentos, `captured == []` cuando falta consentimiento, citas manipuladas filtradas, sin secretos ni rutas de host.

## 3. Auditoría (CA-09)
`READY_WITH_CONCERNS`, sin bloqueantes. Único `LOW` con recomendación `DEFER`: *prompt injection* residual (fragmentos delimitados y citas validadas, pero sin mensaje `system` que los trate como datos no confiables; sin tools/functions ni ejecución de contenido). Seis `INFO` documentan controles verificados. **Sin `RIESGO ACEPTADO`, sin `G-10`.** No se implementa el REFORZAMIENTO sugerido: alteraría el alcance aprobado y se propone como mejora futura al CTO.

## 4. Cierre
Commit local de `F03-T04` con reportes y evidencias, `check-hygiene = 0` verificado antes del commit, sin push. Regla «sin reportes, no hay commit» cumplida. `F03-T01..T04` quedan todas en `PASSED`; retorno global en `reports/verification/F03-architect.md`.
