# F01-T02 — Reporte de Tester

**Estado:** `NO-PASSED` — CA-03 `PASSED`; CA-04 `NO-PASSED` por defecto bloqueante de migración PostgreSQL.  
**Fecha:** `2026-11-21`  
**Rol:** Tester independiente

## CA-03 — PASSED (SQLite local)

- Ejecuté independientemente `pytest tests/unit tests/integration/test_persistence_sqlite.py`: 71 pruebas pasaron, 0 fallaron (62 unitarias + 9 pruebas de persistencia SQLite). El único aviso es Starlette/httpx ya documentado.
- La suite de persistencia cubre `upgrade head`; downgrade/upgrade aislado; creación de esquema y FTS5; sincronización insert/update/delete; rollback transaccional y rebuild de FTS5; vector float32 384D + similitud coseno; seed idempotente (2 usuarios, 5 perfiles, 1 settings); FKs/WAL; límite de 4 cuentas y protección del admin.
- Ruff: 0 errores. Mypy: 0 errores en 18 archivos. Higiene al revisar: 0 hallazgos/P4=0.
- Evidencia: `evidence/F01-T02-tester-sqlite-integration.txt`, `...tester-ruff.txt`, `...tester-mypy.txt`.

## CA-04 — NO-PASSED

- Parseé `.github/workflows/ci.yml` con `js-yaml` existente localmente. El job `quality-sqlite` contiene las pruebas SQLite; `postgres-pgvector-service` usa `pgvector/pgvector:pg16`, ejecuta readiness, Alembic y `test_persistence_postgres.py`. Evidencia: `evidence/F01-T02-tester-ci-yaml.txt`.
- No ejecuté Docker ni conecté a un servicio PostgreSQL local/remoto. Generé SQL PostgreSQL en modo offline de Alembic, que no inicia conexión, para verificar orden y dialecto. El upgrade emite `CREATE TABLE document_chunks` con `embedding_vector VECTOR(384)` antes de `CREATE EXTENSION IF NOT EXISTS vector`; en una base nueva el tipo no existe aún cuando se crea la tabla y la migración fallará.
- El downgrade emite `DROP EXTENSION IF EXISTS vector` antes de `DROP TABLE document_chunks`; la columna `VECTOR` aún depende de la extensión, así que PostgreSQL rechazará quitarla sin eliminar primero la tabla/columna.
- Evidencia: `evidence/F01-T02-tester-postgres-offline-ddl.txt` y `...tester-postgres-offline-downgrade.txt`. La ausencia de ejecución en un servidor real queda declarada; el defecto se demuestra en el SQL generado y el orden del script, no se afirma que el servicio CI haya corrido.
- Las auditorías actuales de dependencias no muestran vulnerabilidades conocidas: `uv audit --locked` y `pnpm audit --prod` limpios. No sustituye revisión posterior de Auditor.

### Hallazgo T02-TEST-01 — Ciclo de vida de extensión pgvector está en orden inválido

- **Comportamiento observado:** Alembic offline produce una columna `VECTOR(384)` en `document_chunks` antes de instalar la extensión; el downgrade elimina la extensión mientras permanece la columna dependiente.
- **Reproducción:** `evidence/F01-T02-tester-postgres-offline-ddl.txt` muestra `CREATE TABLE document_chunks` y `VECTOR(384)` antes de `CREATE EXTENSION`; `...tester-postgres-offline-downgrade.txt` muestra `DROP EXTENSION` antes de `DROP TABLE document_chunks`.
- **Causa raíz:** la creación/eliminación de la extensión está al final del `upgrade()` y al comienzo del bloque PostgreSQL de `downgrade()`, en vez de respetar dependencias de tipo/esquema.
- **Corrección requerida:** crear extensión antes de tablas PostgreSQL con columnas pgvector; en downgrade eliminar primero tablas/columnas que dependan de ella y después retirar la extensión (o preservar la extensión compartida si corresponde).
- **Verificación de regresión requerida:** volver a generar SQL offline y comprobar orden; cuando el entorno CI autorizado ejecute el job, confirmar `upgrade head`, vector roundtrip y `downgrade/upgrade` de PostgreSQL sin Docker local.
- **Superficie afectada:** `backend/alembic/versions/a7ef2dbdf480_core_persistence_schema.py`; CA-04.
- **Incertidumbre restante:** no inicié PostgreSQL por la restricción vigente; el fallo es determinista por resolución del tipo y dependencias de la extensión según DDL generado. La corrida real sigue pendiente del job CI.

## Otros controles y límites

- Evidencia RED/GREEN de Developer fue revisada; los ciclos funcionales SQLite y su salida están presentes. La corrida PostgreSQL está marcada como condicionada al servicio CI y no se cuenta como pasada local.
- No edité implementación/pruebas/documentación, no usé Docker, no inicié servicios locales, no escribí en `%TEMP%` ni hice Git.
- La salida de Auditoría PRE existente se revisó; esta verificación funcional no la sustituye ni emite dictamen de Auditor.

**Dictamen final independiente:** `CA-03 PASSED`; `CA-04 NO-PASSED`; tarea `NO-PASSED` hasta corregir el orden de pgvector y completar revisión posterior de Auditor.

---

## Addendum — re-verificación tras corrección de pgvector (2026-11-21)

Se conserva el `NO-PASSED` anterior como dictamen históricamente correcto antes del arreglo. Esta sección supersede ese resultado para la verificación funcional posterior a la corrección.

### CA-03 — PASSED (revalidado)

- Reejecuté `pytest tests/unit tests/integration/test_persistence_sqlite.py`: 71 pasadas, 0 fallos. Las 9 pruebas de persistencia SQLite vuelven a pasar, incluida la migración roundtrip, FTS5, vector float32 y seed idempotente.
- Ruff y mypy: 0 errores. No se conectó a PostgreSQL, no se inició servicio local ni se usó Docker.
- Evidencias nuevas: `evidence/F01-T02-tester-reverify-sqlite.txt`, `...tester-reverify-ruff.txt`, `...tester-reverify-mypy.txt`.

### CA-04 — PASSED por Tester tras re-verificación offline

- Alembic generó SQL PostgreSQL de upgrade sin conexión. Nuevo orden: `CREATE EXTENSION vector` en línea 14, `CREATE TABLE document_chunks` en línea 119 y columna `VECTOR(384)` en línea 128.
- SQL de downgrade: `DROP TABLE document_chunks` en línea 29 precede `DROP EXTENSION vector` en línea 49.
- Ambas generaciones offline terminaron con código 0. Evidencias: `evidence/F01-T02-tester-reverify-postgres-upgrade.txt` y `...tester-reverify-postgres-downgrade.txt`.
- El workflow y la preparación de pruebas PostgreSQL quedaron validados en la verificación anterior: parseo YAML válido, servicio `pgvector/pgvector:pg16`, migración Alembic y prueba `test_persistence_postgres.py`. La re-verificación no ejecutó Actions ni PostgreSQL real; esa comprobación corresponde al job CI y queda como límite explícito.

**Resultado Tester actualizado:** la causa del NO-PASSED previo queda corregida; CA-03 y CA-04 pasan la verificación independiente de Tester. El cierre global de T02 todavía requiere que Auditor complete la revisión posterior de riesgo 3; este addendum no suplanta ese dictamen.

### Higiene y teardown

- Eliminé únicamente `tests/.tmp/tester-f01-t02-reverify` tras confirmar que resolvía dentro de la raíz del proyecto.
- No inicié servicio PostgreSQL ni escribí en `%TEMP%`; no dejé procesos/puertos propios.
- La higiene se ejecutará después de este addendum y se guardará en `evidence/F01-T02-tester-reverify-hygiene-post-report.txt`.
