---
name: root-cause-diagnosis
description: Diagnostica defectos no triviales, intermitentes o repetidos mediante reproducción mínima e hipótesis falsificables antes de corregirlos.
---

# Diagnóstico de causa raíz

**Estado:** catálogo global reutilizable · adaptación documental 2026-11-07.

Usar desde `.agents/skills/` del proyecto final. Resolver alcance, fuentes y autoridad desde su AGENTS.md y encargo; no depender de rutas del laboratorio. SDD + TDD siguen vigentes salvo excepción expresa de Lino. La skill no concede permisos de ejecución ni aprueba su propio trabajo.

## Cuándo usarla

Úsala cuando un defecto no tenga causa evidente, haya reaparecido, afecte varios callers o haya consumido un loop sin explicación suficiente. Developer la usa antes de corregir; Auditor puede usarla para investigar sin implementar.

No la cargues para errores triviales cuya causa ya esté demostrada.

## Procedimiento

1. Define el comportamiento observado, el esperado y la evidencia disponible.
2. Construye la reproducción más pequeña que conserve el fallo.
3. Confirma una reproducción fiable y, para la corrección de comportamiento, una prueba de regresión en RED antes de implementar. En investigación, registra el procedimiento y cualquier excepción metodológica expresa aplicable.
4. Formula varias hipótesis falsificables, ordenadas por probabilidad e impacto.
5. Cambia o instrumenta una sola variable por experimento.
6. Registra qué evidencia confirma o rechaza cada hipótesis.
7. Detente después de tres hipótesis fallidas y devuelve `NEEDS_CONTEXT`; no encadenes parches especulativos.
8. Cuando la causa quede demostrada, identifica todos los callers o superficies afectados.
9. Developer implementa la corrección mínima completa y añade una regresión; Auditor solo recomienda el resultado esperado.
10. Retira instrumentación, flags y artefactos temporales que no deban conservarse.

## Evidencia de salida

Reporta de forma concisa:

```markdown
Observed behavior:
Minimal reproduction:
Hypotheses tested:
Evidence and rejected alternatives:
Root cause:
Affected surfaces:
Correction or recommendation:
Regression proof:
Remaining uncertainty:
```

No presentes correlación como causalidad ni declares causa raíz si una hipótesis alternativa importante sigue sin discriminarse.

## Continuidad del conocimiento

Integrar en el reporte local de la tarea los problemas relevantes, causa comprobada o hipótesis, solución aplicada o recomendada, verificación, regresión y límites. Si solo se investigó, no afirmar que se corrigió. Proponer el aprendizaje local/global a Architect; CTO y Lino deciden su adopción. No abrir otra memoria ni editar la de Bluemind desde el proyecto.
