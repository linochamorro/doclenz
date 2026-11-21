---
name: impeccable
description: Audita, critica, endurece y refina interfaces existentes con evidencia visual y determinista sin reemplazar la fuente visual aprobada ni autorizar un rediseño.
license: Apache-2.0
---

# Impeccable adaptado

**Estado:** catálogo global reutilizable · adaptación documental 2026-11-07.

Usar desde `.agents/skills/` del proyecto final. Resolver alcance, fuentes y autoridad desde su AGENTS.md y encargo; no depender de rutas del laboratorio. SDD + TDD siguen vigentes salvo excepción expresa de Lino. La skill no concede permisos de ejecución ni aprueba su propio trabajo.

## Selección del modo

Carga solo la referencia necesaria:

- Auditoría técnica de accesibilidad, responsive, theming, rendimiento e integridad: [references/audit.md](references/audit.md).
- Crítica visual independiente en un gate relevante: [references/critique.md](references/critique.md).
- Estados extremos, contenido, permisos, red, i18n y accesibilidad: [references/harden.md](references/harden.md).
- Refinamiento autorizado sin rediseño: [references/polish.md](references/polish.md).

Todos los modos comparten el suelo de calidad de [references/craft-floor.md](references/craft-floor.md).

## Roles

- Designer usa `audit`, `harden` o `polish` como autoauditoría y corrección visual.
- Tester usa detector, `audit` y `harden` como evidencia adicional antes de su dictamen.
- Auditor usa `critique` y evidencia determinista en gates de mayor riesgo.

El detector no emite `PASSED` o `NO-PASSED`, no decide la dirección estética y no sustituye revisión humana.

## Detector opcional

Los launchers de `scripts/` nunca descargan binarios. Solo ejecutan un engine configurado mediante `IMPECCABLE_BIN` o instalado previamente en una ubicación versionada. Comprueba disponibilidad con:

```powershell
scripts\impeccable.cmd engine-probe
```

En sistemas POSIX:

```sh
scripts/impeccable engine-probe
```

Si no está disponible, declara `no disponible` y continúa con el procedimiento manual aplicable. No instales ni descargues el engine sin autorización explícita.

## Tratamiento de hallazgos

- Verifica cada finding en contexto.
- Deduplica por regla, evidencia y causa raíz.
- Separa infracción objetiva, juicio visual, falso positivo y excepción aprobada.
- Trata reglas de gusto como advertencias revisables.
- Una recomendación que altera la dirección aprobada requiere decisión del usuario.
- No adoptes carpetas `.impeccable/`, hooks, live mode ni agentes auxiliares.

## Evidencia

Registra modo, archivos o URL, viewports, comandos, versión del engine, findings únicos, falsos positivos, cobertura manual y limitaciones.

## Continuidad del conocimiento

Integrar en el reporte local de la tarea los problemas relevantes, causa comprobada o hipótesis, solución aplicada o recomendada, verificación, regresión y límites. Si solo se investigó, no afirmar que se corrigió. Proponer el aprendizaje local/global a Architect; CTO y Lino deciden su adopción. No abrir otra memoria ni editar la de Bluemind desde el proyecto.
