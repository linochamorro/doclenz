# DocLenz — Especificación funcional y no funcional

**Estado:** `APROBADO POR LINO (G-1 — 2026-11-21 · ACTUALIZACIÓN DE ALCANCE P-05-IMP — 2026-11-23)`  
**Fecha de actualización:** 2026-11-23  
**Tipo de proyecto:** `T2` — Webapp fullstack de portafolio (`backend/` Python FastAPI + `frontend/` React TypeScript)

---

## 1. Visión y alcance

**DocLenz** es una aplicación local especializada en **comprobantes de pago y compra (Boletas de Venta y Facturas — estándar Perú / SUNAT)** para un equipo pequeño (hasta 4 personas). Permite recepcionar comprobantes en PDF o imagen (de forma individual o por lote desde carpeta local), verificar automáticamente que el archivo sea un comprobante legible, identificar si es **boleta** o **factura**, extraer y persistir en base de datos toda su información estructurada (cabecera, emisor, cliente, montos e ítems), revisarla y corregirla en el visor, buscar con recuperación híbrida y citas verificables, consultar de forma determinista (o con LLM opcional apagado por defecto) y medir precisión en el panel de *Evals*.

### Alcance incluido
- Operación 100 % local sin LLM ni Docker.
- Acceso protegido por **página dedicada de Login (`/login`)** sin menú lateral cuando no hay sesión, header con bloque de usuario real (`[👤 Login]` sin sesión / `[👤 Nombre del usuario]` con menú de cuenta y cierre de sesión cuando está logueado) y selector de idioma `Español / English` en el **footer** global.
- Recepción exclusiva de **boletas y facturas** en formato **PDF** (digital o escaneado) e **imágenes** hasta **50 MB** por archivo (rechazando `.txt`, `.md`, archivos que no sean comprobantes y archivos ilegibles/borrosos).
- Clasificación automática (`boleta` | `factura`) y extracción local estructurada en base de datos: datos de cabecera, emisor (RUC, razón social, dirección), cliente/receptor, montos (subtotal, IGV, descuentos/cargos, total) y tabla de ítems/líneas de compra.
- Corrección humana completa de cabecera e ítems en el visor con trazabilidad de páginas y citas.
- Búsqueda híbrida (léxica exacta + semántica local RRF) por tipo de comprobante (`Boleta` / `Factura`), fecha específica, rango de fechas y texto/frases (incluyendo RUC, emisor, serie-número, cliente e ítems), mostrando **todas** las coincidencias pertinentes con citas verificables.
- Panel y suite de *Evals* enfocados a comprobantes (OCR, clasificación y rechazo de no-comprobantes, extracción de campos/ítems, recuperación y citas).
- Adaptadores opcionales y desactivables para Gemini, OpenAI y DeepSeek (detrás de `LlmProviderPort`, sujetos a `G-5`).
- Gestión local de cuentas (1 `admin` + hasta 3 `users`), configuración de almacenamiento/cuota, tema claro/oscuro e idiomas ES/EN.

### Fuera de alcance (v1)
- Multitenancy SaaS, emisión/declaración directa ante SUNAT, SSO empresarial o sincronización en la nube.
- Recepción de otros tipos documentales no comerciales (notas, historias clínicas, contratos, `.txt`, `.md`) y gestión de perfiles documentales arbitrarios.
- Dependencia obligatoria de GPU o Docker Desktop para el usuario final.

---

## 2. Personas, cuentas y matriz de permisos (aprobada por Lino)

Instalación local con autenticación obligatoria desde el ingreso y comprobantes compartidos por todo el equipo:
- **Capacidad máxima:** 4 usuarios activos (`1 admin` + hasta `3 users`).
- El `admin` se crea en la configuración inicial (*bootstrap*) y gestiona el ciclo de vida de los hasta 3 `users`.

| Módulo / Acción | `admin` | `user` |
|---|:---:|:---:|
| Subir comprobantes (boletas/facturas) individualmente o por lote desde carpeta local (`RF-02b`) | Sí | **Sí** |
| Ver inicio con resumen de comprobantes, biblioteca, visor de páginas y citas | Sí | **Sí** |
| Descargar archivo original del comprobante | Sí | **Sí** |
| Revisar, completar y corregir datos estructurados e ítems del comprobante | Sí | **Sí** |
| Eliminar comprobantes | Sí (cualquiera) | **Solo propios** (subidos por él) |
| Búsqueda híbrida (tipo Boleta/Factura, fecha, rango, texto/RUC/emisor/frases) | Sí | **Sí** |
| Consulta asistida con LLM (cuando el `admin` activó un proveedor) | Sí | **Sí** |
| Ver resultados del panel de *Evals* | Sí | **Sí** (solo lectura) |
| Ejecutar corridas de *Evals* / gestionar datasets de evaluación | Sí | **No** |
| Cambiar propio idioma (`ES`/`EN`), tema (`claro`/`oscuro`) y contraseña | Sí | **Sí** |
| Configurar ruta/cuota de disco, proveedores LLM, usuarios (máx. 4) y respaldos | Sí | **No** |

---

## 3. Requisitos funcionales

### RF-01 — Autenticación, sesión clara, página de Login y gestión de equipo local
- Inicio de sesión obligatorio con contraseña hasheada (`Argon2id`) y sesión segura (`JWT` en cookie `HttpOnly` + `SameSite=Lax` o Bearer token).
- Al ingresar a la aplicación sin sesión válida (o al expirar/invalidarse con `401`), el sistema redirige a la **página dedicada `/login`** (pantalla limpia sin menú lateral).
- En la esquina superior derecha del header se muestra un control real con **ícono de usuario**:
  - Sin sesión: **`Login`** (lleva a `/login`).
  - Con sesión: **nombre del usuario autenticado** con menú desplegable que indica su rol y ofrece acceso a **Configuración** y **Cerrar sesión**.
- El `admin` puede crear, desactivar/reactivar y restablecer contraseña de hasta 3 cuentas `user`.
- El sistema impide crear un 5.º usuario activo (`409 Conflict` / código `USER_LIMIT_REACHED`) y bloquea que el único `admin` se elimine o degrade a sí mismo.
- El CLI `python -m app.modules.auth.bootstrap` funciona directamente desde `backend/` resolviendo `sqlite:///data/doclenz.db` contra la raíz del proyecto (`F05-T04-B01`).

### RF-02 — Recepción exclusiva de comprobantes (PDF e imágenes) y validación de archivos
- Formatos soportados exclusivamente:
  - `.pdf` (digital y escaneado multipágina).
  - Imágenes: `.png`, `.jpg`/`.jpeg`, `.webp`, `.bmp`, `.tif`/`.tiff`, `.gif` (primer frame) y `.heic`/`.heif` (si el decodificador nativo está disponible; en caso contrario `415`).
- **Formatos rechazados (`415 UNSUPPORTED_MEDIA_TYPE`):** `.txt`, `.md` y cualquier otro archivo que no sea PDF ni imagen compatible.
- Límite máximo por archivo: **50 MB** por defecto (validado por tamaño real en streaming y por firma de *magic bytes*, nunca solo por extensión), con protección anti-PDF/image-bombs.
- Al subir un archivo, **no se pide al usuario elegir perfil manual**: el sistema clasifica automáticamente si es `boleta` o `factura`.

### RF-02b — Ingesta por lote desde carpeta local del sistema (*Batch Folder Import*)
- Permite indicar la ruta de una **carpeta local del equipo** y procesar automáticamente por lote los PDF e imágenes contenidos en ella (`recursive: boolean`, por defecto `false` y profundidad máxima acotada).
- **Seguridad y aislamiento de rutas:** validar que el directorio existe y es legible, aplicar allowlist configurable, rechazar rutas críticas del SO, prohibir seguir *symlinks* que apunten fuera de la carpeta raíz seleccionada y aplicar a cada archivo las mismas validaciones de `RF-02` y `RF-04` (formato PDF/imagen, *magic bytes*, ≤ 50 MB, cuota/reserva 2 GB, clasificación y rechazo de no-comprobantes o ilegibles).
- **Tolerancia a fallos y trazabilidad:** modo `continue-on-error` devolviendo `imported[]`, `skipped[]` y `failed[]` con códigos claros (`NOT_A_RECEIPT`, `UNREADABLE_RECEIPT`, `UNSUPPORTED_MEDIA_TYPE`, etc.) traducidos en ES/EN.
- **Permisos:** disponible para **`admin` y `user`** (`uploaded_by = current_user.id`).

### RF-03 — OCR local real y extracción de texto con trazabilidad
- PDFs digitales: extracción directa de texto por página (`PyMuPDF`), aplicando OCR automático sobre páginas sin capa de texto o con baja densidad textual.
- Imágenes y PDFs escaneados: OCR local determinista con `RapidOCR` (`rapidocr-onnxruntime`, CPU, `PP-OCRv6_rec_small.onnx` soporte ES/EN con tildes y `ñ`).
- Todo texto extraído de comprobantes aceptados se segmenta en fragmentos (*chunks*) conservando `document_id`, `page_number`, `chunk_index`, `char_start`, `char_end` y coordenadas cuando OCR las entregue.

### RF-04 — Clasificación automática, rechazo estricto y persistencia estructurada de Boletas y Facturas (SUNAT Perú)
- Antes de guardar el comprobante en disco definitivo y base de datos, el motor determinista local evalúa el texto extraído:
  1. **Ilegible / baja calidad (`422 UNREADABLE_RECEIPT`):** si el texto obtenido está vacío o tiene señal/legibilidad insuficiente (imagen borrosa, oscura o muy baja resolución), el archivo **no se guarda** (se elimina el archivo temporal) y se informa claramente al usuario que **no se pudo leer la información, sugiriendo subir un archivo de mayor calidad**.
  2. **No es un comprobante (`422 NOT_A_RECEIPT`):** si el texto es legible pero no presenta señales válidas de boleta ni factura (p. ej. carta, historia clínica, contrato, nota, foto ajena), el archivo **no se guarda** y se informa claramente que **el archivo no es un comprobante de pago (boleta o factura)**.
  3. **Comprobante válido (`boleta` o `factura`):** identifica automáticamente el tipo (`boleta` | `factura`) y extrae y guarda en BD todos los datos estructurados principales:
     - **Cabecera:** `receipt_type` (`boleta` | `factura`), `series`, `correlative`, `receipt_number`, `issue_date`, `issue_time`, `due_date`, `currency` (`PEN`/`USD`/etc.), `payment_method`.
     - **Emisor (vendedor):** `issuer_ruc` (11 dígitos), `issuer_name` (razón social / nombre comercial), `issuer_address` (dirección fiscal).
     - **Cliente / Receptor:** `customer_doc_type` (`RUC`/`DNI`/`CE`/`PASAPORTE`/`SIN_DOC`), `customer_doc_number`, `customer_name`, `customer_address`.
     - **Montos:** `subtotal` (op. gravada), `tax_igv` (IGV), `discount_amount`, `other_charges`, `total_amount`.
     - **Ítems / Líneas de compra (`receipt_items`):** `line_number`, `quantity`, `unit`, `description`, `unit_price`, `line_total`.
     - **Validaciones de comprobante:** señales no bloqueantes (`validation_warnings_json`) si hay descuadre aritmético (`subtotal + igv != total`), RUC incompleto o falta de fecha, para revisión humana rápida.
- Se elimina la gestión libre de perfiles genéricos (`Perfiles` fuera del menú lateral); el sistema mantiene internamente solo los 2 tipos fijos (`boleta`, `factura`).
- Cualquier usuario autenticado puede revisar, completar y corregir **todos** los campos de cabecera y la tabla de ítems vía `PATCH /api/v1/documents/{document_id}/receipt`, conservando trazabilidad de edición.

### RF-05 — Búsqueda híbrida y recuperación exhaustiva de comprobantes
- Filtros combinables:
  - Tipo de comprobante (`boleta` / `factura`).
  - Fecha exacta (`date_eq`) y rango de fechas (`date_from`, `date_to`).
  - Palabras y frases exactas (buscando sobre texto OCR y también sobre datos estructurados: emisor, RUC, serie-número, cliente y descripciones de ítems).
- Motor híbrido 100 % local: fusión **RRF** (*Reciprocal Rank Fusion*) entre búsqueda léxica exacta/BM25 (`FTS5` en SQLite / `tsvector` en PostgreSQL) y búsqueda semántica local CPU (`fastembed` ONNX), con respaldo limpio en modo solo-léxico.
- **Visibilidad completa de resultados:** pagina **todas** las coincidencias pertinentes indicando puntaje, tipo de coincidencia y fragmentos resaltados.

### RF-06 — Citas verificables y consulta determinista
- Todo resultado de búsqueda y toda respuesta de consulta muestran citas estructuradas `[Comprobante, pág. X, fragmento Y]` con enlace directo al visor en la página y fragmento exacto.
- En modo 100 % local (sin LLM), el modo de consulta genera una síntesis extractiva determinista basada exclusivamente en los fragmentos recuperados y sus citas verificables.

### RF-07 — Adaptadores LLM opcionales (Gemini, OpenAI, DeepSeek)
- Interfaz única `LlmProviderPort` con adaptadores para `gemini`, `openai` y `deepseek`, más `disabled` (local por defecto).
- Desactivado por defecto (`LLM_ENABLED=false`). Cuando está activo, envía únicamente fragmentos recuperados con confirmación visible de envío externo y toggle inmediato a modo local.
- Las llamadas reales a APIs quedan bloqueadas hasta autorización `G-5`.

### RF-08 — Panel y suite de *Evals* de comprobantes
- Dataset sintético reproducible en `tests/evals/` (boletas y facturas peruanas sintéticas + casos negativos no-comprobante/borroso, nunca datos reales) y vista de panel en la UI.
- Métricas medibles y trazables por corrida:
  1. **Calidad OCR:** CER y WER sobre comprobantes sintéticos renderizados a imagen (incluyendo tildes y `ñ`).
  2. **Clasificación y extracción de comprobantes:** precisión de detección `boleta`/`factura`, tasa de rechazo de no-comprobantes/ilegibles y precisión/recall de campos estructurados (RUC, emisor, serie-número, fecha, subtotal, IGV, total, ítems).
  3. **Relevancia de recuperación:** `Recall@K` y `MRR` sobre consultas por emisor, RUC, fecha/rango y semántica.
  4. **Exactitud de citas:** `Citation Grounding Accuracy`.
- `admin` ejecuta corridas; `user` visualiza resultados históricos.

### RF-09 — Configuración de almacenamiento y cuota segura
- Ruta configurable por `admin` (por defecto `data/documents`, protegida contra *path traversal*) y cuota máxima:
  - Mínimo operativo: **512 MB**; reserva obligatoria de disco libre: **2 GB**; alerta visual al **85 %**; bloqueo controlado al **100 %** (`413 STORAGE_QUOTA_EXCEEDED`).

### RF-10 — Experiencia de usuario, temas, idioma, header y footer
- Dirección visual **A · Mesa de trabajo Navy**: sobria, **cero gradientes**, contraste WCAG AA en tema **claro** y **oscuro**.
- Idiomas **Español (`es`)** e **Inglés (`en`)** completos, con el selector `Español / English` ubicado en el **footer global** (visible en Login y en toda la app).
- Header limpio con marca, interruptor de tema y bloque de usuario (`[👤 Login]` sin sesión / `[👤 Nombre del usuario]` con menú de cuenta y cierre de sesión con sesión).
- Menú de configuración dividido en *Preferencias personales* (todos) y *Administración del sistema* (solo `admin`).

### RF-11 — Persistencia dual (`ADR-001`)
- Motor por defecto en local sin Docker: **`SQLite + FTS5 + índice vectorial local`**.
- Motor alternativo para servidor y CI: **`PostgreSQL + pgvector`** detrás del mismo contrato y migraciones Alembic.

### RF-12 — Respaldo local y recuperación básica
- Exportación/respaldo consistente de metadatos, comprobantes e ítems (y verificación de integridad de archivos) desde configuración o CLI.

---

## 4. Requisitos no funcionales y matriz de hardware

| Dimensión | Requisito verificable |
|---|---|
| **Hardware mínimo** | CPU 2 núcleos x64, 4 GB RAM, 2 GB de disco libre; sin GPU ni Docker |
| **Hardware recomendado** | CPU 4+ núcleos x64, 8–16 GB RAM, 10+ GB SSD libre; sin GPU requerida |
| **Rendimiento OCR (CPU)** | Referencia objetivo en equipo recomendado: ≤ 3 s por página A4 estándar (medido con benchmark real) |
| **Seguridad** | Contraseñas Argon2id, RBAC verificado en cada endpoint, *magic bytes* en subida ≤ 50 MB, anti-path-traversal, anti-XSS, 0 secretos en logs/repo |
| **Higiene pública** | `check:hygiene = 0`, `P4 = 0`, sin `.env` real ni `temporary/` en entrega |
| **Calidad** | SDD + TDD permanente en `tests/`, `typecheck`/`lint` en 0, Gate E2E Human-Like sin muletas y dictamen de Auditor en cierre |

---

## 5. Criterios de aceptación de alto nivel (trazables a cierre)

1. Arranque local limpio en Windows sin Docker (`bootstrap` funcionando directamente desde `backend/` + `uvicorn` + `pnpm dev`).
2. Entrada sin sesión redirige a `/login` (sin sidebar) con `[👤 Login]` en el header y `Español / English` en el footer; tras login aparece `[👤 Nombre del usuario]` con menú y cierre de sesión, y el Inicio muestra el resumen real de comprobantes.
3. Ingesta real (individual y carpeta por lote) de boletas y facturas en PDF/imagen hasta 50 MB, con clasificación automática, extracción completa (cabecera + emisor + cliente + montos + ítems), rechazo de `.txt`/`.md` (`415`), rechazo de no-comprobante (`422 NOT_A_RECEIPT`) y rechazo de archivo ilegible/borroso (`422 UNREADABLE_RECEIPT` sugiriendo mayor calidad).
4. Visor con edición manual completa de cabecera e ítems del comprobante y persistencia tras recarga; RBAC intacto (`user` borra solo propios).
5. Búsqueda por tipo (`Boleta`/`Factura`), fecha, rango y texto/RUC/emisor/frase mostrando todas las coincidencias con citas directas al visor.
6. Panel de *Evals* ejecutando métricas reales sobre comprobantes sintéticos sin llamar a ningún LLM externo.
7. Cuota de almacenamiento (512 MB / 85 % / 2 GB / 100 %), Claro/Oscuro WCAG AA y ES/EN en footer.
8. CI verde en GitHub Actions verificando ambos motores (`SQLite` y `PostgreSQL + pgvector`).
