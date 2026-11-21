# F01-T02 — Contrato de tarea

**Estado final:** `PASSED — CA-03/CA-04; Auditoría previa y posterior completadas`  
**Fecha:** `2026-11-21`  
**Propietario:** `Developer`  
**Riesgo:** `3`  
**Criterios:** `CA-03`, `CA-04` de `P-01-core-contracts.md`.

## Estado de entrada

- Paso 0: Developer, Tester y Auditor invocables independientemente; contratos y skills obligatorias leídas desde la raíz correcta. Registro: `F01-T01-task.md`.
- F01-T01: `PASSED` por Tester. Commit inicial F00 `11564c7`; dominio T01 commit `0db00ad` en `main`; working tree limpio y check-hygiene 0/P4=0.
- Antes de tocar persistencia, Auditor debe revisar riesgos y plan en esta tarea (riesgo 3). Developer espera el dictamen previo.

## Alcance CA-03

1. Modelos SQLAlchemy 2.0 y migraciones Alembic del esquema aprobado en ADR-001 y `03-data-model-and-storage-contract.md`.
2. SQLite local como default: FKs/WAL, FTS5 sincronizado, almacenamiento de vectores local conforme ADR-001; seed idempotente de 1 admin, 1 user y 5 perfiles.
3. TDD/integración permanente: `upgrade head`, downgrade/upgrade aislado, FTS5 insertar/actualizar/eliminar coherente, vector local operativo y seed repetido sin duplicados; mínimo 8 pruebas de integración.

## Alcance CA-04

1. Adaptador PostgreSQL + pgvector contra puertos compartidos `DocumentRepositoryPort` / `HybridSearchPort` o contratos ya congelados por T01; revisar si aún no existen y mantener solución modular sin alterar decisiones aprobadas.
2. Actualizar CI PostgreSQL `pgvector/pgvector:pg16` con migraciones y pruebas de contrato/integración. Docker local y servicios locales externos no autorizados.
3. Parsear YAML/estructura CI con parser ya instalado o instalar solo herramienta liviana incluida en G-8 si fuera imprescindible; antes agotar alternativas locales.

## Límites

No auth/RBAC (T03), no congelamiento OpenAPI/tipos/hash (T04), no OCR/embeddings pesados, Docker, APIs LLM, Git remoto/push ni `%TEMP%`. G-8 permite las dependencias núcleo de F01 indicadas en P-01. Cada artefacto de prueba/DB debe quedar confinado en `tests/` y limpiarse al final.

## Addendum de cierre Architect — 2026-11-21

**Estado final:** `PASSED` — CA-03 y CA-04 verificados por Tester independiente; revisión posterior del Auditor `READY_WITH_CONCERNS`.

- Causa temporal `T02-TEST-01` (orden de ciclo de vida de pgvector) corregida por Developer y revalidada: `CREATE EXTENSION` antes de las tablas/columnas `VECTOR`; downgrade elimina tablas dependientes antes de la extensión. Se conservan reportes y evidencia NO-PASSED previa como historial.
- Tester: SQLite/unitarias `71 passed, 0 failed`; Alembic offline PostgreSQL upgrade/downgrade con orden correcto; YAML/CI válido; Ruff/mypy 0; sin Docker ni servicio PostgreSQL.
- Auditoría PRE/POST: `READY_WITH_CONCERNS`; PRE-01..PRE-04 y T02-TEST-01 cerrados. Auditorías actuales `uv audit` y `pnpm audit` limpias. Única limitación: no se ejecutó PostgreSQL real/Actions en esta fase; queda pendiente observar el job CI, sin bloquear el cierre local de T02.
- Architect verificó además `git diff --check`, Ruff, mypy y `check-hygiene.py`: 0 hallazgos, P4=0. No hay remoto ni procesos/puertos/servicios propios; no se usó `%TEMP%`.
- Archivos oficiales completos: Developer, Tester, Auditor PRE/POST y evidencias. A continuación se actualizan `docs/sdd/tasks.md` y `STATE.md`, se crea el reporte Architect y se permite commit local conforme G-6.
