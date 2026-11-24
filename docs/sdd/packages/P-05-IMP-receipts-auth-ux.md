# Paquete de fase — `P-05-IMP`: Mejora integral (Login/UX + Especialización en Comprobantes Boletas y Facturas)

- **Proyecto:** DocLenz (`T2` — Webapp fullstack)
- **Fase / Bloque:** Fase Final — Bloque de Mejora **`P-05-IMP`** (`IMP-T01`..`IMP-T04`)
- **Harness asignado:** `OpenCode` (único harness activo; 0 paralelismo)
- **Riesgo máximo del bloque:** `3` (**Auditor PRE/POST obligatorio** en `IMP-T01` por tocar BD, ingesta, validación y extracción)
- **Fecha de emisión:** `2026-11-23` · **Aprobado por Lino:** `2026-11-23`
- **Carpeta de reportes del bloque:** `reports/implementation/IMP/` y `reports/audits/IMP/` · **Cierre de bloque:** `reports/verification/P05-IMP-architect.md`

---

## 1. Objetivo verificable del bloque

Transformar DocLenz conforme a las decisiones aprobadas por Lino tras la ronda 1 de pruebas exploratorias (`F05-T04`):
1. Corregir el bug real de arranque `F05-T04-B01` (`bootstrap`/`alembic` desde `backend/`) y el bug de sesión fantasma en `AuthProvider` ante `401`.
2. Entregar una experiencia de autenticación y navegación clara: página dedicada `/login` sin menú lateral cuando no hay sesión, bloque de usuario real en el header (`[👤 Login]` sin sesión / `[👤 Nombre del usuario]` con menú de rol, Configuración y Cerrar sesión con sesión), selector `Español / English` en un **footer global**, retirada de `/profiles` e **Inicio** con resumen real de comprobantes.
3. Especializar todo el pipeline en **comprobantes de pago/compra Perú (SUNAT: Boletas de Venta y Facturas)**: aceptar solo PDF e imágenes (rechazar `.txt`/`.md`), clasificar automáticamente `boleta`/`factura`, rechazar de forma diferenciada archivos que no son comprobantes (`422 NOT_A_RECEIPT`) o que son ilegibles/borrosos (`422 UNREADABLE_RECEIPT` sugiriendo mayor calidad) sin guardarlos, extraer y persistir cabecera completa + tabla de ítems (`receipts` y `receipt_items`), permitir edición manual completa en el visor, adaptar búsqueda/consulta/*Evals*, regenerar contratos OpenAPI/TS, re-ejecutar Gate E2E Human-Like intenso y renovar capturas y `README.md`.
4. **Detenerse obligatoriamente al cerrar `IMP-T04`** para la ronda 2 de pruebas exploratorias de Lino antes de `P-05b` (`F05-T05`, `G-11` y `G-12`).

---

## 2. Alcance y exclusiones

### Incluye (`IMP-T01`..`IMP-T04`)
- **Backend:** `backend/app/`, `backend/alembic/`, `tools/scripts/export-contracts.py`, `tests/{unit,integration,evals,e2e}/`.
- **Contratos:** `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json`, `frontend/src/shared/api/schema.ts`.
- **Frontend:** `frontend/src/`, `tests/frontend/`.
- **Documentación y evidencia:** `README.md`, `docs/architecture/00-overview.md` (benchmark si cambia), `docs/images/*.png`, `docs/sdd/tasks.md`, `STATE.md`, `reports/implementation/IMP/`, `reports/audits/IMP/`, `reports/verification/P05-IMP-architect.md`.

### Excluye (PROHIBIDO en `P-05-IMP`)
- **NO** ejecutar `F05-T05` (auditoría final global de cierre), **NO** borrar `temporary/` (`G-11`), **NO** hacer `git push` ni crear remoto (`G-12`).
- **NO** usar Docker (`G-7`), **NO** realizar llamadas reales a APIs LLM (`G-5`), **NO** instalar paquetes nuevos fuera de lo ya autorizado salvo necesidad verificada (sin ampliar `G-8` sin permiso), **NO** escribir en `%TEMP%`, **NO** declarar `RIESGO ACEPTADO` sin ID `G-10`.

---

## 3. Especificación técnica detallada por tarea

### `IMP-T01` — Backend: Fix `F05-T04-B01` + Modelo `receipts`/`receipt_items` + Clasificador/Extractor SUNAT + Lote + Búsqueda + Evals (`Riesgo 3 — Auditor PRE/POST`)
- **Auditor PRE obligatorio** antes de escribir código de producción: revisar validación de formatos, borrado de staging al rechazar `NOT_A_RECEIPT`/`UNREADABLE_RECEIPT`, migración dual SQLite/PostgreSQL, integridad referencial y exposición de datos en `PATCH /api/v1/documents/{document_id}/receipt` y `GET /api/v1/receipts/summary`.
- **Fix `F05-T04-B01`:** extraer helper compartido de normalización de `sqlite:///...` relativo contra `<PROJECT_ROOT>` + `mkdir(parents=True, exist_ok=True)` y usarlo en `app/adapters/db/engine.py`, `app/modules/auth/bootstrap.py` y `alembic/env.py`. Añadir prueba de regresión ejecutando `bootstrap` / migración con `cwd=backend/` y URL relativa `sqlite:///data/doclenz.db`.
- **Migración Alembic dual (SQLite + PostgreSQL):**
  - Crear tablas `receipts` (1:1 con `documents`, `ON DELETE CASCADE`) y `receipt_items` (1:N con `receipts`, `ON DELETE CASCADE`) conforme a `docs/architecture/03-data-model-and-storage-contract.md §2`.
  - Actualizar el catálogo de perfiles fijos de sistema a exactamente 2 (`boleta` y `factura`) en `app/domain/profiles.py` y `app/adapters/db/seed.py` (manteniendo migración idempotente para bases existentes).
  - Deshabilitar en la API la creación/edición/eliminación arbitraria de perfiles (`POST/PATCH/DELETE /api/v1/profiles` devuelve `403` o se retira de rutas públicas manteniendo `GET /api/v1/profiles` solo lectura con `boleta` y `factura`).
- **Restricción estricta de formatos (`RF-02` y `RF-02b`):**
  - Solo PDF e imágenes compatibles por *magic bytes* y ≤ 50 MB.
  - `.txt` y `.md` deben devolverse como `415 UNSUPPORTED_MEDIA_TYPE` tanto en `POST /api/v1/documents` como en `POST /api/v1/documents/import-folder`.
- **Clasificador y extractor local determinista Perú/SUNAT (`backend/app/domain/receipts.py` + módulo `receipts`):**
  - Ejecuta sobre el texto extraído (PyMuPDF / RapidOCR) **antes** de persistir el archivo definitivo en almacenamiento o la fila en BD:
    - **Ilegible (`422 UNREADABLE_RECEIPT`):** texto vacío, ruido sin palabras legibles o longitud/señal alfanumérica insuficiente (ej. imagen en blanco, borrosa o de baja resolución) → elimina staging, no guarda en BD/disco, responde con código `UNREADABLE_RECEIPT`.
    - **No comprobante (`422 NOT_A_RECEIPT`):** texto legible pero sin evidencias válidas de boleta ni factura (ej. carta, historia clínica, contrato, apunte, artículo) → elimina staging, no guarda en BD/disco, responde con código `NOT_A_RECEIPT`.
    - **Válido (`boleta` | `factura`):** detecta tipo por marcadores claros (`FACTURA ELECTRÓNICA` / `FACTURA` / serie `F...` o `E001` vs `BOLETA DE VENTA ELECTRÓNICA` / `BOLETA` / serie `B...` o `EB01`), extrae cabecera (`series`, `correlative`, `receipt_number`, `issue_date`, `issue_time`, `due_date`, `currency`, `payment_method`), emisor (`issuer_ruc` 11 dígitos con validación módulo-11 SUNAT como señal/warning, `issuer_name`, `issuer_address`), cliente (`customer_doc_type`, `customer_doc_number`, `customer_name`, `customer_address`), montos (`subtotal`, `tax_igv`, `discount_amount`, `other_charges`, `total_amount`), líneas de detalle (`receipt_items[]`), `extraction_confidence` y `validation_warnings_json` (p. ej. `TOTAL_MISMATCH` si `subtotal + tax_igv` difiere de `total_amount`, `MISSING_ISSUER_RUC`, `INVALID_RUC_CHECK_DIGIT`, `MISSING_ISSUE_DATE`).
  - No requiere `profile_id` en el formulario de subida ni en `import-folder` (se asigna automáticamente `boleta` o `factura`; si un cliente legacy envía otro valor, se ignora o valida).
  - Sincroniza `documents.document_date = receipt.issue_date` y genera `documents.title` descriptivo (p. ej. `Factura F001-00012345 — Proveedor S.A.C.`) si no se pasó título manual.
  - Indexa también el resumen estructurado (emisor, RUC, serie-número, cliente, ítems) en el índice de búsqueda para que buscar por RUC, serie o nombre de producto encuentre el comprobante y sus citas.
- **Nuevos endpoints y payloads:**
  - `GET /api/v1/documents` y `GET /api/v1/documents/{document_id}` incluyen `receipt` (y `items[]` en detalle).
  - `PATCH /api/v1/documents/{document_id}/receipt` permite actualizar cabecera e ítems completos (`admin` y `user`), recalculando warnings y actualizando `documents.document_date`, `is_manually_edited = true` y `updated_by`.
  - `GET /api/v1/receipts/summary` devuelve totales para la vista de Inicio (`total_count`, `boleta_count`, `factura_count`, `totals_by_currency`, `recent[]`).
- **Evals actualizados (`backend/app/modules/evals/` y `tests/evals/`):**
  - Renovar dataset sintético (`synthetic-receipts-evals-v1`, 100 % ficticio) con boletas y facturas peruanas sintéticas (PDF + imagen con tildes/`ñ`) + casos negativos (`not-a-receipt`, `unreadable-blurry`), midiendo OCR CER/WER, clasificación/rechazo, extracción de cabecera+ítems, búsqueda Recall@K/MRR y grounding de citas.
- **Auditor POST obligatorio** sobre el código implementado en `IMP-T01`.

### `IMP-T02` — Contratos OpenAPI/TS + Frontend Auth, Header, Footer, Navegación e Inicio (`Riesgo 2`)
- **Contratos:** regenerar `docs/architecture/openapi-v1.json`, `frontend/src/shared/api/schema.ts` y `docs/architecture/contracts-manifest.json`; verificar `export-contracts.py --check` sin drift y `test_contract_guard.py` en verde.
- **Corrección `AuthProvider` y `RequireAuth`:**
  - Al detectar `401` desde `client.ts` (mediante evento/callback o estado de query `useMe`), limpiar inmediatamente el token y poner `isAuthenticated = false` y `user = null`.
  - Mientras `useMe()` resuelve un token inicial, mostrar estado de carga (`isLoading = true`) y **nunca** renderizar una vista protegida con `user = null`.
- **Página dedicada `/login` sin menú lateral:**
  - Si no hay sesión, navegar a `/` o cualquier ruta redirige a `/login`.
  - En `/login` **no** se renderiza `<Sidebar />`; se muestra una superficie limpia y centrada (Dirección A · Mesa de trabajo Navy, cero gradientes), con el `Topbar` arriba y el `Footer` abajo.
- **Header (`Topbar.tsx`) — bloque de usuario real:**
  - Retirar el selector `Español / English` del header.
  - Reemplazar el círculo estático `"U"` por el control de usuario con ícono `User` (`lucide-react`):
    - **Sin sesión:** enlace/botón con ícono de usuario y texto exacto **`Login`** hacia `/login`.
    - **Con sesión:** botón con ícono de usuario y **`user.display_name || user.username`**, que abre un menú desplegable accesible (teclado, `Escape`, cierre al clic fuera) mostrando el rol (`Administrador` / `Usuario`), enlace a **Configuración** y botón **Cerrar sesión** (`logout()` → `/login`).
- **Footer global (`Footer.tsx`):**
  - Pie de página sobrio presente en todo el `Shell` (tanto en `/login` como autenticado) conteniendo el selector accesible **`Español / English`** con persistencia.
- **Navegación y vista de Inicio (`/`):**
  - Retirar `Perfiles` de `NAV_ITEMS` y de las rutas activas (`/profiles` redirige a `/library` si alguien escribe la URL manualmente).
  - Reemplazar el `PlaceholderView` de `/` por una vista real **`HomeView`** consumiendo `GET /api/v1/receipts/summary`: tarjetas con total de comprobantes, boletas, facturas, acumulado por moneda, tabla de comprobantes recientes y accesos rápidos a subir/importar/buscar (con estados normal, vacío accionable, carga y error).

### `IMP-T03` — Frontend Comprobantes: Biblioteca, Importar Carpeta, Visor con Ítems, Búsqueda y Evals (`Riesgo 2`)
- **Biblioteca (`/library`):**
  - Eliminar el selector manual de perfil en la zona de subida y restringir `accept` a PDF e imágenes.
  - Mostrar filtro rápido de tipo (`Todos` / `Boletas` / `Facturas`) y tabla/tarjetas orientadas a comprobantes: badge `Factura` / `Boleta`, serie-número, emisor + RUC, fecha de emisión, moneda + total y botón de borrado según RBAC (`admin` cualquiera, `user` solo propios).
  - Manejo explícito y claro en ES/EN de errores al subir o importar carpeta:
    - `UNREADABLE_RECEIPT`: *"No se pudo leer la información del comprobante. Sube una imagen o PDF con mayor calidad."* (y equivalente en EN).
    - `NOT_A_RECEIPT`: *"El archivo no corresponde a una boleta ni a una factura. DocLenz solo recibe comprobantes de pago/compra."* (y equivalente en EN).
    - `UNSUPPORTED_MEDIA_TYPE`: indicar que solo se aceptan PDF e imágenes.
  - En `ImportFolderDialog`: traducir correctamente los códigos de motivo (`NOT_A_RECEIPT`, `UNREADABLE_RECEIPT`, `UNSUPPORTED_MEDIA_TYPE`, cuota, tamaño, etc.) en el resumen `imported`/`skipped`/`failed` (cerrando también el residual `POST-02` de `P-05a`).
- **Visor (`/documents/:id`):**
  - Mantener descarga real autenticada (`requestBlob`) y panel de páginas/citas resaltadas.
  - Panel estructurado de **Datos del comprobante** editable (guarda vía `PATCH /api/v1/documents/{id}/receipt` y persiste tras F5):
    - Cabecera: tipo (`Boleta` / `Factura`), serie, correlativo, fecha de emisión, hora, vencimiento, moneda, forma de pago.
    - Emisor: RUC, razón social/nombre, dirección.
    - Cliente: tipo doc, número doc, nombre/razón social, dirección.
    - Montos: subtotal, IGV, descuentos, otros cargos, total + alertas de validación visibles si existen.
    - **Tabla editable de ítems:** cantidad, unidad, descripción, precio unitario, importe total, con botones para añadir fila y eliminar fila.
- **Búsqueda (`/search`), Consulta y Evals (`/evals`):**
  - Adaptar filtros de búsqueda a tipo de comprobante (`Todos` / `Boleta` / `Factura`), fecha exacta, rango y texto/frase (placeholder sugiriendo RUC, razón social, serie o producto).
  - Adaptar etiquetas y métricas de *Evals* al dataset de comprobantes (`boleta`/`factura`, rechazo de no-comprobantes, precisión de campos/ítems).
- **Calidad visual y a11y:** cero gradientes (Dirección A), WCAG AA Claro/Oscuro, paridad total ES/EN en diccionarios, focus trap y navegación por teclado.

### `IMP-T04` — Gate E2E Human-Like intenso + Capturas Claro/Oscuro + README + DoD (`Riesgo 3`)
- **Gate E2E Human-Like intenso (`tests/e2e/`, `continue-on-failure`, cero muletas):**
  - Arrancar la app real con los comandos literales del `README.md` (probando además `bootstrap` ejecutado **desde `backend/`** con `sqlite:///data/doclenz.db` para verificar en vivo el fix `F05-T04-B01`).
  - Sin `page.route`, sin mocks, sin overrides, sin credenciales demo.
  - Cubrir **≥ 25 escenarios reales** incluyendo:
    1. Acceso sin sesión a `/` y `/settings` → redirige a `/login` sin sidebar; header muestra `[👤 Login]`; footer muestra `Español / English`; cambio de idioma en footer desde `/login`.
    2. Intento de login fallido (error claro) + login correcto como `admin` → header muestra `[👤 Nombre del admin]`, aparece sidebar sin `Perfiles`, Inicio muestra resumen real.
    3. Menú de usuario en header → ir a Configuración y Cerrar sesión → vuelve a `/login` y header vuelve a `[👤 Login]`; invalidación de sesión (`401`) limpia y redirige a `/login` (sin vista fantasma).
    4. Subida real de **Factura PDF** sintética peruana y **Boleta imagen PNG** sintética (con tildes/`ñ`, RUC, dirección, subtotal, IGV, total e ítems) → clasificación automática correcta, datos e ítems guardados en BD y visibles en Biblioteca e Inicio.
    5. Errores humanos reales: subir `.txt` (rechazado `415`), subir `.txt` renombrado a `.pdf` (rechazado por *magic bytes*), subir PDF/imagen que es una carta/historia clínica (rechazado `422 NOT_A_RECEIPT` con mensaje claro y 0 filas creadas), subir imagen casi en blanco/borrosa (rechazado `422 UNREADABLE_RECEIPT` sugiriendo mayor calidad y 0 filas creadas), archivo > 50 MB rechazado.
    6. Importación por carpeta (`RF-02b`) con carpeta mixta (factura válida + boleta válida + carta no-comprobante + imagen borrosa + `.txt` + ruta inexistente) verificando resumen exacto `imported`/`failed` traducido.
    7. Edición manual en el visor de campos de cabecera y de filas de ítems + F5 verificando persistencia en BD; descarga real del archivo original.
    8. Búsqueda por filtro `Boleta` vs `Factura`, por RUC, por razón social, por rango de fechas y por texto de un ítem + clic en cita navegando al visor; consulta local determinista + bloqueo de LLM sin consentimiento.
    9. RBAC con cuenta `user`: puede subir boletas/facturas, importar carpeta y editar datos/ítems, solo borra comprobantes propios (403 en ajenos), solo lee Evals, no accede a Sistema ni Equipo.
    10. Evals ejecutado en vivo por `admin`, cambio Claro/Oscuro y ES/EN desde footer persistido tras F5, y vista responsive móvil `390×844` + escritorio `1440×900`.
- **Capturas reales actualizadas (`docs/images/`):** re-capturar Claro y Oscuro (`1440×900`, navegador real) reflejando la nueva UI (Login limpio con footer ES/EN, Inicio/Resumen, Biblioteca de comprobantes, Visor con ficha e ítems, Búsqueda/Citas, Evals, Configuración/Equipo) y retirar capturas obsoletas de `Perfiles`.
- **`README.md` (en voz natural de Lino):** actualizar descripción, flujo de comprobantes (boletas y facturas SUNAT), formatos (PDF/imágenes), enlaces a las nuevas capturas Claro/Oscuro y comandos verificados (0 lenguaje robótico de gates internos).
- **DoD completo:** backend (orden canónico e invertido), frontend, E2E real, `ruff`, `mypy --strict`, `tsc`, `eslint`, `pnpm build`, `export-contracts.py --check`, guardia SHA-256, `uv audit`, `pnpm audit`, `check-hygiene.py = 0` tras cada escritura de evidencia, y teardown (`0` listeners en 8000/5173, `0` archivos en `%TEMP%`).

---

## 4. Criterios de aceptación verificables (`CA-01`..`CA-14`)

| ID | Criterio verificable | Verifica | Evidencia |
|---|---|---|---|
| `CA-01` | Auditor PRE y Auditor POST completos en `IMP-T01` sin bloqueantes ni `RIESGO ACEPTADO` sin `G-10` | Auditor | `reports/audits/IMP/IMP-T01-auditor.md` |
| `CA-02` | Fix `F05-T04-B01`: `bootstrap` y migraciones Alembic funcionan con `cwd=backend/` y `sqlite:///data/doclenz.db` + migración `receipts`/`receipt_items` compatible SQLite y PostgreSQL (≥ 6 pruebas) | Tester | `reports/implementation/IMP/IMP-T01-tester.md` |
| `CA-03` | Ingesta individual y por lote acepta solo PDF/imágenes (`.txt`/`.md` → `415`), clasifica `boleta`/`factura`, extrae cabecera+ítems y rechaza sin guardar en disco/BD `NOT_A_RECEIPT` y `UNREADABLE_RECEIPT` (≥ 20 pruebas backend) | Tester | `reports/implementation/IMP/IMP-T01-tester.md` |
| `CA-04` | `PATCH /api/v1/documents/{id}/receipt`, `GET /api/v1/receipts/summary`, búsqueda por datos de comprobante y *Evals* de comprobantes pasan en orden canónico e invertido (0 fallos) | Tester | `reports/implementation/IMP/IMP-T01-tester.md` |
| `CA-05` | Contratos OpenAPI/TS regenerados sin drift (`export-contracts.py --check = 0`) y guardia SHA-256 en verde | Tester | `reports/implementation/IMP/IMP-T02-tester.md` |
| `CA-06` | `AuthProvider` limpia sesión ante `401` sin vista fantasma; sin sesión redirige a `/login` sin sidebar; header muestra `[👤 Login]` o `[👤 Nombre]` + menú/logout; `Footer` aloja `Español / English`; `/profiles` retirado; Inicio muestra resumen real (≥ 14 pruebas frontend) | Tester | `reports/implementation/IMP/IMP-T02-tester.md` |
| `CA-07` | Biblioteca (filtro Boleta/Factura, badges, sin selector de perfil, avisos claros `NOT_A_RECEIPT`/`UNREADABLE_RECEIPT`), Importar carpeta traducido y Visor con ficha estructurada + tabla editable de ítems (≥ 14 pruebas frontend) | Tester | `reports/implementation/IMP/IMP-T03-tester.md` |
| `CA-08` | Búsqueda/Consulta/Evals adaptados a comprobantes, WCAG AA Claro/Oscuro, paridad ES/EN, cero gradientes y `tsc`/`eslint`/`pnpm build` en 0 | Tester | `reports/implementation/IMP/IMP-T03-tester.md` |
| `CA-09` | Gate E2E Human-Like intenso: **≥ 25 escenarios reales** en navegador real (`continue-on-failure`, 0 muletas, 0 `page.route`, 0 mocks, probando `bootstrap` desde `backend/`), 100 % `PASSED` | Tester | `reports/implementation/IMP/IMP-T04-tester.md` |
| `CA-10` | Capturas reales Claro/Oscuro actualizadas en `docs/images/` (sin capturas viejas de `Perfiles`) y enlazadas sin roturas en `README.md` | Tester | `reports/implementation/IMP/IMP-T04-tester.md` |
| `CA-11` | `README.md` actualizado en voz natural de Lino (0 lenguaje robótico/gates internos) reflejando el alcance real de comprobantes Boletas/Facturas | Tester | `reports/implementation/IMP/IMP-T04-tester.md` |
| `CA-12` | Suite backend en orden canónico e invertido (`0 failed`), frontend (`0 failed`), `ruff`/`mypy --strict`/`tsc`/`eslint`/`build`/`uv audit`/`pnpm audit` en 0 | Tester | `reports/implementation/IMP/IMP-T04-tester.md` |
| `CA-13` | `check-hygiene.py = 0` (`P4 = 0`) tras cada escritura de evidencia y en el cierre; `0` rutas del host en dumps/stack traces | Tester / Architect | `reports/verification/P05-IMP-architect.md` |
| `CA-14` | Teardown completo (`0` listeners en 8000/5173, `0` procesos propios, `0` archivos en `%TEMP%`), `temporary/` intacto (`G-11` no ejecutado), 0 `git push` (`G-12` no ejecutado) y detención formal para Ronda 2 de Lino | Architect | `reports/verification/P05-IMP-architect.md` |

---

## 5. Reglas de verificación aritmética, higiene continua y commits
1. En todo criterio `≥ N`, el Tester verifica aritmética real por **re-collect y reejecución** desglosando `archivo::test` y conteo efectivo por criterio.
2. En todo volcado de error o stack trace guardado en `evidence/`, normalizar rutas del host a `<PROJECT_ROOT>` y `<VENV>` antes de guardar.
3. Ejecutar `uv run --project backend python tools/scripts/check-hygiene.py` inmediatamente tras cada escritura de reporte o evidencia (`0 findings` obligatorio).
4. Regla **«sin reportes, no hay commit»**: commit local en `main` solo al cerrar cada tarea con sus reportes completos y `check-hygiene = 0`, **sin `git push`**.
5. Al completar `IMP-T04`, entregar `reports/verification/P05-IMP-architect.md` (incluyendo guía actualizada de arranque para la Ronda 2 exploratoria de Lino), actualizar `docs/sdd/tasks.md` y `STATE.md`, y **detenerse retornando al CTO**.
