# F01-T02 — Implementación Developer: persistencia dual

**Estado:** Implementación terminada; pendiente de verificación independiente de Tester y revisión posterior de Auditor. No hacer commit desde esta tarea.
**Fecha:** 2026-11-21
**Alcance:** CA-03 y CA-04 de P-01, dentro de T02.

## Resumen

Se implementó la capa de persistencia SQLAlchemy 2.0/Alembic para SQLite local y PostgreSQL con pgvector en CI. SQLite usa FTS5 transaccional y vectores NumPy float32 locales; PostgreSQL usa pgvector y un índice GIN sobre tsvector. El seed crea un admin, un user, cinco perfiles base y settings, y es idempotente. El modelo y la migración comparten defaults de servidor; `quota_bytes` es `BigInteger` para representar 2 GiB sin desbordar INT32.

## Evidencia TDD cronológica

1. `F01-T02-red-initial.txt`: RED técnica por ausencia del paquete de adaptadores antes del esqueleto; se conserva como contexto, no se usa como evidencia de fallo funcional.
2. `F01-T02-red-functional.txt`: RED funcional tras el esqueleto mínimo; la migración/tablas requeridas todavía no estaban creadas.
3. `F01-T02-red-first-migration.txt`: primer ciclo de migración con fallos funcionales en defaults `ocr_status` y seed idempotente ante el trigger de admin único.
4. Ajuste de defaults de servidor y seed que consulta usuarios existentes antes de insertar, sin relajar los invariantes de cuenta. La fixture de vector pasó a usar el ORM para recorrer realmente `EmbeddingVector`; el intento de enlazar una lista Python mediante SQL crudo se descartó como error del fixture, no como regresión del adaptador.
5. `F01-T02-green-sqlite.txt`: SQLite integración, migración, downgrade/upgrade, FTS5, vector NumPy, seed y límites de cuentas: 9 pruebas, 0 fallos.
6. `F01-T02-green-final.txt`: suite de unidad e integración después de los cambios: 71 pasadas, 1 omitida porque la prueba PostgreSQL requiere el servicio de CI, 0 fallos. Incluye una advertencia deprecada de Starlette/httpx del entorno base.
7. `F01-T02-ruff-pre-cleanup.txt` registra dos hallazgos de orden de imports en tests unitarios existentes de F01-T01. Se corrigió únicamente el formato de imports en `test_domain_policies.py` y `test_health_and_config.py`; no cambió su lógica ni contrato. Ruff volvió a 0.
8. `F01-T02-hygiene.txt`: `check-hygiene.py`, 0 hallazgos, P4=0.

## Cambios

- `backend/app/adapters/__init__.py` declara el paquete de adaptadores; `backend/app/adapters/db/`: modelos SQLAlchemy, motor/sesiones SQLite con foreign keys/WAL y `BEGIN IMMEDIATE`, tipos vector/search portables, FTS5 rebuild transaccional, y similitud coseno NumPy.
- `backend/alembic.ini`, `backend/alembic/`: configuración y migración inicial dual, con defaults de servidor, restricciones de datos, triggers FTS5 insert/update/delete, y límites de cuentas.
- `backend/app/core/config.py`, `backend/pyproject.toml`, `backend/uv.lock`, `.env.example`: URL local SQLite y dependencias base autorizadas (SQLAlchemy, Alembic, psycopg, pgvector y NumPy); no se añadieron claves reales.
- `tests/integration/test_persistence_sqlite.py`: 9 pruebas de migración, roundtrip downgrade/upgrade, sincronización FTS5 y rollback/rebuild, vector float32, seed y límites de cuentas.
- `tests/integration/test_persistence_postgres.py`: caso condicionado al servicio CI; verifica migración, extensión/tipo pgvector, roundtrip ORM vector, tsvector, índice GIN, seed idempotente y triggers de cuentas.
- `.github/workflows/ci.yml`: conserva `pg_isready`; configura Python/uv, instala el lockfile, aplica Alembic y ejecuta la prueba PostgreSQL. El job SQLite incluye la integración SQLite. Se validó sintaxis y estructura con un parser YAML ya presente en el entorno, sin instalación.

## Respuesta a hallazgos PRE del Auditor

- **PRE-01 — CI PostgreSQL:** remediado en el workflow; el job ejecuta `alembic upgrade head` y `test_persistence_postgres.py` contra `pgvector/pgvector:pg16`, además de readiness. La prueba real del servicio queda para Actions; no se inició servicio local.
- **PRE-02 — FTS5:** triggers de insert/update/delete mantienen el índice en la misma transacción SQLite. Las pruebas cubren inserción, actualización, borrado, rollback del source y reconstrucción desde chunks.
- **PRE-03 — vectores:** el almacenamiento SQLite usa arrays float32 NumPy serializados como bytes y similitud coseno local. No se instaló ni usa `sqlite-vec`.
- **PRE-04 — límites de cuentas:** SQLite serializa escrituras con `BEGIN IMMEDIATE` y triggers; PostgreSQL usa triggers con `pg_advisory_xact_lock` transaccional. La suite SQLite verifica el máximo de cuatro cuentas y la protección del único admin; el test condicionado de PostgreSQL cubre ambos límites en CI. T03 debe probar también coherencia de estas restricciones con operaciones de auth/RBAC.

## Verificaciones y límites

- `uv run --project backend ruff check backend/app tools/scripts tests/unit tests/integration`: 0 errores.
- `uv run --project backend mypy backend/app tools/scripts`: 0 errores.
- Suite `tests/unit` + integración SQLite: 71 passed, 1 skipped, 0 failed.
- `uv audit --project backend --locked`: sin vulnerabilidades conocidas ni estados adversos.
- `pnpm --dir frontend audit --prod`: sin vulnerabilidades conocidas.
- `check-hygiene.py`: 0 hallazgos.
- CI YAML: parseado con una dependencia YAML existente del harness; no se instaló parser ni herramienta.
- PostgreSQL no se ejecutó localmente por la restricción de no iniciar servicios; la prueba se ejecutará en el job CI definido.
- No se usó Docker, API externa, OCR/embeddings pesados ni Git.

**Estado de Auditoría post:** pendiente. **Estado de Tester:** pendiente. El Architect debe esperar ambos dictámenes antes del cierre de tarea.

## Addendum — corrección del hallazgo del Tester (T02-TEST-01)

El Tester reportó que la migración PostgreSQL emitía DDL de `VECTOR(384)` antes de crear la extensión `vector`, y que el downgrade intentaba borrar la extensión mientras `document_chunks` todavía dependía de ella. Se ajustó el orden de operaciones, conservando el índice GIN y los triggers después de la creación de las tablas:

- `upgrade()` crea `vector` al inicio cuando el dialecto es PostgreSQL, antes de crear tablas/columnas que usan `VECTOR(384)`; la rama PostgreSQL posterior conserva el índice y triggers.
- `downgrade()` elimina triggers, funciones, índice y tablas dependientes primero; elimina la extensión `vector` al final.
- Evidencia offline nueva: `F01-T02-postgres-upgrade-offline.txt` y `F01-T02-postgres-downgrade-offline.txt`. La inspección de orden confirma `CREATE EXTENSION` antes de `CREATE TABLE document_chunks` y `DROP TABLE document_chunks` antes de `DROP EXTENSION`.
- No se inició PostgreSQL, Docker ni servicio externo. Esta evidencia verifica el SQL generado, no sustituye el próximo re-test independiente del Tester ni el dictamen post del Auditor.
