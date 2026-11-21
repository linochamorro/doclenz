# Lentes de seguridad

Lee solo las secciones aplicables.

## Identidad y sesión

- autenticación, recuperación y expiración;
- fijación, robo o reutilización de sesión;
- protección de credenciales;
- limitación y registro de intentos cuando el riesgo lo justifique.

## Autorización y aislamiento

- autorización en servidor para cada recurso y acción;
- IDOR/BOLA;
- separación de tenants, organizaciones o sedes;
- privilegio mínimo y denegación por defecto;
- acciones administrativas y elevación de privilegios.

## Entradas, salidas y archivos

- validación en la frontera confiable;
- inyección y ejecución indirecta;
- serialización y parseo;
- contenido activo y render inseguro;
- tipo real, tamaño, nombre y almacenamiento de archivos.

## Secretos y criptografía

- ausencia de secretos hardcodeados o expuestos;
- almacenamiento, rotación y permisos;
- algoritmos y parámetros apropiados;
- transporte y datos en reposo según el riesgo;
- redacción segura de logs y errores.

## Datos sensibles y privacidad

- minimización, propósito y retención;
- acceso, exportación y eliminación;
- exposición en logs, caches, URLs o analytics;
- aislamiento de backups y ambientes.

## APIs e integraciones

- autenticación del caller;
- validación de payloads y respuestas;
- replay, idempotencia y webhooks;
- timeouts, retries y fallos parciales;
- confianza en servicios y callbacks externos.

## Pagos y operaciones críticas

- integridad de montos y moneda;
- autorización de transiciones;
- idempotencia y doble ejecución;
- conciliación y trazabilidad;
- separación entre estado declarado y confirmado.

## Dependencias y configuración

- procedencia y versión fijada;
- vulnerabilidades relevantes y explotabilidad;
- permisos de runtime;
- defaults inseguros, debug y errores detallados;
- headers y políticas aplicables.

## Migraciones y destrucción

- backups y restauración probada;
- permisos y doble confirmación;
- pérdida, mezcla o exposición de datos;
- rollback y compatibilidad entre versiones;
- auditoría de quién, cuándo y por qué.

## Severidad y evidencia

Si el proyecto tiene taxonomía aprobada, usarla. Como respaldo: CRITICAL para compromiso/daño extremo, amplio o inmediato; HIGH para impacto grave sobre activos, funciones críticas o datos; MEDIUM para impacto material acotado o condicionado; LOW para impacto menor; INFO para observaciones sin incumplimiento demostrado. Justificar impacto, probabilidad y condiciones. Separar severidad de prioridad, confianza y bloqueo.

Identificar evidencia como REPRODUCED (ejecutada y observada), CORROBORATED (artefactos consistentes) o INDICATIVE (indicio pendiente). Un indicio no confirma un fallo. No aceptar riesgos por el usuario ni convertir un control inspeccionado en control probado en ejecución.
