# Paquete P-05-IMP7 — Lote con selección múltiple, progreso real, detección de duplicados y regreso a Revisión de lote

- **Proyecto:** DocLenz
- **Fase:** P-05-IMP7 (mejoras de flujo por lote previas a `P-05b`)
- **Base verificada:** `HEAD 719f644` (`P-05-IMP6` cerrado y aprobado por CTO)
- **Autorización:** Lino (2026-12-02, Opción A para `CA-01`)
- **Política de metodología:** SDD + TDD estricto, cero regresiones sobre `P-05-IMP6`, Gate E2E Human-Like real en Playwright CLI, Auditor estático y `check-hygiene.py = 0 (P4 = 0)`.
- **Gates vigentes:** `G-5` cerrado (0 llamadas LLM reales), `G-7` cerrado (0 Docker), `G-11` cerrado (NO borrar `temporary/`), `G-12` cerrado (NO hacer `git push`).

---

## 1. Objetivo

Resolver 4 defectos y mejoras de UX detectados en la validación manual del flujo de importación por lote:

1. **Modal «Importar carpeta / lote» (Opción A):** añadir selección múltiple de archivos (sin el diálogo de advertencia nativo del navegador para carpetas), mantener «Seleccionar carpeta» con nota aclaratoria sobre el permiso del navegador y confirmar el resumen con el estilo UI propio de DocLenz antes de iniciar la carga.
2. **Barra de progreso real durante la importación:** mostrar avance real archivo por archivo (`0 % → 100 %` y `Procesando X de N`) en lugar de una barra estática.
3. **Detección de comprobantes duplicados (`tipo + serie + correlativo`):** advertir duplicados contra la BD confirmada y dentro del mismo lote, permitiendo decidir explícitamente por fila: **Cargar nuevamente**, **Reemplazar anterior** o **Eliminar del lote**.
4. **Regreso intacto desde «Ver completo» a «Revisión de lote»:** evitar perder el lote al revisar/editar un borrador individual desde `/import-review`, regresando a `/import-review` con los datos actualizados para guardar todo el lote junto.

---

## 2. Requisitos y criterios de aceptación (`CA-01` a `CA-04`)

### `CA-01` — Modal de importación (Opción A)
- En `frontend/src/features/library/components/ImportFolderDialog.tsx`:
  - Ofrecer dos botones claros en la zona de selección:
    1. **`Seleccionar archivos`** (`<input type="file" multiple accept=".pdf,.png,.jpg,.jpeg,.webp" />`), que abre el explorador nativo sin disparar el diálogo de confirmación de carpeta del navegador y permite seleccionar varios archivos a la vez.
    2. **`Seleccionar carpeta`** (`<input type="file" webkitdirectory multiple />`), acompañado de una nota breve discreta aclarando que el navegador pedirá confirmación local de acceso a la carpeta.
  - Mostrar el resumen previo dentro del modal con el estilo UI de DocLenz (origen elegido, cantidad de archivos soportados vs. ignorados, opción de subcarpetas cuando aplica y límites `200 archivos · 50 MB por archivo · 512 MB en total`) antes de pulsar **`Importar`**.
  - Mantener la opción secundaria plegable «Escribir una ruta manualmente» (endpoint `import-folder`) por compatibilidad.

### `CA-02` — Barra de progreso real archivo por archivo
- En el flujo de importación desde archivos/carpeta seleccionados en navegador:
  - Subir y procesar los archivos soportados **secuencialmente archivo por archivo** (`as_draft=true`, con cookie `HttpOnly` y verificación CSRF `Origin`), actualizando en vivo el estado del modal:
    - `<progress value={processed} max={total} aria-valuenow={processed} aria-valuemin={0} aria-valuemax={total} />` mostrando avance real visible desde `0 %` hasta `100 %`.
    - Etiqueta viva con contador, porcentaje y nombre saneado del archivo actual (ES: `Procesando {current} de {total} ({percent} %): {name}` / EN: `Processing {current} of {total} ({percent}%): {name}`).
  - Si un archivo individual falla o es ilegible/no soportado, registrar su estado sin abortar el resto del lote y continuar hasta el 100 %, cerrando con el resumen completo en `/import-review`.
  - Conservar `POST /api/v1/documents/import-batch` y `POST /api/v1/documents/import-folder` en backend por compatibilidad de contratos y pruebas existentes.

### `CA-03` — Detección de duplicados (`tipo + serie + correlativo`) y resolución explícita
- **Regla de coincidencia:** normalizar `receipt_type` (minúsculas), `series` (`strip().upper()`) y `correlative` (`strip()`). Solo se marca duplicado cuando los tres campos están presentes (no vacíos).
- **Backend:**
  - En la ingesta/detalle de comprobantes y/o mediante consulta dedicada (`POST /api/v1/documents/check-duplicates` o campo estructurado `duplicate_match` en la respuesta del borrador/lote), detectar si ya existe al menos un comprobante **confirmado** en BD (`documents.review_status = 'confirmed'` + `receipts`) con la misma tupla `(receipt_type, series, correlative)`, devolviendo `document_id`, `receipt_number`, `issuer_name`, `issue_date`, `total_amount` y `can_replace` (respetando RBAC: `admin` o propietario del documento existente).
  - Extender `POST /api/v1/documents/confirm-batch` para aceptar reemplazos explícitos (p. ej. `replace_pairs: list[{document_id: str, replace_document_id: str}]`):
    - Validar RBAC antes de borrar el comprobante anterior (`403` si un `user` intenta reemplazar un comprobante ajeno, sin borrar ni corromper nada).
    - Eliminar el comprobante anterior (BD en cascada + archivo físico, tolerando `FileNotFoundError`) y confirmar el nuevo de forma consistente.
    - Mantener compatibilidad hacia atrás cuando `replace_pairs` no se envía o viene vacío.
  - Sincronizar OpenAPI (`contracts/openapi.v1.json`) y tipos frontend (`schema.ts` / `v1-planned-types.ts`) con 0 drift y `operationId` únicos.
- **Frontend (`/import-review`):**
  - Detectar y señalizar tanto **duplicados contra Biblioteca confirmada** como **duplicados dentro del mismo lote** (dos borradores de la misma carga con igual `tipo + serie + correlativo`).
  - Mostrar alerta visible **`Posible duplicado`** (`Possible duplicate`) con el detalle del comprobante existente o repetido en el lote.
  - Mostrar **3 acciones explícitas** en cada fila duplicada con estado seleccionado visible:
    1. **`Cargar nuevamente`** (`Keep both`) — confirma el nuevo dejando el anterior intacto.
    2. **`Reemplazar anterior`** (`Replace existing`) — marca el par para reemplazar el existente al guardar el lote (solo disponible para duplicados en BD donde `can_replace === true`; si no tiene permiso, mostrar deshabilitado con motivo claro).
    3. **`Eliminar del lote`** (`Remove from batch`) — ejecuta `DELETE` sobre el borrador actual y lo quita del lote sin tocar el existente.
  - Bloquear **`Guardar lote`** mientras exista cualquier duplicado sin decisión elegida, mostrando un aviso claro indicando cuántos duplicados faltan por resolver.

### `CA-04` — Regreso desde «Ver completo» a «Revisión de lote» sin perder el lote
- Al pulsar **`Ver completo`** en una fila de `/import-review`, abrir el visor del borrador conservando el contexto de origen (p. ej. `?from=import-review`) y manteniendo el lote activo persistido en `sessionStorage`.
- En `frontend/src/features/viewer/DocumentView.tsx`:
  - Cuando el visor se abre desde `import-review`:
    - El botón de cabecera y el botón inferior de regreso deben decir **`← Volver a Revisión de lote`** (ES) / **`← Back to Batch Review`** (EN) y navegar a `/import-review` (nunca a `/library`).
    - Al pulsar **`Guardar`** en el borrador abierto desde `/import-review`, guardar los cambios en el comprobante (`PATCH` de `receipt`) **manteniendo el documento en estado `draft`** (sin confirmarlo anticipadamente ni romper el lote) y **regresar automáticamente a `/import-review`**.
    - Si el usuario pulsa volver con ediciones sin guardar, mostrar el diálogo «Cambios sin guardar» (Seguir editando / Salir sin guardar hacia `/import-review`).
    - Si el usuario pulsa **`Eliminar`** en ese borrador, eliminarlo, retirarlo del lote y regresar a `/import-review` conservando el resto del lote intacto.
- En `frontend/src/features/library/ImportReviewView.tsx`:
  - Al volver desde «Ver completo», reconciliar y refrescar los datos de los borradores activos desde la API para reflejar inmediatamente cualquier edición hecha (emisor, serie-correlativo, fecha, total, alertas y re-evaluación de duplicados) y permitir pulsar **`Guardar lote`** para confirmar todos los archivos del lote juntos.

---

## 3. Plan de tareas sugerido

1. **`IMP7-T01` (Backend — detección de duplicados + reemplazo seguro en `confirm-batch` + contratos):**
   - Lógica de normalización y detección de duplicados `(receipt_type, series, correlative)` sobre comprobantes confirmados.
   - Soporte de `replace_pairs` con RBAC estricto y borrado seguro en `POST /api/v1/documents/confirm-batch`.
   - Regenerar OpenAPI + tipos TS (0 drift, `operationId` únicos, guardia 4/4).
   - Pruebas TDD (RED→GREEN) en `tests/unit/` y `tests/integration/` (incluyendo intento `403` de `user` reemplazando comprobante ajeno, reemplazo exitoso por propietario/admin, y `keep both`).
2. **`IMP7-T02` (Frontend — Opción A modal, progreso real por archivo, UI de duplicados y regreso a `/import-review`):**
   - `ImportFolderDialog.tsx` (`CA-01`, `CA-02`), `ImportReviewView.tsx` (`CA-03`, `CA-04`), `DocumentView.tsx` (`CA-04`), i18n ES/EN y estilos Claro/Oscuro responsivos.
   - Pruebas Vitest/Testing Library TDD (RED→GREEN) cubriendo `CA-01..CA-04`.
3. **`IMP7-T03` (Auditoría estática + Gate E2E Human-Like + cierre documental):**
   - Auditoría independiente (`Auditor`) enfocada en RBAC de reemplazo en `confirm-batch`, consistencia de estados draft/confirmed, contratos y a11y/i18n.
   - Verificación independiente (`Tester`) con Playwright CLI real (sin muletas) sobre `CA-01..CA-04` + regresión completa de la suite E2E, backend canónico e invertido, frontend, `ruff`/`mypy --strict`/`tsc`/`eslint`/`pnpm build`, `uv audit`/`pnpm audit`, `check-hygiene.py = 0 (P4 = 0)` y teardown de puertos 8000/5173.
   - Reportes en `reports/implementation/IMP7/`, `reports/audits/IMP7/` y cierre en `reports/verification/P05-IMP7-architect.md` (con guía corta de validación para Lino) + actualización de `STATE.md`.

---

## 4. Criterios de salida de `P-05-IMP7`

- `CA-01` a `CA-04` `PASSED` por Tester independiente con evidencia real.
- `Auditor`: sin `CRITICAL`/`HIGH`.
- Backend (canónico e invertido), frontend, Gate E2E Human-Like, lint/typecheck/build, `uv audit`/`pnpm audit`, contratos (0 drift, guardia 4/4) y `check-hygiene.py = 0 (P4 = 0)` en verde.
- `temporary/` intacto (`G-11`), `0` `git push` (`G-12`), árbol limpio (salvo `.pi/` local no versionado).
- Pausa para revisión del CTO y validación manual de Lino antes de abrir `P-05b`.
