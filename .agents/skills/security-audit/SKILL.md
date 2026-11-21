---
name: security-audit
description: Audita seguridad según la superficie y el riesgo reales; es obligatoria para autenticación, autorización, pagos, secretos, datos sensibles, permisos y APIs críticas.
---

# Auditoría de seguridad

**Estado:** catálogo global reutilizable · adaptación documental 2026-11-07.

Usar desde `.agents/skills/` del proyecto final. Resolver alcance, fuentes y autoridad desde su AGENTS.md y encargo; no depender de rutas del laboratorio. SDD + TDD siguen vigentes salvo excepción expresa de Lino. La skill no concede permisos de ejecución ni aprueba su propio trabajo.

## Uso

Auditor la usa en revisiones de riesgo nivel 2 y obligatoriamente en nivel 3. Tester puede cargarla solo para verificar los controles asignados en el task packet. No convierte a Tester en Auditor ni autoriza pruebas ofensivas fuera del alcance.

Antes de revisar, confirma activos, actores, fronteras de confianza, datos, entorno y autorización. Lee [references/security-lenses.md](references/security-lenses.md) y selecciona únicamente las lentes que correspondan a la superficie real.

## Procedimiento

1. Define el activo protegido y el impacto de su compromiso.
2. Mapea entradas, salidas, identidades, privilegios, secretos y dependencias relevantes.
3. Identifica amenazas plausibles contra esa arquitectura; no copies un checklist completo sin filtro.
4. Verifica controles en código, configuración y ejecución cuando sea seguro.
5. Distingue control presente, control demostrado y control no verificado.
6. Deduplica síntomas que compartan causa raíz.
7. Registra hallazgos fuera del alcance sin profundizar.
8. En la revisión final, reproduce el riesgo original y comprueba que la corrección no abrió una ruta equivalente.

## Límites

- No uses producción, datos reales, credenciales ni explotación activa sin autorización específica.
- No imprimas secretos ni datos sensibles en evidencia.
- Usa la taxonomía aprobada del proyecto; si falta, utiliza la escala de respaldo en [references/security-lenses.md](references/security-lenses.md#severidad-y-evidencia). No depender de un protocolo externo al proyecto ni inventar umbrales numéricos.
- No implementes la corrección.
- Un control inspeccionado estáticamente no cuenta como verificado en ejecución.

## Salida

Por hallazgo incluye activo, escenario, evidencia, reproducción segura, impacto, probabilidad, confianza, cobertura y resultado esperado. Declara también controles comprobados y cobertura no ejecutada.

## Continuidad del conocimiento

Integrar en el reporte local de la tarea los problemas relevantes, causa comprobada o hipótesis, solución aplicada o recomendada, verificación, regresión y límites. Si solo se investigó, no afirmar que se corrigió. Proponer el aprendizaje local/global a Architect; CTO y Lino deciden su adopción. No abrir otra memoria ni editar la de Bluemind desde el proyecto.
