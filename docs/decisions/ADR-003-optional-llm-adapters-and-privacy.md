# ADR-003: Adaptadores LLM opcionales (`Gemini`, `OpenAI`, `DeepSeek`) con privacidad estricta

**Fecha:** 2026-11-21  
**Estado:** `APROBADO POR LINO (G-1 — 2026-11-21)` — llamadas reales sujetas a `G-5`

## Contexto

DocLenz debe operar íntegramente en local sin costes ni dependencia de APIs. Al mismo tiempo, debe permitir que usuarios con claves propias conecten opcionalmente proveedores LLM (Gemini, OpenAI o DeepSeek) para respuestas asistidas con citas, protegiendo documentos potencialmente sensibles (financieros, legales, personales o de salud).

## Decisión

1. **Aislamiento tras `LlmProviderPort`:** implementar adaptadores ligeros con `httpx` para `gemini`, `openai` y `deepseek`, más `disabled` como implementación activa por defecto (`LLM_ENABLED=false`).
2. **Desactivado por defecto y reversible al instante:** si no hay clave configurada o el `admin` desactiva el proveedor, el endpoint `/api/v1/query` responde con síntesis extractiva local determinista y citas verificables.
3. **Política de minimización de datos y consentimiento:**
   - Solo se envían al proveedor los **fragmentos recuperados** estrictamente necesarios para la consulta actual (nunca el archivo original completo ni documentos ajenos a la búsqueda).
   - El backend exige confirmación explícita (`external_llm_consent: true`) cuando se invoca el modo asistido, y la UI muestra un aviso claro de envío externo con botón inmediato para volver a modo local.
   - Las claves viven exclusivamente en `.env` local (jamás en repositorio, BD sin protección, reportes ni logs).
4. **Pruebas sin coste:** las suites unitarias, de integración y E2E usan adaptadores deterministas y pruebas de contrato HTTP sin efectuar llamadas pagas reales salvo autorización explícita `G-5`.

## Consecuencias

- **Positivas:** cero coste por defecto, total independencia de proveedor, privacidad verificable y cumplimiento estricto de `G-3` y `G-5`.
- **Compromisos:** mantener validación estricta de citas devueltas por el LLM para rechazar o marcar cualquier referencia que no exista en los fragmentos recuperados.
