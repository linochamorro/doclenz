# Paquete `P-05-IMP19` — Login sin «SUNAT», progreso real al importar carpeta local, fechas `DD-MM-AAAA`, orden de Biblioteca por emisión y fecha en selector de respaldo

**Proyecto:** DocLenz (`projects/portfolio/doclenz/`)  
**Fecha:** `2026-12-12` · **Base:** `HEAD fb4eb68` (`P-05-IMP18` aprobado por CTO)  
**Origen:** Validación manual de Lino tras `P-05-IMP18` (5 ajustes funcionales y UX).  
**Harness ejecutor:** OpenCode Harness (`architect` orquestando `developer`, `designer`, `auditor` y `tester` independientes).

---

## 1. Objetivo y alcance cerrado

Resolver 5 mejoras concretas detectadas por Lino en uso real:

| CA | Requisito de Lino | Resultado verificable |
|---|---|---|
| `CA-01` | Retirar «SUNAT» del subtítulo superior del Login | `auth.hero.eyebrow` pasa a `COMPROBANTES · BOLETAS Y FACTURAS` (ES) y `RECEIPTS · INVOICES & SALES RECEIPTS` (EN), sin «SUNAT» visible en el Login. |
| `CA-02` | Barra de progreso real al importar carpeta (selector nativo del SO y ruta manual) | Al importar una carpeta vía `POST /api/v1/documents/import-folder/stream` (NDJSON), la barra arranca en `0 %` y avanza archivo por archivo (`1/N`, `2/N`, …, `N/N` + `100 %` pintado antes de navegar a `/import-review`), nunca estática llena desde el inicio. |
| `CA-03` | Formato de fechas visible y editable en `DD-MM-AAAA` | Todas las fechas de documentos y vistas muestran `DD-MM-AAAA` (y fecha+hora `DD-MM-AAAA HH:MM`); los campos `Fecha de emisión` y `Vencimiento` en el visor (y edición en lote si aplica) aceptan y muestran `DD-MM-AAAA` (placeholder completo sin cortarse) manteniendo `YYYY-MM-DD` en BD/API; Excel exportado muestra `DD-MM-AAAA` / `DD-MM-AAAA HH:MM`. |
| `CA-04` | Biblioteca ordenada por fecha de emisión | `GET /api/v1/documents` ordena los comprobantes confirmados por fecha de emisión descendente (`COALESCE(receipts.issue_date, documents.document_date) DESC`), con registros sin fecha al final y desempate estable (`documents.created_at DESC, documents.id DESC`). |
| `CA-05` | Selector «Respaldo local» en Recuperación con fecha y hora | Cada opción del `<select>` de Recuperación muestra `<filename> · DD-MM-AAAA HH:MM · <tamaño>` para ayudar a elegir la copia correcta. |

**Fuera de alcance (reservado a `P-05b`):** deuda `LOW`/INFO heredada, `pnpm audit LOW` (`minimatch` dev), limpieza `tests/.tmp/` y capturas viejas, `LICENSE`/CI badge/`README.md`, `F05-T05`, `G-11` (`temporary/`) y `G-12` (`git push`).

---

## 2. Especificación técnica por criterio

### `CA-01` — Login sin «SUNAT»
- Actualizar `frontend/src/shared/i18n/dictionaries.ts`:
  - ES: `"auth.hero.eyebrow": "COMPROBANTES · BOLETAS Y FACTURAS"`.
  - EN: `"auth.hero.eyebrow": "RECEIPTS · INVOICES & SALES RECEIPTS"`.
- Comprobar que en `/login` (ES y EN) no aparezca la palabra `SUNAT` y que el layout siga cabiendo en una pantalla (`1366×768` y `1440×900`, `0` scroll vertical) y en `360 px` sin overflow horizontal.

### `CA-02` — Progreso real archivo por archivo en «Importar carpeta» local (`import-folder/stream`)
- **Causa raíz actual:** cuando el usuario elige una carpeta con el selector nativo del SO (`POST /api/v1/system/pick-folder`) o escribe una ruta manual, `importManual` llama a `POST /api/v1/documents/import-folder` en una sola petición HTTP síncrona y deja `progress = undefined`, pintando `<progress>` sin `value` (en Chromium/Windows se ve como barra azul llena al 100 % desde el inicio).
- **Backend (`backend/app/modules/ingestion/`):**
  - Conservar `POST /api/v1/documents/import-folder` 100 % retrocompatible.
  - Añadir `POST /api/v1/documents/import-folder/stream` (con `operation_id` único y OpenAPI actualizado) que:
    - Exija exactamente la misma seguridad que `import-folder`: `current_user`, `require_cookie_write_origin`, `resolve_allowed_folder`, cuotas, límites (`200` archivos, `50 MB`/archivo, `512 MB`/lote, profundidad `5`) y lectura confinada `O_NOFOLLOW`.
    - Valide la carpeta y sus errores previos (`400`/`403`/`404`/`422`) **antes** de abrir el `StreamingResponse`, devolviendo los mismos códigos de error JSON que `import-folder`.
    - Enumere primero los candidatos soportados (`total = len(candidates)`) y responda con `StreamingResponse(..., media_type="application/x-ndjson", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})`.
    - Emita líneas NDJSON puras (solo nombres saneados `_safe_name`, **nunca** rutas internas):
      - Inicial: `{"type":"progress","processed":0,"total":N,"current_name":"<safe_name_1_o_vacio>"}`.
      - Tras procesar cada archivo `i` (`1..N`): `{"type":"progress","processed":i,"total":N,"current_name":"<safe_name_siguiente_o_vacio>"}`.
      - Final: `{"type":"complete","summary": <FolderImportResponse JSON>}`.
      - Error inesperado en curso: `{"type":"error","code":"<codigo_estable>"}` (sin `str(exc)` ni rutas).
    - Reutilizar la lógica de ingesta por archivo de `folder_import.py` sin duplicar reglas de negocio ni OCR.
- **Frontend (`frontend/src/features/library/importWorkflow.ts` + `endpoints.ts` + `ImportFolderDialog.tsx`):**
  - `importManual` consume `POST /api/v1/documents/import-folder/stream` con `fetch` (`credentials: "include"`) + `ReadableStream` (`getReader()` + `TextDecoder`), parseando cada línea NDJSON y llamando a `setImportState({ kind: "loading", progress })` en vivo.
  - Al recibir `complete` (con `total > 0`), fijar el `100 %` con `flushSync` + `await nextPaintFrame()` antes de guardar en `sessionStorage` y navegar a `/import-review`, igual que `importSelection`.
  - Si un entorno de test/mock no devuelve `application/x-ndjson` o no provee `body.getReader()`, conservar fallback limpio a `import-folder` sin romper tests existentes.
  - El modal de «Importar carpeta» debe seguir cabiendo sin scroll vertical en `1366×768` y `1440×900` mostrando la barra determinada (`value`/`max`, `0 % → … → 100 %`) y el texto vivo (`Importando archivo X de N (P %) — nombre`).
- **Contratos:** regenerar `contracts/openapi.json` y tipos TS del frontend; validar `0` drift y guardia `4/4`.

### `CA-03` — Formato de fechas `DD-MM-AAAA` (y `DD-MM-AAAA HH:MM`)
- **Regla de oro:** BD, API JSON, OpenAPI y parámetros de consulta (`date_from`, `date_to`) permanecen en **ISO `YYYY-MM-DD`** (y `created_at` UTC ISO-8601) para preservar ordenamiento SQL, filtros y contratos. La conversión ocurre en la capa de presentación/entrada de UI y en el formato visible del Excel exportado.
- **Utilidad única en frontend (`frontend/src/shared/ui/timestamp.ts` o módulo hermano `dates.ts`):**
  - `formatDateDMY(iso)`: `"2026-10-20"` → `"20-10-2026"`; valores vacíos/inválidos → `null`.
  - `parseDateDMYToISO(value)`: valida estrictamente `DD-MM-AAAA` con comprobación real de calendario (rechaza `30-02-2026`, `32-01-2026`, `2026-10-20`, texto arbitrario) y devuelve `"YYYY-MM-DD"` (o `""` si vacío).
  - `formatUploadedAt(value, timeZone?)`: devolver **`DD-MM-AAAA HH:MM`** (ej. `12-12-2026 17:45`).
- **Vistas y componentes a alinear:**
  - **Visor (`ReceiptEditor.tsx`):**
    - Modo lectura: `Fecha de emisión` y `Vencimiento` en `DD-MM-AAAA`.
    - Modo edición: inputs de texto para `Fecha de emisión` y `Vencimiento` con valor inicial formateado en `DD-MM-AAAA`, placeholder `DD-MM-AAAA` (ajustar `min-width`/padding de la celda para que `DD-MM-AAAA` nunca se corte como `AAAA-MM-D` en `t03`), validación estricta con mensaje claro ES/EN (`Usa el formato DD-MM-AAAA` / `Use DD-MM-YYYY format`) y conversión a ISO `YYYY-MM-DD` antes de `PATCH` (vacío → `null`).
    - Subtítulo «Cargado el …» en `DocumentView.tsx`: usa `formatUploadedAt` → `DD-MM-AAAA HH:MM`.
  - **Biblioteca (`LibraryView.tsx`):** columna «Fecha de emisión» en `DD-MM-AAAA` y «Fecha de carga» en `DD-MM-AAAA HH:MM`.
  - **Revisión de lote (`ImportReviewView.tsx`):** fecha de emisión de cada comprobante en `DD-MM-AAAA`.
  - **Búsqueda (`ResultCard.tsx`, `SearchFilters.tsx`, `BulkEditDialog.tsx`):**
    - Tarjetas de resultados muestran fecha en `DD-MM-AAAA`.
    - Si `BulkEditDialog` permite editar fecha, usa el mismo formato y validador `DD-MM-AAAA` → ISO.
    - En `SearchFilters.tsx`, si los filtros de fecha son `<input type="text">` usar `DD-MM-AAAA` → ISO; si son `<input type="date">` nativos, mantener compatibilidad con `date_from`/`date_to` ISO sin romper los filtros existentes.
  - **Evals (`EvalsView.tsx`) y Respaldos (`SystemTab.tsx`):** heredan `formatUploadedAt` → `DD-MM-AAAA HH:MM`.
  - **Exportación Excel (`backend/app/modules/receipts/export.py`):** formatear columnas de fecha de emisión/vencimiento como `DD-MM-AAAA` y fecha de carga como `DD-MM-AAAA HH:MM` (respetando la neutralización contra Formula Injection y el orden determinista).

### `CA-04` — Biblioteca ordenada por fecha de emisión
- **Backend (`backend/app/modules/ingestion/routes.py` → `list_documents`):**
  - Reemplazar `statement.order_by(Document.created_at.desc(), Document.id)` por ordenación por fecha de emisión descendente, dejando nulos al final y desempatando de forma determinista:
    ```python
    effective_issue_date = func.coalesce(Receipt.issue_date, Document.document_date)
    statement.order_by(
        case((effective_issue_date.is_(None), 1), else_=0).asc(),
        effective_issue_date.desc(),
        Document.created_at.desc(),
        Document.id.desc(),
    )
    ```
  - Verificar que funciona igual en SQLite y PostgreSQL (sin depender de sintaxis específica de un motor).
  - Verificar que al editar `issue_date` de un comprobante en el visor y volver a Biblioteca, la posición del comprobante se actualiza según su nueva fecha de emisión.

### `CA-05` — Selector «Respaldo local» en Recuperación con fecha y hora
- **Frontend (`frontend/src/features/settings/components/SystemTab.tsx`):**
  - En el `<select id="settings-restore-backup">`, cada `<option value={artifact.filename}>` muestra:
    `{artifact.filename} · {formatUploadedAt(artifact.created_at) ?? artifact.created_at} · {formatFileSize(artifact.size_bytes, locale)}`
    Ejemplo: `doclenz-backup-20261212-01.zip · 12-12-2026 17:45 · 50,2 MB`.
  - Funciona tanto para respaldos nuevos (`doclenz-backup-AAAAMMDD-XX.zip`) como para respaldos legados con UUID, en ES y EN, Claro/Oscuro y 360 px.

---

## 3. Plan de tareas (`IMP19-T01`..`IMP19-T03`)

1. **`IMP19-T01` (Developer — Backend + Contratos):**
   - `CA-02` (`POST /api/v1/documents/import-folder/stream` NDJSON con progreso real por archivo y misma política de seguridad/path_policy/CSRF/cuotas).
   - `CA-04` (`list_documents` ordenado por `COALESCE(Receipt.issue_date, Document.document_date) DESC` con nulos al final y desempate estable).
   - `CA-03` (formato `DD-MM-AAAA` / `DD-MM-AAAA HH:MM` en exportación Excel).
   - Regenerar `contracts/openapi.json` + tipos TS; pruebas TDD (RED → GREEN).
2. **`IMP19-T02` (Designer + Developer — Frontend + UX):**
   - `CA-01` (retirar «SUNAT» de `auth.hero.eyebrow` en ES/EN).
   - `CA-02` (`importWorkflow.ts` consumiendo `import-folder/stream` + `BatchProgressMeter` + `flushSync` al 100 % antes de navegar).
   - `CA-03` (`formatDateDMY`, `parseDateDMYToISO`, `formatUploadedAt` en `DD-MM-AAAA` / `DD-MM-AAAA HH:MM` en Visor, Biblioteca, Revisión de lote, Búsqueda, Evals y Respaldos; placeholder `DD-MM-AAAA` sin cortarse).
   - `CA-05` (fecha y hora en cada `<option>` del selector «Respaldo local» en `SystemTab.tsx`).
   - Revisión visual con `.agents/skills/impeccable/` (Claro/Oscuro, 1366×768, 1440×900 y 360 px).
3. **`IMP19-T03` (Auditor + Tester independientes + Gate E2E + Cierre):**
   - Auditoría estática (`reports/audits/IMP19/IMP19-auditor.md`): seguridad de `import-folder/stream` (CSRF, RBAC, `path_policy`, `O_NOFOLLOW`, 0 fuga de rutas en NDJSON, 0 `str(exc)`), validación de fechas `DD-MM-AAAA`, orden SQL portable y contratos.
   - Tester independiente con Playwright CLI real (0 muletas) verificando `CA-01`..`CA-05` en vivo + actualización/ampliación del Gate E2E Human-Like (`100 % PASSED`, 0 `pageerror`, 0 HTTP 5xx).
   - `check-hygiene.py = 0 (P4 = 0)`, teardown `0` listeners, `temporary/` intacto (`G-11`), `0` `git push` (`G-12`).
   - Cierre documental en `reports/verification/P05-IMP19-architect.md`, `STATE.md` y `docs/sdd/tasks.md`.

---

## 4. Restricciones y gates obligatorios

- **Privacidad:** 100 % datos sintéticos en pruebas, fixtures, capturas y reportes. Prohibido incluir datos reales de comprobantes de Lino.
- **Sin Docker (`G-7`), sin APIs LLM reales (`G-5`), sin `git push` (`G-12`).**
- **`temporary/` intacto (`G-11`):** prohibido ejecutar `Remove-Item`/`rm` sobre `temporary/` ni sobre sus subcarpetas.
- **No tocar `IMP/`, `IMP2/` ni `docs/images/`** (salvo autorización expresa).
- **Regla «sin reportes, no hay commit»** y **`check-hygiene.py = 0 (P4 = 0)`** antes de cada commit.
