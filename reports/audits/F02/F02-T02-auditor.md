# F02-T02 — Auditor PRE: ingesta multimodal, descarga y borrado

**Estado:** READY_WITH_CONCERNS  
**Fecha:** 2026-11-21  
**Fase/tarea:** F02 / F02-T02  
**Riesgo:** 3  
**Alcance:** `POST /api/v1/documents`, `GET /api/v1/documents/{document_id}`, `GET /api/v1/documents/{document_id}/download`, `DELETE /api/v1/documents/{document_id}`; validación de entrada, almacenamiento y control de cuota.  
**Fuentes:** `AGENTS.md`, contrato Auditor, paquete P-02 §2–§6, ADR-002, `backend/app/ports/__init__.py`, `backend/app/adapters/db/models.py`, implementación/reportes T01 y skills `security-audit`, `root-cause-diagnosis`, `performance-review`.

## Activos y fronteras de confianza

Los originales de documentos y sus metadatos son datos privados locales. La frontera de confianza es cada multipart recibido de un usuario autenticado y las claves/document paths que posteriormente usa el servidor. Actores: `admin` y `user`; el `admin` opera sobre todos los documentos y `user` solo elimina los que subió. El paquete requiere lectura/descarga autenticada para ambos roles, validación del contenido hasta 50 MB y liberación de cuota al borrar.

El contrato congelado `StoragePort.store(content: bytes, media_type: str, object_key: str)` recibe bytes completos. El endpoint debe aceptar el archivo en streaming; la interacción con ese puerto merece revisión de memoria para no cargar contenido no acotado antes de comprobar el límite. El máximo contractual de 50 MB limita el tamaño por archivo, pero no por sí solo la concurrencia de solicitudes ni el costo de descompresión/renderizado.

## Hallazgos preventivos

### AUD-F02-T02-PRE-01 — Tamaño real, streaming y cuota bajo concurrencia

- **Activo:** disponibilidad del servicio local y consistencia de cuota.
- **Escenario:** un cliente declara tamaño pequeño y envía más de 50 MB; o múltiples cargas concurrentes superan el límite, agotan memoria/disco, evaden el contador, dejan parciales o consumen la reserva de 2 GiB.
- **Evidencia:** `CORROBORATED` por el contrato P-02 (streaming, máximo 50 MB, cuota y reserva), T01 y el `StoragePort` congelado que acepta `bytes`. Auditoría POST T01 identificó que su lock de cuota es en proceso y no coordina varios procesos backend.
- **Reproducción segura:** con cliente de pruebas local y SQLite aislada, declarar `Content-Length` menor que los bytes enviados; probar 50 MB exactos y 1 byte adicional; ejecutar cargas concurrentes controladas al llegar a cuota/reserva y verificar estado del objeto, cuota y temporales. No levantar listener externo ni usar archivos fuera de `tests/.tmp/`.
- **Impacto:** `413` incorrecto/ausente, presión de memoria o escritura por encima de cuota/reserva, y objetos huérfanos.
- **Probabilidad:** media bajo concurrencia o cliente no confiable.
- **Confianza:** alta en las condiciones contractuales; no existe implementación T02 que permita confirmar un defecto.
- **Cobertura:** limitada, auditoría preventiva.
- **Resultado esperado:** contar bytes realmente leídos antes/durante el almacenamiento y detenerse inmediatamente en `50 MB + 1`; no confiar en cabeceras o nombre/extensión. Alinear la cuota y reserva con T01, limpiar staging ante cada error y mantener el límite explícito de despliegue monoproceso mientras no exista coordinación multiproceso. Si se requiere multiproceso, coordinar un bloqueo/persistencia compartidos antes de habilitarlo.
- **Severidad:** `MEDIUM`.
- **RECOMENDACIÓN:** `REMEDIATE` en T02; mantener requisito operativo monoproceso documentado hasta resolver el lock multiproceso.

### AUD-F02-T02-PRE-02 — Tipo real, archivos engañosos y contenido de texto

- **Activo:** integridad del sistema de documentos y protección de parsers.
- **Escenario:** extensión/MIME elegido por cliente se usa como tipo cierto; un payload de otro formato o binario se guarda/entrega con un tipo permisivo. `.txt`/`.md` no tienen una firma mágica inequívoca.
- **Evidencia:** `CORROBORATED` por el paquete P-02, que enumera PDF, PNG/JPEG/WebP/BMP/TIFF/GIF y HEIC/HEIF condicional, y exige `415` para formato no soportado. La detección debe implementarse en T02.
- **Reproducción segura:** pares de archivos sintéticos pequeños donde extensión/MIME y firma discrepen; probar JPEG truncado, PDF con firma inválida, texto UTF-8 válido, texto con NUL/bytes inválidos y formato no admitido. No usar muestras privadas ni archivos grandes reales.
- **Impacto:** parsers incompatibles pueden fallar o tratar contenido inesperado; tipo/descarga incorrecta amplía exposición al navegador.
- **Probabilidad:** media.
- **Confianza:** alta en la necesidad de validar; no se observó implementación T02.
- **Cobertura:** preventiva.
- **Resultado esperado:** decidir formato por firma/parseo real y consistencia de extensión como señal secundaria; validar UTF-8 y rechazar contenido binario donde se admite texto. Para GIF aplicar el contrato de primer frame; HEIC/HEIF solo cuando el decoder autorizado esté disponible, y devolver error descriptivo si no lo está. Devolver `415 UNSUPPORTED_MEDIA_TYPE` ante discrepancias o truncamiento.
- **Severidad:** `MEDIUM`.
- **RECOMENDACIÓN:** `REMEDIATE` con pruebas por firma y casos engañosos.

### AUD-F02-T02-PRE-03 — PDF/image bombs, dimensiones y costo de procesamiento

- **Activo:** disponibilidad local y seguridad de PyMuPDF/Pillow/decodificadores.
- **Escenario:** archivo pequeño se expande a imagen con dimensiones/píxeles extremos, contiene muchas páginas/frames, recursión/estructura dañada o causa cómputo desproporcionado antes de OCR.
- **Evidencia:** `CORROBORATED` por P-02, que exige mitigaciones de PDF/image bombs y cita límites de páginas y píxeles. T02 valida, pero OCR se implementa en T03.
- **Reproducción segura:** fixtures sintéticos truncados/dañados y metadatos con dimensiones/páginas sobre los límites definidos; probar el rechazo antes de asignación grande o render. No cargar ONNX ni correr OCR real en T02.
- **Impacto:** proceso backend bloqueado, memoria/CPU excesiva o agotamiento de almacenamiento temporal.
- **Probabilidad:** media.
- **Confianza:** alta en amenaza; límites numéricos del paquete aún requieren quedar explícitos en código/tests y acordes a recursos locales.
- **Cobertura:** preventiva; no hay implementación T02 que medir.
- **Resultado esperado:** establecer límites deterministas de páginas, dimensiones/píxeles y frames antes de decodificar/renderizar; tratar warnings de Pillow por pixel limit como rechazo, gestionar errores de parser con respuesta segura y asegurar cleanup en todo camino. Evitar claims de protección por tamaño comprimido solamente.
- **Severidad:** `MEDIUM`.
- **RECOMENDACIÓN:** `REMEDIATE`; llevar límites a constantes/documentación y probar rechazos sin ejecutar OCR.

### AUD-F02-T02-PRE-04 — IDOR al consultar/descargar y borrado con ownership

- **Activo:** originales y metadatos de documentos compartidos.
- **Escenario:** autorización limitada a la UI, se usa un `document_id` ajeno sin comprobar el rol, o un `user` borra un documento subido por otra persona.
- **Evidencia:** `CORROBORATED` por P-02: `GET`/descarga requieren auth `admin|user`; `DELETE` permite al admin cualquiera y al user solo `uploaded_by == current_user.id`, con `403` para el ajeno. Modelo F01 tiene `Document.uploaded_by`.
- **Reproducción segura:** `TestClient(create_f02_app())` con admin, dos users y documentos sintéticos; consultar, descargar y borrar por IDs cruzados, comprobando propietario, respuestas 403/404 definidas y estado de disco/BD sin filtrar existencia de terceros si la política lo requiere.
- **Impacto:** exposición o destrucción irreversible de documentos de otro usuario.
- **Probabilidad:** media si falta una dependencia en ruta o la autorización sucede después de abrir el archivo.
- **Confianza:** alta en el requisito; no hay rutas T02 para inspeccionar.
- **Cobertura:** preventiva.
- **Resultado esperado:** autorización backend por cada endpoint y antes de abrir/leer/eliminar el objeto; admin total, user con acceso de lectura acorde al contrato y borrado exclusivo de propios. Mantener las rutas exactas de P-02 y verificar pruebas negativas y positivas.
- **Severidad:** `HIGH`.
- **RECOMENDACIÓN:** `REMEDIATE` y cubrir IDOR en pruebas HTTP.

### AUD-F02-T02-PRE-05 — Confinamiento de objeto, descarga y borrado real

- **Activo:** integridad de archivos bajo la raíz configurable de storage.
- **Escenario:** nombre original o ruta manipulada se incorpora a `object_key`; una symlink/junction o carrera entre validación y apertura escapa de la raíz; descarga devuelve ruta física o contenido inline activo; borrado de disco y transacción DB divergen.
- **Evidencia:** `CORROBORATED` por `LocalQuotaStorageAdapter` T01, el `StoragePort` y los requisitos de P-02 para descarga segura y borrado físico. La ruta del original proviene de entrada controlada por el cliente y no debe ser clave de storage.
- **Reproducción segura:** usar claves sintéticas con `../`, separadores, UNC y nombre Unicode; sustituir un componente por symlink si el entorno lo permite; forzar error entre borrado de archivo y commit DB; revisar headers con archivo de nombre adversarial.
- **Impacto:** lectura/sobrescritura/borrado fuera de storage, divulgación de ubicación local, archivo huérfano o metadato que ocupa cuota sin objeto.
- **Probabilidad:** media.
- **Confianza:** alta en el escenario; T02 aún no existe.
- **Cobertura:** preventiva. El bloqueo en proceso de T01 no cubre una carrera multiproceso.
- **Resultado esperado:** generar claves del lado servidor, revalidar confinamiento justo al abrir/eliminar, nunca interpolar ruta física a headers/respuestas, usar `Content-Disposition: attachment` con filename saneado, `X-Content-Type-Options: nosniff` y MIME detectado. Definir compensación/orden idempotente entre filesystem y DB para fallos parciales; liberar cuota una sola vez y no ocultar fallo de borrado.
- **Severidad:** `HIGH` para escape de raíz/IDOR; `MEDIUM` para inconsistencia por fallo parcial.
- **RECOMENDACIÓN:** `REMEDIATE` con pruebas de traversal, descarga y rollback/cleanup.

### AUD-F02-T02-PRE-06 — Higiene global concurrente

- **Activo:** política pública P4 (`G-6b`).
- **Escenario:** otra fase en paralelo añade un path de host en contenido F04 mientras el reporte del harness F02 pasa higiene.
- **Evidencia:** `REPRODUCED` en la inspección actual: `check-hygiene.py` reportó un hallazgo en `frontend/src/features/settings/components/PersonalTab.tsx`, ámbito F04. La verificación independiente previa de T01 obtuvo 0 hallazgos antes de este cambio concurrente.
- **Reproducción segura:** ejecutar `uv run --project backend python tools/scripts/check-hygiene.py` en el árbol actual; salida reporta una ruta. No editar F04 desde este encargo.
- **Impacto:** el árbol compartido no satisface P4 mientras persista; un harness F02 no puede corregir legítimamente un archivo del harness F04.
- **Probabilidad:** presente en este snapshot compartido.
- **Confianza:** alta; el comando se ejecutó y observó.
- **Cobertura:** verificación del árbol en este instante, susceptible a cambios del harness paralelo.
- **Resultado esperado:** notificar al coordinador F04/CTO para corregir la ruta y volver a correr higiene global antes del cierre de ola. F02 mantiene P4 en todos los archivos propios y no toca `frontend/**`.
- **Severidad:** `MEDIUM`.
- **RECOMENDACIÓN:** `REMEDIATE` en el harness propietario; no bloquea iniciar implementación F02, pero bloquea afirmar P4 global en este snapshot.

## Controles revisados y límites

- Endpoints verificados contra P-02 §2: `POST /api/v1/documents`; `GET /api/v1/documents/{document_id}`; `GET /api/v1/documents/{document_id}/download`; `DELETE /api/v1/documents/{document_id}`. Responses requeridas: `413 FILE_TOO_LARGE`, `413 STORAGE_QUOTA_EXCEEDED`, `413 DISK_RESERVE_PROTECTED`, `415 UNSUPPORTED_MEDIA_TYPE`; descarga con `Content-Disposition: attachment`; borrado real libera cuota.
- `StoragePort` y columna `Document.uploaded_by` son contratos congelados y deben mantenerse compatibles. No revisar ni proponer cambios a `main.py`, OpenAPI/manifest, frontend, STATE, tasks o Git durante paralelismo.
- No se ejecutaron pruebas de producto, no hay router/validador T02 disponible aún y los escenarios no se consideran defectos presentes.
- G-5 (APIs LLM), G-7 (Docker), fastembed/F03 y Git escritura permanecen fuera de autorización. No se requiere añadir dependencias para el validador salvo que Developer identifique una necesidad aprobada en G-8.

## Dictamen PRE

`READY_WITH_CONCERNS` para iniciar F02-T02: no existe defecto T02 que pueda reproducirse antes de su implementación y las amenazas tienen controles concretos verificables. Antes de avanzar a Tester, Developer debe cubrir límites, formatos, autenticación/ownership, descargas y fallos parciales bajo pruebas HTTP reales con `create_f02_app()` y SQLite aislada. La dependencia monoproceso de cuota de T01 debe permanecer explícita. El hallazgo actual de higiene en `PersonalTab.tsx` pertenece a F04; requiere coordinación paralela y no se corrige desde F02.

## Addendum PRE — precisión de unidad del límite

La revisión del task report de `F02-T02` encuentra que lo interpreta como `50 MiB`, aunque P-02 expresa el máximo como `50 MB` sin declarar unidad binaria. Esto puede permitir un máximo mayor que el contrato si MB se entiende decimal. No es un defecto de implementación (aún no existe) ni bloquea iniciar el trabajo porque la intención es fijar un tope máximo; Architect debe alinear el criterio a 50,000,000 bytes o registrar explícitamente la convención aprobada antes de que Tester codifique el límite esperado.

- **Severidad:** `LOW`.
- **Evidencia:** `CORROBORATED` por la diferencia textual entre el paquete y el task report.
- **RECOMENDACIÓN:** `REMEDIATE` en el task report antes de autorización de Developer; no ampliar el límite aprobado.

**Dictamen PRE confirmado:** `READY_WITH_CONCERNS`, sin bloqueantes de seguridad. Controles de implementación en PRE-01..PRE-06 siguen aplicando.

### Resolución del addendum de unidad

Architect actualizó `F02-T02-task.md` para decir `50 MB` de forma alineada con P-02, retirando `MiB`. Verifiqué la versión corregida. Mantengo recomendación de que Developer implemente un límite exacto y único en bytes y que pruebas cubran el byte límite y el siguiente byte; el hallazgo de discrepancia textual queda resuelto para despacho.

## Revisión POST (estática provisional, funcional pendiente)

**Fecha:** `2026-11-21`  
**Riesgo:** `3`  
**Estado:** `NOT_READY` — remediación requerida antes del cierre. El Tester independiente no emitió dictamen PASSED y detuvo su verificación al comunicarse los hallazgos siguientes. Esta sección no sustituye su dictamen funcional.

### AUD-F02-T02-POST-01 — El parser multipart escribe cargas grandes en el temporal del sistema

- **Escenario:** una solicitud multipart con archivo de más de 1 MiB provoca que el parser estándar de Starlette vuelque el `SpooledTemporaryFile` al directorio temporal predeterminado del sistema antes de que el endpoint reciba `UploadFile` y llame a `LocalQuotaStorageAdapter.store_stream()`.
- **Evidencia:** `CORROBORATED` por el código instalado de `starlette.formparsers.MultiPartParser`: `spool_max_size = 1 MiB`, importación de `tempfile.SpooledTemporaryFile` y creación del archivo multipart con solo `max_size`, sin `dir` confinado. La ruta de endpoint acepta `UploadFile`, por lo que usa el parser estándar. No se ejecutó una carga de diagnóstico durante esta auditoría.
- **Reproducción segura:** inspeccionar el parser configurado y enviar una carga sintética mayor a 1 MiB; observar que el endpoint lee el `UploadFile` ya volcado desde almacenamiento temporal antes de transferirlo al storage configurado. No guardar datos reales ni credenciales.
- **Impacto:** hasta 50 MB de contenido documental puede duplicarse transitoriamente fuera de la raíz de storage/cuota configurada, en el temporal de sistema. Esto contradice la prohibición de escritura en `%TEMP%`, debilita el confinamiento de datos sensibles y deja copias transitorias fuera de las reglas de borrado/cuota del adaptador.
- **Probabilidad:** alta para archivos >1 MiB; el límite aceptado llega a 50 MB.
- **Confianza:** alta en el comportamiento del parser; la ruta de materialización se corroboró estáticamente, sin inspección dinámica del archivo temporal.
- **Cobertura:** suficiente para identificar la ruta de escritura del framework; limitada para medir retención exacta en Windows en escenarios de cancelación/crash.
- **Severidad:** `HIGH` — bloqueante por contradicción con confinamiento explícito y exposición de documentos fuera del storage configurado.
- **RECOMENDACIÓN:** `REMEDIATE` antes de continuar T02. Procesar el multipart en streaming hacia staging dentro de una ubicación autorizada/confinada y sujeta a cuota (o configurar de forma segura un parser equivalente que no use el temporal del sistema). No cambiar una variable global de `tempfile` con concurrencia. Añadir prueba que confirme que una carga >1 MiB no crea archivos fuera de `tests/.tmp/` en tests ni fuera del staging autorizado en runtime.

### AUD-F02-T02-POST-02 — La descarga mantiene el lock del storage durante el envío al cliente

- **Escenario:** `LocalQuotaStorageAdapter.iter_read()` conserva `self._lock` dentro de un `with` que abarca los `yield`; `StreamingResponse` consume ese iterador mientras envía los bytes al cliente.
- **Evidencia:** `CORROBORATED` por inspección estática de `backend/app/adapters/storage/local_quota.py:iter_read` y `backend/app/modules/ingestion/routes.py:download_document`/`body`. No se ejecutó una carrera concurrente.
- **Reproducción segura:** iniciar una lectura con consumidor deliberadamente lento que mantenga el iterador abierto y observar que otra instancia de operación sobre el mismo adapter/root queda esperando el lock; usar datos sintéticos y no iniciar listener externo.
- **Impacto:** un cliente lento puede bloquear storage, cuota, borrado y métricas mientras dure el envío; el bloqueo se extiende fuera de la lectura de disco y depende del ritmo del consumidor.
- **Probabilidad:** media en descargas concurrentes o cliente detenido.
- **Confianza:** alta en el alcance del lock por estructura del generador; no se midió el tiempo de espera dinámicamente.
- **Cobertura:** limitada; falta prueba de concurrencia con iterador retenido.
- **Severidad:** `MEDIUM`.
- **RECOMENDACIÓN:** `REMEDIATE`. Evitar mantener un lock global/root durante el envío de red; adquirirlo solo para validar/abrir el descriptor y mantener un handle seguro durante lectura, o usar coordinación acotada que no bloquee otras operaciones por la duración de la respuesta. Añadir prueba de lectura concurrente y operación de storage.

### AUD-F02-T02-POST-03 — La precedencia depende de una estructura privada de FastAPI

- **Escenario:** `create_f02_app()` identifica y reordena grupos de rutas por `original_router` para hacer prevalecer F02 DELETE sobre el DELETE DB-only de F01. `original_router`/`_IncludedRouter` son detalles internos de FastAPI y no un contrato público estable.
- **Evidencia:** `CORROBORATED` por `backend/app/modules/ingestion/app_factory.py` y `FastAPI 0.165`; el código falla cerrado si no identifica ambos grupos. Los tests de ruta se reportan verdes por Developer, pendientes de re-ejecución independiente por Tester.
- **Reproducción segura:** inspeccionar ruta de arranque bajo versiones compatibles distintas dentro de `fastapi>=0.115,<1.0`; un cambio de wrapper provoca `RuntimeError` y evita iniciar la aplicación de pruebas F02.
- **Impacto:** actualización compatible de FastAPI puede romper la factoría de integración al arranque o reactivar el orden anterior, dejando el borrado físico inoperante en pruebas F02.
- **Probabilidad:** media durante actualización de dependencia; no es explotable por un usuario remoto en la versión instalada actual.
- **Confianza:** alta en el acoplamiento interno; sin prueba de compatibilidad multi-version.
- **Cobertura:** limitada a la versión instalada.
- **Severidad:** `MEDIUM`.
- **RECOMENDACIÓN:** `REMEDIATE`. Preferir un montaje de prueba que no inspeccione atributos privados de wrappers o una extensión explícita y pública; si no es viable por la restricción de mantener intactos contratos globales, limitar y probar la versión de FastAPI y registrar el acoplamiento como deuda técnica concreta sin ocultar el fallo cerrado.

### Controles revisados y evidencia de dependencias

- `uv audit --project backend --locked`: exit 0, resolvió 50 paquetes; no encontró vulnerabilidades conocidas ni estados adversos en 49 paquetes. Evidencia independiente: `reports/audits/F02/F02-T02-uv-audit-auditor.txt`.
- Las evidencias actuales de Architect registran Ruff check 0, formato 12 archivos limpios, `mypy --strict` sin issues y `check-hygiene.py` en 0 hallazgos/P4=0. Las salidas tempranas archivadas conservan sus fallos diagnósticos y no se toman como estado final.
- El resultado reportado por Developer fue 160 aprobadas/3 omitidas, guard contractual 4/4, y F02 focal 55/2; no se verificó independientemente aquí y no se interpreta como dictamen de Tester.
- No se verificó teardown más allá de la información del Architect (no hay procesos activos y solo permanecen temporales históricos F01). Auditor no limpió archivos.
- `backend/app/main.py`, OpenAPI/manifest congelados, frontend y Git permanecen fuera de este ámbito y sin cambios observables en `git diff` para las rutas congeladas.

### Dictamen POST provisional

**Auditor POST:** `NOT_READY` — requiere remediar AUD-F02-T02-POST-01 (HIGH, bloqueante) y evaluar/remediar AUD-F02-T02-POST-02/03 antes del cierre. No se acepta ningún riesgo. La verificación funcional independiente del Tester sigue pendiente; cuando Developer entregue remediación, se requiere revisión Auditor POST actualizada y Tester independiente.

### AUD-F02-T02-POST-04 — La restauración del original falla si el commit de borrado en DB falla

- **Escenario:** el endpoint elimina físicamente el objeto, después el `session.commit()` de los metadatos falla; el bloque de recuperación ejecuta `storage.read(key)` antes de restaurar el contenido original.
- **Evidencia:** `CORROBORATED` por inspección estática de `backend/app/modules/ingestion/routes.py:delete_document`. Tras `storage.delete(key)`, cualquier excepción causa `session.rollback()`; a continuación `storage.read(key)` se llama sin capturar `FileNotFoundError`, por lo que el intento de `storage.store(original, ...)` no ocurre si el unlink físico sí tuvo éxito.
- **Reproducción segura:** inyectar una sesión cuyo `commit()` falle después de que el adapter confirme el borrado; verificar que la fila se recupera mediante rollback y que el objeto permanece presente e íntegro. Usar fixture SQLite y bytes sintéticos bajo `tests/.tmp/`.
- **Impacto:** falla la respuesta de borrado, la fila queda registrada después del rollback pero el archivo original falta; se pierde la disponibilidad del documento y el cliente recibe una excepción distinta al error manejado.
- **Probabilidad:** baja; requiere fallo de persistencia después del borrado del archivo.
- **Confianza:** alta en la secuencia estática; el fallo de commit no se ha reproducido dinámicamente.
- **Cobertura:** limitada para el camino de compensación, que aún necesita una prueba negativa.
- **Severidad:** `MEDIUM` — bloqueante provisional para cierre de T02 hasta que quede probado el camino de compensación.
- **RECOMENDACIÓN:** `REMEDIATE`. Asegurar restauración aunque `storage.read(key)` encuentre el archivo ausente (capturar `FileNotFoundError` y reescribir el original, o diseñar una secuencia de cuarentena/compensación). Añadir una prueba que fuerce el commit a fallar y compruebe bytes exactos del original, metadatos y cuota tras rollback.

**Estado POST provisional tras la nueva observación:** `NOT_READY`. El parser temporal, lock del reader y orden DELETE ya tienen remediación implementada y evidencias de Developer; este hallazgo MEDIUM requiere remediación y prueba dirigida. Auditor espera confirmación de Developer y el informe formal de Tester antes de emitir dictamen POST final.

## Addendum POST — revisión tras mitigaciones y reporte formal de Tester

**Fecha:** `2026-11-21`  
**Estado de Auditor POST:** `NOT_READY` — el hallazgo `AUD-F02-T02-POST-04` sigue bloqueando provisionalmente cierre. Los POST-01..03 y la nueva observación de concurrencia de cuota/disco tienen remediaciones documentadas; el resultado funcional se corrobora con el informe formal Tester.

### Mitigaciones verificadas

- **POST-01, staging fuera del temp del sistema — REMEDIADO:** `ConfinedMultiPartParser` escribe con `NamedTemporaryFile(dir=storage/.incoming)`; prueba de carga >1 MiB intercepta el directorio, instala una trampa en `tempfile.gettempdir()` y verifica cleanup. Tester documenta que no se escribió en `%TEMP%`.
- **POST-02, lock mantenido durante descarga — REMEDIADO:** `iter_read()` valida/abre el descriptor bajo el lock, lo libera antes de ceder bloques; la prueba mantiene pausado el consumidor y comprueba que métricas completa.
- **POST-03, dependencia de `_IncludedRouter` — REMEDIADO:** `create_f02_app()` registra la implementación F02 DELETE por API pública `add_api_route()` y antepone la ruta concreta en la app de pruebas; no inspecciona `_IncludedRouter` ni modifica `main.py`/OpenAPI. Los tests revisan el primer DELETE efectivo y la guardia F01 permanece verde.
- **Reserva física entre chequeo y escritura — REMEDIADA:** contador `_ROOT_PENDING_DISK_BYTES` y ack tras `write`+`flush` cierran la ventana asíncrona; prueba determinista con eventos provoca `DiskReserveProtected` en el segundo token. Developer ejecutó suite completa tras el cambio.

### Verificación independiente de Tester

El informe formal `reports/implementation/F02/F02-T02-tester.md` registra **166 passed, 3 skipped, 0 failed** en la suite completa; `test_contract_guard.py` **4/4**; `check-hygiene.py` **0 hallazgos/P4=0**; basetemps de Tester retirados, fixture de SQLite con cleanup estricto, sin procesos de prueba activos ni escrituras `%TEMP%`. Los tres skips de symlink/junction real se deben a limitación Windows; existe cobertura simulada.

### Hallazgo aún abierto

`AUD-F02-T02-POST-04` permanece `MEDIUM` y bloqueante provisional: el camino compensatorio de DELETE no captura `FileNotFoundError` cuando el commit SQL falla después del unlink. La suite formal actual no ejerce ese fallo. Hace falta corrección y prueba negativa que compruebe archivo exacto, fila DB y cuota tras rollback; después Tester debe rerun la prueba dirigida y decidir su veredicto final.

### Dictamen POST provisional

**`NOT_READY` — remediación requerida solo para AUD-F02-T02-POST-04 antes del cierre.** No se acepta ningún riesgo. El informe Tester confirma la verificación funcional, pero lo deja `NO-PASSED` pendiente de Auditor POST final. Auditor revisará la corrección de compensación y actualizará el dictamen append-only cuando Developer entregue evidencia.

## Addendum append-only — dictamen Auditor POST final

**Fecha:** 2026-11-21  
**Estado:** `READY_WITH_CONCERNS` — sin hallazgos bloqueantes para F02-T02.  
**Alcance:** revalidación de `AUD-F02-T02-POST-01..04`, la reserva física concurrente incorporada durante la remediación, evidencia Developer y reporte formal Tester posterior a POST-04. No se modificaron código, pruebas ni informes de otros roles.

### Revalidación de hallazgos

- **POST-01 — escritura multipart en temp del sistema (HIGH): RESUELTO.** El endpoint usa `ConfinedMultiPartParser` y staging explícito bajo `<PROJECT_ROOT>/data/.incoming`; limita bytes antes de materializar el bloque que excede el máximo y limpia staging/reservas en finalización y error. La prueba de 2 MiB coloca una trampa en `tempfile.gettempdir()` y comprueba staging confinado y cleanup. La suite Tester posterior incluye esta regresión.
- **POST-02 — lock durante streaming de descarga (MEDIUM): RESUELTO.** `iter_read()` abre/valida el descriptor mientras posee el lock, lo libera antes de entregar el primer bloque y cierra el descriptor en `finally`. La prueba pausa el consumidor y demuestra que otra operación de métricas termina sin esperar al stream.
- **POST-03 — precedencia DELETE mediante router privado (MEDIUM): RESUELTO.** `create_f02_app()` registra y antepone la ruta F02 mediante `add_api_route()` público; ya no inspecciona `_IncludedRouter`. La guardia de contratos permanece intacta y Tester obtuvo 4/4.
- **Reserva física concurrente: RESUELTA para el proceso local.** El contador de bytes pendientes por root/token protege la ventana anterior al write materializado; `ReservedUploadFile.write()` confirma luego de `write` y `flush`. La prueba sincronizada por Events comprueba rechazo de la segunda reserva cuando se agotaría el margen reservado. El mecanismo de coordinación es en memoria y presupone una sola instancia de aplicación escritora por raíz de almacenamiento; no ofrece coordinación entre procesos independientes.
- **POST-04 — rollback DB luego de unlink físico (MEDIUM): RESUELTO.** El handler conserva el resultado booleano de `storage.delete()` y, si falla `commit()` tras borrar el objeto, intenta restaurar los bytes originales después de rollback. Evidencia focal: `reports/implementation/F02/evidence/F02-T02-green-delete-commit-recovery.txt`, 2 pruebas aprobadas: fallo de commit conserva fila, bytes exactos y cuota; fallo de recuperación devuelve explícitamente `DOCUMENT_DELETE_RECOVERY_FAILED` sin éxito engañoso. La limitación ante un fallo real de restauración queda expuesta como error explícito y está cubierta, no se clasifica como aceptación del riesgo.

### Verificación independiente y evidencia

El informe formal `reports/implementation/F02/F02-T02-tester.md` ahora contiene el addendum `PENDING_AUDITOR_POST`: suite completa **168 passed, 3 skipped, 0 failed**; compensación DELETE **2 passed, 17 deselected**; `test_contract_guard.py` **4 passed, 0 failed**; higiene **0 findings / P4=0**; teardown sin procesos propios, sin escritura `%TEMP%` y con `tests/.tmp/` conservando solo directorios históricos F01. Los tres skips corresponden a symlink/junction reales no disponibles en Windows; también se informa una advertencia de deprecación Starlette/httpx sin fallo.

La evidencia disponible documenta además `ruff` sin hallazgos, `mypy --strict backend/app` con 0 issues, `uv audit --locked` con 50 paquetes resueltos y sin vulnerabilidades conocidas ni estados adversos en los 49 evaluados, y `check-hygiene.py` con salida 0/P4=0. Los cambios POST-04 no agregan dependencias; la verificación de auditoría de dependencias corresponde a la evidencia final Developer/Auditor registrada para esta tarea.

### Concerns no bloqueantes

1. La reserva y sincronización de cuota/disco son en memoria; despliegues con varias instancias escritoras sobre el mismo root requieren una coordinación interproceso o restricción operacional antes de habilitar ese escenario. El alcance actual es la aplicación local de una sola instancia.
2. Si fallan simultáneamente rollback/reescritura de recuperación, el sistema solo puede reportar `DOCUMENT_DELETE_RECOVERY_FAILED`; queda una intervención operativa posible para reconciliar metadatos y archivo. El camino está explicitado y probado, pero no puede garantizar recuperación frente a un fallo del propio almacenamiento.
3. Los tests de symlink/junction real no corrieron en este Windows; la suite indica cobertura simulada. La advertencia deprecada de Starlette/httpx debería revisarse en una actualización futura compatible.

Estos concerns se registran como recomendaciones pendientes; ninguno se marca `RIESGO ACEPTADO` ni sustituye una decisión de G-10. Para la configuración local de una sola instancia, los hallazgos POST quedan cerrados y no impiden que Tester emita su dictamen funcional.

### Dictamen

**`READY_WITH_CONCERNS` — Auditor POST no identifica bloqueantes pendientes en F02-T02.** La decisión funcional final corresponde a Tester; al momento de este dictamen, su informe permanece `PENDING_AUDITOR_POST`. Auditor no altera ni anticipa el estado `PASSED` de Tester.

### Addendum append-only — cierre formal de Tester

Posterior a este dictamen, Tester actualizó formalmente `reports/implementation/F02/F02-T02-tester.md` a **`PASSED`**. El cierre reporta suite completa **168 passed, 3 skipped, 0 failed**, compensación DELETE **2/2**, guardia de contratos **4/4**, higiene **0 findings / P4=0** y teardown completo, sin procesos propios ni basetemp activo. El estado `PENDING_AUDITOR_POST` arriba describe únicamente el corte temporal previo a ese cierre y queda reemplazado por este registro posterior; el dictamen Auditor `READY_WITH_CONCERNS` no cambia.
