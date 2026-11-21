---
name: performance-review
description: Diseña y ejecuta revisiones de rendimiento reproducibles con línea base, escenario, presupuesto y comparación antes/después cuando el riesgo o el task packet lo exige.
---

# Revisión de rendimiento

**Estado:** catálogo global reutilizable · adaptación documental 2026-11-07.

Usar desde `.agents/skills/` del proyecto final. Resolver alcance, fuentes y autoridad desde su AGENTS.md y encargo; no depender de rutas del laboratorio. SDD + TDD siguen vigentes salvo excepción expresa de Lino. La skill no concede permisos de ejecución ni aprueba su propio trabajo.

## Uso

Actívala cuando exista un presupuesto aprobado, una regresión observada, un flujo crítico o una decisión arquitectónica sensible al rendimiento. No la uses para afirmar mejoras basadas únicamente en lectura de código.

Lee [references/measurement-protocol.md](references/measurement-protocol.md) para preparar la medición.

## Procedimiento

1. Define la pregunta y la métrica que puede responderla.
2. Recupera la línea base y el umbral desde la especificación; no los inventes.
3. Fija escenario, datos, entorno, calentamiento y número de muestras.
4. Ejecuta una medición inicial reproducible.
5. Aísla cuellos de botella con perfiles o instrumentación proporcional.
6. Tras la corrección, repite el mismo escenario.
7. Compara distribución y variabilidad, no solo el mejor resultado.
8. Declara efectos secundarios, límites y cobertura no medida.

## Evidencia

Distingue:

- inspección estática: riesgo potencial;
- perfil o benchmark local: medición del entorno descrito;
- prueba representativa: evidencia contra el escenario aprobado;
- datos de campo: comportamiento real bajo sus condiciones.

No extrapoles entre estas categorías sin justificarlo.

## Salida

Incluye escenario, entorno, datos, herramienta, línea base, resultado, umbral, variabilidad, comparación, conclusión y limitaciones. Si la medición no es estable, reporta `DONE_WITH_CONCERNS` o `NEEDS_CONTEXT` según su impacto.

## Continuidad del conocimiento

Integrar en el reporte local de la tarea los problemas relevantes, causa comprobada o hipótesis, solución aplicada o recomendada, verificación, regresión y límites. Si solo se investigó, no afirmar que se corrigió. Proponer el aprendizaje local/global a Architect; CTO y Lino deciden su adopción. No abrir otra memoria ni editar la de Bluemind desde el proyecto.
