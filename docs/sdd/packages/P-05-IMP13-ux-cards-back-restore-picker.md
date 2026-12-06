# Paquete P-05-IMP13 — Cards en Visor, botón universal «Atrás» con preservación de filtros, unificación de «Exportar a Excel», retiro de LLM + Respaldo/Recuperación y fix del selector nativo de carpetas

- **Proyecto:** DocLenz
- **Fase:** P-05-IMP13 (mejoras finales de UX, respaldo/recuperación y selector local previas a `P-05b`)
- **Base verificada:** `HEAD f780c9c` (`P-05-IMP12` cerrado y aprobado por CTO)
- **Autorización:** Lino (2026-12-06)
- **Política de metodología:** SDD + TDD estricto, uso de `.agents/skills/impeccable/`, cero regresiones sobre `P-05-IMP12`, Gate E2E Human-Like real en Playwright CLI, Auditor estático y `check-hygiene.py = 0 (P4 = 0)`.
- **Gates vigentes:** `G-5` cerrado (0 llamadas LLM reales), `G-7` cerrado (0 Docker), `G-11` cerrado (NO borrar `temporary/`), `G-12` cerrado (NO hacer `git push`).

---

## 1. Objetivo

Resolver 7 ajustes concretos detectados en la validación manual de `P-05-IMP12`:

1. **Agrupación visual en cards en el Visor (`ReceiptEditor.tsx`):** agrupar cada sección (`Cabecera`, `Emisor`, `Cliente`, `Montos`, `Ítems`) y cada par etiqueta + valor/input dentro de cards/celdas limpias tanto en modo lectura como en modo edición (aplicando `impeccable`).
2. **Retirar «Proveedor LLM» de Configuración (`SystemTab.tsx`):** no se contempla en esta versión.
3. **Respaldo completo descargable + nueva sección «Recuperación» en Configuración:** incluir `receipts`, `receipt_items` y archivos originales en el respaldo `.zip`, mostrar ubicación/descarga, y añadir restauración verificada (solo `admin`, con backup automático de seguridad previo).
4. **Unificar «Exportar a Excel» en Búsqueda (`/search`):** dejar un único botón `Exportar a Excel` a la altura de `Resultados`, deshabilitado con 0 seleccionados y habilitado al seleccionar ≥ 1 registro para exportar los seleccionados.
5. **Botón universal «← Atrás» preservando el estado de Búsqueda:** navegar siempre a la página anterior real; al volver a `/search` desde un documento, restaurar automáticamente texto, filtros, resultados y página sin perder el trabajo.
6. **Selector nativo de carpeta SIEMPRE delante del navegador:** forzar la ventana del diálogo OS al primer plano (`topmost` + `focus_force`) para que nunca quede detrás de Chrome/Edge.
7. **Permitir carpetas de usuario (como Escritorio / Documentos / unidades locales elegidas en el selector nativo):** corregir el falso bloqueo `OUTSIDE_ALLOWED_ROOT` manteniendo siempre el bloqueo estricto de carpetas protegidas del SO, raíces de disco, rutas UNC y symlinks.

---

## 2. Requisitos y criterios de aceptación (`CA-01` a `CA-07`)

### `CA-01` — Agrupación en cards de datos y campos en el Visor (`ReceiptEditor.tsx` + `styles.css`)
- Aplicar `.agents/skills/impeccable/` en `ReceiptEditor.tsx` y `styles.css`:
  - Encapsular cada sección (`Cabecera`, `Emisor`, `Cliente`, `Montos`, `Ítems`) en un sub-card con borde nítido, cabecera clara y espaciado consistente.
  - Dentro de cada sección, agrupar visualmente cada par **etiqueta + dato** (en modo lectura) y **etiqueta + campo de entrada** (en modo edición) como celdas/cards individuales con fondo sutil y borde definido, de modo que `RUC del emisor`, `Razón social del emisor`, `Tipo de documento del cliente`, `Nombre del cliente`, direcciones y montos se lean y editen con claridad profesional.
  - Mantener 0 overflow en 1440×900 y 360×800 en Claro y Oscuro.

### `CA-02` — Retirar «Proveedor LLM» de Configuración (`SystemTab.tsx`)
- Eliminar completamente la sección visual `Proveedor LLM` (`Estado: Desactivado (modo local)`) de `SettingsView` / `SystemTab.tsx`.
- Mantener los adaptadores internos en backend desactivados bajo `G-5` sin exponer el panel en la UI de esta versión.

### `CA-03` — Respaldo completo descargable y nueva sección «Recuperación» (solo `admin`)
- **Backend (`backend/app/modules/settings/backup.py` y `routes.py`):**
  - Extender `create_local_backup` para incluir en el `.zip` **todas** las tablas del producto (añadiendo `receipts` y `receipt_items` que faltaban en `safe_columns`) además de un snapshot binario consistente de SQLite (`doclenz.db`) y los archivos originales bajo `files/` con su SHA-256 en `manifest.json` (`format_version: 2`, compatible con lectura de `v1`).
  - Exponer endpoints seguros (solo `admin`, cookie `HttpOnly` + CSRF `Origin`):
    - `GET /api/v1/settings/backups` — lista los respaldos locales disponibles en `.backups/` (nombre, fecha, tamaño en bytes; nunca rutas absolutas del host en la API pública si no corresponde, mostrando nombre de archivo y carpeta relativa `.backups/`).
    - `GET /api/v1/settings/backups/{filename}/download` — descarga segura del `.zip` (validando nombre estricto sin path traversal, `X-Content-Type-Options: nosniff`).
    - `POST /api/v1/settings/restore` (`multipart/form-data` con archivo `.zip` o `backup_name` existente) — **Recuperación segura:**
      1. Validar formato `.zip`, tamaño máximo seguro, **protección anti zip-slip y anti zip-bomb** y verificación de `manifest.json` + SHA-256 de todos los archivos incluidos antes de tocar nada.
      2. Crear automáticamente un **respaldo preventivo** del estado actual antes de sobrescribir.
      3. Restaurar atómicamente la base de datos y los archivos almacenados en el directorio de almacenamiento configurado, recargando/invalidando conexiones SQLite de forma segura y devolviendo resumen (`restored_documents`, `restored_receipts`, `pre_restore_backup`).
      4. Rechazar con `403` a usuarios no `admin` y con `422` archivos corruptos o inválidos sin alterar el estado actual.
  - Regenerar `contracts/openapi.v1.json` y `frontend/src/shared/api/schema.ts` (0 drift, `operationId` únicos, guardia 4/4).
- **Frontend (`SystemTab.tsx`):**
  - En **`Respaldo`**: explicar claramente dónde se guarda (`<ruta de almacenamiento>/.backups/`), permitir **`Crear respaldo`**, listar los respaldos recientes y ofrecer botón **`Descargar`** por respaldo.
  - Añadir sección **`Recuperación`** (solo `admin`): permitir seleccionar un archivo `.zip` de respaldo (o elegir uno de la lista local), mostrar diálogo de confirmación explícita (avisando que se creará un respaldo preventivo antes de restaurar) y ejecutar la restauración con estado claro de progreso, éxito o error.

### `CA-04` — Unificar botón «Exportar a Excel» en Búsqueda (`/search`)
- En `SearchView.tsx`:
  - Retirar el botón redundante **`Exportar seleccionados a Excel`** de la barra de selección.
  - Conservar **un único botón `Exportar a Excel`** a la altura del encabezado `Resultados`:
    - Permanece **deshabilitado** cuando hay `0` registros seleccionados (con `title`/aviso claro: «Selecciona al menos un comprobante para exportar»).
    - Se **habilita** apenas haya `≥ 1` registro seleccionado y exporta únicamente los registros seleccionados (`GET /api/v1/receipts/export.xlsx?document_ids=...`).

### `CA-05` — Botón universal «← Atrás» con preservación de filtros en Búsqueda
- Implementar un componente/acción consistente **`← Atrás`** (ES) / **`← Back`** (EN) en la navegación de las páginas internas (`/documents/:id`, `/import-review`, `/unreadable-review`, `/search`, `/library`, `/evals`, `/settings`, `/team` cuando exista historial previo en la sesión de la app, manteniendo fallback lógico a `/library` o `/home` si se accede directo por URL).
- **Preservación real del estado de `/search`:**
  - Persistir en `sessionStorage` el estado activo de Búsqueda (`query`, `filters`, `submitted`, `page`, resultados/consulta activa) al ejecutar una búsqueda y al abrir cualquier documento desde `/search`.
  - Cuando el usuario revisa un documento filtrado y pulsa **`← Atrás`**, regresa a **`/search` exactamente con los mismos filtros y resultados cargados** (sin tener que volver a filtrar desde cero).
  - Si viene de `/import-review`, `← Atrás` regresa a `/import-review` conservando el lote (sin romper `CA-04` de `IMP7` ni el diálogo «Cambios sin guardar»).

### `CA-06` — Ventana del selector nativo de carpeta siempre delante del navegador
- En el servicio de `POST /api/v1/system/pick-folder`:
  - Configurar la ventana raíz oculta de `tkinter` con `root.attributes("-topmost", True)`, `root.lift()`, `root.focus_force()`, `root.update()` (y en Windows `SetForegroundWindow` si está disponible) antes de abrir `filedialog.askdirectory(parent=root)` para garantizar que el explorador de Windows aparezca **siempre al frente** de Chrome/Edge y nunca escondido atrás.
  - Limpiar `root.destroy()` siempre en `finally`.

### `CA-07` — Permitir carpetas de usuario (Escritorio / Documentos / carpetas elegidas en selector nativo)
- **Causa raíz:** `default_folder_policy()` en `backend/app/modules/ingestion/path_policy.py` solo incluía `Path.home()`, rechazando carpetas legítimas como Escritorio redirigido (OneDrive o una unidad local distinta) con `OUTSIDE_ALLOWED_ROOT`.
- **Solución segura:**
  - Ampliar `default_folder_policy()` para incluir automáticamente las carpetas estándar del usuario en Windows (p. ej. `Desktop`/`Escritorio`, `Documents`, `Downloads`, `OneDrive` si existen) **y** cuando una carpeta fue elegida explícitamente por el usuario en el selector nativo local (`POST /api/v1/system/pick-folder`), registrarla como raíz temporal autorizada para esa sesión/proceso (en memoria acotada), permitiendo preview e importación sin falso error `OUTSIDE_ALLOWED_ROOT`.
  - **Mantener intactas todas las barreras de seguridad:** rechazar siempre directorios protegidos del SO (`SystemRoot`/`Windows`, `Program Files`, `/etc`, `/usr`, etc.), raíces completas de disco (letras de unidad, `/`), rutas UNC (`\\...`), streams alternativos y escapes por symlink/reparse point.

---

## 3. Plan de tareas sugerido

1. **`IMP13-T01` (Backend — Respaldo v2 + Recuperación segura, fix `pick-folder` al frente y política de rutas para Escritorio/selector nativo + contratos):**
   - `CA-03`, `CA-06`, `CA-07` bajo TDD (RED→GREEN) en `tests/unit/` y `tests/integration/` (incluyendo prueba anti zip-slip, prueba de restauración completa de `receipts` + `receipt_items` + archivos, prueba 403 para `user`, prueba de rechazo de `SystemRoot`/raíz de disco y aceptación de carpeta autorizada por `pick-folder`).
   - Regenerar OpenAPI + `schema.ts` (0 drift, `operationId` únicos, guardia 4/4).
2. **`IMP13-T02` (Frontend — Cards en Visor, retiro de Proveedor LLM, UI Respaldo/Recuperación, botón único «Exportar a Excel» en Búsqueda y navegación «← Atrás» con estado preservado):**
   - `CA-01`, `CA-02`, `CA-03` (UI), `CA-04`, `CA-05` aplicando `.agents/skills/impeccable/` bajo TDD (RED→GREEN) en `tests/frontend/`.
   - Actualizar y ampliar suite E2E real para `CA-01..CA-07`.
3. **`IMP13-T03` (Auditoría estática + Gate E2E Human-Like + cierre documental):**
   - Auditoría independiente (`Auditor`) enfocada en seguridad de `restore` (zip-slip, zip-bomb, RBAC `admin`, backup preventivo, integridad SQLite), `path_policy` (sin bypass a rutas protegidas), contratos y revisión `impeccable` Claro/Oscuro.
   - Verificación independiente (`Tester`) con Playwright CLI real (Gate E2E Human-Like sin muletas cubriendo `CA-01..CA-07` + regresión completa), `pytest` canónico e invertido, `vitest`, `tsc`, `eslint`, `pnpm build`, `ruff`, `mypy --strict`, `uv audit`, `pnpm audit`, `check-hygiene.py = 0 (P4 = 0)` y teardown de puertos 8000/5173.
   - Reportes en `reports/implementation/IMP13/`, `reports/audits/IMP13/` y cierre en `reports/verification/P05-IMP13-architect.md` + actualización de `STATE.md`.

---

## 4. Criterios de salida de `P-05-IMP13`

- `CA-01` a `CA-07` `PASSED` por Tester independiente con evidencia real.
- `Auditor`: sin `CRITICAL`/`HIGH`.
- Backend (canónico e invertido), frontend, Gate E2E Human-Like, lint/typecheck/build, `uv audit`, contratos (0 drift, guardia 4/4) y `check-hygiene.py = 0 (P4 = 0)` en verde.
- `temporary/` intacto (`G-11`), `0` `git push` (`G-12`), árbol limpio (salvo `.pi/` local no versionado).
- Pausa para revisión del CTO y validación manual de Lino antes de abrir `P-05b`.
