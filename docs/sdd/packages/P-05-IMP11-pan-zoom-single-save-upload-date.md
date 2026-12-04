# Paquete P-05-IMP11 — Arrastre de imagen con zoom (pan), botón único «Guardar» en lote y fecha de carga visible en UI/Excel

- **Proyecto:** DocLenz
- **Fase:** P-05-IMP11 (pulido final previo a `P-05b`)
- **Base verificada:** `HEAD e611c05` (`P-05-IMP10` cerrado y aprobado por CTO)
- **Autorización:** Lino (2026-12-03)
- **Política de metodología:** SDD + TDD estricto, cero regresiones sobre `P-05-IMP10`, Gate E2E Human-Like real en Playwright CLI, Auditor estático y `check-hygiene.py = 0 (P4 = 0)`.
- **Gates vigentes:** `G-5` cerrado (0 llamadas LLM reales), `G-7` cerrado (0 Docker), `G-11` cerrado (NO borrar `temporary/`), `G-12` cerrado (NO hacer `git push`).

---

## 1. Objetivo

Resolver 3 ajustes finales de UX antes de abrir `P-05b`:

1. **Arrastre de imagen con mouse (drag-to-pan) cuando hay zoom > 100 % (`DocumentView.tsx`):** permitir mover la imagen ampliada manteniendo presionado el clic izquierdo del mouse.
2. **Simplificar acciones en «Ver completo» del lote a un solo botón «Guardar» (`DocumentView.tsx` + `ImportReviewView.tsx`):** retirar la dualidad «Guardar en el lote» vs. «Guardar y confirmar», dejando un único botón **`Guardar`** que guarda las ediciones del borrador, lo marca como **`Editado`** en `/import-review` y regresa al resumen del lote (donde **`Guardar lote`** acepta y confirma todos los comprobantes de una vez).
3. **Exponer la fecha de carga (`documents.created_at`) en UI y Excel:** la BD ya almacena `documents.created_at` con fecha y hora de subida; hacerlo visible en el visor (`/documents/:id`), en Biblioteca (`/library`) y en la hoja `Comprobantes` de `export.xlsx`.

---

## 2. Requisitos y criterios de aceptación (`CA-01` a `CA-03`)

### `CA-01` — Arrastrar para mover la imagen ampliada (drag-to-pan en `DocumentView.tsx`)
- Cuando `zoom > 100 %` en la pestaña **`Imagen`** de `DocumentView.tsx`:
  - El contenedor de la imagen muestra cursor `grab` (y `grabbing` mientras se arrastra).
  - Manteniendo el botón principal del mouse presionado (`pointerdown` / `pointermove` / `pointerup` / `pointercancel`), el usuario puede desplazar la imagen en cualquier dirección actualizando `scrollLeft` y `scrollTop` del contenedor en el sentido del movimiento.
  - Desactivar el arrastre nativo de imagen (`draggable={false}`) y la selección accidental de texto mientras se arrastra.
  - Cuando `zoom <= 100 %`, el cursor vuelve a normal y no intercepta clics.
  - Mantener intactos los controles `-` / `100 %` / `+` / `Restablecer`, scroll normal, 0 overflow global (1440×900 y 360×800) y Claro/Oscuro.

### `CA-02` — Botón único «Guardar» en «Ver completo» del lote
- En `DocumentView.tsx` cuando se abre un borrador desde `/import-review` (`?from=import-review`):
  - Retirar el botón redundante **`Guardar y confirmar`** y dejar **un único botón `Guardar`** (ES) / **`Save`** (EN) junto a `Añadir ítem` y `Eliminar` (más `← Volver a Revisión de lote` en cabecera y pie).
  - Al pulsar **`Guardar`**, guarda las ediciones en el borrador (`keep_draft=true`), marca la fila como **`Editado`** en el resumen del lote y regresa automáticamente a `/import-review` para continuar revisando el resto de archivos.
  - En `/import-review`, mantener el badge **`Editado`**, el contador **`Editados: N`** y el botón principal **`Guardar lote`** para aceptar y confirmar todos los comprobantes del lote de una sola vez (sin obligar a confirmar uno por uno).
  - En carga individual (1 solo documento, sin `?from=import-review`), **`Guardar`** sigue confirmando el documento en Biblioteca como hasta ahora.
  - Actualizar pruebas unitarias y E2E de `IMP10` que esperaban el botón «Guardar y confirmar» para validar el flujo simplificado de botón único `Guardar`.

### `CA-03` — Fecha de carga (`documents.created_at`) visible en Visor, Biblioteca y Excel
- **Base de datos:** verificar que `documents.created_at` se persiste al cargar (ya existe en el modelo `Document`) y asegurar que `DocumentSummaryResponse` (listado de Biblioteca) exponga `created_at` (si no lo expone aún, añadirlo y regenerar OpenAPI + `schema.ts` con 0 drift y guardia 4/4).
- **Visor (`/documents/:id`):** mostrar de forma limpia la fecha de carga en los metadatos de cabecera (ES: `Cargado el {fecha}` / EN: `Uploaded on {date}`, formato legible `YYYY-MM-DD HH:MM`).
- **Biblioteca (`/library`):** mostrar **`Fecha de carga`** (`Uploaded`) en la tabla de comprobantes (diferenciada de `Fecha de emisión` del comprobante), sin romper responsive ni generar overflow a 360 px.
- **Exportación Excel (`backend/app/modules/receipts/export.py`):** añadir la columna **`Fecha de carga`** (`YYYY-MM-DD HH:MM` a partir de `document.created_at`) en la hoja **`Comprobantes`** (con ancho adecuado y pruebas TDD actualizadas).

---

## 3. Plan de tareas sugerido

1. **`IMP11-T01` (Backend + Frontend — `created_at` en listado/Excel, drag-to-pan con zoom y botón único «Guardar» en lote + TDD):**
   - Backend: exponer `created_at` en `DocumentSummaryResponse` si faltara + columna `Fecha de carga` en `export.xlsx` + contratos (0 drift, guardia 4/4) bajo TDD.
   - Frontend: drag-to-pan en `DocumentView.tsx`, simplificación a botón único `Guardar` en `?from=import-review`, y visualización de fecha de carga en Visor y Biblioteca bajo TDD (RED→GREEN).
2. **`IMP11-T02` (Auditoría estática + Gate E2E Human-Like + cierre documental):**
   - Revisión del `Auditor` (a11y, i18n, temas Claro/Oscuro, contratos y seguridad/higiene).
   - Verificación independiente del `Tester` con Playwright CLI real (Gate E2E Human-Like sin muletas cubriendo `CA-01..CA-03` + regresión completa), `pytest` canónico e invertido, `vitest`, `tsc`, `eslint`, `pnpm build`, `ruff`, `mypy --strict`, `uv audit`, `pnpm audit`, `check-hygiene.py = 0 (P4 = 0)` y teardown de puertos 8000/5173.
   - Reportes en `reports/implementation/IMP11/`, `reports/audits/IMP11/` y cierre en `reports/verification/P05-IMP11-architect.md` + actualización de `STATE.md`.

---

## 4. Criterios de salida de `P-05-IMP11`

- `CA-01` a `CA-03` `PASSED` por Tester independiente con evidencia real.
- `Auditor`: sin `CRITICAL`/`HIGH`.
- Backend (canónico e invertido), frontend, Gate E2E Human-Like, lint/typecheck/build, `uv audit`/`pnpm audit`, contratos (0 drift, guardia 4/4) y `check-hygiene.py = 0 (P4 = 0)` en verde.
- `temporary/` intacto (`G-11`), `0` `git push` (`G-12`), árbol limpio (salvo `.pi/` local no versionado).
- Pausa para revisión del CTO y validación manual de Lino antes de abrir `P-05b`.
