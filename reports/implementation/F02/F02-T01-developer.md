# F02-T01 — Developer: almacenamiento local y configuración

**Estado:** `DONE_WITH_CONCERNS`  
**Fecha:** `2026-11-21`  
**Fase/tarea:** `F02 / P-02 / F02-T01`  
**Riesgo:** `3`  
**Ámbito:** almacenamiento confinado, ajustes del sistema y respaldo SQLite.  
**Dictamen independiente:** pendiente de Tester y Auditor POST; este informe no declara `PASSED`.

## Entrega

- Implementé `LocalQuotaStorageAdapter` con raíz canónica, rechazo de traversal y symlink/junction, claves de objeto restringidas, escritura por staging y publicación atómica, verificación SHA-256, cuota mínima de 512 MiB, aviso desde 85 %, protección de reserva libre de 2 GiB y métricas de uso.
- Implementé DTOs y rutas admin-only de settings: lectura de métricas, actualización de cuota/ruta/opciones y respaldo. Una reducción por debajo del uso actual se rechaza; una nueva ruta no mueve ni borra documentos y solo se acepta si los objetos existentes siguen verificables en ella.
- Implementé respaldo SQLite consistente usando la API de backup sobre conexión DBAPI separada, que captura WAL. El ZIP se prepara en `.backups`, se verifica antes de publicación atómica, aplica retención mediante nombres únicos y revalida la reserva de disco. Incluye metadatos de columnas explícitamente permitidas y manifiesto con claves relativas, tamaños y hashes; omite hashes de contraseña, sesiones y rutas de almacenamiento. No se afirma restauración.
- La factory `create_f02_app()` monta settings para pruebas HTTP aisladas. No edité `backend/app/main.py`, contratos OpenAPI congelados, frontend, STATE, tareas SDD ni `.git/`.
- La regresión OpenAPI positiva/negativa F01 se mantiene en su prueba unitaria. Las rutas protegidas en `local_quota.py` se construyen con los valores del entorno en Windows y componentes relativos a `os.sep` en POSIX; no quedan literales de rutas absolutas de host en el código F02.

## TDD y evidencia

Se preservaron las RED previas y se normalizaron las rutas reales en evidencia a `<PROJECT_ROOT>` o referencias relativas. No se escribieron archivos en `%TEMP%`.

- RED de almacenamiento, importación, rutas y regresión: `evidence/F02-T01-red-storage.txt`, `F02-T01-red-settings-import.txt`, `F02-T01-red-settings-routes.txt` y `F02-T01-red-initial.txt`.
- GREEN de storage/P4 preexistente: `F02-T01-storage-green.txt` y `F02-T01-hygiene-regression-green.txt`.
- RED reproducible del backup: el snapshot sobre la conexión de sesión quedaba esperando después de los seis primeros casos; la corrida focal aislada reprodujo el bloqueo.
- GREEN focal del backup y API después del arreglo: `F02-T01-green-backup.txt` (2 passed) y `F02-T01-refactor-settings-api.txt` (8 passed).
- Suite de unidad F00/F01/F02 más integración F02: `F02-T01-green-suite.txt` — `96 passed, 2 skipped, 0 failed`.
- Suite F02 focal posterior a tipado/formato: `26 passed, 2 skipped, 0 failed`; settings API posterior al refactor: `8 passed, 0 failed`.
- `mypy --strict backend/app`: 34 archivos, sin errores. Ruff sobre los archivos F02: `All checks passed!`.
- `check-hygiene.py` dio 0 hallazgos tras normalizar paths del host en reportes RED. Una comprobación posterior detectó un hallazgo nuevo en `tests/frontend/t03-search.test.tsx`, fuera del ámbito F02 y escrito por el harness paralelo F04; no se modificó.
- Los tests omitidos son dos casos de symlink/junction no disponibles en este entorno Windows. Se conserva la cobertura determinista alternativa mediante simulación de punto de reanálisis ya existente en el test unitario.

Comando canónico para pytest desde la raíz, aislando temporales bajo `tests/.tmp/`:

```powershell
uv run --project backend python -m pytest -c backend/pyproject.toml tests/unit tests/integration/ingestion -q --basetemp tests/.tmp/pytest-f02-t01-final
```

## Incidencias y diagnóstico de causa raíz (7 campos)

| Comportamiento / reproducción | Causa | Impacto | Corrección | Verificación | Superficie | Incertidumbre pendiente |
|---|---|---|---|---|---|---|
| La llamada de respaldo no terminaba; se reprodujo con la ruta de backup aislada. | F01 inicia `BEGIN IMMEDIATE`; SQLite backup API sobre la misma conexión de sesión puede quedar esperando por el bloqueo de escritura de esa transacción. | El administrador no podía completar un respaldo y la suite HTTP quedaba bloqueada. | Cerrar la transacción de lectura/escritura del request tras `flush`, tomar snapshot WAL con conexión DBAPI separada y cerrar siempre esa conexión. | Focal de backup 2/2; settings API 8/8; suite conjunta 96/96 pass, 2 skips. | `backend/app/modules/settings/backup.py` | Tester debe confirmar la consistencia bajo SQLite WAL y el manejo de errores del backup. |
| El staging `.part` no se podía borrar en Windows después de publicar el ZIP. | El descriptor OS seguía abierto mientras se intentaba borrar el hardlink temporal. | Quedaban residuos o el endpoint devolvía error pese a crear el archivo final. | Cerrar explícitamente el descriptor luego de `fsync` y antes de enlazar/eliminar staging; proteger el cierre en `finally`. | Backup focal 2/2 y settings API 8/8 en Windows. | `backend/app/modules/settings/backup.py` | Tester debe verificar limpieza de parciales en rutas de error adicionales. |
| La primera ejecución de pytest desde la raíz no resolvía `app`; otra ejecución sin `-c` también ignoraba `pythonpath=[.]`. | El `rootdir` elegido por pytest no era `backend/pyproject.toml`; además se lanzaron procesos contra la misma `--basetemp` durante recuperación. | Resultados inválidos o bloqueos por procesos/temporales compartidos, no defecto del producto. | Adoptar `uv run --project backend python -m pytest -c backend/pyproject.toml ...` desde raíz y serializar corridas con basetemp única bajo `tests/.tmp/`. Se terminó la familia antigua de pytest identificada y se verificó que no quedaban procesos propios activos. | Suite conjunta 96 pass/2 skip y suite final F02 26 pass/2 skip. No hay procesos pytest activos al cierre. | Ejecución/evidencia en `tests/.tmp/`; proceso de prueba, sin cambio funcional. | Tester debe ejecutar su propia verificación con directorio temporal exclusivo. |
| El hygiene inicial encontró paths del host en artefactos RED anteriores; después apareció un path en un test frontend F04. | Los primeros stdout conservaban rutas Windows reales; la prueba nueva del harness F04 contiene una ruta relativa de varias partes que el detector interpreta como path absoluto. | Riesgo P4 en artefactos públicos y hygiene global distinto de cero durante la ola paralela. | Se normalizaron solo las rutas reales dentro de evidencia/reportes F02. El hallazgo F04 se dejó intacto para el harness dueño. | Hygiene llegó a 0 tras normalización; posterior ejecución reportó únicamente `tests/frontend/t03-search.test.tsx`. | `reports/implementation/F02/**`, `reports/audits/F02/F02-T01-auditor.md`; el hallazgo posterior pertenece a F04. | CTO debe coordinar el hygiene global con OpenCode antes de cerrar la ola paralela. |
| Mypy estricto señaló `object.free`, inferencia de tipos heterogénea del JSON, unión `Engine | Connection` y tipo de proveedor. | Las interfaces de inyección y el snapshot carecían de contratos estáticos explícitos. | Comprobación estricta no reproducible en cero aunque la ejecución funcional pasaba. | Añadí un `Protocol` para espacio libre, anotación de JSON, guardia runtime de `Engine` y estrechamiento del `Literal` de proveedor. | `mypy --strict backend/app`: 34 archivos sin errores; Ruff limpio; tests funcionales posteriores pasan. | Adapter/settings y respaldo F02. | Auditor y Tester revisan tipos/contrato; no queda error estático conocido. |

## Gates, alcance y handoff

- Se usaron únicamente SQLite local y dependencias ya disponibles. No se usó Docker, APIs LLM reales, fastembed ni Git de escritura.
- Los archivos modificados pertenecen a `backend/app/adapters/storage/**`, `backend/app/modules/settings/**`, `backend/app/modules/ingestion/app_factory.py`, `tests/unit/ingestion/**`, `tests/integration/ingestion/**` y reportes/auditoría `F02`. Las modificaciones concurrentes de F04/CTO permanecen intactas.
- Riesgo residual: el último `check-hygiene.py` es `NO-PASSED` global por el archivo F04 indicado; era 0 después de normalizar las rutas de los artefactos F02. No se declara riesgo aceptado.
- **Handoff:** listo para Tester independiente y Auditor POST. Confirmar suite y hygiene global coordinado antes de cerrar CA-02/CA-03; no interpretar este informe como dictamen de Tester o Auditor.
