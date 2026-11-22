# F03-T04 — Adaptadores LLM opcionales y auditoría

- **Fase:** `F03` · **Depende de:** `F03-T03` · **Rol:** Developer + Auditor · **Riesgo:** 2
- **Criterios:** `CA-08` (≥12 pruebas), `CA-09` (Auditor), `CA-10` (DoD) · **Estado:** `PENDIENTE`
- **Fecha:** `2026-11-22` · **P4 = 0**, higiene continua, desglose aritmético

## 1. Objetivo
1. **Adaptadores `LlmProviderPort`** (puerto ya definido en `app.ports`) en `backend/app/adapters/llm/`: `DisabledLlmAdapter` (por defecto con `LLM_ENABLED=false`), `GeminiAdapter`, `OpenAiAdapter`, `DeepSeekAdapter` usando `httpx` con timeouts estrictos.
2. **Privacidad estricta**: envío **exclusivo** de los fragmentos recuperados de la consulta actual (nunca archivos completos ni documentos ajenos); bloquear si `LLM_ENABLED=false` o si `external_llm_consent !== true` en modo `llm_assisted` (respuesta clara `400/422` o fallback explícito a local); validar que cualquier cita devuelta por el proveedor pertenezca a los fragmentos recuperados.
3. **Pruebas de contrato HTTP con `httpx.MockTransport`**: 0 llamadas reales a Gemini/OpenAI/DeepSeek (`G-5` NO autorizado). Inspeccionar el payload enviado en el mock para demostrar que solo van los fragmentos. Cubrir errores HTTP y timeout.
4. **Auditoría** (`reports/audits/F03/F03-T04-auditor.md`): aislamiento de privacidad LLM, prompt injection en fragmentos, grounding de citas, licencia/procedencia del modelo de embeddings, `uv audit` sin CRITICAL/HIGH sin dictamen, P4=0, sin `RIESGO ACEPTADO` sin G-10.

## 2. Ámbito y límites
Escritura: `backend/app/adapters/llm/**`, `backend/app/modules/search/**` (integración del modo LLM en `/query`), `tests/unit/search/**`, `reports/implementation/F03/F03-T04-developer.md`, `reports/audits/F03/**` (Auditor). Prohibido: `frontend/**`, `backend/app/main.py`, contratos congelados, `STATE.md` hasta el cierre, Git push, `%TEMP%`, rutas absolutas, APIs reales, Docker.

## 3. TDD y verificación
RED→GREEN→REFACTOR con evidencia `F03-T04-*.txt`; desglose aritmético `CA-08 = N ≥ 12`. P4 en stack traces; higiene 0 tras cada evidencia. Checks: ruff, mypy --strict, pytest completo, uv audit. Auditor independiente sin bloqueantes; Tester independiente para CA-08/CA-10. Cierre de fase: `docs/sdd/tasks.md` y `STATE.md` actualizados, commits locales limpios y `reports/verification/F03-architect.md`.
