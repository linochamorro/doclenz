# F01-T02 — Auditoría previa (riesgo 3)

**Estado:** `READY_WITH_CONCERNS` — la implementación puede iniciar con las remediaciones recomendadas registradas aquí; estos controles deben verificarse en la revisión posterior antes de cerrar CA-03/CA-04.  
**Fecha:** `2026-11-21`  
**Alcance:** revisión previa del diseño aprobado y del estado del repositorio antes de implementar persistencia dual.  
**Skills consultadas:** `security-audit` (lentes aplicables: dependencias/configuración, migraciones, persistencia y CI) y `root-cause-diagnosis` (sin defecto de runtime investigado en esta revisión previa).

## Activos, límites y método

- Activos: integridad y disponibilidad de datos de usuario; consistencia del índice léxico/vectorial; portabilidad de migraciones entre SQLite y PostgreSQL; validez de CI como evidencia del adaptador PostgreSQL.
- Fronteras: almacenamiento local `data/`; SQLite/FTS5/NumPy local; PostgreSQL + pgvector únicamente en CI/servidor. En esta revisión no se inició Docker ni servicio local/remoto de BD, no se instalaron dependencias y no se usaron secretos ni datos privados.
- Artefactos consultados: `F01-T02-task.md`, `P-01-core-contracts.md`, `ADR-001-dual-storage-sqlite-and-pgvector.md`, `03-data-model-and-storage-contract.md`, `.github/workflows/ci.yml`, `backend/pyproject.toml`, `frontend/package.json` y skills citadas arriba.
- CI se parseó con el `js-yaml` ya presente en el pnpm store. `uv audit --project backend --locked` no encontró vulnerabilidades conocidas en el lock actual (30 paquetes); `pnpm --dir frontend audit --prod` tampoco encontró vulnerabilidades conocidas. Es una línea base anterior a la incorporación de dependencias de F01; debe repetirse después de modificar lockfiles.
- Git existe y está en `main`; la revisión cubre el árbol de trabajo y el commit actual visible, no un análisis completo de todos los refs/historial. No se verificaron servicios reales.

## Hallazgos y recomendaciones

### AUD-F01-T02-PRE-01 — Job PostgreSQL de CI no ejecuta migraciones ni pruebas

- **Activo:** evidencia de compatibilidad PostgreSQL/pgvector y protección frente a regresiones de persistencia.
- **Escenario:** el job `postgres-pgvector-service` arranca el servicio y solo ejecuta `pg_isready`. Puede pasar aunque Alembic no aplique el esquema, el adaptador no conecte, falten extensiones o las pruebas compartidas fallen.
- **Evidencia:** `REPRODUCED` por inspección del workflow actual y parseo local. El job tiene un único step: `Confirm pgvector service readiness`; no instala Python/dependencias ni ejecuta migraciones/pruebas.
- **Reproducción segura:** parsear `.github/workflows/ci.yml` y enumerar `jobs['postgres-pgvector-service'].steps`; no requiere iniciar el servicio.
- **Impacto:** material y acotado al contrato de portabilidad; la afirmación de compatibilidad PostgreSQL quedaría sin cobertura funcional en CI. **Probabilidad:** alta si el job permanece así. **Confianza:** alta.
- **Cobertura:** `SUFFICIENT` para constatar la carencia del job actual; ejecución futura de Actions fuera de esta revisión.
- **Resultado esperado:** añadir setup Python/uv, instalar lockfile, configurar URL de prueba, aplicar Alembic y correr pruebas de contrato/integración contra `pgvector/pgvector:pg16`; mantener `pg_isready` como precondición. Parser YAML local confirma sintaxis; Tester/Auditor deben inspeccionar comandos y estructura en revisión posterior.
- **Recomendación:** `REMEDIATE` antes de declarar CA-04 cerrado. No es necesario Docker local.

### AUD-F01-T02-PRE-02 — Sincronización y recuperación de FTS5 no concretadas en el contrato de migración

- **Activo:** integridad del índice léxico derivado de `document_chunks`.
- **Escenario:** inserciones/actualizaciones/borrados parciales o un fallo a mitad de transacción dejan FTS5 desfasado; una migración o restauración omite reconstruir el índice y la búsqueda devuelve documentos obsoletos o pierde coincidencias.
- **Evidencia:** `CORROBORATED` por los contratos: indican que FTS5 debe quedar sincronizado, pero no asignan explícitamente sincronización a triggers SQLite o a operaciones transaccionales del adaptador ni especifican procedimiento de rebuild. Todavía no existen modelos/migraciones T02 que permitan probar el resultado.
- **Reproducción segura:** no aplica en revisión previa; no hay adaptador implementado. Pruebas requeridas luego: insert/update/delete, rollback transaccional y reconstrucción del índice sobre datos fuente.
- **Impacto:** resultados de búsqueda inconsistentes, con impacto sobre la localización de documentos. **Probabilidad:** media si el índice virtual se gestiona fuera de la misma transacción. **Confianza:** media.
- **Cobertura:** `LIMITED`, evaluación de diseño; no es un defecto funcional reproducido.
- **Resultado esperado:** establecer una estrategia única y atómica (triggers SQLite versionados o actualización del adaptador dentro de la misma transacción), incluir borrado/rollback y operación de rebuild; verificar que FTS5 esté disponible en SQLite runtime durante setup/tests.
- **Recomendación:** `REMEDIATE` dentro de T02 y demostrar con integración. Puede quedar en detalle de implementación sin cambiar requisitos aprobados.

### AUD-F01-T02-PRE-03 — Alternativa de vector SQLite podría exceder la lista autorizada de G-8

- **Activo:** conformidad de dependencias y disponibilidad del modo local sin servicios.
- **Escenario:** la decisión admite `sqlite-vec` o arrays float32 con similitud coseno NumPy, mientras que G-8 enumera `numpy` y no incluye `sqlite-vec`. Instalar la primera alternativa excedería el gate tal como está escrito.
- **Evidencia:** `CORROBORATED` por comparación de ADR-001/03-data-model, P-01 §2 y lista de dependencias permitidas. No se encontró evidencia de que `sqlite-vec` esté instalado o sea necesario.
- **Reproducción segura:** inspección documental de las dos alternativas y la lista de G-8; no se instaló nada.
- **Impacto:** incumplimiento de autorización y posible fragilidad nativa de SQLite entre plataformas. **Probabilidad:** media si el implementador elige `sqlite-vec` sin autorización. **Confianza:** alta.
- **Cobertura:** `SUFFICIENT` para comparar el gate; no es hallazgo sobre un paquete actualmente instalado.
- **Resultado esperado:** usar representación float32 persistida + NumPy ya autorizado, o detener solo esa elección y solicitar ampliación expresa de G-8 antes de instalar `sqlite-vec`.
- **Recomendación:** `REMEDIATE` mediante la alternativa NumPy, salvo decisión de gate por Lino/CTO.

### AUD-F01-T02-PRE-04 — Límites de cuentas activas requieren enforcement transaccional común

- **Activo:** integridad del único admin activo y límite de cuatro usuarios activos.
- **Escenario:** dos altas concurrentes leen un conteo de tres cuentas y ambas insertan, superando el máximo; eliminación/desactivación de admin puede dejar cero admins. Un `CHECK` fila-a-fila no expresa por sí solo estas invariantes agregadas.
- **Evidencia:** `CORROBORATED` por `03-data-model-and-storage-contract.md` §2.1, que declara invariantes de conteo, pero no define el mecanismo transaccional ni paridad SQLite/PostgreSQL.
- **Reproducción segura:** pendiente de implementación; los tests de T03 deben intentar límites y transiciones. No se ejecutaron operaciones sobre BD.
- **Impacto:** inconsistencia de equipo y posible pérdida de acceso administrativo. **Probabilidad:** baja en uso local de hasta cuatro personas, mayor con operaciones concurrentes/importación. **Confianza:** media.
- **Cobertura:** `LIMITED`, revisión de contrato previa.
- **Resultado esperado:** crear transacción/serialización que garantice invariantes y política de borrado/seed idempotente; no depender solo de validación UI o conteo previo. Alinear con el flujo de auth de T03.
- **Recomendación:** `REMEDIATE` en la frontera de persistencia/servicio compartida, con tests de integración de límite y transiciones. Evitar duplicar reglas incompatibles entre adaptadores.

## Controles confirmados y límites

- Los defaults acordados apuntan a SQLite local y CI aislado para pgvector; Docker local y APIs externas no son necesarios ni se usaron.
- Los lockfiles actuales están limpios en `uv audit` y `pnpm audit`, pero ambas auditorías son solo baseline pre-dependencias F01.
- El esquema detallado aún no está implementado; esta revisión no confirma constraints SQL, atomicidad, FTS5, almacenamiento vectorial, seed ni conexión PostgreSQL en ejecución.
- No hay `RIESGO ACEPTADO`. Todos los hallazgos llevan recomendación de remediación y deben revisitarse tras la implementación funcional.

## Dictamen previo

`READY_WITH_CONCERNS` para iniciar F01-T02 con los cuatro puntos como controles de implementación. El hallazgo de CI (PRE-01) debe cerrarse antes de CA-04; PRE-02/03/04 requieren evidencia de diseño y pruebas de T02/T03 según la superficie afectada. Esta revisión no sustituye el dictamen posterior tras pruebas funcionales ni el de Tester.

---

## Revisión POST — persistencia dual tras re-verificación funcional (2026-11-21)

**Dictamen:** `READY_WITH_CONCERNS` para CA-03/CA-04. No quedan hallazgos bloqueantes en el código/configuración revisados; queda una limitación de cobertura de ejecución PostgreSQL que debe conservarse visible y comprobarse cuando el job CI pueda ejecutarse. Esta sección preserva y supersede la disposición PRE solo para el estado posterior a la corrección.

### Alcance y método posterior

- Releí el contrato Auditor y `security-audit` con sus lentes pertinentes (dependencias, migraciones, integridad de datos y servicios/CI). No implementé ni modifiqué código.
- Revisé el reporte Developer y la re-verificación independiente de Tester: CA-03/CA-04 `PASSED`; suite actual `71 passed`, 0 fallos (un warning de Starlette/httpx); DDL PostgreSQL generado offline tras el arreglo; parseo y estructura CI.
- Ejecuté las auditorías actuales: `uv audit --project backend --locked --output-format text` resolvió 41 paquetes y encontró 0 vulnerabilidades conocidas en 40; `pnpm --dir frontend audit --prod` encontró 0 vulnerabilidades conocidas. No hay findings `HIGH`/`CRITICAL` que se hayan descartado.
- Ejecuté `check-hygiene.py`: 0 findings, P4=0. Revisión Git: `HEAD` más árbol de trabajo de T02; no revisé refs/historial completo. No se inició Docker, no se inició/conectó un servicio PostgreSQL y no se hicieron llamadas de API externa.

### Estado de hallazgos PRE

- **AUD-F01-T02-PRE-01 — CI PostgreSQL solo readiness:** `CLOSED`. El job actual prepara Python/uv, instala el lock congelado, comprueba readiness, corre `alembic upgrade head` y ejecuta `tests/integration/test_persistence_postgres.py` contra `pgvector/pgvector:pg16`. El workflow parsea correctamente con el parser local disponible. Sin ejecución de Actions en esta revisión.
- **AUD-F01-T02-PRE-02 — FTS5 y ciclo de vida:** `CLOSED`. La migración crea triggers transaccionales para insert/update/delete; la suite SQLite verifica esos cambios, rollback y rebuild. FKs/WAL se configuran en el engine y las pruebas de integración SQLite volvieron a pasar.
- **AUD-F01-T02-PRE-03 — dependencia vector SQLite fuera de G-8:** `CLOSED`. El adaptador SQLite serializa float32 y usa similitud coseno NumPy; `sqlite-vec` no se instaló ni está requerido.
- **AUD-F01-T02-PRE-04 — invariantes de cuentas:** `CLOSED` para el alcance de T02. SQLite serializa escrituras (`BEGIN IMMEDIATE`) y ambas variantes implementan triggers para límite de cuatro cuentas/único admin; PostgreSQL toma `pg_advisory_xact_lock`. Tester verificó los límites SQLite y el test PostgreSQL contiene las aserciones correspondientes, pero la rama PostgreSQL aún no se ejecutó contra servicio real.
- **T02-TEST-01 — orden de pgvector en Alembic:** `CLOSED` por inspección reproducida del SQL offline nuevo. En `upgrade`, `CREATE EXTENSION IF NOT EXISTS vector` precede a `CREATE TABLE document_chunks`/`VECTOR(384)`; en `downgrade`, `DROP TABLE document_chunks` ocurre antes de `DROP EXTENSION vector`. La evidencia Tester conserva ambas salidas y la suite SQLite revalidada dio 71 pasadas. No afirmo una corrida funcional PostgreSQL.

### Hallazgo/limitación POST restante

#### AUD-F01-T02-POST-01 — PostgreSQL CI configurado, pero sin ejecución de servicio en esta fase

- **Activo:** compatibilidad de migración, `pgvector`, triggers y ORM con PostgreSQL 16.
- **Escenario:** errores de sintaxis/semántica exclusivos de PostgreSQL pueden subsistir pese a DDL offline y a una configuración CI correcta, hasta que el job arranque el servicio real.
- **Evidencia:** `CORROBORATED` para la limitación: Tester y Architect no iniciaron servicio local (Docker no autorizado); la prueba está condicionada al `DOCLENZ_DB_URL` PostgreSQL y CI la configura, pero no hay resultado de ejecución Actions adjunto. Las salidas offline reproducen el orden correcto de extensión y tablas, no la ejecución de triggers ni la conexión ORM.
- **Reproducción segura:** ninguna local bajo las restricciones vigentes; evidencia a observar en el job `postgres-pgvector-service` cuando ejecute `upgrade head` y `test_persistence_postgres.py`.
- **Impacto:** incertidumbre de compatibilidad de runtime acotada al adaptador PostgreSQL; el modo local SQLite sí quedó verificado. **Probabilidad:** baja a media; la migración/adapter/test son coherentes, pero no ejecutados sobre servidor. **Confianza:** alta en la limitación declarada.
- **Cobertura:** `LIMITED` para PostgreSQL runtime; `SUFFICIENT` para orden offline, SQLite, modelo/trigger inspeccionados, YAML y configuración de CI.
- **Resultado esperado:** el job CI complete readiness, migración y prueba PostgreSQL sin errores, incluyendo roundtrip vector, tsvector/GIN, seed y límites de usuario. Si falla, abrir loop de Developer/Tester/Auditor antes de declarar el adaptador probado.
- **Recomendación:** `DEFER` la confirmación runtime al job CI autorizado; no es una petición para habilitar Docker local ni para hacer push desde esta revisión. Mantener la limitación indicada hasta que exista evidencia real del job.

### Controles y decisión de cierre

- La migración crea `vector` antes de usar el tipo y solo intenta eliminar la extensión al final del downgrade, después de quitar dependencias del esquema DocLenz. No usa `CASCADE`.
- Seed usa inserciones `ON CONFLICT DO NOTHING`, hashes recibidos como argumentos no vacíos (no imprime ni contiene contraseñas) y transacción única; la re-ejecución no duplica settings/usuarios/perfiles en la suite SQLite. La autenticación efectiva corresponde a T03.
- SQLite FTS5 y NumPy quedaron probados en las integraciones locales; PostgreSQL vector/tsvector queda cubierto por test de CI no ejecutado en esta revisión.
- No se declara `RIESGO ACEPTADO`. La limitación se eleva como concern, sin bloquear el cierre local de T02, porque CA-04 exige adaptador preparado, pruebas de contrato, workflow válido y pgvector CI configurado, todos presentes; no exige arrancar un servicio local no autorizado.

**Dictamen posterior de Auditor:** `READY_WITH_CONCERNS`; PRE-01..PRE-04 y T02-TEST-01 cerrados. La única preocupación abierta es evidencia real de PostgreSQL en CI. Este dictamen no sustituye Tester.
