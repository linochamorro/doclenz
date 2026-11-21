# F01-T04 — Contrato de tarea: puertos y contratos congelados v1

**Estado:** `IN_PROGRESS — Auditor PRE READY_WITH_CONCERNS; Developer autorizado`  
**Fecha:** `2026-11-21`  
**Propietario:** `Developer`  
**Riesgo:** `3`  
**Criterios:** `CA-07`, `CA-08`, `CA-09` de `P-01-core-contracts.md`.

## Estado de entrada

- F01-T01, F01-T02 y F01-T03: `PASSED` por Tester; commits locales en `main` hasta `e04e2ec feat: add local authentication and RBAC`.
- F01-T03 Auditor PRE/POST `READY_WITH_CONCERNS`; concern no aceptado: añadir rate limiting antes de habilitar exposición no-loopback. El binding sigue `127.0.0.1`.
- Árbol limpio al abrir T04, rama `main`, sin remoto, check-hygiene `0`/P4=`0`.
- Antes de implementar, Auditor debe revisar diseño/procedimiento de generación, hash y deriva para los contratos congelados.

## Alcance de CA-07

1. Definir en `backend/app/ports/` interfaces Python tipadas para `DocumentRepositoryPort`, `HybridSearchPort`, `OcrPort`, `EmbeddingPort`, `StoragePort` y `LlmProviderPort`, sin implementación de OCR/embeddings/LLM ni dependencias pesadas.
2. Exportar el OpenAPI real de FastAPI a `docs/architecture/openapi-v1.json`, incluyendo rutas implementadas en T01–T03 y contratos v1.
3. Generar determinísticamente `frontend/src/shared/api/schema.ts` desde el OpenAPI con herramienta liviana/autorizada (preferentemente `tools/scripts/export-contracts.py` y sin instalar dependencias adicionales si no hacen falta).
4. Crear `docs/architecture/contracts-manifest.json` con SHA-256 de los artefactos canónicos y procedimiento reproducible.
5. Actualizar dentro del ámbito autorizado `docs/architecture/04-api-and-component-contract.md` para distinguir la superficie implementada/exportada en F01 de las rutas planificadas para F02/F03 y reflejar `DELETE /api/v1/users/{id}` ya implementado.

## Alcance de CA-08

- Implementar guardia positiva de contrato en `tests/unit/test_contract_guard.py` con `≥3` pruebas: artefactos sincronizados pasan; drift del OpenAPI falla; drift del esquema TS falla; cálculo del hash corresponde al contenido exacto en disco.
- Capturar RED funcional antes de corregir/exportar; preservar salidas y explicar los falsos positivos/diagnósticos sin borrar evidencia.
- Confirmar `mypy --strict` para puertos y typecheck/lint/build frontend sin cambios funcionales de UI.

## Alcance de CA-09

- Auditoría PRE/POST (riesgo 3) de superficies de contrato, secretos, integridad de hashes, generación determinista, dependencias y deriva; repetir `uv audit --project backend --locked` y `pnpm --dir frontend audit --prod`.
- Tester independiente verifica guardia ≥3 pruebas, artefactos reproducibles y suite/checks; Architect cierra sólo con P4=0, check-hygiene 0 y sin secretos/rutas absolutas.

## Límites

No implementar módulos F02/F03/F04, OCR/embeddings, APIs LLM, Docker, PostgreSQL local, Git remoto/push ni `%TEMP%`. No modificar SDD/ADRs/gates. Contratos de datos/API no deben divergir del SDD aprobado; toda decisión táctica de export/typegen queda documentada en el reporte. Mantener rate limiting como concern T03; no ampliar el binding fuera de loopback.

## Evidencia requerida para cierre

- Reporte Developer con RED/GREEN/REFACTOR, exportación reproducible, checks y auditorías.
- Auditor PRE y POST en `reports/audits/F01/F01-T04-auditor.md` sin hallazgos bloqueantes.
- Tester independiente PASSED CA-07/08/09 con evidencia de guardia de hash positiva y negativa.
- Reporte Architect, actualización de `docs/sdd/tasks.md`/`STATE.md`, higiene 0/P4=0 y commit local sólo tras reportes completos.

## Addendum de Auditor PRE — 2026-11-21

Auditoría PRE `READY_WITH_CONCERNS`; Developer está autorizado. Controles a cerrar: OpenAPI debe exportar solamente operaciones reales de FastAPI (sin inventar rutas futuras) y el doc de arquitectura debe separar rutas F01 exportadas de fases planificadas e incluir DELETE de users; SHA-256 se calcula de bytes exactos y guardia negativa detecta drift independiente en OpenAPI y TypeScript; los seis puertos deben ser Protocols neutrales al framework/adapter, sin `Any`, con `mypy --strict`; generación liviana/determinista sin dependencia innecesaria; auditorías actuales se repiten después de artefactos/lockfiles. La limitación de rate-limit T03 sigue LOW/DEFER bajo loopback, sin aceptación formal.
