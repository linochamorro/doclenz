# Paquete P-05-IMP12 — Pulido profesional con Impeccable, selector nativo de carpeta sin popup, «Revisar» + aceptar todo el lote, edición/exportación en lote desde Búsqueda y limpieza de puntuación

- **Proyecto:** DocLenz
- **Fase:** P-05-IMP12 (elevación visual integral con `impeccable` y productividad en lote previa a `P-05b`)
- **Base verificada:** `HEAD e1bfcd3` (`P-05-IMP11` + `IMP11-T03` cerrados y aprobados por CTO)
- **Autorización:** Lino (2026-12-05)
- **Política de metodología:** SDD + TDD estricto, cero regresiones sobre `P-05-IMP11-T03`, uso obligatorio de la skill `.agents/skills/impeccable/`, Gate E2E Human-Like real en Playwright CLI, Auditor estático y `check-hygiene.py = 0 (P4 = 0)`.
- **Gates vigentes:** `G-5` cerrado (0 llamadas LLM reales), `G-7` cerrado (0 Docker), `G-11` cerrado (NO borrar `temporary/`), `G-12` cerrado (NO hacer `git push`).

---

## 1. Objetivo

Elevar la calidad visual de toda la aplicación a nivel profesional (especialmente en **Modo Claro**, donde hoy los bordes de botones, inputs y paneles se pierden contra el fondo blanco) usando la skill **`impeccable`**, y resolver 5 mejoras funcionales concretas:

1. **Pulido visual integral con `impeccable` (Claro y Oscuro):** bordes nítidos y contraste WCAG ≥ 3:1 en todos los botones secundarios, inputs, selects, textareas, tarjetas y caja de «Límites del lote», con jerarquía tipográfica y acabados profesionales en todas las vistas.
2. **Eliminar el popup del navegador en «Importar carpeta» en uso local Windows:** selector nativo de carpeta del sistema operativo vía endpoint local seguro (`POST /api/v1/system/pick-folder`, solo habilitado en local con display disponible) + fallback transparente a `webkitdirectory` en entornos sin display / CI.
3. **«Revisar» + «Aceptar y guardar todo el lote» + botón «Volver a Biblioteca» siempre visible:** renombrar `Ver completo` → `Revisar`, ofrecer aceptación rápida de todo el lote sin revisar uno por uno, y asegurar botón visible de regreso a Biblioteca en carga individual y revisión de lote.
4. **Acciones avanzadas en lote desde Búsqueda (`/search`):** **Exportar seleccionados a Excel** y **Editar en lote** (propagar cambios de campos comunes como emisor, RUC, dirección del emisor, forma de pago, moneda o cliente a todos los comprobantes seleccionados/filtrados).
5. **Retirar «Puntuación: …» de las tarjetas de Búsqueda:** eliminar el score interno RRF de la UI de `/search` manteniendo `score` en el contrato API para Evals.

---

## 2. Requisitos y criterios de aceptación (`CA-01` a `CA-06`)

### `CA-01` — Pulido visual profesional en todas las vistas con la skill `impeccable`
- Ejecutar la skill `.agents/skills/impeccable/` (auditoría + pulido visual) en `frontend/src/styles.css` y componentes principales (`HomeView`, `LibraryView`, `ImportFolderDialog`, `ImportReviewView`, `DocumentView`, `ReceiptEditor`, `SearchView`, `ResultCard`, `EvalsView`, `SettingsView`, `TeamView`).
- **Correcciones obligatorias en Modo Claro (y coherencia en Modo Oscuro):**
  - **Botones secundarios** (`Importar carpeta`, `Exportar a Excel`, `Seleccionar carpeta`, `Cancelar`, `Revisar`, `Volver a cargar`, `-`/`+`/`Restablecer`, `Re-extraer datos`, `Volver a Biblioteca`, paginación): borde bien definido y visible contra fondo blanco (contraste ≥ 3:1, p. ej. `#94a3b8` / `#64748b` en hover, superficie limpia con ligera elevación y foco accesible claro).
  - **Campos de formulario** (`input`, `select`, `textarea` en Visor, Búsqueda, Configuración, Login): borde nítido y visible en reposo (`1px solid` de alto contraste en Claro y Oscuro), fondo diferenciado y anillo `:focus-visible` limpio.
  - **Bloque «Límites del lote»** en `ImportFolderDialog`: contenedor visualmente remarcado (fondo suave tintado, borde completo visible + acento lateral Navy/Slate, tipografía clara).
  - **Tarjetas, tablas y cabeceras:** separación limpia entre superficie de página y paneles, badges legibles, cero elementos que «se pierdan» contra el fondo blanco.
  - Cero overflow horizontal en 1440×900 y 360×800 en Claro y Oscuro.

### `CA-02` — Selector nativo de carpeta sin popup del navegador (en uso local) + fallback seguro
- **Backend:**
  - Añadir endpoint `POST /api/v1/system/pick-folder` (autenticado con cookie `HttpOnly` + CSRF `Origin`):
    - Solo se ejecuta si el servidor corre en local con soporte de diálogo nativo de escritorio (p. ej. `tkinter.filedialog.askdirectory` en hilo aislado para no bloquear el event loop de FastAPI, sin depender de paquetes externos) y devuelve `{ supported: bool, cancelled: bool, folder_path: str | None }` (en modo headless/CI/remoto donde no hay display o si `DOCLENZ_DISABLE_NATIVE_PICKER=1`, devuelve `{ supported: false, cancelled: false, folder_path: null }` sin error 500).
    - **Seguridad:** nunca exponer excepciones internas ni rutas fuera de lo elegido por el usuario; la ruta devuelta pasa por las mismas validaciones de `path_policy` y límites (`200 archivos · 50 MB · 512 MB · 5 niveles`) de `import-folder`.
  - Cuando el usuario elige una carpeta mediante el selector nativo, ofrecer endpoint ligero de inspección o vista previa (`POST /api/v1/documents/import-folder/preview` devolviendo `{ folder_name, supported_count, ignored_count, files }` sin rutas completas del servidor en la UI) e importar con progreso real archivo por archivo (o mostrando el resumen antes de pulsar `Importar`).
- **Frontend (`ImportFolderDialog.tsx`):**
  - Al pulsar **`Seleccionar carpeta`**, intentar primero `POST /api/v1/system/pick-folder`.
  - Si `supported: true` y el usuario elige carpeta: **no aparece ningún popup de advertencia del navegador**; se muestra el resumen de DocLenz (`Carpeta: <nombre>`, `Archivos soportados`, `Archivos ignorados`) y al pulsar **`Importar`** se procesa el lote y abre `/import-review`.
  - Si `supported: false` (entorno headless/CI/remoto), caer automáticamente y de forma transparente al selector `<input type="file" webkitdirectory multiple />` existente.

### `CA-03` — «Revisar», «Aceptar y guardar todo el lote» y botón «Volver a Biblioteca» visible
- En `ImportReviewView.tsx` (`/import-review`):
  - Renombrar **`Ver completo`** → **`Revisar`** (ES) / **`Review`** (EN).
  - Hacer visible la acción **`Aceptar y guardar todo el lote`** (ES) / **`Accept & save all`** (EN) tanto en la barra superior del resumen como al pie de la lista, permitiendo confirmar todo el lote en un clic sin revisar archivo por archivo (manteniendo el bloqueo solo cuando existan duplicados sin decisión elegida).
  - Asegurar botón **`← Volver a Biblioteca`** claramente visible y remarcado (tanto arriba como abajo) aparte del sidebar.
- En `DocumentView.tsx` (`/documents/:id`):
  - Mantener **`← Volver a Biblioteca`** (en carga individual) o **`← Volver a Revisión de lote`** (cuando viene de `/import-review`) bien destacado y visible en la cabecera y en el pie del formulario.

### `CA-04` — Exportar seleccionados a Excel desde Búsqueda (`/search`) y Biblioteca (`/library`)
- **Backend (`GET /api/v1/receipts/export.xlsx`):**
  - Soportar parámetro opcional `document_ids` (lista repetida o separada por comas, p. ej. `?document_ids=id1&document_ids=id2`) para exportar únicamente los comprobantes confirmados seleccionados por el usuario, manteniendo todos los controles de seguridad (cookie `HttpOnly`, `JOIN receipts`, sanitización anti Formula Injection, 2 hojas `Comprobantes` e `Ítems`, columna `Fecha de carga`).
- **Frontend:**
  - En la barra de selección múltiple de **`/search`** (y **`/library`**), añadir el botón **`Exportar seleccionados a Excel`** (`Export selected to Excel`) que descarga `doclenz-comprobantes-YYYY-MM-DD.xlsx` con los comprobantes marcados.

### `CA-05` — Edición masiva en lote de comprobantes seleccionados desde Búsqueda (`/search`)
- **Backend:**
  - Añadir endpoint `POST /api/v1/receipts/bulk-update` (autenticado con cookie `HttpOnly` + CSRF `Origin`):
    - Cuerpo validado con Pydantic (`extra="forbid"`): `document_ids: list[str]` (1..200 IDs) + `fields` opcionales con los campos comunes seguros para propagar en lote:
      `issuer_ruc`, `issuer_name`, `issuer_address`, `payment_method`, `currency`, `customer_doc_type`, `customer_doc_number`, `customer_name`, `customer_address`.
    - Solo actualiza los campos explícitamente incluidos en `fields` (nunca sobreescribe campos no marcados ni montos/ítems/serie/correlativo individuales).
    - Valida RBAC estricto por documento (`admin` o propietario `uploaded_by == user.id`): si un `user` incluye documentos ajenos, no los modifica y los reporta en `forbidden_ids`.
    - Marca `is_manually_edited = True`, `updated_by = user.id`, regenera el resumen estructurado y re-indexa búsqueda/embeddings de cada comprobante actualizado.
    - Devuelve `{ updated_ids: list[str], forbidden_ids: list[str], not_found_ids: list[str] }`.
  - Regenerar `contracts/openapi.v1.json` y `frontend/src/shared/api/schema.ts` (0 drift, `operationId` únicos, guardia 4/4).
- **Frontend (`/search`):**
  - En la barra de selección múltiple de `/search`, añadir botón **`Editar en lote`** (`Bulk edit`).
  - Al pulsarlo, abrir modal profesional con el estilo de DocLenz que:
    - Muestra cuántos comprobantes se actualizarán (indicando si alguno ajeno no se modificará por permisos).
    - Precarga los valores del **primer comprobante seleccionado** como referencia editable y permite activar mediante checkbox qué campos se desean aplicar a todos los seleccionados (p. ej. `Razón social del emisor`, `RUC del emisor`, `Dirección del emisor`, `Forma de pago`, `Moneda`, `Nombre del cliente`, `Dirección del cliente`).
    - Al confirmar **`Aplicar a seleccionados`**, invoca `POST /api/v1/receipts/bulk-update`, muestra confirmación clara con el conteo actualizado y refresca automáticamente los resultados de `/search`.

### `CA-06` — Eliminar «Puntuación: …» de las tarjetas de Búsqueda
- En `frontend/src/features/search/components/CitationLink.tsx` / `ResultCard.tsx`:
  - Dejar de renderizar el texto/badge `Puntuación: <valor>` (`Score: <valor>`) en los resultados de `/search`.
  - Conservar el campo `score` en el DTO backend (`SearchResult`) y en el módulo de `Evals` para no romper contratos ni métricas de evaluación.

---

## 3. Plan de tareas sugerido

1. **`IMP12-T01` (Backend — `pick-folder` + preview local, `export.xlsx?document_ids=...`, `POST /api/v1/receipts/bulk-update` + contratos):**
   - Implementación y pruebas TDD (RED→GREEN) en `tests/unit/` y `tests/integration/` (incluyendo RBAC estricto en `bulk-update`, `export.xlsx` filtrado por `document_ids`, y fallback seguro `supported: false` en `pick-folder` sin display).
   - Regenerar OpenAPI + `schema.ts` (0 drift, `operationId` únicos, guardia 4/4).
2. **`IMP12-T02` (Frontend — Pulido integral con `impeccable`, «Revisar» + aceptar todo, picker nativo con fallback, modal «Editar en lote» + «Exportar seleccionados», quitar «Puntuación»):**
   - Aplicar `.agents/skills/impeccable/` sobre `styles.css` y todas las vistas (verificando Claro/Oscuro y 1440×900 / 360×800).
   - Implementar `CA-01`..`CA-06` bajo TDD (RED→GREEN) en `tests/frontend/` y actualizar/ampliar suite E2E.
3. **`IMP12-T03` (Auditoría estática + Gate E2E Human-Like + cierre documental):**
   - Auditoría independiente (`Auditor`) enfocada en seguridad de `pick-folder` (sin fuga de rutas/excepciones), RBAC/CSRF de `bulk-update`, `export.xlsx`, contratos y revisión `impeccable` en Claro/Oscuro.
   - Verificación independiente (`Tester`) con Playwright CLI real (Gate E2E Human-Like sin muletas cubriendo `CA-01..CA-06` + regresión completa + capturas de contraste en Modo Claro y Oscuro), `pytest` canónico e invertido, `vitest`, `tsc`, `eslint`, `pnpm build`, `ruff`, `mypy --strict`, `uv audit`, `pnpm audit`, `check-hygiene.py = 0 (P4 = 0)` y teardown de puertos 8000/5173.
   - Reportes en `reports/implementation/IMP12/`, `reports/audits/IMP12/` y cierre en `reports/verification/P05-IMP12-architect.md` + actualización de `STATE.md`.

---

## 4. Criterios de salida de `P-05-IMP12`

- `CA-01` a `CA-06` `PASSED` por Tester independiente con evidencia real (incluyendo verificación visual en Modo Claro y Modo Oscuro).
- `Auditor`: sin `CRITICAL`/`HIGH`.
- Backend (canónico e invertido), frontend, Gate E2E Human-Like, lint/typecheck/build, `uv audit`, contratos (0 drift, guardia 4/4) y `check-hygiene.py = 0 (P4 = 0)` en verde.
- `temporary/` intacto (`G-11`), `0` `git push` (`G-12`), árbol limpio (salvo `.pi/` local no versionado).
- Pausa para revisión del CTO y validación manual de Lino antes de abrir `P-05b`.
