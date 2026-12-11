# Paquete P-05-IMP17 — Login en una pantalla, modal de carpeta más ancho, imagen fija (sticky) en Visor, botón oculto tras Guardar en lote, «Ver todos» en Biblioteca/Búsqueda y fix de filtro de fechas

- **Proyecto:** DocLenz
- **Fase:** P-05-IMP17 (pulido final de UX y corrección de filtro de fechas previo a `P-05b`)
- **Base verificada:** `HEAD 05abd03` (`P-05-IMP16` cerrado y aprobado por CTO)
- **Autorización:** Lino (2026-12-10)
- **Política de metodología:** SDD + TDD estricto, uso de `.agents/skills/impeccable/`, cero regresiones sobre `P-05-IMP16`, Gate E2E Human-Like real en Playwright CLI, Auditor estático y `check-hygiene.py = 0 (P4 = 0)`.
- **Gates vigentes:** `G-5` cerrado (0 llamadas LLM reales), `G-7` cerrado (0 Docker), `G-11` cerrado (**PROHIBIDO tocar o borrar `temporary/`**), `G-12` cerrado (NO hacer `git push`).

---

## 1. Objetivo

Resolver 7 detalles finales de UX y un bug real de filtrado por fecha detectados en la validación manual:

1. **Login completo en una sola pantalla sin scroll y centrado vertical (`LoginView.tsx`).**
2. **Copy del Login más breve, claro y natural (sin la palabra «buscables»).**
3. **Modal «Importar carpeta» más ancho para aprovechar el espacio y evitar scroll innecesario.**
4. **Imagen del comprobante fija (`position: sticky`) en el Visor mientras se hace scroll en los datos de la derecha.**
5. **Ocultar el botón «Aplicar a seleccionados» tras guardar con éxito en «Editar en lote».**
6. **Opción «Ver todos» (selector de tamaño de vista + scroll) en Biblioteca y Búsqueda para seleccionar y exportar sin limitarse a páginas cortas.**
7. **Corregir el filtro de fechas en Búsqueda para usar siempre `COALESCE(receipts.issue_date, documents.document_date)` y mantener sincronizado `document.document_date`.**

---

## 2. Requisitos y criterios de aceptación (`CA-01` a `CA-07`)

### `CA-01` — Login compacto en 1 pantalla sin scroll y alineado verticalmente (`LoginView.tsx` + `styles.css`)
- En escritorio (`1440×900` y `1366×768`):
  - Centrar verticalmente ambas columnas (`align-items: center`) dentro del alto disponible entre el topbar y el footer.
  - Acotar la altura de la imagen hero (`max-height: clamp(190px, 34vh, 290px)`, `object-fit: contain`) y compactar los márgenes para que **toda la vista de Login (topbar, hero, texto, tarjeta de acceso y footer de idioma) quepa en 1 sola pantalla sin scroll vertical**.
  - En móvil (`360×800`), mantener apilado limpio en 1 columna sin overflow horizontal, en Claro y Oscuro.

### `CA-02` — Copy del Login más breve y natural (`dictionaries.ts` + `LoginView.tsx`)
- Retirar la palabra «buscables» y las viñetas extensas que empujan el alto de la pantalla, dejando un mensaje corto y claro:
  - **ES:**
    - Eyebrow: `COMPROBANTES SUNAT · BOLETAS Y FACTURAS`
    - Titular: `Organiza tus boletas y facturas en segundos.`
    - Subtítulo: `Extrae datos con OCR local, revisa lotes, encuentra comprobantes al instante y exporta a Excel — todo sin salir de tu equipo.`
  - **EN:**
    - Eyebrow: `SUNAT RECEIPTS · INVOICES & SALES RECEIPTS`
    - Titular: `Organize your receipts and invoices in seconds.`
    - Subtítulo: `Extract data with local OCR, review batches, find records instantly, and export to Excel — 100% on your machine.`

### `CA-03` — Modal «Importar carpeta» más ancho sin scroll innecesario (`ImportFolderDialog.tsx` + `styles.css`)
- Ampliar el ancho máximo del modal en escritorio (`width: min(680px, 92vw)`) y compactar el espaciado interno (p. ej. disponiendo límites y resumen de carpeta de forma ordenada y legible) para que **todo el contenido del modal —incluidos límites, resumen de carpeta, barra de progreso y botones— quepa sin scroll** en escritorio (`1440×900` / `1366×768`), manteniendo responsive limpio a `360×800`.

### `CA-04` — Imagen del Visor fija (`sticky`) al hacer scroll en los datos (`DocumentView.tsx` + `styles.css`)
- En la vista de 2 columnas de escritorio del Visor (`/documents/:id`):
  - La columna izquierda (pestañas `Imagen`/`Texto OCR`, barra de zoom `-`/`+`/`Restablecer` y visor de imagen) debe mantenerse **fija en pantalla (`position: sticky; top: 1rem; align-self: start;`)** con altura máxima adaptada al viewport (`max-height: calc(100vh - 6rem)`) mientras el usuario hace scroll hacia abajo en la columna derecha (`Datos del comprobante`, `Emisor`, `Cliente`, `Montos`, `Ítems`).
  - Mantener intactos el zoom (`50 %`–`300 %`) y el arrastre con el mouse (`drag-to-pan`) dentro del contenedor fijo.
  - En móvil (1 columna), comportamiento normal sin `sticky` para no cubrir el formulario.

### `CA-05` — Ocultar «Aplicar a seleccionados» tras guardar con éxito en «Editar en lote» (`BulkEditDialog.tsx`)
- Cuando `POST /api/v1/receipts/bulk-update` finaliza con éxito (`result !== null`), **no renderizar el botón `Aplicar a seleccionados`** (ni siquiera deshabilitado): mostrar únicamente el resumen del resultado y el botón primario **`Cerrar`** (`Close`).

### `CA-06` — Opción «Ver todos» con scroll en Biblioteca (`/library`) y Búsqueda (`/search`)
- **Backend:**
  - Ampliar el tope seguro de `page_size` en `GET /api/v1/documents` y `POST /api/v1/search` de `200` a `1000` (manteniendo paginación por defecto para cargas rápidas) y regenerar OpenAPI + `schema.ts` (0 drift, guardia 4/4).
- **Frontend (`LibraryView.tsx` y `SearchView.tsx`):**
  - Añadir un selector de tamaño de vista claro (ES/EN): **`10` · `25` · `50` · `Todos`** (en Biblioteca, por defecto `10`) y **`20` · `50` · `Todos`** (en Búsqueda, por defecto `20`).
  - Cuando se selecciona **`Todos`**, cargar hasta `1000` registros en una sola vista con contenedor de scroll vertical limpio (ocultando los controles de paginación innecesarios cuando todos los registros caben en la vista), permitiendo marcar con checkboxes y exportar a Excel o editar en lote todos los comprobantes filtrados sin quedar cortado por página.

### `CA-07` — Fix del filtro de fechas en Búsqueda (`backend/app/modules/search/service.py` + `receipts/service.py`)
- **Causa raíz diagnosticada:** `_LEXICAL_SQL`, `_SUMMARY_RECALL_SQL` y `semantic_candidates` en `backend/app/modules/search/service.py` filtraban por `documents.document_date` en lugar de `COALESCE(receipts.issue_date, documents.document_date)`. Cuando un comprobante tenía `document_date = None` o desfasado respecto a `receipts.issue_date` (p. ej. tras edición manual o re-extracción), quedaba excluido silenciosamente al buscar con texto + rango de fechas (`date_from`..`date_to`).
- **Solución requerida:**
  - En todos los caminos de búsqueda (`_LEXICAL_SQL`, `_SUMMARY_RECALL_SQL`, `semantic_candidates` y `_filter_only_candidates`), usar siempre **`COALESCE(r.issue_date, d.document_date)`** como fecha efectiva del comprobante para `date_eq`, `date_from` y `date_to`.
  - En `backend/app/modules/receipts/service.py` (`update_receipt` / `reextract` / ingesta), sincronizar siempre `document.document_date = receipt.issue_date`.
  - Cubrir con pruebas TDD (RED→GREEN): un comprobante con `documents.document_date = None` (o diferente) y `receipts.issue_date = 2026-06-16` debe aparecer en búsquedas con texto + rango `2026-01-01`..`2026-07-31` (en modos léxico, semántico e híbrido), y editar `issue_date` debe actualizar también `document.document_date`.

---

## 3. Plan de tareas sugerido

1. **`IMP17-T01` (Backend — fix filtro de fechas `COALESCE(r.issue_date, d.document_date)` + sync `document_date` + `page_size <= 1000` + contratos + TDD):**
   - `CA-07` y parte backend de `CA-06` bajo TDD (RED→GREEN) en `tests/unit/` y `tests/integration/`.
   - Regenerar OpenAPI + `schema.ts` (0 drift, `operationId` únicos, guardia 4/4).
2. **`IMP17-T02` (Frontend — Login 1 pantalla + copy claro, modal carpeta ancho, visor sticky, ocultar Aplicar tras éxito y selector «Ver todos» + TDD):**
   - `CA-01..CA-06` aplicando `.agents/skills/impeccable/` bajo TDD (RED→GREEN) en `tests/frontend/`.
   - Añadir escenarios E2E reales cubriendo `CA-01..CA-07`.
3. **`IMP17-T03` (Auditoría estática + Gate E2E Human-Like + cierre documental):**
   - Revisión del `Auditor` (seguridad/rendimiento de `page_size=1000`, consistencia de fechas, a11y/i18n/Claro/Oscuro).
   - Verificación independiente del `Tester` con Playwright CLI real (Gate E2E Human-Like sin muletas cubriendo `CA-01..CA-07` + regresión completa; **prohibido tocar o borrar `temporary/`**), `pytest` canónico e invertido, `vitest`, `tsc`, `eslint`, `pnpm build`, `ruff`, `mypy --strict`, `uv audit`, `pnpm audit`, contratos 0 drift / guardia 4/4, `check-hygiene.py = 0 (P4 = 0)` y teardown de puertos 8000/5173.
   - Reportes en `reports/implementation/IMP17/`, `reports/audits/IMP17/` y cierre en `reports/verification/P05-IMP17-architect.md` + actualización de `STATE.md`.

---

## 4. Criterios de salida de `P-05-IMP17`

- `CA-01` a `CA-07` `PASSED` por Tester independiente con evidencia real.
- `Auditor`: sin `CRITICAL`/`HIGH`.
- Backend (canónico e invertido), frontend, Gate E2E Human-Like, lint/typecheck/build, `uv audit`, contratos (0 drift, guardia 4/4) y `check-hygiene.py = 0 (P4 = 0)` en verde.
- `temporary/` **no modificado** (`G-11` cerrado), `0` `git push` (`G-12` cerrado), árbol limpio (salvo `.pi/` local no versionado).
- Pausa para revisión del CTO y validación manual de Lino antes de abrir `P-05b`.
