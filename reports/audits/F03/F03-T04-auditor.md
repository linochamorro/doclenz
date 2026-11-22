# Auditoría independiente — F03-T04 (CA-09): adaptadores LLM opcionales y privacidad

- **Fecha:** `2026-11-22` · **Fase / tarea:** `F03` / `F03-T04` · **Riesgo:** `2`
- **Rol:** Auditor independiente · **Skill:** `security-audit` (+ lentes *Datos sensibles y privacidad*, *APIs e integraciones*, *Entradas, salidas y archivos*, *Secretos y criptografía*, *Dependencias y configuración*). `performance-review` **no procede**: no hay presupuesto de rendimiento ni regresión observada en el encargo de CA-09.
- **P4 = 0** en este reporte y en todas las evidencias: la ruta exacta del proyecto permanece solo en memoria; se usa `<PROJECT_ROOT>`. Sin `%TEMP%`, sin Git de escritura, sin secretos ni credenciales reales.
- **Alcance:** superficie CA-09 definida en `P-03` y en el prompt de auditoría. No se emite `PASSED`/`NO-PASSED` (competencia del Tester). No se implementó corrección alguna.

## 0. Fuentes y método

Leídas en entrada obligatoria: `AGENTS.md`, `STATE.md`, `.agents/roles/auditor.md`, `docs/sdd/packages/P-03-search-evals-llm.md`, `docs/sdd/spec.md` (RF-07/RF-08), `ADR-003`, `ADR-002` (addenda OCR y embeddings), `F03-T04-task.md`, `F03-T04-developer.md`, `.agents/skills/security-audit/SKILL.md` + `references/security-lenses.md` y `.agents/skills/performance-review/SKILL.md`.

Inspeccionados: `backend/app/adapters/llm/**` (8 módulos), `backend/app/modules/search/{query_service,query_routes,app_factory}.py`, `backend/app/ports/__init__.py`, `backend/app/domain/citations.py`, `tests/unit/search/test_llm_adapters.py`, `tests/integration/search/{test_query_llm_api,conftest}.py`, `frontend/src/features/query/QueryPanel.tsx` (solo lectura, fuera de alcance), `.env.example`, `backend/uv.lock`, `tools/scripts/check-hygiene.py` y la cache del modelo de embeddings.

Ejecutado en esta sesión: `uv audit --project backend`; `uv run --project backend python tools/scripts/check-hygiene.py` (5 veces: tras cada escritura de evidencia); `git diff --exit-code HEAD` y `git diff --exit-code 01fe9a9 HEAD` sobre los 4 contratos congelados; `git status --short` y `git log -n 6 --oneline` (solo lectura); 26 pruebas LLM focalizadas; un `collect-only`; un escenario de *prompt injection* 100 % en memoria con `httpx.MockTransport` (sin LLM real, sin archivos temporales).

Evidencias: `reports/implementation/F03/evidence/F03-T04-auditor-{llm-isolation,dependencies-model,hygiene-git,privacy-grounding}.txt`.

## 1. Hallazgos

### AUD-F03T04-01 — Riesgo residual de *prompt injection* en fragmentos recuperados (LOW)

- **Activo:** integridad del texto de la respuesta asistida (`answer`) y, en menor medida, la confianza del usuario en las citas.
- **Escenario:** un usuario autenticado (incluido `user`) sube un documento cuyo texto contiene instrucciones hostiles dirigidas al modelo; otro usuario consulta con `mode=llm_assisted` y `external_llm_consent=true`; el fragmento hostil es recuperado y el proveedor obedece la instrucción, produciendo texto engañoso.
- **Evidencia:** **REPRODUCED** para la ausencia de defensa de prompt y **CORROBORATED** para los controles presentes. Reproducción segura (solo en memoria, `MockTransport`, sin proveedor real): `PAYLOAD_HAS_HOSTILE_TEXT=True`, `ROLES=['user']`, `ANSWER_UNFILTERED=respuesta influenciada por el fragmento`, `CITATIONS_ACCEPTED=1` (evidencia `llm-isolation` [5]). Código: `build_user_prompt()` (`base.py:39-47`) delimita con `[fragmento N]` y advierte que no se envía archivo completo, pero **no hay mensaje `system`** que instruya a tratar los fragmentos como datos no confiables; los tres proveedores envían un único rol `user`. `query_service.py:342` devuelve `answer=response.text` sin validación semántica.
- **Reproducción segura:** `uv run python -c "..."` con `RetrievedPassage` sintético y `httpx.MockTransport`; ninguna red, ningún dato privado, ningún archivo en disco.
- **Impacto:** acotado. El modelo **no tiene herramientas, *function calling* ni acceso a datos fuera del prompt**; el único material que podría "exfiltrar" son los propios fragmentos de la consulta, que el usuario autenticado ya puede ver. No hay ejecución de contenido (`SafeHighlight`/React escapado en F04, sin `eval`). El vector real se reduce a texto engañoso en la respuesta; las **citas sí se validan** y no se pueden forjar contra documentos ajenos.
- **Probabilidad:** baja-media (requiere documento adversario + consulta asistida consentida).
- **Confianza:** alta en el análisis de código y en la reproducción con mock; media en el comportamiento de un proveedor real (no probado: `G-5` no autorizado).
- **Cobertura:** `SUFFICIENT` para controles estáticos y de transporte; `LIMITADA` para comportamiento real del LLM. Controles comprobados: delimitación `[fragmento N]`, validación de citas devueltas y ausencia de ejecución de contenido. No se impone el mensaje `system` como requisito: es una decisión de diseño, no un incumplimiento de CA-09.
- **Resultado esperado:** mantener el comportamiento actual es aceptable para `G-5`/F03; si se decide reforzar, añadir una instrucción de sistema que declare los fragmentos como datos no confiables y reconsiderar el filtrado de la respuesta textual en una iteración futura.
- **Severidad:** `LOW` · **RECOMENDACIÓN: DEFER** (no bloquea CA-09 ni el cierre de F03). **No se declara `RIESGO ACEPTADO`**; no se invoca `G-10`.

### AUD-F03T04-02 — Aislamiento LLM y `G-5`: cero llamadas reales (INFO, control verificado)

- **Activo:** tráfico HTTP hacia Gemini/OpenAI/DeepSeek.
- **Escenario:** ejecución de la suite `CA-08` y de la integración HTTP del modo asistido.
- **Evidencia:** **REPRODUCED** (`26 passed`, `26 tests collected` = 18 + 8). Un único `httpx.Client` en `backend/app/adapters/llm/base.py:166`, siempre con `transport` inyectado. `factory.py:36-37` devuelve `DisabledLlmAdapter` cuando `enabled=False` o el proveedor es desconocido; `disabled.py` nunca abre conexión. `app.state.llm_transport` se fija en el fixture con `httpx.MockTransport` (`conftest.py:161-175`).
- **Reproducción segura:** ver evidencia `llm-isolation` [1]-[4]. Sin sockets reales.
- **Impacto:** ningún coste ni llamada pagada en F03; `G-5` permanece sin autorizar y sin ejecución.
- **Probabilidad:** n/a (control activo) · **Confianza:** alta · **Cobertura:** `SUFFICIENT`.
- **Resultado esperado:** conservar la inyección obligatoria de transporte en factories y fixtures; no sustituirla por clientes HTTP por defecto en pruebas.
- **Severidad:** `INFO` · **RECOMENDACIÓN: DEFER** (solo seguimiento; no requiere acción).

### AUD-F03T04-03 — Minimización del payload enviado al proveedor (INFO, control verificado)

- **Activo:** fragmentos de documentos potencialmente sensibles.
- **Escenario:** construcción de `build_context`/`build_user_prompt` y de los tres payloads nativos.
- **Evidencia:** **CORROBORATED** en código y **REPRODUCED** por inspección de `httpx.Request.content` en los mocks (`test_gemini/openai/deepseek_sends_only_retrieved_passages`, `test_llm_assisted_sends_only_retrieved_passages`). `RetrievedPassage` contiene solo `(document_id, page_number, text)`: sin título, sin ruta de archivo y sin contenido completo. Los marcadores de archivo completo y de documento ajeno están ausentes del cuerpo capturado.
- **Reproducción segura:** ver evidencia `privacy-grounding` [1].
- **Impacto:** se cumple ADR-003/RF-07: solo viajan los fragmentos recuperados de la consulta actual (más la pregunta del usuario, necesaria y cubierta por el consentimiento).
- **Probabilidad:** n/a · **Confianza:** alta · **Cobertura:** `SUFFICIENT` para payload; `LIMITADA` para lo que el proveedor hace con él aguas abajo (fuera de alcance).
- **Resultado esperado:** no ampliar `RetrievedPassage` con metadatos de documento innecesarios.
- **Severidad:** `INFO` · **RECOMENDACIÓN: DEFER**.

### AUD-F03T04-04 — Consentimiento explícito y bloqueo `LLM_DISABLED`/`EXTERNAL_CONSENT_REQUIRED` (INFO, control verificado)

- **Activo:** activación no consentida de envío externo.
- **Escenario:** `mode=llm_assisted` con LLM apagado o sin `external_llm_consent=true`.
- **Evidencia:** **REPRODUCED**. `query_service.py:304-310` bloquea antes de cualquier recuperación; `base.py:145-148` reaplica la guarda; HTTP 422 con `{"code": ...}` (`query_routes.py:56-57`). Pruebas parametrizadas para los tres proveedores con `captured == []`, más los dos casos de integración. La UI de F04 (fuera de alcance) muestra aviso, exige confirmación y ofrece «Volver a modo local» (`QueryPanel.tsx:31-73`).
- **Reproducción segura:** ver evidencia `privacy-grounding` [2].
- **Impacto:** sin consentimiento no se abre ninguna petición; el fallback/local permanece disponible.
- **Probabilidad:** n/a · **Confianza:** alta · **Cobertura:** `SUFFICIENT`.
- **Resultado esperado:** mantener el doble control (servicio + adaptador) y el código de error estable.
- **Severidad:** `INFO` · **RECOMENDACIÓN: DEFER`.

### AUD-F03T04-05 — Grounding de citas del proveedor y modo local intacto (INFO, control verificado)

- **Activo:** veracidad de las citas devueltas al usuario.
- **Escenario:** el proveedor devuelve citas huérfanas, de otro documento, con snippet manipulado o índice fuera de rango; y consulta en modo local con LLM habilitado.
- **Evidencia:** **REPRODUCED** + **CORROBORATED**. `validate_provider_citations()` (`base.py:69-116`) reutiliza explícitamente `validate_grounding` (`base.py:103`) contra una verdad formada **solo** por los fragmentos enviados (`_authoritative_from_passages`, líneas 50-66). `run_query()` aplica una segunda capa contra la BD real (`query_service.py:323-346`). `validate_grounding` (`citations.py:119-158`) compara documento, página, chunk, rango de caracteres y snippet exacto. Pruebas: índice 99/-1, `document_id=doc-c`, snippet inventado y cita huérfana vía HTTP → `citations == ()`/`[]`. Modo local: `mode_used=local_extractive`, `provider=None`, con citas y sin invocar al adaptador.
- **Reproducción segura:** ver evidencia `privacy-grounding` [3]-[4].
- **Impacto:** no se pueden devolver citas forjadas; no hay regresión del modo determinista local.
- **Probabilidad:** n/a · **Confianza:** alta · **Cobertura:** `SUFFICIENT`.
- **Resultado esperado:** preservar la doble validación.
- **Severidad:** `INFO` · **RECOMENDACIÓN: DEFER`.

### AUD-F03T04-06 — Dependencias y modelo de embeddings (INFO, control verificado)

- **Activo:** cadena de dependencias backend y procedencia del modelo de búsqueda semántica.
- **Escenario:** reejecución de la auditoría de dependencias y comprobación del modelo provisionado.
- **Evidencia:** **REPRODUCED** (`uv audit --project backend`: 73 resueltos, **0 vulnerabilidades y 0 estados adversos en 72 paquetes**, EXIT=0; aviso experimental de `uv`, no un hallazgo). **CORROBORATED**: `uv.lock` sin `torch`/`torchvision`/`torchaudio`/`nvidia-*`/`cupy`/`pycuda`/`tensorrt`; `model_optimized.onnx` de **235.052.644 bytes** y snapshot `faf4aa42…` en la caché; ADR-002 documenta `apache-2.0`, 384 dimensiones y ~224 MiB para el ONNX.
- **Reproducción segura:** ver evidencia `dependencies-model` [1]-[5].
- **Impacto:** no hay `CRITICAL`/`HIGH` que exija dictamen contextual; no se ha etiquetado nada como «informativo» para eludir revisión. Sin PyTorch/CUDA, coherente con hardware objetivo CPU.
- **Probabilidad:** n/a · **Confianza:** alta en lockfile/disco; media en la declaración de licencia (no se verificó el texto aguas arriba).
- **Cobertura:** `SUFFICIENT` para ausencia de vulnerabilidades conocidas y artefactos en disco; `LIMITADA` para procedencia remota del texto de licencia.
- **Resultado esperado:** conservar el modelo único y documentar cualquier cambio de snapshot/licencia en ADR-002.
- **Severidad:** `INFO` · **RECOMENDACIÓN: DEFER`.

### AUD-F03T04-07 — Secretos, higiene P4 y contratos congelados (INFO, control verificado)

- **Activo:** exposición de credenciales y rutas del host; integridad de contratos F01.
- **Escenario:** ejecución del escáner de higiene y comparación Git de los archivos congelados.
- **Evidencia:** **REPRODUCED**. `check-hygiene.py` = **0 findings (P4=0)** tras cada escritura de evidencia y al cierre. `.env.example` declara `LLM_ENABLED=false`/`LLM_PROVIDER=disabled` sin claves; las credenciales se leen de `DOCLENZ_*_CREDENTIAL` en el entorno local y nunca se imprimen. Los marcadores sintéticos de los tests (`SENTINEL-*`, `UPSTREAM-*`, `test-key`) son fixtures, **no credenciales reales**, y se verificó su ausencia en errores/respuestas. `git diff --exit-code HEAD` y `git diff --exit-code 01fe9a9 HEAD` sobre `backend/app/main.py`, `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json` y `frontend/src/shared/api/schema.ts` → **EXIT=0** en ambos; `git status --short` no los lista.
- **Cobertura Git declarada:** el escáner cubre **árbol de trabajo + índice Git** (`git ls-files --cached`); **no cubre refs ni historial**. Los 4 contratos se verificaron además contra `HEAD` y contra el commit de congelación `01fe9a9`. **Cobertura no ejecutada:** escaneo de blobs en refs/historial completos.
- **Impacto:** 0 rutas absolutas del host, 0 secretos en reportes/evidencias, contratos intactos.
- **Probabilidad:** n/a · **Confianza:** alta · **Cobertura:** `SUFFICIENT` para el alcance declarado.
- **Resultado esperado:** repetir higiene tras cada evidencia hasta el cierre de F03 (CA-10).
- **Severidad:** `INFO` · **RECOMENDACIÓN: DEFER`.

## 2. Registro fuera de alcance (sin profundizar)

- `backend/app/adapters/ocr/model_assets.py` usa `urlopen` para provisioning de modelos OCR desde URLs (introducido en F02). No es un adaptador LLM y no participa en F03-T04; se registra para trazabilidad, sin evaluarlo en esta auditoría.
- El factory permite un transporte HTTP real cuando se inyecta `None` y el proveedor está activo. Es el diseño previsto para el uso futuro de la funcionalidad sujeta a `G-5`; en F03 todas las ejecuciones de prueba inyectan `MockTransport` y no se efectuó llamada real. No constituye desviación de CA-09.

## 3. Conclusión

**`READY_WITH_CONCERNS`** — sin hallazgos bloqueantes para CA-09 y sin `RIESGO ACEPTADO` (no se invocó `G-10`). Los siete puntos verificados muestran controles activos y demostrados en ejecución: aislamiento `G-5`, minimización del payload, consentimiento, grounding de citas, modo local intacto, dependencias sin `CRITICAL`/`HIGH`, licencia/tamaño del modelo documentados y higiene P4 = 0 con contratos congelados intactos.

El único concern es **AUD-F03T04-01 (LOW / DEFER)**: ausencia de una instrucción de sistema que trate los fragmentos como datos no confiables y devolución de la respuesta textual sin filtrado semántico. No impone corrección ni bloquea el cierre; si Architect/Lino deciden reforzarlo, debe derivarse al Developer como mejora (no la ejecuta este Auditor). La cobertura es `LIMITADA` únicamente en el comportamiento real de un proveedor (G-5 no autorizado) y en la verificación remota del texto de licencia.

**Estado de checks reejecutados por el Auditor:** `uv audit --project backend` → 0 vulnerabilidades/0 estados adversos (72 paquetes auditados); `check-hygiene.py` → 0 findings (P4=0) en 5 ejecuciones; 26/26 pruebas LLM focalizadas en verde; contratos congelados sin diff en `HEAD` ni desde `01fe9a9`.

**No bloqueante real para el Developer.** No se cerró ninguna tarea ni se emitió dictamen de Tester.
