# F02-T02 — Informe de Developer

**Estado:** `DONE_WITH_CONCERNS` — entrega técnica para Auditor POST y Tester; no es dictamen PASSED.  
**Fecha:** 2026-11-21  
**Fase/tarea:** F02 / F02-T02  
**Riesgo:** 3

## Resultado implementado

- Añadí `POST /api/v1/documents` con lectura en bloques, límite decimal de `50_000_000` bytes, conteo real durante streaming y cuotas/restricciones reutilizadas desde `LocalQuotaStorageAdapter`. El tipo se valida contra extensión, firmas y contenido antes de publicar el staging; se rechazan archivos vacíos, inválidos o mayores al límite con códigos definidos por el handler F01.
- Añadí validadores de PDF, imágenes y texto. PDF usa PyMuPDF con máximo de 100 páginas, límite de objetos y de imágenes; Pillow verifica formato, dimensiones, frames y máximo de 40 millones de píxeles antes de decodificar. `.txt` y `.md` requieren UTF-8 válido. La política `.heic/.heif` queda sujeta al wheel compatible indicado por P-02 y no se añadió `pillow-heif`.
- Añadí `GET /api/v1/documents/{id}`, `GET /api/v1/documents/{id}/download` con `Content-Disposition: attachment`, nombre saneado y `X-Content-Type-Options: nosniff`, además de `DELETE /api/v1/documents/{id}`. Admin puede borrar cualquier documento; `user` solo el propio. La descarga y borrado usan la clave interna de storage y el borrado elimina el original y sus metadatos.
- Extendí `create_f02_app()` para montar y priorizar el router F02 de documentos, retirando en esa factoría aislada la ruta DELETE anterior de F01 que solo eliminaba la fila. La app F01, `main.py` y OpenAPI/manifest congelados no se editaron. La precedencia usa inspección de grupos `_IncludedRouter.original_router` de FastAPI 0.165 y falla cerrado si no identifica ambos grupos; Auditor POST debe evaluar este acoplamiento.
- Añadí pruebas de validación y API, incluida prueba de almacenamiento byte-exact, propiedad del borrado, límites y cleanup. El fixture de API cierra el engine, elimina su directorio de forma estricta y afirma que desapareció.

## TDD y verificación reportada

### RED

- `F02-T02-red-validation-import.txt`: imports/prueba de validadores fallaban antes de crear el módulo.
- `F02-T02-red-api-router.txt`: endpoints inexistentes devolvían 404.
- `F02-T02-red-multipart-dependency.txt`: FastAPI no cargaba rutas multipart sin `python-multipart`.
- `F02-T02-red-api-behavior.txt` y `F02-T02-api-diagnostic-2.txt`: reproducían mismatches de bytes, status/cuerpo de error, precedencia de DELETE y efectos de fixtures. Las rutas host fueron normalizadas a `<PROJECT_ROOT>` después de detectarse en evidencia.

### GREEN

- Suite focal F02 (unit + integration): **55 passed, 2 skipped, 0 failed** (`F02-T02-suite-final2.txt`).
- Suite combinada `tests/unit` + `tests/integration`: **160 passed, 3 skipped, 0 failed** (`F02-T02-full-suite-final.txt`).
- Guardia de contrato explícita: **4 passed, 0 failed** (`F02-T02-contract-guard-final.txt`).
- Límites de carga: **2 passed**; exactamente `50_000_000` bytes fue aceptado y `50_000_001` rechazado (`F02-T02-boundary-final.txt`).
- Regresión del adapter T01 para preservar bytes de PDF: **1 passed** (`F02-T02-api-binary-green.txt`). Regresiones de cuota llena y fallo parcial de escritura T01: **2 passed** (`F02-T02-storage-regression-green.txt`).
- Seguridad de dependencias: `uv audit --locked` resolvió 50 paquetes y no encontró vulnerabilidades ni estados adversos en 49 paquetes (`F02-T02-uv-audit-final.txt`).
- El estado final de `ruff` fue comunicado como limpio tras formato y retiro del probe exploratorio; `mypy --strict backend/app` fue comunicado con 0 errores tras anotar PyMuPDF, rutas y el iterador.

### REFACTOR y causas raíz

| Comportamiento observado | Causa raíz | Corrección | Verificación / incertidumbre |
|---|---|---|---|
| El tamaño y SHA del original variaban en Windows, con bytes extra y LF convertido a CRLF. | `os.open` creó staging sin `O_BINARY`; el CRT Windows aplicó conversión de texto. | Agregué `O_BINARY` a descriptores de escritura y lectura; conservé un test `b'A\nB'` y comparación byte-exact de PDF. | Regressión de bytes **1/1** y API focal verde. |
| DELETE devolvía 204 y quitaba la fila, pero dejaba el original en disco. | La app F01 montaba primero un DELETE DB-only que ocultaba la ruta F02. | `create_f02_app()` retira la ruta de esa app y pone el grupo F02 antes del grupo de contratos F01; prueba de precedencia y spy verifica llamada a adapter. | Tres casos ownership en API focal; el Auditor POST debe revisar la dependencia en grupos internos de FastAPI. |
| Validación HTTP daba 415 con cuerpo que no coincidía con el esperado por el test. | El handler congelado serializa `HTTPException` en `error.code`, no en `detail.code`. | Alineé aserciones y respuestas a `error.code`, sin cambiar handler ni OpenAPI F01. | Suite conjunta + contract guard verdes. |
| Dos tests previos de storage T01 fallaron tras adaptar la escritura a chunks. | El rechazo de objeto vacío precedía la evaluación de cuota, y se perdió el seam de fallo de escritura parcial. | Preservé la precedencia de cuota al 100 % y restauré `_write_staged_file` como seam para verificar cleanup real del parcial. | Storage regression T01 **2/2** y suite F02 verde. |
| Fixtures SQLite de pruebas dejaban directorios persistentes. | `shutil.rmtree(..., ignore_errors=True)` ocultaba fallos de cleanup. | `engine.dispose(close=True)`, `rmtree` estricto y `assert not test_root.exists()`. | Smoke de fixture **1 passed**; Architect confirmó cleanup posterior de directorios de esta fase. |
| Primera resolución de PyMuPDF agregó dependencias transitivas ajenas (incluido ONNX Runtime). | Se resolvió una versión 2.x no necesaria para esta fase. | Se fijó `pymupdf>=1.25,<2.0`; lock quedó en 1.28.2. Dependencias F02 añadidas: Pillow 13.0.0 y `python-multipart`; no se añadió RapidOCR. | `uv audit --locked` limpio; no se observa ONNX Runtime/networkx en lock actual. |

## Herramientas y limitaciones de evidencia

`backend/pyproject.toml` y `backend/uv.lock` agregan Pillow, PyMuPDF 1.x y `python-multipart`. No se instaló OCR/RapidOCR ni embeddings; tampoco Docker o servicios externos.

**Concierne de cierre documental:** los archivos `F02-T02-ruff-final.txt`, `F02-T02-mypy-final.txt` y `F02-T02-hygiene-final.txt` conservan corridas anteriores con resultados fallidos (formato/tipos/rutas). Developer reportó ejecuciones posteriores limpias tras las correcciones, pero no actualizó esos artefactos de evidencia antes de esta entrega. Architect registró después `check-hygiene.py` con 0 hallazgos tras normalizar evidencia y limpiar temporales; falta adjuntar evidencia final de Ruff/mypy/higiene en formato actual antes del cierre de tarea por Auditor/Tester.

El reporte no afirma teardown global de `tests/.tmp`: se limpiaron los temporales de F02-T02 verificados y permanecen los históricos `F01-T02`, `F01-T03` y `F01-T04`, ajenos a esta tarea. No se usó `%TEMP%`.

## Ámbito y gates

Cambios de implementación/permanentes: `backend/app/adapters/storage/local_quota.py`, `backend/app/modules/ingestion/{app_factory.py,routes.py,schemas.py,validation.py}`, `backend/pyproject.toml`, `backend/uv.lock`, `tests/unit/ingestion/**`, `tests/integration/ingestion/**` y `reports/implementation/F02/**`. No se tocaron `frontend/**`, `STATE.md`, `docs/sdd/tasks.md`, `backend/app/main.py`, contratos OpenAPI/manifest F01 ni Git. En F02-T02 se usaron gates autorizados G-2, G-4 y G-8; G-5, G-6 escritura y G-7 siguen cerrados.

**Handoff:** lista para Auditor POST (riesgo 3) y Tester independiente. No se declara `PASSED`; cierre depende de ambos dictámenes y de reconciliar los artefactos finales de Ruff/mypy/higiene indicados arriba.

## Addendum Developer — remediaciones Auditor POST (2026-11-21)

Los tres hallazgos POST han recibido correcciones en código y pruebas; el dictamen de Auditor POST y Tester independiente siguen pendientes y Developer no declara `PASSED`.

1. **Multipart / temp del sistema (HIGH):** el endpoint ya no declara `File()`/`Form()` ni llama a `Request.form()`. `ConfinedMultiPartParser` cuenta bytes de archivo antes de que python-multipart escriba el bloque y usa `NamedTemporaryFile(delete=False)` con `dir=storage.root/.incoming`. Rechaza sobre `50_000_000` bytes antes de escribir el bloque que excede. Campos multipart están limitados en cantidad/tamaño. `finally` cierra FormData, elimina staging y libera reserva; el parser elimina parciales también ante error/desconexión. El test de 2 MiB activa una trampa en `tempfile.gettempdir()` y confirma destino en `.incoming`, limpieza y reserva liberada.
2. **Cuota/reserva durante staging:** el adapter tiene reservas incrementales compartidas por root y protegidas por el mismo `RLock`: cuota usada persistente + cargas pendientes + siguiente bloque no puede superar el límite; espacio libre menos el bloque entrante no puede bajar de 2 GiB. El scanner omite del uso contabilizado únicamente archivos `.incoming` cuyo token está activamente reservado; archivos huérfanos se contabilizan. La publicación final usa hardlink/unlink atómico dentro del mismo root y consume la reserva sin copiar/doblar cuota. Errores de cuota/disco abortan parser y dejan cero token/archivo.
3. **Lock de descarga (MEDIUM):** `iter_read()` valida y abre el descriptor con `O_NOFOLLOW`/`O_BINARY` bajo lock, libera el lock antes del primer `yield`, lee por bloques y cierra descriptor en `finally`. Un hilo de métricas termina mientras un consumidor mantiene pausado el iterador.
4. **Precedencia DELETE (MEDIUM):** se eliminó inspección de `original_router`/`_IncludedRouter`. `create_f02_app()` registra con `add_api_route()` el endpoint F02 DELETE en la lista pública antes de los grupos incluidos; la prueba comprueba que la primera ruta DELETE pública del path es F02 y el spy confirma borrado físico/ownership. `main.py`, OpenAPI/manifest y app F01 siguen intactos.

**Evidencia funcional posterior:** remediaciones focales **6/6**; route ownership/temp/contract guard **8/8**; suite F02 **60 passed, 2 skipped**; suite conjunta F00/F01/F02 **165 passed, 3 skipped**. El error anterior de teardown del fixture provenía de un test settings que no cerraba `f02_api.sessions()`; se corrigió a un context manager. La fixture sigue estricta (`dispose(close=True)`, `rmtree` visible y aserción de inexistencia). La evidencia RED/GREEN normalizada está en `evidence/F02-T02-red-auditor-findings.txt` y `evidence/F02-T02-green-auditor-remediations.txt`.

**Handoff actual:** queda pendiente que Tester repita la suite y emita PASSED/NO-PASSED, Auditor confirme remediation de POST-01..03 y se renueven las evidencias finales de ruff/mypy/audit/higiene tras esta última modificación. No se acepta riesgo ni se usa una excepción de G-10.

## Addendum Developer — reserva física incremental (Auditor POST, 2026-11-21)

Se corrigió la ventana de concurrencia entre reservar espacio físico y materializar un bloque multipart. `LocalQuotaStorageAdapter` mantiene un contador `_ROOT_PENDING_DISK_BYTES` independiente de la cuota acumulada, por root y token. Cada reserva comprueba `disk_free - pending_disk_total - incoming_chunk >= reserve`; el `store_stream()` y la promoción también descuentan las reservas físicas todavía pendientes. `ReservedUploadFile.write()` espera a completar el write y `flush` antes de reconocer los bytes materializados. Si ocurre error/cancelación antes de ese reconocimiento, el `finally` del endpoint elimina la reserva física y la de cuota. La cuota de cada chunk ya recibido permanece reservada hasta publicación o liberación.

La prueba `test_incoming_physical_reservations_cover_bytes_before_write_materializes` usa Events, sin sleeps: mantiene una primera reserva de 7 bytes en espera de materialización con free=10/reserve=3 y comprueba que una segunda reserva de 1 byte se rechaza con `DiskReserveProtected`. La prueba de reservas de cuota concurrentes permanece activa.

Verificación tras este cambio: suite focal de adapter/API **37 passed, 2 skipped**; suite F02 completa **61 passed, 2 skipped**; suite combinada F00/F01/F02 **166 passed, 3 skipped**. Ruff check en los tres archivos tocados **0 findings**, Ruff format **3 archivos ya formateados**, `mypy --strict backend/app` **0 issues**, `uv audit --locked` **50 paquetes resueltos, 0 vulnerabilidades conocidas / estados adversos en 49 paquetes** y `check-hygiene.py` **0 findings (P4=0)**. La corrida completa produjo solo la advertencia existente de deprecación de Starlette TestClient/httpx; los skips son por limitaciones de symlink/junction del entorno Windows.

Teardown propio: eliminadas estrictamente las tres carpetas basetemp `f02-t02-pending-disk*` bajo `tests/.tmp/`; quedaron únicamente directorios históricos F01 y temporales previos de F02/Tester que no pertenecen a esta corrida. No hubo escritura fuera de F02 ni uso de `%TEMP%`. Auditor POST y Tester independiente deben revisar esta remediación; Developer no declara `PASSED`.

## Addendum Developer — compensación de borrado físico/DB (Auditor POST-04, 2026-11-21)

RED se reprodujo inyectando un fallo en `Session.commit()` después de que el objeto físico fue borrado. El handler previo intentaba llamar `storage.read(key)` para inferir si debía restaurar, lo que propagaba `FileNotFoundError` y dejaba el archivo ausente. Evidencia: `evidence/F02-T02-red-delete-commit-recovery.txt`.

El handler conserva ahora el resultado booleano de `storage.delete()` y restaura los bytes originales solo cuando el borrado físico se completó. El fallo de commit devuelve `DOCUMENT_DELETE_FAILED` tras rollback y compensación. Si rollback o restauración fallan, devuelve explícitamente `DOCUMENT_DELETE_RECOVERY_FAILED` encadenando el error de recuperación; no borra ni confirma la fila como exitosa. Se añadieron dos pruebas API: (1) commit falla después del unlink y exige status 500, fila intacta, bytes exactos restaurados y cuota usada igual al tamaño original; (2) la escritura de recuperación falla y exige error 500 distinguible `DOCUMENT_DELETE_RECOVERY_FAILED`, fila intacta y ninguna respuesta de éxito.

GREEN final: los dos casos tras las aserciones de cuota **2 passed, 17 deselected**; suite F02 **63 passed, 2 skipped**; suite combinada F00/F01/F02 **168 passed, 3 skipped**. Ruff check **0 findings**, Ruff format **2 archivos ya formateados**, `mypy --strict backend/app` **0 issues** y `check-hygiene.py` **0 findings (P4=0)**. Evidencia: `evidence/F02-T02-green-delete-commit-recovery.txt`. La advertencia deprecada de Starlette TestClient/httpx permanece; no afecta el resultado.

Teardown propio de esta remediación: las carpetas basetemp `f02-t02-delete-*` ya no existen bajo `tests/.tmp`; los fixtures eliminaron estrictamente sus directorios de prueba. Sin uso de `%TEMP%`, sin cambios de Git y sin archivos fuera del ámbito F02. Auditor debe revisar el POST-04 corregido y Tester repetir verificación independiente; Developer no declara `PASSED`.
