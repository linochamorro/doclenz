# F03-T04 — Tester independiente (cierre de fase)

- **Fecha:** `2026-11-22` · **Fase / tarea:** `F03` / `F03-T04` · **Riesgo:** `2`
- **Rol:** Tester independiente · **Único dictamen:** **`PASSED`**
- **Criterios:** `CA-08 PASSED` (26 = 18 + 8 ≥ 12, 0 fallos) · `CA-09 PASSED` (Auditor `READY_WITH_CONCERNS`, sin bloqueantes) · `CA-10 PASSED` (DoD en 0)
- **P4 = 0** en este reporte y en las evidencias: la ruta exacta del proyecto permanece solo en memoria; se usa `<PROJECT_ROOT>`. Sin `%TEMP%`, sin Git de escritura, sin secretos, sin rutas de host, sin Docker, sin llamadas LLM reales (`G-5` intacto).
- **Desglose aritmético y higiene continua:** aplicados; `check-hygiene.py = 0` tras cada escritura de evidencia y tras este reporte.

---

## 1. Entrada y método

Leídos como entrada obligatoria: `AGENTS.md`, `STATE.md`, `.agents/roles/tester.md` (2026-11-22), `docs/sdd/packages/P-03-search-evals-llm.md` (CA-08..CA-10), `docs/sdd/tasks.md`, `F03-T04-task.md`, `F03-T04-developer.md`, `F03-T03-architect.md`, `reports/audits/F03/F03-T04-auditor.md` y las evidencias `F03-T04-*.txt` del Developer y del Auditor.

**Reejecución independiente** (workdir `<PROJECT_ROOT>/backend` salvo indicación): re-collect de los dos archivos de CA-08, suite focalizada de 26 pruebas, suite canónica completa en orden `unit → integration → evals`, contract guard, `ruff`, `mypy --strict`, `uv audit --project backend`, `check-hygiene.py`, `git log/status/remote` y diffs de contratos congelados (solo lectura), más comprobación de teardown. Salidas normalizadas en `evidence/F03-T04-tester-{recollect,suites,checks}.txt`.

---

## 2. CA-08 — Adaptadores LLM (`PASSED`)

### 2.1 Desglose aritmético (re-collect propio)

| Archivo | Recolectadas | Ejecutadas | Fallos |
|---|---:|---:|---:|
| `tests/unit/search/test_llm_adapters.py` | 18 | 18 | 0 |
| `tests/integration/search/test_query_llm_api.py` | 8 | 8 | 0 |
| **Total CA-08** | **26** | **26** | **0** |

Aritmética verificada: **18 + 8 = 26 ≥ 12** ✔. Coincide con la declaración del Developer (26). El parámetro `provider` se contó individualmente (`gemini`, `openai`, `deepseek`), tal como lo recolecta pytest. Suite focalizada: `26 passed, 1 warning`, EXIT=0.

### 2.2 Sustancia verificada (no solo conteo)

- **Cuatro adaptadores:** `DisabledLlmAdapter` (siempre `LLM_DISABLED`, nunca abre conexión), `GeminiAdapter` (`generateContent`, cabecera `x-goog-api-key`), `OpenAiAdapter` y `DeepSeekAdapter` (`chat/completions`, `Authorization: Bearer`, modelo `deepseek-chat`). Factory con `enabled=False` o proveedor desconocido devuelve el desactivado.
- **Bloqueo por estado/consentimiento:** `LLM_DISABLED` (LLM apagado) y `EXTERNAL_CONSENT_REQUIRED` (sin consentimiento), este último con doble guarda (servicio + adaptador) y `captured == []`: sin consentimiento no se abre ninguna petición. HTTP 422 con `{"error":{"code":...}}`.
- **Payload solo fragmentos:** las pruebas inspeccionan `httpx.Request.content` capturado por el mock (`json.loads(...)`). Los textos de los `RetrievedPassage` sí viajan; los marcadores de archivo completo y de documento ajeno no. `RetrievedPassage = (document_id, page_number, text)`: sin título, ruta ni documento completo.
- **Citas del proveedor validadas:** `validate_provider_citations()` reutiliza `validate_grounding` contra una verdad formada solo por los fragmentos enviados; se descartan índice fuera de rango (99/-1), documento ajeno y snippet manipulado; segunda capa contra la BD real en `run_query()`. `citations == ()`/`[]` en los casos negativos.
- **Errores HTTP/timeout:** 4xx/5xx → `LLM_HTTP_ERROR`, timeout → `LLM_TIMEOUT`, respuesta mal formada → `LLM_INVALID_RESPONSE`; mensajes constantes sin claves ni rutas del host (marcadores sintéticos truncados, no credenciales reales, ausentes del error y de la respuesta HTTP).
- **DTO 1:1 con `v1-planned-types.ts`:** `QueryResponse = {answer, mode_used, provider, citations}` y `Citation = {document_id, title, page, snippet, citation}`; coinciden exactamente con las aserciones de `set(payload)` de la integración. `QueryRequest = {question, filters?, mode, external_llm_consent}`.
- **Modo local intacto:** con LLM habilitado y mock activo, `mode=local_extractive` devuelve `mode_used=local_extractive`, `provider=None`, con citas y sin invocar al adaptador.
- **0 llamadas reales (`G-5`):** todo el tráfico pasa por `httpx.MockTransport` inyectado (`app.state.llm_transport` en integración; `transport=` en unitarias). No se abrió ningún socket a Gemini/OpenAI/DeepSeek.

---

## 3. CA-09 — Revisión del Auditor (`PASSED`)

`reports/audits/F03/F03-T04-auditor.md` concluye **`READY_WITH_CONCERNS`**: sin hallazgos bloqueantes y sin `RIESGO ACEPTADO` (no se invocó `G-10`). Siete controles verificados con severidad `INFO`/`LOW`: aislamiento `G-5` (0 llamadas reales), minimización del payload, consentimiento, grounding de citas, modo local intacto, dependencias (`uv audit` sin `CRITICAL`/`HIGH` sin dictamen) y higiene P4 = 0 con contratos congelados intactos.

El único concern es **`AUD-F03T04-01` (`LOW` / `DEFER`)**: ausencia de mensaje `system` que trate los fragmentos como datos no confiables y devolución de la respuesta textual sin filtrado semántico. El Auditor no impone corrección ni bloquea el cierre; es una decisión de diseño diferida. **No hay bloqueante no resuelto**, por lo que no procede `NO-PASSED` por esta vía. Cobertura `LIMITADA` únicamente en el comportamiento real del proveedor (`G-5` no autorizado) y en el texto remoto de la licencia, sin impacto en CA-09.

---

## 4. CA-10 — DoD de fase (`PASSED`)

| Check | Resultado |
|---|---|
| `uv run ruff check .` | `All checks passed!`, EXIT=0 |
| `uv run mypy --strict` | `Success: no issues found in 72 source files`, EXIT=0 |
| Suite canónica `unit + integration + evals` | `332 passed, 3 skipped, 0 failed`, EXIT=0; orden `unit → integration → evals`, sin desviación |
| `test_contract_guard.py` | `4 passed`, EXIT=0 |
| `uv audit --project backend` | 0 vulnerabilidades / 0 estados adversos en 72 paquetes, EXIT=0 |
| `check-hygiene.py` | `0 findings (P4=0)`, EXIT=0 tras cada escritura y al cierre |
| Teardown | 0 puertos propios, 0 procesos propios, 0 archivos en `tests/.tmp`, 0 en `%TEMP%` |
| Commits locales | 6 iniciales + 5 esperados (`e56f10a`, `4799b79`, `fa1d6e1`, `e201ad7`, `4bb0052`) = 11; sin remoto ni push |
| Contratos congelados | `backend/app/main.py`, `openapi-v1.json`, `contracts-manifest.json`, `schema.ts` sin diff en `HEAD` ni desde `01fe9a9` (EXIT=0 ambos) |
| Documentación | `docs/sdd/tasks.md` y `STATE.md` actualizados (T01..T03 `PASSED`, T04 `EN CIERRE` pendiente de este dictamen) |

**Observación de orden (F02):** ya evaluada en `F03-T02` como no bloqueante y ajena a F03. Se usó el orden canónico en una sola invocación; **no hubo desviación** que registrar (0 hallazgos por este concepto).

**Fuera del ámbito del Tester:** la actualización final de `STATE.md`/`tasks.md` a `T04 PASSED`, el commit local de cierre y el retorno en `reports/verification/F03-architect.md` corresponden al Architect; este rol no edita esos archivos ni realiza operaciones Git de escritura.

---

## 5. Hallazgos (7 campos) — 0 hallazgos

Esquema obligatorio de 7 campos por hallazgo: **(1) comportamiento/reproducción, (2) causa, (3) impacto, (4) corrección, (5) verificación, (6) superficie, (7) incertidumbre pendiente.**

**No se registran hallazgos del Tester**: la reejecución independientemente no produjo fallos, regresiones ni aserciones de ausencia usadas como sustituto de un efecto real. Los veredictos se apoyan en efectos comprobados (26 pruebas CA-08 ejecutadas con aserciones sobre el payload capturado; 332 pruebas de la suite canónica; 4/4 contract guard; checks en 0; teardown en 0). El `LOW/DEFER` del Auditor y el aviso `StarletteDeprecationWarning` (1 warning) son observaciones no bloqueantes ya documentadas, no defectos de F03-T04.

---

## 6. Dictamen final

**`F03-T04: PASSED`** — `CA-08 PASSED` (26 = 18 + 8 ≥ 12, 0 fallos), `CA-09 PASSED` (Auditor `READY_WITH_CONCERNS`, sin bloqueantes ni `RIESGO ACEPTADO` sin `G-10`), `CA-10 PASSED` (DoD en 0). En consecuencia, el dictamen global de `F03-T04` y de la fase **`F03` es `PASSED`**, a la espera del cierre documental y del commit del Architect.

**Evidencias:** `reports/implementation/F03/evidence/F03-T04-tester-recollect.txt`, `F03-T04-tester-suites.txt`, `F03-T04-tester-checks.txt`. Higiene final: `check-hygiene.py = 0 findings (P4=0)`.
