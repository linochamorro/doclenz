# F00-T04 — Contrato de tarea

**Estado:** `IN_PROGRESS`  
**Fecha:** `2026-11-21`  
**Propietario:** `Developer`  
**Riesgo:** `1`  
**Criterios:** `CA-08`, `CA-09` del paquete P-00.

## Alcance

1. Documentar requisitos de entorno/hardware y comandos exactos de desarrollo, incluyendo backend, health HTTP real, frontend, checks y teardown.
2. Ejecutar smoke real de `/api/v1/health` y frontend dev/build con comandos del runbook; guardar evidencias normalizadas bajo `reports/implementation/F00/evidence/`.
3. Confirmar suite y checks base en verde; registrar procesos/puertos propios y teardown completo sin `%TEMP%`.
4. Tester independiente verifica CA-08/09; Architect cierra higiene P4=0 y actualiza estado/documentos.

## Límites

Sin Docker, servicios externos, llamadas LLM reales, Git remoto/push ni uso/escritura de `%TEMP%`. No implementar lógica de producto F01–F04. No leer ni exponer `.env`.

## Secuencia

Developer captura comandos y evidencias reproducibles; Tester ejecuta smoke/verificaciones independientemente; Architect revisa P4, teardown y cierra la tarea solo con CA-08/09 PASSED.
