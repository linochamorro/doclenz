---
name: browser-qa
description: Ejecuta QA de interfaz en navegador con viewports, estados, teclado, accesibilidad, consola y evidencia reproducible para Designer, Tester o Auditor.
---

# QA en navegador

**Estado:** catálogo global reutilizable · adaptación documental 2026-11-07.

Usar desde `.agents/skills/` del proyecto final. Resolver alcance, fuentes y autoridad desde su AGENTS.md y encargo; no depender de rutas del laboratorio. SDD + TDD siguen vigentes salvo excepción expresa de Lino. La skill no concede permisos de ejecución ni aprueba su propio trabajo.

## Uso

Designer la usa para auto-QA; Tester para verificación independiente; Auditor para gates visuales de mayor riesgo. No decide la dirección estética ni sustituye la fuente visual aprobada indicada por el proyecto.

Antes de ejecutar, confirma URL o comando de arranque, datos seguros, usuarios de prueba, viewports, navegadores y flujos autorizados. Lee [references/browser-coverage.md](references/browser-coverage.md) y selecciona solo la cobertura aplicable.

## Procedimiento

1. Comprueba que el entorno corresponde al alcance y no usa producción sin autorización.
2. Recorre el flujo principal y sus estados alternativos.
3. Ejecuta los viewports y navegadores requeridos.
4. Verifica teclado, foco, semántica, contraste y reduced motion.
5. Revisa consola, errores de red y recursos fallidos.
6. Prueba contenido extremo y estados vacíos, de carga y error cuando apliquen.
7. Captura evidencia identificable para cada hallazgo material.
8. Deduplica síntomas compartidos entre viewports y separa regresiones distintas.

## Límites

- Una screenshot no demuestra accesibilidad ni comportamiento completo.
- Un detector automático aporta evidencia, no el dictamen.
- No actualices snapshots para ocultar una regresión.
- No introduzcas datos reales ni acciones irreversibles.
- Declara toda cobertura omitida o no disponible.

## Salida

Reporta entorno, viewports, navegadores, flujos, estados, procedimientos, evidencia, consola, hallazgos y cobertura no ejecutada. Tester integra el resultado en `PASSED` o `NO-PASSED`; otros roles no emiten ese dictamen.

## Continuidad del conocimiento

Integrar en el reporte local de la tarea los problemas relevantes, causa comprobada o hipótesis, solución aplicada o recomendada, verificación, regresión y límites. Si solo se investigó, no afirmar que se corrigió. Proponer el aprendizaje local/global a Architect; CTO y Lino deciden su adopción. No abrir otra memoria ni editar la de Bluemind desde el proyecto.
