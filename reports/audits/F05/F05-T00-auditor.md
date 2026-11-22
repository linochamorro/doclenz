# F05-T00 — Auditoría de seguridad (riesgo 3)

- **Tarea:** `F05-T00` — ingesta por lote desde carpeta local (`RF-02b`, `admin` y `user`) + aislamiento del estado global OCR de `F02`.
- **Paquete:** `docs/sdd/packages/P-05a-integration-batch-e2e.md` · **Criterio auditado:** `CA-04` (PRE + POST).
- **Rol:** Auditor independiente. No implementa correcciones, no cierra tareas, no emite `PASSED`/`NO-PASSED` y no acepta riesgos en nombre de Lino.
- **Fecha:** `2026-11-22` · **Higiene:** `P4 = 0` (todas las rutas se expresan como `<PROJECT_ROOT>/...` o relativas; sin secretos ni rutas absolutas del host).
- **Modo:** `append-only`. Esta entrega registra únicamente la **Revisión PRE**; la revisión POST se añadirá como addenda tras la verificación funcional independiente.
- **Límites de la sesión:** sin Docker, sin APIs LLM reales (`G-5`), sin Git remoto/`push`, sin directorios temporales del SO y sin escrituras fuera de este reporte. Comandos Git ejecutados: solo lectura.

---

## Revisión PRE (2026-11-22)

### 0. Alcance, método y cobertura

**Fuentes leídas íntegramente:** `AGENTS.md`, `STATE.md` (solo lectura), `.agents/roles/auditor.md`, `docs/sdd/packages/P-05a-integration-batch-e2e.md` (`CA-02`, `CA-04`), `reports/implementation/F05/F05-T00-task.md`, `docs/sdd/spec.md` (`RF-02`, `RF-02b`, `RF-09`), `docs/architecture/04-api-and-component-contract.md`, `.agents/skills/security-audit/SKILL.md` y `security-lenses.md` (catálogo global `agents/skills/security-audit/references/`), además del código actual de ingesta, OCR, almacenamiento y dominio indicado en el encargo.

**Estado de la implementación:** búsqueda exhaustiva en `backend/` sin coincidencias para `import-folder`, `import_folder`, `folder_path`. Por tanto, la revisión evalúa el **diseño propuesto** en `F05-T00-task.md` y los **controles ya implementados** que deben reutilizarse; no hay comportamiento en ejecución que auditar todavía. La evidencia de las condiciones es `INDICATIVE` (brecha de diseño) o `CORROBORATED` (patrón de código existente que debe replicarse o que demuestra el riesgo). No se ha emitido ningún veredicto de prueba.

**Cobertura Git:** rama `main`, `HEAD = ecd7feb`, con 3 archivos de gobernanza modificados (`AGENTS.md`, `STATE.md`, `docs/sdd/tasks.md`) y 2 rutas sin seguimiento (`docs/sdd/packages/P-05a-integration-batch-e2e.md`, `reports/implementation/F05/`) en el árbol de trabajo. El escaneo cubrió **`HEAD` + índice/árbol de trabajo** (estado actual del código fuente). **No cubrió `refs` ni historial completo** (no se inspeccionaron commits anteriores ni otras ramas). No se realizaron escrituras Git ni `push`.

**Lentes aplicadas:** autorización y aislamiento; entradas, salidas y archivos; secretos y redacción de errores; APIs e integraciones; dependencias y configuración (solo en la medida en que afecta a la nueva superficie).

---

### 1. Condiciones previas (PRE)

#### PRE-01 — Traversal y lectura arbitraria de archivos locales vía `folder_path`

- **Activo:** confidencialidad del sistema de archivos local del servidor y de los documentos ya almacenados (`.env`, base de datos, catálogo de perfiles, archivos de otros directorios).
- **Escenario:** un `user` autenticado (o un atacante que controle esa sesión mediante XSS/vector equivalente) envía un `folder_path` con UNC (`\\\\host\\share`), dispositivo/extendido (`\\\\.\\`, `\\\\?\\`), unidad alternativa, raíz de volumen, 8.3 corto, o una ruta que tras canonicalización resuelve a un directorio protegido. El diseño propone una **denylist** por ejemplos («`Windows/System32`, `/etc`, `/proc`, raíz de disco»), que no cubre esas formas ni exige comparación de prefijo real. Si los archivos resultantes pasan los controles de `RF-02`, se convierten en documentos consultables y descargables por todo el equipo.
- **Evidencia:** `INDICATIVE` — ni `P-05a` ni `F05-T00-task.md` definen algoritmo de canonicalización, allowlist ni rechazo explícito de UNC/dispositivo/unidad alternativa; `CORROBORATED` — no existe validador de `folder_path` en `backend/`, y el único patrón seguro presente es `_validate_storage_root` en `<PROJECT_ROOT>/backend/app/adapters/storage/local_quota.py` (rechaza `..`, raíz de volumen, `SystemRoot`/`ProgramFiles`, `/etc`, `/usr`, `/var`, `/proc`, `/sys`, `/dev`, `/boot` y reparse points).
- **Impacto:** lectura local arbitraria con **exfiltración persistente**: el contenido sensible se materializa como documento indexado, visible en búsquedas y descargable por los 4 miembros.
- **Probabilidad:** `MEDIA` (requiere autenticación, pero el rol `user` está expresamente autorizado y el parámetro es totalmente controlado por el cliente).
- **Confianza:** `ALTA` en la brecha de diseño; `MEDIA` en la explotabilidad concreta.
- **Severidad:** `HIGH`.
- **RECOMENDACIÓN:** `REMEDIATE`.
- **Cobertura:** `SUFFICIENT` para diseño y código existente; `LIMITED` para ejecución (sin implementación).
- **Resultado esperado (verificación POST):** el endpoint rechaza con código estable UNC, dispositivo/`\\?\\`, unidad alternativa, raíz de volumen y rutas protegidas tras `resolve(strict=True)`; se prefiere **allowlist** (raíz configurada o directorios permitidos) sobre denylist; comparación por `relative_to` sobre la raíz real; `folder_path` sin NUL/controlchars y con longitud acotada; batería de casos negativos en `tests/`; ninguna ruta del host aparece en la respuesta.

#### PRE-02 — Symlinks/junctions dentro del árbol y TOCTOU validación↔lectura

- **Activo:** el confinamiento del árbol importado y la integridad de lo que se valida.
- **Escenario:** la carpeta raíz o cualquier entrada es symlink/junction (incluidas las junctions de Windows bajo `AppData`) que apunta fuera; o se sustituye el enlace entre validar y leer. Con `os.walk(followlinks=True)` o `open()` directo se sigue el enlace y se importa contenido externo, burlando PRE-01. Una junction intermedia en la propia ruta del `folder_path` produce el mismo efecto antes de entrar al bucle.
- **Evidencia:** `INDICATIVE` — la tarea exige «anti-symlinks que salgan de la raíz» pero no especifica resolución real, comparación de prefijo ni lectura con `O_NOFOLLOW`; `CORROBORATED` — `local_quota.py` ya expone `_is_reparse_point`, `_path_is_within`, `os.walk(..., followlinks=False)` en `_used_bytes()` y `os.open(..., O_NOFOLLOW)` en `read()`/`verify_object()`, patrones que el lote debe reutilizar.
- **Impacto:** equivalente a PRE-01, con la agravante de que el denylist de PRE-01 queda eludido por un enlace situado en una ruta aparentemente legítima.
- **Probabilidad:** `MEDIA`.
- **Confianza:** `ALTA` (el patrón correcto existe en el proyecto y no se ha prescrito su uso para esta superficie).
- **Severidad:** `HIGH`.
- **RECOMENDACIÓN:** `REMEDIATE`.
- **Cobertura:** `SUFFICIENT` (diseño + patrones existentes); `LIMITED` (ejecución).
- **Resultado esperado:** `root_real = Path(folder_path).resolve(strict=True)` y cada entrada resuelta con `relative_to(root_real)`; rechazo de cualquier reparse point en la ruta y en el árbol; lectura desde **staging** confinado con `O_NOFOLLOW`; pruebas con symlink interno (permitido), symlink externo (rechazado) y junction intermedia.

#### PRE-03 — DoS por enumeración: cantidad, bytes totales y presupuesto de tiempo

- **Activo:** disponibilidad del servicio local y estabilidad de CPU/RAM/base de datos.
- **Escenario:** una carpeta con decenas de miles de archivos pequeños, o con nombres muy largos, dispara una iteración sin límite de cantidad. El diseño acota la profundidad a 5, pero no define `max_files`, `max_batch_bytes` ni presupuesto de tiempo/OCR por archivo o por lote. Cada imagen/PDF escaneado puede costar hasta ~3 s de OCR y además genera fragmentos (*chunks*) e indexación híbrida.
- **Evidencia:** `INDICATIVE` — `P-05a`, `CA-02` y `F05-T00-task.md` aclaran profundidad y tamaño por archivo, pero no mencionan límite de archivos, bytes agregados ni timeout; `CORROBORATED` — `LocalOcrAdapter` no impone timeout de inferencia y sus topes (`_MAX_PAGES = 100`, `_MAX_RENDER_PIXELS = 40_000_000`) son **por documento**, no por lote.
- **Impacto:** bloqueo del proceso, crecimiento descontrolado de la base de datos y degradación para los demás usuarios; posible agotamiento de memoria al mantener varios archivos de 50 MB en memoria.
- **Probabilidad:** `MEDIA`.
- **Confianza:** `MEDIA` (la brecha es documental; el efecto real dependerá del tamaño del lote).
- **Severidad:** `MEDIUM`.
- **RECOMENDACIÓN:** `REMEDIATE`.
- **Cobertura:** `SUFFICIENT` (diseño); `LIMITED` (ejecución).
- **Resultado esperado:** constantes explícitas `MAX_IMPORT_FILES`, `MAX_IMPORT_BATCH_BYTES`, `MAX_IMPORT_DEPTH = 5`, timeout por archivo y presupuesto global; al superarse, parada limpia con el motivo en `failed` sin importar parcialmente; al menos una prueba con carpeta que excede el límite y otra con profundidad 6.

#### PRE-04 — Reutilización de la validación `RF-02` por archivo y orden staging→validar→publicar

- **Activo:** integridad del pipeline de validación de contenido y del almacenamiento confinado.
- **Escenario:** el lote decide el tipo solo por extensión, o valida el archivo **original** y después lee una copia distinta (cambio entre validación y uso), o no reutiliza `validate_staged_upload` y por tanto omite *magic bytes*, tope de 50 MB y límites anti-bombas. Un PDF con 100 k objetos o una imagen de 40 M píxeles podría llegar al OCR.
- **Evidencia:** `CORROBORATED` — `<PROJECT_ROOT>/backend/app/modules/ingestion/validation.py` ya implementa `validate_staged_upload()` con firma, `MAX_DOCUMENT_BYTES`, `_validate_pdf()` (≤ 100 páginas, ≤ 100 k objetos, ≤ 40 M px/imagen) y `_validate_image()` (≤ 40 M px, ≤ 100 frames); `<PROJECT_ROOT>/backend/app/adapters/storage/local_quota.py::store_stream()` ya admite `validate_staged=` y realiza staging atómico con `O_EXCL`/`O_NOFOLLOW`, cuota, reserva y `os.link`. `INDICATIVE` — el diseño dice «aplica *magic bytes* ≤ 50 MB» pero no prescribe reutilizar estas funciones ni el orden de las operaciones.
- **Impacto:** contenido no validado almacenado e indexado; bomba PDF/imagen que consume recursos; deriva entre el archivo validado y el importado.
- **Probabilidad:** `MEDIA`.
- **Confianza:** `ALTA` en que los controles ya existen; `MEDIA` en que el lote los reutilizará sin instrucción explícita.
- **Severidad:** `MEDIUM`.
- **RECOMENDACIÓN:** `REMEDIATE`.
- **Cobertura:** `SUFFICIENT` (código de control inspeccionado); `LIMITED` (flujo del lote aún no escrito).
- **Resultado esperado:** cada archivo se copies a staging dentro de la raíz, se valida ahí con `validate_staged_upload()` y se publica con `store_stream(..., max_bytes=MAX_DOCUMENT_BYTES, validate_staged=...)`; extensión y firma deben coincidir; prueba de formato falsificado y de archivo > 50 MB dentro de la carpeta; 0 archivos publicados sin validar.

#### PRE-05 — Cuota/reserva 2 GB, parada limpia al 100 % y atomicidad por documento

- **Activo:** integridad de la cuota global (`RF-09`), de la reserva obligatoria de 2 GB y de los documentos ya importados.
- **Escenario:** el lote comprueba la cuota solo al inicio, o la recalcula por archivo con `_used_bytes()` (que hace `os.walk` completo → coste O(n²)), sin reservar el total del lote. Al alcanzar el 100 % sigue publicando archivos o deja documentos a medias (fila en BD sin chunks/OCR, objeto huérfano), o vulnera la reserva física de 2 GB por no descontar los bytes pendientes.
- **Evidencia:** `CORROBORATED` — `LocalQuotaStorageAdapter` ya provee `reserve_incoming_bytes()`, `acknowledge_incoming_write()`, `publish_incoming_file()`, `DISK_RESERVE_PROTECTED` y publicación atómica; `upload_document()` hace `session.rollback()` + `storage.delete()` si falla la persistencia. `INDICATIVE` — el diseño pide «parada limpia al 100 %» sin especificar reserva por lote ni atomicidad por documento.
- **Impacto:** cuota sobrepasada, disco lleno (afecta al SO y a los 4 usuarios, incluidas lectura/búsqueda/eliminación que `RF-09` exige mantener operativas) y documentos corruptos o huérfanos.
- **Probabilidad:** `MEDIA`.
- **Confianza:** `MEDIA-ALTA`.
- **Severidad:** `HIGH`.
- **RECOMENDACIÓN:** `REMEDIATE`.
- **Cobertura:** `SUFFICIENT` (primitivas inspeccionadas); `LIMITED` (orquestación del lote aún no escrita).
- **Resultado esperado:** presupuesto/reserva global del lote con reutilización de las primitivas de `local_quota.py`; al primer `StorageQuotaExceeded`/`DiskReserveProtected`, el lote se detiene y devuelve `failed` con código sin corromper lo ya importado; **rollback por documento** y limpieza de staging en `finally`; prueba de alerta 85 %, bloqueo 100 % y recuperación tras borrar; 0 huérfanos en almacenamiento ni en BD.

#### PRE-06 — RBAC: `uploaded_by = current_user.id`, sin mass-assignment

- **Activo:** atribución de autoría y regla «`user` solo elimina documentos propios».
- **Escenario:** el esquema de petición acepta `uploaded_by`/`user_id` u otro campo de identidad y el endpoint lo consume, o se omite `Depends(current_user)`; un `user` podría importar en nombre de otro y alterar quién puede borrar cada documento. Adicionalmente, ampliar la capacidad a `user` (decisión aprobada de Lino) incrementa quién puede disparar las lecturas locales de PRE-01/PRE-02, haciendo crítico ese confinamiento.
- **Evidencia:** `CORROBORATED` — `upload_document()` fija `uploaded_by=user.id` a partir de `current_user` y existe `require_admin` en `<PROJECT_ROOT>/backend/app/core/dependencies.py`; `current_user` valida JWT, sesión activa y `session_version`. `INDICATIVE` — el diseño afirma `uploaded_by = current_user.id`, pero no define el esquema de entrada, por lo que el mass-assignment queda por verificar.
- **Impacto:** suplantación de autoría y evasión de la restricción de borrado de `user`; pérdida de trazabilidad.
- **Probabilidad:** `BAJA-MEDIA`.
- **Confianza:** `MEDIA`.
- **Severidad:** `MEDIUM`.
- **RECOMENDACIÓN:** `REMEDIATE`.
- **Cobertura:** `SUFFICIENT` (patrón correcto disponible); `LIMITED` (endpoint nuevo).
- **Resultado esperado:** dependencia `current_user` obligatoria; DTO de entrada restringido a `folder_path`, `profile_id`, `recursive` (longitudes acotadas); `uploaded_by = user.id` en **cada** documento; prueba de que `admin` y `user` pueden importar y de que un `user` no puede fijar identidad ajena; ninguna evasión de cuota por cambio de rol.

#### PRE-07 — Respuesta `continue-on-error` sin filtrar rutas ni secretos

- **Activo:** higiene pública (`P4 = 0`, `G-6b`) y no divulgación de información del servidor.
- **Escenario:** los arrays `imported`/`skipped`/`failed` incluyen `str(exception)` de `OSError`, `pymupdf` o `UnicodeDecodeError`, o hacen eco del `folder_path` recibido. Un mensaje podría revelar la ruta absoluta real del host, fragmentos de un archivo sensible (p. ej. un `.env` dentro de la carpeta) o la estructura interna del almacenamiento, y además filtrarse a reportes/evidencias.
- **Evidencia:** `CORROBORATED` — `upload_document()` mapea todas las excepciones a códigos estables (`DocumentValidationError.code`, `detail={"code": ...}`) y sanitiza nombres con `_safe_original_filename()`; patrón a replicar. `INDICATIVE` — el diseño pide «resumen con código de motivo» pero no prohíbe explícitamente propagar texto de excepción ni la ruta completa.
- **Impacto:** divulgación del layout del servidor y de posibles secretos; incumplimiento de `P4 = 0` si el contenido se vierte en evidencias.
- **Probabilidad:** `MEDIA` (es un error frecuente al construir resúmenes `try/except` por archivo).
- **Confianza:** `MEDIA`.
- **Severidad:** `MEDIUM`.
- **RECOMENDACIÓN:** `REMEDIATE`.
- **Cobertura:** `SUFFICIENT` (patrón de código disponible); `LIMITED` (DTO de respuesta aún no definido).
- **Resultado esperado:** DTO con nombre de archivo sanitizado y `reason` perteneciente a un enum cerrado (`FILE_TOO_LARGE`, `UNSUPPORTED_MEDIA_TYPE`, `PATH_OUTSIDE_ROOT`, `SYMLINK_ESCAPE`, `QUOTA_EXCEEDED`, `OCR_FAILED`, …); **0** rutas absolutas, secretos ni `str(exc)` en respuesta, reportes ni evidencias; `check-hygiene.py = 0`.

#### PRE-08 — Estado global OCR de `F02`: interpolación entre documentos del lote y orden de pruebas

- **Activo:** corrección de la atribución `ocr_engine`/`ocr_status` y estabilidad de la suite backend.
- **Escenario:** el lote reutiliza una única instancia de `LocalOcrAdapter` para todos los archivos; `_used_ocr` se activa en el primer documento con OCR y hace que los siguientes se etiqueten «RapidOCR ONNX CPU» aunque no lo usaron. Si el lote se paraleliza, la inferencia sobre `_shared_engine` concurre sin protección (el `_engine_lock` solo cubre la inicialización). Además, el estado de clase hace que `test_ocr_import_does_not_load_rapidocr_model` falle si otra prueba corrió antes, reproduciendo los 2 fallos por orden no canónico ya observados en `F03`.
- **Evidencia:** `CORROBORATED` — `<PROJECT_ROOT>/backend/app/adapters/ocr/local_ocr.py` declara `_shared_engine`/`_engine_lock` a nivel de clase y `_used_ocr` por instancia; tres pruebas aplican `monkeypatch.setattr(LocalOcrAdapter, "_shared_engine", None)`; `STATE.md` registra la observación de 2 fallos en orden no canónico y la recomendación de tarea de aislamiento en `F02`. `INDICATIVE` — el diseño pide «aislamiento del estado global OCR» sin criterio verificable.
- **Impacto:** metadatos erróneos en documentos importados, riesgo de concurrencia sobre el motor ONNX y suite roja en orden invertido (`CA-03`/`CA-07`).
- **Probabilidad:** `ALTA` (el síntoma ya se observó en `F03`).
- **Confianza:** `ALTA`.
- **Severidad:** `MEDIUM`.
- **RECOMENDACIÓN:** `REMEDIATE`.
- **Cobertura:** `SUFFICIENT` (código y evidencia histórica inspeccionados); `LIMITED` (ejecución del lote aún no disponible).
- **Resultado esperado:** una instancia de adapter por documento (o reset explícito de `_used_ocr` por documento); inferencia serializada o motor aislado por petición; atribución `ocr_engine` correcta caso por caso; suite backend en **orden canónico e invertido** sin fallos, con evidencia en `F05-T00` (no solo en `F03`).

#### PRE-09 — Modal «Importar carpeta»: rutas del servidor, gradientes e i18n/a11y

- **Activo:** higiene pública y coherencia visual/idiomática de `frontend/`.
- **Escenario:** el modal muestra o devuelve la ruta absoluta del servidor, la escribe en reportes/evidencias, o introduce `linear-gradient`/`radial-gradient`, cadenas hardcodeadas y foco no gestionado.
- **Evidencia:** `INDICATIVE` — no hay código del modal aún (revisión PRE); `CORROBORATED` — `AGENTS.md` y `docs/architecture/04-api-and-component-contract.md` exigen `P4 = 0`, **0 gradientes**, ES/EN completos y estados accesibles; `CA-03` exige ≥ 6 pruebas frontend.
- **Impacto:** incumplimiento de `P4 = 0`/`CA-03` y exposición de rutas del servidor en la interfaz o en capturas.
- **Probabilidad:** `BAJA`.
- **Confianza:** `MEDIA`.
- **Severidad:** `LOW`.
- **RECOMENDACIÓN:** `REMEDIATE`.
- **Cobertura:** `SUFFICIENT` (requisitos documentales); `LIMITED` (sin implementación).
- **Resultado esperado:** el modal solo muestra nombre de archivo/estado (nunca la ruta absoluta); 0 gradientes; etiquetas ES/EN; foco visible y gestionado; ≥ 6 pruebas frontend y capturas sin rutas del host.

#### PRE-10 — Protección de origen en el endpoint mutante nuevo

- **Activo:** integridad de la acción de importación frente a disparo cross-site.
- **Escenario:** un navegador con la cookie `doclenz_session` visita un sitio hostil que provoca un `POST` a `import-folder`. `SameSite=Lax` mitiga el vectorsimple, pero `require_cookie_write_origin()` está definido y **no aplicado** en la superficie actual, por lo que el nuevo endpoint podría depender solo de la política del navegador.
- **Evidencia:** `CORROBORATED` — `require_cookie_write_origin` en `<PROJECT_ROOT>/backend/app/core/dependencies.py` no tiene usos fuera de su definición (solo `enforce_origin` se invoca en `auth/routes.py`); `STATE.md` registra el binding por defecto `127.0.0.1` y el criterio `LOW/DEFER` previo de `F01`. `INDICATIVE` — el endpoint nuevo aún no existe.
- **Impacto:** disparo no consentido de lectura/importación de una ruta local, con amplitud limitada por el binding loopback.
- **Probabilidad:** `BAJA`.
- **Confianza:** `MEDIA`.
- **Severidad:** `LOW`.
- **RECOMENDACIÓN:** `REMEDIATE` (no bloquea el inicio de `T00`; debe incluirse en la implementación del endpoint).
- **Cobertura:** `SUFFICIENT` (código de dependencias inspeccionado); `LIMITED` (sin ejecución).
- **Resultado esperado:** el endpoint invoca `require_cookie_write_origin(request, app_settings)` para escrituras autenticadas por cookie (o equivalente), con prueba de `Origin` no permitido → `403`; revisar de nuevo antes de cualquier exposición fuera de loopback.

---

### 2. Controles existentes verificados (no son hallazgos)

- `validate_staged_upload()` + `_validate_pdf()` + `_validate_image()`: firma (*magic bytes*), tope de 50 MB, anti-bombas por páginas/objetos/píxeles/frames (`<PROJECT_ROOT>/backend/app/modules/ingestion/validation.py`).
- `LocalQuotaStorageAdapter`: confinamiento de raíz, rechazo de reparse points, `O_NOFOLLOW`, publicación atómica, cuota mínima 512 MB, reserva 2 GB y `StorageQuotaExceeded`/`DiskReserveProtected` (`<PROJECT_ROOT>/backend/app/adapters/storage/local_quota.py`).
- `current_user`: JWT firmado con `sub`/`jti`/`sv`, usuario activo y versión de sesión vigentes; `require_admin` disponible (`<PROJECT_ROOT>/backend/app/core/dependencies.py`).
- `_safe_original_filename()` y mapeo de excepciones a códigos estables en `upload_document()` (`<PROJECT_ROOT>/backend/app/modules/ingestion/routes.py`).
- `model_assets.py`: verificación SHA-256 de modelos/diccionario OCR y confinamiento de rutas; sin descarga en tiempo de ejecución.

Estos controles son **inspeccionados estáticamente**; en la revisión POST deberán estar **demostrados en ejecución** para el flujo del lote.

---

### 3. Resumen y conclusión PRE

**Conclusión PRE:** `READY_WITH_CONCERNS`.

El diseño es implementable dentro del alcance autorizado y no hay ningún gate nuevo que bloquee el inicio de `F05-T00`, **siempre que** las 10 condiciones `REMEDIATE` se traten como criterios de aceptación verificables en la revisión POST (`CA-04`). Las tres condiciones `HIGH` (PRE-01, PRE-02, PRE-05) son requisitos de seguridad, no cambios de alcance: no se solicita `G-10` ni se declara `RIESGO ACEPTADO`.

**Conteo por severidad:**

| Severidad | Cantidad | Condiciones |
|---|---:|---|
| `CRITICAL` | 0 | — |
| `HIGH` | 3 | `PRE-01`, `PRE-02`, `PRE-05` |
| `MEDIUM` | 5 | `PRE-03`, `PRE-04`, `PRE-06`, `PRE-07`, `PRE-08` |
| `LOW` | 2 | `PRE-09`, `PRE-10` |
| `INFO` | 0 | — |
| **Total** | **10** | todas con `RECOMENDACIÓN: REMEDIATE` |

**Condiciones `REMEDIATE` que el implementador debe atender:** `PRE-01` (confinamiento canónico de `folder_path`, allowlist preferente, UNC/dispositivo/unidad/raíz), `PRE-02` (symlinks/junctions y TOCTOU con `resolve()` + `relative_to` + `O_NOFOLLOW`), `PRE-03` (límite de archivos/bytes/tiempo y profundidad 5), `PRE-04` (reutilizar `validate_staged_upload` y `store_stream` en orden staging→validar→publicar), `PRE-05` (reserva de cuota/2 GB, parada limpia y atomicidad por documento), `PRE-06` (`uploaded_by = current_user.id`, sin mass-assignment), `PRE-07` (resumen con códigos, sin rutas ni secretos), `PRE-08` (aislamiento del estado global OCR y suite en orden invertido), `PRE-09` (modal sin rutas del servidor, 0 gradientes, ES/EN, a11y) y `PRE-10` (`require_cookie_write_origin` en el endpoint).

**Recomendaciones no emitidas:** 0 `PROPONER_G10`, 0 `DEFER`. Sin `RIESGO ACEPTADO` y sin invocación de `G-10`. Sin `PASSED`/`NO-PASSED` (competencia del Tester). Sin correcciones implementadas por este Auditor.

**Pendiente:** addenda `## Revisión POST (2026-11-22)` en este mismo archivo, tras la verificación funcional independiente, comprobando que las 10 condiciones quedaron demostradas en ejecución y que la corrección no abrió una ruta equivalente.

---

## Revisión POST (2026-11-22)

### 0. Alcance, método y cobertura

Se añade esta sección en modo `append-only`; la sección PRE queda intacta. Se han leído, además de las fuentes de la PRE, `reports/implementation/F05/F05-T00-developer.md`, `reports/implementation/F05/F05-T00-designer.md`, las nueve evidencias `F05-T00-{red,green,refactor,backend-checks,order,ui-red,ui-green,ui-refactor,frontend-checks}.txt`, el código implementado (`path_policy.py`, `folder_import.py`, `schemas.py`, `routes.py`, `validation.py`, `local_ocr.py`, `ImportFolderDialog.tsx`, `importFolder.ts`, `dictionaries.ts`, `LibraryView.tsx`, `main.py`) y las pruebas nuevas (`test_folder_path_policy.py`, `test_folder_import_api.py`, `test_ocr_adapter.py`, `f05-t00-import-folder.test.tsx`).

**Reproducción/verificación del riesgo original:** para cada `PRE-xx` se ha vuelto a plantear el escenario de amenaza y se comprobó contra el código y sus pruebas negativas. Como evidencia propia —no solo lectura de los informes del Developer/Designer— este Auditor **reejecutó** la suite focalizada (`pytest ../tests/unit/ingestion/test_folder_path_policy.py ../tests/integration/ingestion/test_folder_import_api.py ../tests/unit/ingestion/test_ocr_adapter.py -q`) obteniendo **`50 passed, 3 warnings, 0 failed`**. Los warnings son de deprecación de `starlette.testclient`/cookies por petición, sin rutas ni secretos. Por tanto, los controles cubiertos por esas pruebas se califican como `REPRODUCED` en esta sesión; las propiedades solo inspeccionadas en código se califican como `CORROBORATED`.

**Cobertura Git:** rama `main`, `HEAD = ecd7feb` (sin commits nuevos; el commit de `F05-T00` queda para el cierre del Architect bajo «sin reportes, no hay commit»). El árbol de trabajo contiene 14 archivos modificados y 9 rutas sin seguimiento, correspondientes a la entrega de `F05-T00`. El escaneo cubrió **`HEAD` + índice/árbol de trabajo** (código y evidencias vigentes). **No cubrió `refs` ni historial completo**: no se inspeccionaron commits anteriores ni otras ramas. Solo comandos Git de lectura; sin `push`, remoto ni escrituras Git.

**Higiene reejecutada:** `uv run --project backend python tools/scripts/check-hygiene.py` → **`0 findings (P4=0, no secrets or prohibited indexed files)`**, ejecutado tras incorporar la sección POST. El escaneo cubre los reportes y evidencias nuevos, incluidos los tracebacks normalizados de RED/GREEN/order y la salida de Vitest (con la raíz sustituida por `<PROJECT_ROOT>`). No se encontraron secretos, rutas absolutas del host, `/@fs/` ni `%TEMP%` en archivos de disco. Ninguna ruta del host se ha escrito en este reporte.

---

### 1. Verificación de las 10 condiciones PRE y del riesgo original

| Condición | Riesgo original replanteado | Control verificado | Evidencia | Cobertura | Estado |
|---|---|---|---|---|---|
| **PRE-01 (HIGH)** traversal / lectura arbitraria | `folder_path` UNC, dispositivo, unidad alternativa, ADS, raíz, zona protegida o `..` fuera de allowlist | `resolve_import_root()` rechaza `\\`/`//`, `\\?\`, `\\.\`, `C:rel`, ADS, NUL/controlchars y longitud > 2048; `resolve(strict=True)`; raíz de volumen; `SystemRoot`/`ProgramFiles`/POSIX protegidos; `policy.contains()` por `relative_to`; allowlist `DOCLENZ_IMPORT_ALLOWED_ROOTS` o `Path.home()` | `path_policy.py`; `test_unsupported_path_forms_are_rejected` (5 formas), `test_path_outside_allowlist_is_rejected`, `test_volume_root_is_rejected`, `test_unc_device_and_protected_paths_are_rejected`; reejecución propia 50/50 | `SUFFICIENT` | **ATENDIDO** |
| **PRE-02 (HIGH)** symlinks/junctions y TOCTOU | enlace raíz/intermedio/entrada que apunta fuera; sustitución entre validar y leer | reparse points rechazados en la ruta y en cada entrada; `entry_path.resolve()` + `_path_is_within(real, root)`; `real.stat(follow_symlinks=False)`; `os.scandir` sobre raíces resueltas; lectura con `O_NOFOLLOW` en `_read_confined`; staging con `O_EXCL`/`O_NOFOLLOW` | `path_policy.py`, `folder_import.py`; `test_external_symlink_and_intermediate_link_are_rejected`, `test_internal_symlink_entry_is_allowed`, `test_external_symlink_entry_is_failed`, `test_symlink_root_and_external_entry_are_rejected` (junction real, 0 skips); reejecución propia | `SUFFICIENT` | **ATENDIDO** |
| **PRE-03 (MEDIUM)** DoS por enumeración/tiempo | carpeta con miles de archivos o profundidad excesiva; lote desbordado | `MAX_IMPORT_FILES=200`, `MAX_IMPORT_BATCH_BYTES=512 MiB`, `MAX_IMPORT_DEPTH=5`, `BATCH_TIMEOUT_SECONDS=600`; `BatchBudget.account()` al admitir y `check_time()` en enumeración y antes de cada archivo; parada limpia con `TOO_MANY_FILES`/`BATCH_TOO_LARGE`/`BATCH_TIME_BUDGET_EXCEEDED` | `folder_import.py`; `test_max_files_limit_stops_enumeration_cleanly`, `test_batch_bytes_limit_stops_enumeration_cleanly`, `test_recursive_enforces_maximum_depth`, `test_time_budget_is_enforced`; reejecución propia. **Residual:** ver `POST-01` | `SUFFICIENT` (control) / `LIMITED` (magnitud del corte en inferencia) | **ATENDIDO CON SEGUIMIENTO** |
| **PRE-04 (MEDIUM)** staging→validar→publicar | validate por extensión o deriva entre validado e importado; bomba PDF/imagen | `validate_staged_upload` inyectado como `validate_staged` de `store_stream(..., max_bytes=MAX_DOCUMENT_BYTES)`; firma, 50 MB y anti-bombas heredados; `SUPPORTED_EXTENSIONS` único | `folder_import.py::process`, `validation.py`; `test_magic_bytes_forged*`, `test_oversized_file_is_failed_without_importing`; reejecución propia | `SUFFICIENT` | **ATENDIDO** |
| **PRE-05 (HIGH)** cuota/reserva/parada limpia | cuota sobrepasada, disco lleno, documentos huérfanos al 100 % | `base_used` medido una vez; `used_provider = base_used + publicados` (evita O(n²)); `reserve_bytes` heredado (2 GB); `StorageQuotaExceeded`/`DiskReserveProtected` → `return True` y `break`; rollback de BD + borrado de objeto por documento; limpieza en `finally` | `folder_import.py::run_folder_import`; `test_quota_exhaustion_stops_cleanly_without_orphans`, `test_recovers_after_quota_is_released`; reejecución propia | `SUFFICIENT` | **ATENDIDO** |
| **PRE-06 (MEDIUM)** RBAC / mass-assignment | `user` suplanta autoría; endpoint sin autenticación | `Depends(current_user)` sin `require_admin` (`admin` y `user`); `uploaded_by=user.id` por documento; `FolderImportRequest` con `extra="forbid"` y solo 3 campos | `routes.py::import_folder`, `schemas.py`; `test_user_can_import_and_owns_imported_documents`, `test_import_requires_authentication`, `test_request_rejects_identity_fields_and_missing_profile`; reejecución propia | `SUFFICIENT` | **ATENDIDO** |
| **PRE-07 (MEDIUM)** resumen sin fugas | `str(exc)`, rutas del host o secretos en `imported`/`skipped`/`failed` | `FolderImportReason` enum cerrado (17 códigos); `_safe_name()` basename; `_item()` fija `detail=None`; respuesta sin campos de ruta; errores HTTP vía `{"error":{"code"}}` sin texto de excepción | `schemas.py`, `folder_import.py`, `main.py::http_error`; `test_summary_never_echoes_server_paths_or_exception_text`; higiene 0 en evidencias; reejecución propia | `SUFFICIENT` | **ATENDIDO** |
| **PRE-08 (MEDIUM/HIGH)** estado global OCR | `_used_ocr`/`ocr_engine` interpolados; suite roja en orden invertido | `_engine_loaded` y `_used_ocr` por instancia; `_inference_lock` serializa inferencia; adapter nuevo por documento; prueba en intérprete limpio + `test_fresh_adapters_do_not_inherit_ocr_state`; atribución verificada PNG vs TXT | `local_ocr.py`, `test_ocr_adapter.py`, `test_ocr_engine_is_attributed_per_document`; `F05-T00-order.txt`: canónico e invertido **365 passed / 3 skipped / 0 failed**; reejecución propia | `SUFFICIENT` | **ATENDIDO** |
| **PRE-09 (LOW)** modal ES/EN, 0 gradientes, a11y | rutas del servidor en UI, gradientes, foco/i18n incompletos | `safeDisplayName()`, razones i18n, `detail` nunca renderizado; `role="dialog"`, `aria-modal`, foco inicial, Escape, Cancelar, *focus trap*; 28 claves ES/EN con paridad tipada; tokens semánticos; 10 pruebas frontend; `no-gradients.test.ts` en verde; 79/79 suite | `ImportFolderDialog.tsx`, `importFolder.ts`, `dictionaries.ts`, `F05-T00-ui-{green,refactor,frontend-checks}.txt`; higiene 0. **Observación:** `POST-02` | `SUFFICIENT` | **ATENDIDO** (con observación INFO) |
| **PRE-10 (LOW)** origen de cookie | POST cross-site con cookie `doclenz_session` | `require_cookie_write_origin(request, app_settings)` al inicio del endpoint **más** middleware global `guard_cookie_mutations`; respuesta `403 ORIGIN_NOT_ALLOWED` | `routes.py::import_folder`, `main.py::guard_cookie_mutations`, `test_cookie_write_requires_allowed_origin`; reejecución propia | `SUFFICIENT` | **ATENDIDO** |

**Comprobación de rutas equivalentes abiertas por la corrección:** se revisó explícitamente que (a) el allowlist por `Path.home()` no elimina las zonas protegidas (`_is_protected` se aplica después del allowlist), (b) `_inference_lock` no introduce interbloqueo con `_engine_lock` (adquisición anidada `inference → engine`, consistente), (c) el `used_bytes_provider` del lote no oculta reservas concurrentes (`store_stream` sigue consultando `_ROOT_PENDING_DISK_BYTES` globales), (d) el middleware de origen no se elude con Bearer (el Bearer no se envía automáticamente en un POST cross-site) y (e) `detail=None` no se sustituye por el mensaje del servidor en la UI. No se detectó ninguna ruta equivalente.

---

### 2. Decisión sobre el timeout de lote (decisión a revisar)

#### POST-01 — El presupuesto de tiempo no interrumpe una inferencia OCR en curso

- **Activo:** disponibilidad del servicio local frente a un único documento OCR deliberadamente intensivo.
- **Escenario:** un PDF escaneado sin capa de texto, de hasta 100 páginas y con render protegido por `_MAX_RENDER_PIXELS = 40_000_000` (≤ 50 MB por `MAX_DOCUMENT_BYTES`), dispara RapidOCR sobre cada página. `BatchBudget.check_time()` se ejecuta al admitir cada entrada y antes de cada `process()`, pero **no dentro** de `LocalOcrAdapter._extract_pdf()`/`_recognize()`. Un único archivo puede por tanto agotar y superar `BATCH_TIMEOUT_SECONDS = 600` antes de que el bucle vuelva a comprobar el reloj; el lote se detiene limpiamente *después* de ese archivo, pero no lo corta.
- **Evidencia:** `CORROBORATED` — `folder_import.py` invoca `check_time()` solo en `enumerate_candidates` y en el bucle de `run_folder_import`; `local_ocr.py::_extract_pdf` itera páginas sin callback de deadline; `test_time_budget_is_enforced()` valida el presupuesto con `now` inyectado, no un corte de inferencia. El Developer lo declara explícitamente en `F05-T00-developer.md` §7 y lo remite como decisión de diseño. `LIMITED` para la magnitud temporal real: no hay benchmark de una inferencia patológica.
- **Impacto:** consumo prolongado de CPU local y respuesta diferida del lote. **Sin impacto de confidencialidad ni integridad**: el archivo se procesa hasta completarse o falla limpiamente, los documentos ya importados no se corrompen y la cuota/reserva siguen vigentes.
- **Probabilidad:** `BAJA` — exige un archivo sintético intensivo y un usuario autenticado en una instalación local de ≤ 4 personas con binding loopback; el presupuesto global sí detiene el lote.
- **Confianza:** `ALTA` en el comportamiento (código + informe del Developer + pruebas); `MEDIA` en la magnitud del exceso (no medida).
- **Severidad:** `LOW`.
- **RECOMENDACIÓN:** `DEFER` — **con seguimiento obligatorio**.
- **Cobertura:** `SUFFICIENT` para diseño y código; `LIMITED` para la magnitud temporal.
- **Razonamiento de la decisión:** el PRE-03 pedía «timeout por archivo y presupuesto global»; la implementación cumple el presupuesto global y el control por archivo *entre* archivos, pero no un corte duro *dentro* de la inferencia. No exijo `REMEDIATE` porque: (1) el residual es de disponibilidad local y está acotado por topes ya verificados (`_MAX_PAGES=100`, `_MAX_RENDER_PIXELS=40M`, 50 MB, `_inference_lock`, 200 archivos, 512 MiB, 600 s); (2) un corte duro exige añadir un deadline cooperativo dentro de `extract_text` —lo que toca la interfaz `OcrPort`/`F02`— o un proceso trabajador con `kill`, es decir, una decisión de diseño fuera del alcance autorizado de `F05-T00` que debe arbitrar el Architect/Lino; (3) no hay evidencia de explotación ni de corruptela. **No se declara `RIESGO ACEPTADO` y no se invoca `G-10`:** `DEFER` es la categoría emitida y conlleva las acciones de seguimiento siguientes.
- **Resultado esperado / seguimiento:** (a) documentar este residual y sus topes en `docs/architecture/00-overview.md` o `docs/runbooks/development-workflow.md` con la decisión `DEFER`; (b) reevaluar **antes** de cualquier exposición fuera de loopback o de admitir usuarios no confiables; (c) proponer al Architect una tarea posterior de deadline cooperativo entre páginas OCR (sin dependencias nuevas ni `kill` de proceso), sujeta a aprobación de Lino si afecta al contrato `OcrPort`; (d) que el Tester incluya en `F05-T02` un caso de lote con PDF intensivo dentro de la batería E2E y registre el tiempo medido, sin convertirlo en aserción de ausencia.

---

### 3. Observación adicional (INFO)

#### POST-02 — Desajuste entre el enum de razones del backend y las claves i18n del modal

- **Activo:** claridad del resumen mostrado al usuario (calidad de UX, no superficie de seguridad).
- **Escenario:** `FolderImportReason` define 17 códigos, pero `importFolder.ts::REASON_KEYS` y los diccionarios ES/EN cubren 12; los códigos `UNSUPPORTED_EXTENSION`, `NOT_A_REGULAR_FILE`, `FOLDER_UNREADABLE`, `UNREADABLE_FILE`, `INVALID_UPLOAD`, `PERSISTENCE_FAILED`, `BATCH_TOO_LARGE` y `BATCH_TIME_BUDGET_EXCEEDED` caen en `UNKNOWN`. En sentido inverso, `INVALID_PATH` y `DIRECTORY_NOT_FOUND` existen en la UI pero el backend nunca los emite.
- **Evidencia:** `CORROBORATED` — `schemas.py` (enum de 17) frente a `importFolder.ts` (`REASON_KEYS` de 12) y `dictionaries.ts` (12 razones + `UNKNOWN`, paridad ES/EN). `reasonTranslationKey()` usa `?? UNKNOWN_REASON_KEY`, por lo que **nunca** imprime el código crudo ni texto del servidor: no hay fuga ni incumplimiento de PRE-07/PRE-09.
- **Impacto:** mensajes menos informativos para 8 razones poco frecuentes; sin exposición de datos ni efecto en RBAC/cuota/rutas.
- **Probabilidad:** `ALTA` (determinista cuando aparecen esos códigos).
- **Confianza:** `ALTA`.
- **Severidad:** `INFO`.
- **RECOMENDACIÓN:** `DEFER` — pulido de i18n, fuera del alcance de seguridad de `CA-04`; alinear en `F05-T01`/`F05-T02` junto con la paridad tipada existente.
- **Cobertura:** `SUFFICIENT` (inspección estática de ambos lados del contrato).
- **Resultado esperado:** paridad `FolderImportReason` ↔ `REASON_KEYS` ↔ diccionarios ES/EN, o documentar `UNKNOWN` como comportamiento esperado para razones nuevas.

---

### 4. Resumen y conclusión POST

**Conclusión POST:** `READY_WITH_CONCERNS`.

No hay hallazgos `CRITICAL`, `HIGH` ni `MEDIUM`, ninguna condición PRE sin atender y ninguna ruta equivalente abierta por las correcciones. Los diez controles PRE quedan demostrados en ejecución (reejecución propia de 50 pruebas focalizadas y evidencia de 365/3 skipped en ambos órdenes). Los dos únicos elementos abiertos son un residual `LOW` de disponibilidad con `DEFER` y seguimiento (POST-01) y una observación `INFO` de i18n con `DEFER` (POST-02). No se emite `PASSED`/`NO-PASSED` (competencia del Tester). No se corrigió nada en esta revisión.

**Estado final de cada PRE-xx:**

| ID | Estado | Nota |
|---|---|---|
| `PRE-01` | **ATENDIDO** | allowlist + canonicalización + anti-UNC/dispositivo/unidad/raíz/protegidas |
| `PRE-02` | **ATENDIDO** | reparse points, resolución por entrada, `O_NOFOLLOW`, junction externa rechazada |
| `PRE-03` | **ATENDIDO CON SEGUIMIENTO** | límites y presupuesto implementados; corte dentro de OCR → `POST-01` (`DEFER`) |
| `PRE-04` | **ATENDIDO** | staging → `validate_staged_upload` → publicación atómica |
| `PRE-05` | **ATENDIDO** | reserva 2 GB, parada limpia, rollback y 0 huérfanos |
| `PRE-06` | **ATENDIDO** | `current_user`, `uploaded_by=user.id`, DTO sin identidad |
| `PRE-07` | **ATENDIDO** | enum estable, basename, `detail=None`, sin `str(exc)` ni rutas |
| `PRE-08` | **ATENDIDO** | estado OCR por instancia, `_inference_lock`, 365/3 en ambos órdenes |
| `PRE-09` | **ATENDIDO** | modal sin rutas, 0 gradientes, ES/EN, a11y; observación `POST-02` |
| `PRE-10` | **ATENDIDO** | endpoint + middleware de origen, `403 ORIGIN_NOT_ALLOWED` |

**Recuento POST:** 10/10 PRE atendidos (9 plenamente, 1 con seguimiento); 0 no atendidos. Hallazgos nuevos: 1 `LOW` (`POST-01`) y 1 `INFO` (`POST-02`), ambos `DEFER`. **0 `REMEDIATE`, 0 `PROPONER_G10`, 0 `CRITICAL`/`HIGH`/`MEDIUM`.** Sin `RIESGO ACEPTADO` y sin invocación de `G-10`. Higiene `0 findings` y cobertura Git declarada en el §0.

**Cierre del encargo del Auditor:** PRE y POST completadas en este único archivo, sin ediciones fuera de él. El dictamen funcional `CA-02`/`CA-03` corresponde al Tester independiente y el cierre de `CA-04` al Architect en `F05-T00`; esta auditoría no lo sustituye.
