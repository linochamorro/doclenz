# F03-T04 — Developer: adaptadores LLM opcionales y modo `llm_assisted`

- **Estado:** `DONE` (entregable a verificación independiente; no se emite dictamen de Tester ni de Auditor).
- **Fase / tarea:** `F03` / `F03-T04` · **Criterio implementado por Developer:** `CA-08` (`CA-09` y `CA-10` corresponden a Auditor y Tester/Architect).
- **Fecha:** `2026-11-22` · **P4 = 0** (la ruta exacta del proyecto se mantiene solo en memoria; nunca se escribe en archivos ni reportes en disco).
- **Gates:** `G-3` (credenciales solo desde variables de entorno locales; ninguna clave en código, BD, logs ni reportes), `G-4` (SQLite aislada en `tests/.tmp/` con limpieza), `G-5` **NO autorizado** (cero llamadas reales a Gemini/OpenAI/DeepSeek; todo con `httpx.MockTransport`), `G-7` (sin Docker), sin Git push, sin `%TEMP%`, sin `RIESGO ACEPTADO` ni `G-10`.

---

## 1. Archivos entregados

### Código de producto (ámbito exclusivo)

| Archivo | Contenido |
|---|---|
| `backend/app/adapters/llm/__init__.py` (nuevo) | Exporta `DisabledLlmAdapter`, `GeminiAdapter`, `OpenAiAdapter`, `DeepSeekAdapter`, `LlmAdapterError` y `make_llm_adapter`. |
| `backend/app/adapters/llm/errors.py` (nuevo) | `LlmAdapterError`: error normalizado con `code` estable (`LLM_DISABLED`, `EXTERNAL_CONSENT_REQUIRED`, `LLM_HTTP_ERROR`, `LLM_TIMEOUT`, `LLM_TRANSPORT_ERROR`, `LLM_INVALID_RESPONSE`) y mensaje constante sin claves ni rutas del host. |
| `backend/app/adapters/llm/base.py` (nuevo) | `BaseHttpLlmAdapter`: `httpx.Client` con `transport` inyectable y `httpx.Timeout(5.0)`; `build_context()` / `build_user_prompt()` construyen el cuerpo **solo** con los `RetrievedPassage` de la consulta actual; `validate_provider_citations()` reutiliza `validate_grounding` contra un *authoritative* formado exclusivamente por esos fragmentos y filtra las citas huérfanas o manipuladas. |
| `backend/app/adapters/llm/disabled.py` (nuevo) | `DisabledLlmAdapter`: nunca abre conexión; siempre informa `LLM_DISABLED`. Implementación por defecto. |
| `backend/app/adapters/llm/gemini.py` (nuevo) | `GeminiAdapter`: `generateContent`, cabecera `x-goog-api-key`, respuesta `candidates[0].content.parts[0].text`. |
| `backend/app/adapters/llm/openai_adapter.py` (nuevo) | `OpenAiAdapter`: ruta `chat/completions`, `Authorization: Bearer`, respuesta `choices[0].message.content`. |
| `backend/app/adapters/llm/deepseek.py` (nuevo) | `DeepSeekAdapter`: ruta `chat/completions`, `Authorization: Bearer`, modelo `deepseek-chat`. |
| `backend/app/adapters/llm/factory.py` (nuevo) | `make_llm_adapter(provider, transport, api_key, enabled)`: selecciona el adaptador activo o el desactivado; la credencial se lee de una variable de entorno local por proveedor y nunca se imprime. |
| `backend/app/modules/search/query_service.py` (ampliar) | `run_query()` acepta `llm_adapter`, `external_llm_consent` y `llm_enabled`. Bloquea `llm_assisted` sin consentimiento o con LLM apagado; recupera fragmentos, llama al adaptador y revalida las citas devueltas contra los chunks reales antes de construir `QueryResult`. El modo `local_extractive` no cambia. |
| `backend/app/modules/search/query_routes.py` (ampliar) | `POST /api/v1/query` lee `SystemSettings.llm_enabled` / `llm_provider` (con *fallback* a la configuración de la app), construye el adaptador con el transporte inyectado por la app y propaga el `code` del adaptador como HTTP 422. |
| `backend/app/modules/search/app_factory.py` (ampliar) | `create_f03_app()` acepta `llm_transport` y `llm_api_key` opcionales y los expone en `app.state` para las pruebas de contrato; sin tocar `backend/app/main.py`. |

### Pruebas (ámbito exclusivo)

| Archivo | Contenido |
|---|---|
| `tests/unit/search/test_llm_adapters.py` (nuevo) | 18 pruebas unitarias con `httpx.MockTransport`: desactivado, consentimiento obligatorio para los tres proveedores, inspección del payload, citas válidas/huérfanas/manipuladas, errores 4xx/5xx, timeout, respuesta mal formada y payload vacío. |
| `tests/integration/search/test_query_llm_api.py` (nuevo) | 8 pruebas HTTP: bloqueo por `LLM_ENABLED=false`, bloqueo sin consentimiento, respuesta con `mode_used`/`provider`/citas verificadas, inspección del payload enviado, filtrado de citas huérfanas, modo local intacto, error HTTP y timeout. |
| `tests/integration/search/conftest.py` (ampliar) | `F03ApiContext.set_llm()` activa el proveedor en BD y sustituye el transporte por un mock; `import httpx` para el tipo. |
| `tests/integration/search/test_query_api.py` (actualizar) | La prueba preexistente de `llm_assisted` espera ahora el código `LLM_DISABLED` (antes `LLM_ASSISTED_NOT_AVAILABLE`), coherente con la nueva integración. |

### Evidencia

`reports/implementation/F03/evidence/F03-T04-{red,green,refactor,collect,checks}.txt`.

**No se modificaron:** `frontend/**`, `backend/app/main.py`, `backend/app/ports/**`, `backend/app/adapters/db/**`, `backend/app/adapters/embeddings/**`, `backend/app/domain/**`, `backend/app/core/**`, contratos congelados (`openapi-v1.json`, `contracts-manifest.json`, `schema.ts`), `STATE.md`, `docs/sdd/tasks.md`, reportes ajenos ni historial Git.

---

## 2. Desglose aritmético de pruebas (`CA-08`)

| Archivo | Pruebas recolectadas | Pruebas ejecutadas | Fallos |
|---|---:|---:|---:|
| `tests/unit/search/test_llm_adapters.py` | 18 | 18 | 0 |
| `tests/integration/search/test_query_llm_api.py` | 8 | 8 | 0 |
| **Total `CA-08`** | **26** | **26** | **0** |

Aritmética: **18 + 8 = 26 ≥ 12** ✔. Verificado con `F03-T04-collect.txt` (`18 tests collected` y `8 tests collected`) y con `F03-T04-green.txt` / `F03-T04-refactor.txt` (`26 passed`). Ningún criterio se declara atendido sin la suma comprobada. Los 3 casos del parámetro `provider` se cuentan individualmente, tal como los recolecta pytest.

Cobertura: los cuatro adaptadores; bloqueo por desactivación y por falta de consentimiento en los tres proveedores; inspección del cuerpo JSON capturado por el mock (solo fragmentos recuperados, sin archivo completo ni documento ajeno); citas del proveedor validadas y filtradas (índice fuera de rango, documento ajeno, snippet manipulado); errores 4xx y 5xx, timeout y respuesta mal formada sin fuga del marcador secreto; integración HTTP con modo local determinista intacto.

---

## 3. Evidencia TDD (RED → GREEN → REFACTOR)

- **RED:** `F03-T04-red.txt` — error de recolección `ModuleNotFoundError: No module named 'app.adapters.llm'` (EXIT=2). Tracebacks normalizados (`<PROJECT_ROOT>`, `<UV_PYTHON_LIB>`).
- **GREEN:** `F03-T04-green.txt` — `26 passed, 1 warning`, EXIT=0. Durante la transición se corrigió la causa raíz de 11 fallos: `_text_from_path()` comprobaba `key not in current` también para listas, donde el entero `0` se evalúa como valor y no como índice; se separó el caso `Mapping` del caso `Sequence`.
- **REFACTOR:** `F03-T04-refactor.txt` — `26 passed, 1 warning`, EXIT=0. Se dividieron las líneas largas de `base.py` para ruff, se simplificó la rama `llm_assisted` de `run_query()` eliminando una condición redundante y se documentó la guarda de tipo para el verificador estático.
- **Higiene:** `check-hygiene.py = 0 findings` tras cada escritura de evidencia y tras el reporte final.

---

## 4. Demostración de 0 llamadas reales (G-5)

- Todo el tráfico HTTP de las pruebas pasa por `httpx.MockTransport`: el constructor de cada adaptador recibe `transport=` y el factory lo propaga desde `app.state.llm_transport`. No hay ninguna instancia de `httpx.Client` sin transporte inyectado en la ruta ejecutada por las pruebas.
- Las aserciones inspeccionan `httpx.Request.content` capturado por el mock (`json.loads(...)`), de modo que la demostración del payload es sobre la petición real que el adaptador intentó enviar.
- El marcador `CONTENIDO DEL ARCHIVO COMPLETO QUE NUNCA DEBE VIAJAR` y el de otra consulta están presentes solo en el test y se verifica su ausencia en el cuerpo; el marcador secreto `UPSTREAM-...` no aparece en el `LlmAdapterError` ni en la respuesta HTTP.
- Los casos de timeout y error HTTP se simulan dentro del propio *handler* del mock ( respuesta 401/502 o `httpx.TimeoutException`), sin abrir sockets.
- Sin llamadas a APIs externas, sin Docker y sin variables de entorno con credenciales reales en la ejecución.

---

## 5. Checks finales (workdir `backend/`)

| Check | Comando | Resultado |
|---|---|---|
| Lint | `uv run ruff check .` | `All checks passed!` |
| Tipado | `uv run mypy --strict` | `Success: no issues found in 72 source files` |
| Suite canónica | `uv run python -m pytest ../tests/unit ../tests/integration ../tests/evals -q` | `332 passed, 3 skipped, 0 failed` (306 + 26 nuevos) |
| Contrato congelado | `uv run python -m pytest ../tests/unit/test_contract_guard.py -q` | `4 passed` |
| Auditoría de dependencias | `uv audit` | 73 resueltos; 0 vulnerabilidades y 0 estados adversos en 72 paquetes (aviso experimental de `uv`) |
| Higiene | `uv run python ../tools/scripts/check-hygiene.py` | `0 findings (P4=0)` tras cada escritura y al cierre |

Salidas normalizadas en `F03-T04-checks.txt`. Orden canónico de la suite: `unit` → `integration` → `evals` (la corrida de Evals carga el motor OCR compartido y debe ejecutarse después de las unitarias, precaución ya documentada en `F03-T03`).

---

## 6. Incidencias y diagnóstico de causa raíz (7 campos)

| Comportamiento / reproducción | Causa | Impacto | Corrección | Verificación | Superficie | Incertidumbre pendiente |
|---|---|---|---|---|---|---|
| RED inicial: `ModuleNotFoundError: No module named 'app.adapters.llm'`. | El paquete de adaptadores aún no existía al ejecutar las pruebas. | Bloqueo esperado de la fase RED. | Escribir primero las 26 pruebas, ejecutar RED y después implementar el mínimo completo. | `F03-T04-red.txt` → `F03-T04-green.txt` (26 passed). | `tests/unit/search/**`, `tests/integration/search/**` | El Tester debe repetir la verificación de forma independiente. |
| 11 pruebas fallaban con `LLM_INVALID_RESPONSE` aunque el mock devolvía un JSON válido. | `_text_from_path()` usaba `key not in current` para recorrer listas: con `key=0`, comprobaba si el valor `0` estaba en la lista, no si existía el índice. | Bloqueo de las rutas de los tres proveedores y de la integración HTTP. | Distinguir el acceso por `Mapping` del acceso por `Sequence` con comprobación de rango. | 26/26 en verde; `F03-T04-green.txt`. | `app/adapters/llm/base.py` | Ninguna conocida. |
| Tres `E501` de ruff tras el GREEN. | Líneas de 102–103 caracteres en los mensajes de error y en la guarda de consentimiento. | Lint roto por archivos de este alcance. | Partir las líneas y mantener mensajes constantes. | `All checks passed!`; mypy 0 en 72 archivos. | `app/adapters/llm/base.py` | Ninguna conocida. |
| Expectativa preexistente `LLM_ASSISTED_NOT_AVAILABLE` dejó de ser válida. | `F03-T02` devolvía ese código porque el modo no estaba implementado; `F03-T04` lo integra y bloquea con `LLM_DISABLED`. | Una prueba de regresión de CA-04 habría fallado tras el cambio. | Actualizar la aserción al código nuevo sin alterar el comportamiento local. | 10/10 pruebas de `test_query_api.py` en verde dentro de la suite canónica. | `tests/integration/search/test_query_api.py` | Ninguna conocida. |

---

## 7. Límites y handoff

- No se emite ningún dictamen `PASSED`/`NO-PASSED`; corresponden al Tester independiente (`CA-08`, `CA-10`) y al Auditor (`CA-09`).
- `CA-09` (auditoría de privacidad, prompt injection, grounding, licencia del modelo de embeddings, `uv audit`, P4) y `CA-10` (DoD de fase, `STATE.md`, `tasks.md`, commits locales y retorno en `reports/verification/F03-architect.md`) quedan para los roles respectivos.
- No se modificó `STATE.md` ni `docs/sdd/tasks.md`; no se realizó ninguna operación Git de escritura ni commit.
- Sin llamadas a APIs LLM, sin red externa, sin Docker, sin secretos, sin rutas absolutas en disco y sin uso de `%TEMP%`.
- Entrega lista para el Tester y el Auditor; el desglose aritmético, la inspección del payload y la salida real de los checks quedan registrados en `evidence/`.
