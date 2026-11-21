# Auditoría técnica visual

## Cobertura

Selecciona según el alcance:

- accesibilidad;
- responsive y overflow;
- theming y tokens;
- integridad de implementación;
- rendimiento visual;
- consola y recursos;
- fidelidad a la fuente visual aprobada indicada por el proyecto.

## Procedimiento

1. Revisa primero la interfaz y el contrato aprobado.
2. Ejecuta el detector si el engine está disponible.
3. Verifica manualmente cada finding material y descarta falsos positivos.
4. Complementa con teclado, foco, estados y viewports que el detector no cubra.
5. Deduplica repeticiones del mismo componente o causa.
6. Separa bloqueos verificables de advertencias estéticas.

No uses una puntuación agregada como sustituto de los criterios de aceptación. Reporta evidencia, impacto y cobertura no ejecutada.
