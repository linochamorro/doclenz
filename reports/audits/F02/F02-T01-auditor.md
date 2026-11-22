# F02-T01 — Auditoría de almacenamiento y cuota

## Revisión PRE — antes de autorizar Developer

**Fecha:** `2026-11-21`  
**Fase:** `F02 / P-02`, tarea `F02-T01`  
**Riesgo:** `3`  
**Dictamen PRE:** `READY_WITH_CONCERNS` — sin bloqueantes de diseño; Developer puede iniciar atendiendo los controles abajo.  
**Skills:** `security-audit` y sus lentes pertinentes de entradas/archivos, autorización, secretos/criptografía, privacidad, backup/destrucción y dependencias; `root-cause-diagnosis` y `performance-review` leídas para preparar diagnóstico y medición aplicables.  
**Cobertura Git:** árbol de trabajo inspeccionado; no se inspeccionaron todos los refs ni el historial completo.

### Alcance, activos y límites

- Activos: documentos originales y sus metadatos, cuota/configuración de almacenamiento, identidad y hashes de integridad, y respaldos locales.
- Fronteras: API local FastAPI con sesión F01 (Bearer o cookie); usuarios `admin` y `user`; ruta de almacenamiento configurada por admin; SQLite con WAL; ola paralela con harness F04 que escribe en `frontend/`.
- Fuentes: `P-02-ingestion-ocr-profiles.md`, `F02-T01-task.md`, `ADR-001-dual-storage-sqlite-and-pgvector.md`, `ADR-002-local-ocr-and-hybrid-search.md`, `03-data-model-and-storage-contract.md`, `04-api-and-component-contract.md`, `StoragePort`, modelos SQLAlchemy, settings/dependencies/auth F01, `.env.example`, `backend/pyproject.toml` y controles de higiene.
- Estado de implementación: todavía no existen adaptador `backend/app/adapters/storage/` ni módulo `backend/app/modules/settings/`. No se inicia ni valida un servicio en esta revisión PRE. Los resultados son condiciones de diseño corroboradas por requisitos, no defectos de código reproducidos.
- Límites: no se leyó `.env`, no se inspeccionaron datos locales, no se escribieron archivos fuera de este reporte, no se instalaron dependencias ni se iniciaron servicios.

### AUD-F02-T01-PRE-01 — Confinamiento de rutas, symlinks y nombres de objetos

- **Activo:** integridad y confidencialidad de documentos y del sistema de archivos local.
- **Escenario:** `object_key`, nombre recibido, raíz configurada o un directorio intermedio controlado por el usuario atraviesa el destino mediante `..`, ruta absoluta/UNC/drive, symlink o junction; una operación de escritura, lectura o borrado modifica archivos fuera de `storage_path`.
- **Evidencia:** `CORROBORATED` como riesgo de diseño. P-02 exige ruta configurable, `Path.resolve()` y barrera estricta; el `StoragePort.store/read/delete` recibe claves de objeto y la implementación F02 aún no existe. La ruta cruda del nombre de archivo no debe convertirse en ruta física.
- **Reproducción segura:** en pruebas unitarias, suministrar claves sintéticas con traversal, ruta absoluta, drive/UNC y symlink/junction a un directorio hermano; afirmar rechazo sin mutar archivos externos. No usar una ruta real del host ni escribir fuera del fixture temporal permitido.
- **Impacto:** lectura/escritura/borrado arbitrario de archivos por una operación de documentos; posible pérdida de datos o exposición local. **Probabilidad:** media si se confía en claves o se valida solo el string. **Confianza:** alta en el escenario, no hay implementación aún. **Cobertura:** limitada al diseño previo.
- **Resultado esperado:** almacenar con identificadores UUID generados por el servidor y extensiones validadas; rechazar cualquier clave con componentes ascendentes, raíz absoluta, drive o UNC; resolver raíz y destino y verificar que el destino queda estrictamente bajo la raíz canónica; validar symlinks/junctions en raíz, padre y destino. Donde la plataforma lo permita, evitar seguir enlaces durante apertura/borrado; repetir validación inmediatamente antes de la operación sensible para reducir TOCTOU. Rechazar raíz del sistema/protegida, raíz de volumen y destinos no escribibles; errores no deben filtrar paths absolutos.
- **Recomendación:** `REMEDIATE` con pruebas unitarias para rutas y links, incluida detección cuando el SO de prueba no permite crear symlink. El servicio no debe omitir la barrera al leer o borrar una clave previamente guardada.

### AUD-F02-T01-PRE-02 — Invariantes de cuota, reserva real y operaciones concurrentes

- **Activo:** disponibilidad de la unidad configurada y capacidad de almacenar documentos válidos.
- **Escenario:** solicitudes simultáneas calculan el mismo `used_bytes`/espacio libre y ambas aceptan; se excede la cuota o se consume la reserva de 2 GiB. Un cambio de `quota_mb` por admin queda por debajo del uso actual o el cálculo mide el volumen equivocado.
- **Evidencia:** `CORROBORATED` por los invariantes de P-02 y el modelo `SystemSettings` (`quota_bytes >= 512 MiB`). El default actual es 2048 MiB; la reserva de disco exigida es adicional y la unidad correcta es el volumen real del destino final. SQLite está configurado con transacción inmediata, pero una reserva que incluya bytes aún no persistidos necesita coordinación con las operaciones de filesystem.
- **Reproducción segura:** pruebas de dominio con cuota simulada y funciones de disco inyectadas: mínimo 512 MiB, aviso al alcanzar 85 %, rechazo `413 STORAGE_QUOTA_EXCEEDED` al exceder 100 %, y `413 DISK_RESERVE_PROTECTED` cuando `free_bytes - incoming_bytes < 2 * 1024^3`. Probar dos reservas concurrentes cercanas al límite y ajuste de cuota menor al uso sin eliminar datos.
- **Impacto:** disco agotado, corrupción/fracaso de otros procesos locales, cuota reportada erróneamente o aceptación de una carga que debía ser rechazada. **Probabilidad:** media con usuarios concurrentes o comprobación no atómica. **Confianza:** alta en los invariantes requeridos. **Cobertura:** limitada, sin adaptador.
- **Resultado esperado:** evaluar el espacio libre en el volumen de la ruta canónica y exigir que la reserva permanezca después de cada escritura; aplicar la cuota antes de reservar y confirmar la reserva bajo exclusión mutua/contador transaccional que cubra bytes entrantes, con revalidación antes de promover el archivo. Si una escritura falla, liberar la reserva y borrar el parcial. `warning_active` debe activarse en `usage_ratio >= 0.85`. Cambiar la cuota nunca debe borrar ni mover objetos; rechazar o impedir nuevas cargas mientras el uso supere el límite resultante. Errores al medir espacio deben fallar cerrados, no reportar espacio infinito.
- **Recomendación:** `REMEDIATE` y demostrar límites con casos exactos (85 %, 100 %, reserva justo igual/menor) y concurrencia. Documentar la regla de ajuste de cuota en el reporte Developer.

### AUD-F02-T01-PRE-03 — Respaldo consistente, verificable y con datos mínimos

- **Activo:** disponibilidad e integridad de metadatos, perfiles y documentos, más hashes de credenciales almacenados en la BD.
- **Escenario:** copiar directamente el archivo `.db` SQLite durante WAL produce respaldo inconsistente; un archivo parcial se presenta como exitoso, la verificación confía solo en una lista de nombres, o el respaldo exporta `password_hash`, secretos, sesión o `.env`.
- **Evidencia:** `CORROBORATED` por P-02, que pide exportación consistente de metadatos/perfiles e integridad de archivos, y por `ADR-001`/el engine F01 que activan WAL. No existe implementación de backup en T01.
- **Reproducción segura:** integración con SQLite temporal bajo `tests/.tmp/`: crear metadatos y objetos sintéticos, ejecutar el backup mediante la API autorizada, verificar que el snapshot abre/valida y que el digest detecta un objeto alterado o ausente. Inspeccionar que el payload no exporta `password_hash`, claves ni sesiones.
- **Impacto:** respaldo irrecuperable o divulgación de datos de autenticación/archivos. **Probabilidad:** media si se hace copia de archivo cruda o serialización general del ORM. **Confianza:** alta en riesgo; cobertura de implementación no disponible.
- **Resultado esperado:** usar la API de backup/snapshot consistente de SQLite para incluir WAL; publicar el resultado solo tras finalizar y validar, con escritura temporal dentro del destino autorizado y renombrado atómico, limpiando parciales ante fallo. Manifest con rutas relativas permitidas, tamaños y SHA-256 de objetos; verificar hash y existencia sin revelar paths. Excluir credenciales/secretos y datos no requeridos por el contrato de respaldo. Comprobar espacio suficiente sin consumir la reserva de 2 GiB.
- **Recomendación:** `REMEDIATE`; el reporte debe aclarar qué entidades se exportan y cómo se restaura/verifica, sin afirmar restaurabilidad que no haya probado Tester.

### AUD-F02-T01-PRE-04 — RBAC y separación de harnesses/contratos F01

- **Activo:** control administrativo sobre la raíz/cuota/backup y estabilidad de contratos durante la ejecución paralela con F04.
- **Escenario:** se permite `PATCH settings` o `POST backup` a `user`, la UI es el único control, o los routers F02 se agregan a `main.py`/OpenAPI global mutado, causando colisión con F04 y fallo de `test_contract_guard.py`.
- **Evidencia:** `CORROBORATED` por contrato P-02: GET/PATCH settings y POST backup son admin-only; durante paralelismo están congelados `main.py`, OpenAPI/manifest F01, `frontend/**`, estado/roadmap y Git en escritura. El uso esperado de `create_f02_app()` permite un montaje aislado. Los routers F02 aún no existen.
- **Reproducción segura:** `TestClient(create_f02_app())` con identidades admin/user y SQLite real aislada; comprobar `403` a mutaciones/settings/backup para user y el acceso admin permitido. En prueba separada importar el `app` F01 y comprobar que el hash/guardia OpenAPI original sigue sin drift. Sin listener ni Docker.
- **Impacto:** usuario no autorizado cambia destino/borrado o crea respaldo; o la fase F04 pierde su contrato compilable por un cambio compartido. **Probabilidad:** media si se omite dependency en ruta o se edita una superficie congelada. **Confianza:** alta en reglas y separación. **Cobertura:** limitada antes de implementación.
- **Resultado esperado:** aplicar `require_admin` en servidor en cada ruta mutante y de backup; no confiar en controles visuales. Montar routers solo desde `backend/app/modules/ingestion/app_factory.py:create_f02_app()` para integración, sin modificar `backend/app/main.py`, `openapi-v1.json`, manifest ni frontend. Preservar `test_contract_guard.py` verde.
- **Recomendación:** `REMEDIATE` y hacer que los tests cubran acceso permitido/denegado; no introducir dependencia o escritura fuera del ámbito F02.

### AUD-F02-T01-PRE-05 — Regresión P4 de referencias JSON y ruta host dentro del OpenAPI

- **Activo:** higiene pública y protección contra publicar paths de host en artefactos/versionado (`G-6b`, `P4=0`).
- **Escenario:** el scanner excluye todo OpenAPI por su referencia local a componentes y deja pasar un path de host incrustado en el mismo contenido; o la prueba escribe rutas reales/fixtures fuera de `tests/.tmp/`.
- **Evidencia:** `CORROBORATED` por el concern de F01-T04 y el requerimiento explícito de P-02 para la regresión negativa bajo `tests/unit/ingestion/test_hygiene_openapi_regression.py`. El scanner actual limita la excepción al artefacto OpenAPI y su prueba unitaria persistente presente cubre pointer positivo; el caso negativo dentro del mismo contenido quedó recomendado como `LOW / DEFER` al cierre de F01.
- **Reproducción segura:** invocar la función pura `find_content_issues` con (1) contenido OpenAPI sintético con una referencia JSON Pointer válida y path relativo exacto que debe aceptarse, y (2) el mismo contenido más una ruta host Windows/UNC sintética que debe producir `host path`. No escribir fixture en disco ni usar ruta real.
- **Impacto:** regresión en whitelist puede filtrar ubicación del host en repo público o CI. **Probabilidad:** baja si excepción permanece por ruta exacta; **Confianza:** alta en la recomendación. **Cobertura:** comportamiento actual corroborado en F01, no prueba nueva ejecutada en este PRE.
- **Resultado esperado:** conservar la excepción exacta para el archivo OpenAPI y añadir ambos casos como regresión en la prueba F02 especificada, con ruta host sintética construida sin incrustar un host real; la prueba debe detectar el caso negativo en el mismo artefacto.
- **Recomendación:** `REMEDIATE` en F02-T01 según P-02. No ampliar la excepción del scanner a directorios/tipos de archivo.

### Controles transversales y gates

- Auth F01 valida sesión y ofrece `require_admin`; settings/backup deben aplicarlo en backend. No se deben copiar credenciales, claves de `.env` ni rutas reales a logs/reportes.
- Configuración actual expone `storage_path` y `storage_quota_mb` con cuota mínima 512 MB; `.env.example` mantiene defaults no secretos. No se leyó `.env`.
- El backend actual declara dependencias base de F01. F02-T01 no necesita OCR pesado para storage; cualquier adición deberá estar en G-8 y reflejarse/auditarse en `uv.lock`. No descartar HIGH/CRITICAL como informativos.
- No se necesitan Docker, APIs LLM, `fastembed`, red ni servicios para esta tarea. SQLite de integración debe residir bajo `tests/.tmp/` y limpiarse.
- Durante paralelismo no escribir Git, frontend, `main.py`, contratos F01, `STATE.md` ni `docs/sdd/tasks.md`.
- No se ejecutó producto, se modificó ningún archivo congelado ni se comprobó un flujo en servicio real.

## Dictamen PRE

`READY_WITH_CONCERNS`. Los controles son condiciones verificables de implementación, no defectos presentes: no hay código F02 de storage/settings para reproducirlos. No hay decisión material ausente ni gate que impida iniciar T01. Developer puede comenzar tras registrar este dictamen en `F02-T01-task.md`, atendiendo PRE-01..05. La autorización de implementación no sustituye la revisión Auditor POST posterior a Tester.


## Revisión POST — después de la verificación funcional

**Fecha:** `2026-11-21`  
**Riesgo:** `3`  
**Cobertura:** revisión estática de implementación y artefactos de prueba; no se volvió a ejecutar código de producto.  
**Verificación funcional recibida:** Tester comunicó suite backend unit + integración F02 con `96 passed, 2 skipped, 0 failed` y guard de contrato + regresión con `6 passed, 0 failed`. El reporte formal `F02-T01-tester.md` seguía pendiente al emitir esta sección. Las dos omisiones corresponden a symlink/junction no disponibles en el entorno Windows.  
**Dependencias:** `uv audit --locked`: `0` vulnerabilidades conocidas en 46 paquetes; `pnpm audit --lockfile-only`: `0` vulnerabilidades conocidas. No hay hallazgos HIGH/CRITICAL que dictaminar.  
**Higiene:** el reporte del Tester indica tres hallazgos globales en archivos F04; quedan fuera del ámbito F02 y no fueron modificados. El Developer documenta que la higiene global estaba en cero tras normalizar artefactos F02 y volvió a fallar por contenido posterior del harness F04. No afirmo P4 global cero durante la ola paralela.  
**Cobertura Git:** solo árbol de trabajo; no se inspeccionaron todas las refs ni el historial completo. No se hicieron escrituras Git.

### Controles revisados

- Las rutas de settings y respaldo usan `require_admin` en backend. Las pruebas de integración reportadas comprueban denegación para `user` en lectura/modificación de settings y backup.
- `LocalQuotaStorageAdapter` canonicaliza la raíz, rechaza traversal/nombres peligrosos y puntos de reanálisis, verifica archivos regulares, usa staging con creación exclusiva, lock por raíz dentro del proceso, hashes SHA-256 y fallos cerrados al medir disco. Hay pruebas reportadas de cuota mínima, 85 %, 100 %, reserva, errores de medición, escritura concurrente entre instancias del mismo proceso y limpieza ante fallo.
- Las comprobaciones OpenAPI cubren referencia JSON Pointer positiva y ruta host sintética negativa en el mismo contenido. El montaje de settings es por `create_f02_app()` y el Tester informa que el guard de contratos F01 se mantiene verde.
- La serialización del respaldo selecciona columnas explícitas y omite `password_hash`, sesiones y ruta física. El ZIP se verifica estructuralmente antes de publicación y los objetos se verifican contra tamaño/hash; el alcance declarado es exportación de metadatos y verificación de objetos, no backup restaurable.
- En los archivos F02 revisados no encontré rutas absolutas reales del host ni secretos. No leí `.env`, no inspeccioné datos locales ni escribí fuera de este reporte.

### AUD-F02-T01-POST-01 — El snapshot de metadatos y el manifiesto de objetos no comparten una instantánea

- **Activo:** integridad y trazabilidad del respaldo local de metadatos/documentos.
- **Escenario:** durante `POST /api/v1/settings/backup`, una carga, eliminación o edición cambia documentos después de `_sqlite_snapshot()` y antes de `_object_manifest()`. El ZIP puede contener metadatos obtenidos desde un snapshot y un manifiesto construido desde una consulta posterior; también se verifica el objeto en el sistema de archivos en un momento distinto. El manifiesto podría omitir/incluir documentos distintos a los reflejados en `metadata.json`, aunque cada objeto enumerado pase individualmente el hash.
- **Evidencia:** `CORROBORATED` por `backend/app/modules/settings/backup.py`: `_sqlite_snapshot()` confirma la transacción y captura SQLite mediante otra conexión; después `_object_manifest()` consulta `Document` desde la sesión viva y verifica sus objetos, sin ID de snapshot ni coordinación de escrituras. P-02 exige exportación consistente de metadatos/perfiles y verificación de integridad de archivos presentes, sin especificar un backup restaurable completo.
- **Reproducción segura:** revisión de la secuencia anterior; no se ejecutó una carrera ni se mutaron datos. Tester informa pruebas de integridad de un objeto estático, no una carrera concurrente durante el respaldo.
- **Impacto:** el artefacto de respaldo puede reflejar estados temporalmente distintos y su manifest no correlacionar 1:1 con metadatos exportados. No se observó divulgación de secreto ni pérdida en la base viva; el alcance requerido no promete restauración integral.
- **Probabilidad:** baja a media, condicionada a mutaciones concurrentes durante la ventana del respaldo local.
- **Confianza:** alta en la diferencia de ventanas de lectura; no reproducida dinámicamente.
- **Cobertura:** limitada para carreras; suficiente para detectar el desacoplamiento estructural entre las dos lecturas.
- **Resultado esperado:** derivar IDs, claves y hashes del manifest desde el mismo snapshot SQLite usado para `metadata.json`, y coordinar cambios de filesystem durante la generación; alternativamente, documentar/versionar una ventana de consistencia y verificar antes de publicar que la revisión/IDs no cambió. Mantener explícito que el ZIP no incluye originales ni es un backup restaurable mientras eso siga siendo cierto.
- **Severidad:** `MEDIUM`.
- **RECOMENDACIÓN:** `REMEDIATE` en una tarea futura de backup/consistencia; no bloquea F02-T01 dado el alcance exacto de P-02 (exportación de metadatos + verificación de archivos, sin promesa de restauración), pero el límite debe permanecer documentado.

### Limitaciones y dictamen POST

- Los dos skips significan que symlink/junction real no se probó en este Windows; se observó cobertura simulada determinista, que no sustituye completamente la validación del comportamiento del sistema operativo.
- La prueba concurrente de cuota cubre instancias en un proceso. El lock es `threading.RLock` en memoria, por lo que no serializa más de un proceso backend; el modo soportado/configurado en P-02 para la aplicación local debe permanecer en un único proceso mientras ese modelo no cambie.
- El reporte formal del Tester estaba pendiente al momento de esta auditoría, aunque su resultado independiente fue comunicado al Architect; se requiere conservar el informe antes del cierre de T01.
- No se ejecutó ni instaló una herramienta adicional, no se usó Docker, API LLM ni Git de escritura.

**Dictamen Auditor POST:** `READY_WITH_CONCERNS` — sin hallazgos bloqueantes para F02-T01 bajo el alcance aprobado de P-02. Concierne la coordinación temporal del manifest (MEDIUM, recomendación de remediación futura) y la dependencia de ejecución monoproceso para serializar la cuota. La aceptación funcional pertenece al Tester y queda pendiente hasta que su reporte formal se incorpore. No se acepta ningún riesgo ni se modifica el dictamen PRE.

### Addendum de verificación documental posterior

Tras incorporar el dictamen POST ejecuté el control de higiene global sobre el árbol de trabajo: reportó `4` hallazgos, todos en superficies F04 (`F04-T03-green.txt`, `F04-T03-red.txt`, `t03-query.test.tsx`, `t03-search.test.tsx`). Esta evidencia posterior corrige el conteo comunicado previamente como tres hallazgos; no cambia el alcance del dictamen sobre F02 y no se modificaron esos archivos. El reporte formal del Tester sigue siendo requisito documental antes de cerrar T01.

### Addendum de recepción del informe Tester y verificación final

Recibí y revisé el reporte formal `reports/implementation/F02/F02-T01-tester.md`, con dictamen `PASSED`. Sus evidencias registran `96 passed, 2 skipped, 0 failed` y `6 passed, 0 failed` para el guard de contratos/regresión OpenAPI. Ejecuté la comprobación final `python tools/scripts/check-hygiene.py`: `0 findings`, `P4=0`. La auditoría `uv audit --locked` y `pnpm audit --lockfile-only` ya registradas no reportaron vulnerabilidades conocidas.

**Teardown, verificación independiente:** no observé procesos activos de `pytest`, `uv` o `check-hygiene` asociados al proyecto. Sin embargo, `tests/.tmp/` contiene artefactos remanentes `settings-api-*` y `probe.sqlite` junto con directorios históricos F01. Por tanto, confirmo ausencia de procesos, pero no puedo confirmar que todo el material temporal de F02 haya sido retirado. El Tester declara teardown de sus basetemp dedicados; la inspección posterior muestra residuos fuera de esos basetemp. Se requiere que Architect/Developer determine y limpie de forma segura los residuos atribuibles a F02 antes de declarar teardown global en cero; este Auditor no elimina archivos.

**Dictamen:** `READY_WITH_CONCERNS` continúa válido, sin bloqueantes de seguridad bajo el alcance P-02. El hallazgo MEDIUM de consistencia temporal DB/manifest permanece como recomendación no bloqueante. El resultado funcional del Tester y P4=0 quedan confirmados; teardown total queda pendiente por los residuos identificados.

### Corrección append-only — limpieza posterior de temporales F02-T01

Architect confirmó y la inspección actual corrobora que retiró únicamente los temporales dedicados a F02-T01 (`settings-api-*` y `probe.sqlite`). En `tests/.tmp/` solo permanecen los directorios históricos `F01-T02`, `F01-T03` y `F01-T04`, preservados. No hay procesos activos de pytest/uv del proyecto. La suite final independiente del Tester continúa registrada como `PASSED` (96 passed, 2 skipped; guard/regresión 6 passed), y su evidencia registra hygiene en `0 findings / P4=0`.

Con esto queda resuelta la preocupación de teardown sobre los artefactos temporales propios de T01; no se requiere borrar los temporales históricos F01 en esta tarea. Distinción temporal de higiene global: una nueva corrida posterior a esa evidencia detectó un hallazgo actual en `frontend/src/features/settings/components/PersonalTab.tsx`, ajeno al ámbito F02. Por tanto, el `0 findings` corresponde a la verificación final del Tester para T01, mientras que la última observación del árbol completo durante la ola paralela es `1` hallazgo F04. No se modificó frontend. El dictamen `READY_WITH_CONCERNS` sigue vigente, sin bloqueantes de seguridad para T01.
