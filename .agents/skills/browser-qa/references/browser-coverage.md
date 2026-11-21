# Cobertura de navegador

Selecciona según el task packet; no ejecutes una matriz universal por defecto.

## Viewports y adaptación

- móvil estrecho y amplio;
- tablet cuando cambie la composición;
- escritorio base y amplio;
- zoom y reflow;
- orientación cuando sea relevante;
- overflow horizontal y contenido recortado.

## Estados

- loading y skeleton;
- empty y primera ejecución;
- error, retry y offline si aplica;
- success y confirmación;
- disabled, permisos y sesión vencida;
- texto largo, datos grandes y valores ausentes;
- i18n, RTL o CJK cuando estén en alcance.

## Accesibilidad

- recorrido completo por teclado;
- orden y visibilidad del foco;
- activación con controles esperados;
- headings, landmarks, labels y nombres accesibles;
- contraste y significado no dependiente solo del color;
- targets táctiles;
- reduced motion y alto contraste cuando aplique;
- lectura con tecnología asistiva cuando sea requerida.

## Integridad técnica

- consola sin errores relevantes;
- solicitudes fallidas;
- hydration o render mismatch;
- assets ausentes;
- layout shifts y bloqueos visibles;
- comportamiento después de refresh, back y navegación directa.

## Evidencia

Asocia cada captura, log o grabación con flujo, viewport, navegador y paso. Distingue fallo reproducible, observación heurística, limitación de herramienta y falso positivo confirmado.
