---
name: ui-ux-pro-max
description: Consulta un catálogo UI/UX offline para generar candidatos de estilo, color, tipografía, UX, accesibilidad, iconos, charts, motion y stacks durante discovery visual.
license: MIT
---

# UI UX Pro Max

**Estado:** catálogo global reutilizable · adaptación documental 2026-11-07.

Usar desde `.agents/skills/` del proyecto final. Resolver alcance, fuentes y autoridad desde su AGENTS.md y encargo; no depender de rutas del laboratorio. SDD + TDD siguen vigentes salvo excepción expresa de Lino. La skill no concede permisos de ejecución ni aprueba su propio trabajo.

## Propósito

Designer usa esta biblioteca para investigar y justificar candidatos visuales. No la uses como autoridad, generador de una única respuesta ni sustituto de la aprobación del usuario.

Antes de consultar, lee [references/query-contract.md](references/query-contract.md). El catálogo funciona offline con Python y sus datos no deben cargarse completos en contexto.

## Consulta

Desde la carpeta de la skill:

```powershell
python scripts/search.py "product audience primary-task" --design-system -p "Project"
python scripts/search.py "focused controlled terms" --domain color
python scripts/search.py "focused controlled terms" --domain typography
python scripts/search.py "focused controlled terms" --domain ux
python scripts/search.py "focused controlled terms" --stack nextjs
```

Ajusta el stack y los dominios al proyecto real. Si `python` no está disponible, declara la limitación; no instales herramientas por cuenta propia.

## Uso del resultado

1. Comprueba que la categoría y el tipo de producto devueltos sean correctos.
2. Separa salida literal del catálogo, análisis propio y decisiones aprobadas.
3. Contrasta color, tipografía y accesibilidad; el catálogo puede contener contradicciones.
4. Formula dos o tres direcciones realmente distintas mediante layout, tipografía, paleta, densidad y motion, no solo cambios cosméticos.
5. Materializa las direcciones en la ubicación de preview acordada para la plataforma del proyecto.
6. Espera la elección del usuario antes de consolidar la fuente visual aprobada indicada por el proyecto o implementar páginas reales.

## Límites

- Normaliza consultas al inglés; conversa y reporta en español.
- No persistas `MASTER.md`, overrides por página ni otro design system paralelo.
- No uses APIs externas, MCPs, generación de logos o instalación de paquetes.
- No ejecutes comandos `@latest`.
- No presentes recomendaciones de stack sin verificar su vigencia y fuente.
- No conviertas una sugerencia estética en requisito.

## Evidencia

Registra consultas ejecutadas, categorías obtenidas, candidatos usados o rechazados, verificaciones propias y limitaciones. No copies catálogos completos en el reporte.

## Continuidad del conocimiento

Integrar en el reporte local de la tarea los problemas relevantes, causa comprobada o hipótesis, solución aplicada o recomendada, verificación, regresión y límites. Si solo se investigó, no afirmar que se corrigió. Proponer el aprendizaje local/global a Architect; CTO y Lino deciden su adopción. No abrir otra memoria ni editar la de Bluemind desde el proyecto.
