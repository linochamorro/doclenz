# DocLenz — Especificación funcional y no funcional

**Estado:** `APROBADO POR LINO (G-1 — 2026-11-21)`  
**Fecha de consolidación:** 2026-11-21  
**Tipo de proyecto:** `T2` — Webapp fullstack de portafolio (`backend/` Python FastAPI + `frontend/` React TypeScript)

---

## 1. Visión y alcance

**DocLenz** es una aplicación local multipropósito para un equipo pequeño (hasta 4 personas) que permite almacenar, organizar, leer mediante OCR local real, corregir campos estructurados, buscar con recuperación híbrida y consultar documentos de múltiples rubros con citas verificables y evaluación de precisión (*Evals*).

### Alcance incluido
- Operación local completa sin LLM ni Docker.
- Ingesta multimodal (PDF digital/escaneado, amplia gama de imágenes, `.txt`, `.md`) hasta **50 MB** por archivo.
- Catálogo editable de perfiles documentales iniciales + creación ilimitada de perfiles propios con campos tipados y reglas.
- Corrección humana completa de campos extraídos y visor de documento/páginas con trazabilidad de citas.
- Búsqueda híbrida (léxica exacta + semántica local RRF) por tipo documental, fecha específica, rango de fechas y palabras/frases contenidas, mostrando **todas** las coincidencias pertinentes con citas verificables.
- Panel y suite de *Evals* para medir OCR, extracción, relevancia de recuperación y exactitud de citas.
- Adaptadores opcionales y desactivables para Gemini, OpenAI y DeepSeek (detrás de `LlmProviderPort`, sujetos a `G-5`).
- Gestión local de cuentas (1 `admin` + hasta 3 `users`), configuración de almacenamiento/cuota, tema claro/oscuro e idiomas ES/EN.

### Fuera de alcance (v1)
- Multitenancy SaaS, facturación, SSO empresarial o sincronización en la nube.
- Reglas fiscales o tributarias específicas impuestas globalmente a todos los documentos.
- Dependencia obligatoria de GPU o Docker Desktop para el usuario final.

---

## 2. Personas, cuentas y matriz de permisos (aprobada por Lino)

Instalación local con autenticación desde el inicio y documentos compartidos por todo el equipo:
- **Capacidad máxima:** 4 usuarios activos (`1 admin` + hasta `3 users`).
- El `admin` se crea en la configuración inicial (*bootstrap*/seed) y gestiona el ciclo de vida de los hasta 3 `users`.

| Módulo / Acción | `admin` | `user` |
|---|:---:|:---:|
| Subir documentos y asignar perfil documental (individual o lote desde carpeta local `RF-02b`) | Sí | **Sí** |
| Ver documentos compartidos, visor de páginas y citas | Sí | **Sí** |
| Descargar archivo original | Sí | **Sí** |
| Completar y corregir campos extraídos | Sí | **Sí** |
| Eliminar documentos | Sí (cualquiera) | **Solo propios** (subidos por él) |
| Búsqueda híbrida (tipo, fecha, rango, frases) y ver todas las coincidencias | Sí | **Sí** |
| Consulta asistida con LLM (cuando el `admin` activó un proveedor) | Sí | **Sí** |
| Crear / editar / eliminar perfiles documentales y sus reglas | Sí | **No** (solo lectura/uso) |
| Ver resultados del panel de *Evals* | Sí | **Sí** (solo lectura) |
| Ejecutar corridas de *Evals* / gestionar datasets de evaluación | Sí | **No** |
| Cambiar propio idioma (`ES`/`EN`), tema (`claro`/`oscuro`) y contraseña | Sí | **Sí** |
| Configurar ruta/cuota de disco, proveedores LLM, usuarios (máx. 4) y respaldos | Sí | **No** |

---

## 3. Requisitos funcionales

### RF-01 — Autenticación y gestión de equipo local
- Inicio de sesión obligatorio con contraseña hasheada (`Argon2id` o `BCrypt`) y sesión segura (`JWT` en cookie `HttpOnly` + `SameSite=Lax` o Bearer token auditable en pruebas API).
- El `admin` puede crear, desactivar/reactivar y restablecer contraseña de hasta 3 cuentas `user`.
- El sistema impide crear un 5.º usuario activo (`409 Conflict` / código `USER_LIMIT_REACHED`) y bloquea que el único `admin` se elimine o degrade a sí mismo.

### RF-02 — Ingesta multimodal y validación de archivos
- Formatos soportados:
  - Documentos de texto: `.pdf` (digital y escaneado multipágina), `.txt`, `.md`.
  - Imágenes: `.png`, `.jpg`/`.jpeg`, `.webp`, `.bmp`, `.tif`/`.tiff`, `.gif` (primer frame) y `.heic`/`.heif` (si el decodificador nativo está disponible en el entorno; de lo contrario, respuesta `415` explicando formatos activos).
- Límite máximo por archivo: **50 MB** por defecto (validado tanto por tamaño real en streaming como por firma de *magic bytes*, nunca solo por extensión).
- Al subir un documento, el usuario asigna un perfil/tipo documental y opcionalmente metadatos iniciales (título, fecha del documento, etiquetas).

### RF-02b — Ingesta por lote desde carpeta local del sistema (*Batch Folder Import*, agregado por Lino `2026-11-22`)
- Además de la subida individual o múltiple desde el selector de archivos, el sistema debe permitir indicar la ruta de una **carpeta local del equipo** y procesar automáticamente por lote todos los documentos e imágenes compatibles contenidos en ella (con opción `recursive: boolean`, por defecto `false` y profundidad máxima acotada).
- **Seguridad y aislamiento de rutas:** validar que el directorio existe y es legible, rechazar rutas críticas del sistema operativo (p. ej. `Windows`, `System32`, `/etc`, `/proc`, raíz de disco), prohibir seguir *symlinks* que apunten fuera de la carpeta raíz seleccionada y aplicar a cada archivo encontrado las mismas validaciones de `RF-02` (*magic bytes*, límite ≤ 50 MB, anti-PDF/image-bombs y control estricto de cuota/reserva 2 GB).
- **Tolerancia a fallos y trazabilidad:** procesar en modo `continue-on-error` (si un archivo falla o excede tamaño/formato, continúa con los válidos; si se alcanza el 100 % de cuota, detiene el lote limpiamente sin corromper los ya importados) y devolver un resumen estructurado por archivo (`imported[]`, `skipped[]`, `failed[]` con código de motivo). Cada documento importado conserva `uploaded_by = current_user.id`.
- **Permisos de rol (aprobado por Lino `2026-11-22`):** disponible tanto para **`admin` como para `user`** (cada documento importado queda atribuido a `uploaded_by = current_user.id`, respetando que `user` solo puede eliminar los documentos propios).

### RF-03 — OCR local real y extracción de texto con trazabilidad
- PDFs digitales: extracción directa de texto por página (`PyMuPDF`), aplicando OCR automático sobre páginas sin capa de texto o con baja densidad textual.
- Imágenes y PDFs escaneados: OCR local determinista con `RapidOCR` (`rapidocr-onnxruntime`, CPU, soporte ES/EN con tildes y `ñ`).
- `.txt` y `.md`: lectura directa UTF-8 con segmentación en fragmentos numerados.
- Todo texto extraído se segmenta en fragmentos (*chunks*) conservando `document_id`, `page_number`, `chunk_index`, `char_start`, `char_end` y coordenadas aproximadas cuando OCR las entregue.

### RF-04 — Perfiles documentales extensibles, campos y validaciones
- Catálogo inicial precargado (todo editable por `admin`):
  1. `general-note` (*General / Nota / Apunte*)
  2. `invoice-receipt` (*Factura / Comprobante*)
  3. `utility-rent-receipt` (*Recibo de servicio / Alquiler*)
  4. `legal-contract` (*Documento legal / Contrato*)
  5. `record-appointment` (*Historia / Registro / Cita*)
- El `admin` puede crear perfiles nuevos ilimitados con esquema de campos tipados: `text`, `date`, `time`, `number`, `currency`, `identity_doc`, `boolean`, `enum`.
- **Validaciones generales** (aplicables cuando el perfil declara el campo correspondiente): formato de fecha ISO/local, hora válida, nombre no vacío y formato de documento de identidad según tipo configurado.
- **Reglas específicas de perfil:** solo se evalúan en documentos asignados a ese perfil (nunca se aplican reglas de factura a un documento legal o a una nota).
- Cualquier usuario autenticado puede revisar, completar y corregir **todos** los campos extraídos de un documento; el historial de edición preserva quién corrigió y cuándo.

### RF-05 — Búsqueda híbrida y recuperación exhaustiva
- Filtros combinables:
  - Tipo / perfil documental (`profile_id`).
  - Fecha exacta (`date_eq`) y rango de fechas (`date_from`, `date_to`).
  - Palabras y frases exactas (p. ej. `"Suiza Labs"`).
- Motor híbrido 100 % local: fusión **RRF** (*Reciprocal Rank Fusion*) entre búsqueda léxica exacta/BM25 (`FTS5` en SQLite / `tsvector` en PostgreSQL) y búsqueda semántica por embeddings locales CPU (`fastembed` ONNX), con respaldo limpio en modo solo-léxico si el índice semántico está desactivado.
- **Visibilidad completa de resultados:** la búsqueda devuelve y pagina **todas** las coincidencias pertinentes (sin ocultar resultados arbitrariamente bajo un top-3 fijo), indicando puntaje, tipo de coincidencia (léxica/semántica/híbrida) y fragmentos resaltados.

### RF-06 — Citas verificables y consulta determinista
- Todo resultado de búsqueda y toda respuesta de consulta muestran citas estructuradas: `[Documento, pág. X, fragmento Y]` con enlace directo al visor del documento en la página y fragmento exacto.
- En modo 100 % local (sin LLM), el modo de consulta genera una síntesis extractiva determinista basada exclusivamente en los fragmentos recuperados y sus citas verificables.

### RF-07 — Adaptadores LLM opcionales (Gemini, OpenAI, DeepSeek)
- Interfaz única `LlmProviderPort` con adaptadores para `gemini`, `openai` y `deepseek`, más un adaptador `disabled` (local por defecto).
- Desactivado por defecto (`LLM_ENABLED=false`). El `admin` puede seleccionar proveedor y activar/desactivar desde configuración si la API key existe en `.env` local.
- **Privacidad explícita:** cuando está activo, el sistema envía únicamente los fragmentos recuperados de la consulta actual (nunca el archivo completo ni documentos no solicitados), exige confirmación visible de envío externo y ofrece un botón inmediato para desactivar el LLM y volver a modo local.
- Las llamadas reales a APIs quedan bloqueadas hasta autorización `G-5`; el desarrollo y CI validan contratos con adaptadores deterministas/mockeados.

### RF-08 — Panel y suite de *Evals*
- Dataset reproducible en `tests/evals/` (documentos sintéticos multipropósito, nunca datos privados reales) y vista de panel en la UI.
- Métricas medibles y trazables por corrida:
  1. **Calidad OCR:** CER (*Character Error Rate*) y WER (*Word Error Rate*) sobre imágenes/PDF escaneados sintéticos.
  2. **Calidad de extracción:** precisión/recall de campos extraídos por perfil.
  3. **Relevancia de recuperación:** `Recall@K` y `MRR` sobre consultas léxicas exactas, por rango de fechas y semánticas.
  4. **Exactitud de citas:** porcentaje de citas que apuntan al documento, página y subcadena reales (`Citation Grounding Accuracy`).
- `admin` ejecuta y gestiona corridas; `user` visualiza resultados históricos.

### RF-09 — Configuración de almacenamiento y cuota segura
- El `admin` configura la ruta de almacenamiento de archivos (por defecto `data/documents`, validada contra *path traversal* y escritura efectiva) y la cuota máxima asignada.
- **Límites verificables:**
  - Cuota mínima operativa: **512 MB**.
  - Reserva de seguridad del sistema: el máximo asignable nunca puede dejar menos de **2 GB libres** en el volumen del disco destino.
  - Alerta visual al alcanzar el **85 %** de uso.
  - Al alcanzar el **100 %** de cuota: rechazo controlado de nuevas subidas (`413` / código `STORAGE_QUOTA_EXCEEDED`), manteniendo operativos lectura, búsqueda y eliminación para liberar espacio.

### RF-10 — Experiencia de usuario, temas, idioma y configuración
- Diseño profesional y sobrio, paleta neutra/acento profesional **sin gradientes**.
- Tema **claro** y tema **oscuro** con contraste WCAG AA y persistencia por usuario.
- Idiomas **Español (`es`)** e **Inglés (`en`)** completos en toda la interfaz y mensajes de error de usuario.
- Menú de configuración dividido claramente en: *Preferencias personales* (todos) y *Administración del sistema* (solo `admin`).

### RF-11 — Persistencia dual (`ADR-001`)
- Motor por defecto en local (Windows/macOS/Linux sin Docker): **`SQLite + FTS5 + índice vectorial local`**.
- Motor alternativo para servidor y CI: **`PostgreSQL + pgvector`** detrás del mismo contrato de repositorio y migraciones Alembic, validado en GitHub Actions Linux.

### RF-12 — Respaldo local y recuperación básica
- El `admin` puede disparar una exportación/respaldo consistente de metadatos y catálogo de perfiles (y verificar integridad de archivos en el almacenamiento configurado) desde configuración o CLI de mantenimiento.

---

## 4. Requisitos no funcionales y matriz de hardware

| Dimensión | Requisito verificable |
|---|---|
| **Hardware mínimo** | CPU 2 núcleos x64, 4 GB RAM, 2 GB de disco libre; sin GPU ni Docker |
| **Hardware recomendado** | CPU 4+ núcleos x64, 8–16 GB RAM, 10+ GB SSD libre; sin GPU requerida |
| **Rendimiento OCR (CPU)** | Referencia objetivo en equipo recomendado: ≤ 3 s por página A4 estándar (medido y documentado con benchmark real) |
| **Seguridad** | Contraseñas hasheadas, RBAC verificado en cada endpoint, *magic bytes* en subida ≤ 50 MB, protección anti-path-traversal, sanitización contra XSS en visor/MD, 0 secretos en logs/repo |
| **Higiene pública** | `check:hygiene = 0`, `P4 = 0`, sin `.env` real ni `temporary/` en entrega |
| **Calidad** | SDD + TDD permanente en `tests/`, `typecheck`/`lint` en 0, Gate E2E Human-Like sin muletas y dictamen de Auditor en cierre |

---

## 5. Criterios de aceptación de alto nivel (trazables a Fase Final)

1. Arranque local limpio en Windows sin Docker usando exactamente los comandos del `README.md`.
2. Flujo completo autenticado (`admin` y `user`) demostrando que `user` solo puede borrar documentos propios y no puede editar perfiles ni configuración del sistema.
3. Ingesta real de PDF digital, PDF/imagen escaneada (OCR local real), `.txt` y `.md` hasta 50 MB (y rechazo de archivo > 50 MB o firma falsa).
4. Creación de perfil documental nuevo, corrección manual de campos y comprobación de que reglas de un perfil no contaminan documentos de otro perfil.
5. Búsqueda por tipo, fecha, rango y frase exacta (p. ej. `"Suiza Labs"`) mostrando todas las coincidencias y navegando por citas verificables hasta la página/fragmento exacto.
6. Panel de *Evals* ejecutando métricas reales de OCR, extracción, recuperación y citas sin llamar a ningún LLM externo.
7. Verificación de cuota de almacenamiento (mínimo 512 MB, reserva 2 GB, bloqueo controlado al 100 %) y cambio de tema Claro/Oscuro + ES/EN.
8. CI verde en GitHub Actions verificando ambos motores (`SQLite` y `PostgreSQL + pgvector`).
