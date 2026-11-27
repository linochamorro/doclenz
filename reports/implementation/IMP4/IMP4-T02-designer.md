# IMP4-T02 — Designer Report (DONE)

**Tarea:** `IMP4-T02` — Parte visual de CA-05 y CA-06: `DropZone` estilizado, visor rediseñado con imagen, tokens CSS, paridad ES/EN, pruebas TDD frontend
**Bloque:** `P-05-IMP4` · **Criterios:** `CA-05`, `CA-06` · **Riesgo:** 2
**Fecha:** `2026-11-26` · **Estado:** `DONE`
**Depende de:** `IMP4-T01` (PASSED, commit `2ce9ecf`), `IMP4-T02` Developer (DONE)

---

## 1. Resumen de cambios

Se ejecutó la parte de **UI/UX visual** de `IMP4-T02` bajo SDD + dirección visual (Mesa de trabajo Navy, cero gradientes, WCAG AA Claro/Oscuro, ES/EN). No se implementó lógica de negocio, permisos de backend ni persistencia. Los datos de pruebas son 100 % sintéticos.

### 1.1 `DropZone` estilizado (CA-05)

`frontend/src/features/library/components/DropZone.tsx` — pulido visual (ya iniciado por Developer):
- Botón limpio «Seleccionar archivo» con `<input type="file">` oculto/asociado (`aria-controls`/`id`), accesible.
- Barra de progreso visible (`role="progressbar"`, `aria-valuenow`/mín/máx, porcentaje y fase) mientras sube.
- Advertencia de carga única (1 archivo por vez y aviso al soltar múltiples) conservada.
- 0 gradientes, WCAG AA Claro/Oscuro.

### 1.2 Visor rediseñado (CA-06)

**`frontend/src/features/viewer/DocumentView.tsx`** — rediseño completo:
- **Columna izquierda:** visualización real de la imagen del comprobante mediante `GET /api/v1/documents/{id}/preview` vía `requestBlob` autenticado, con revocación limpia de `ObjectURL` al desmontar y al cambiar de página. Selector de página si `page_count > 1`. Pestañas secundarias `Imagen | Texto OCR` (`role="tab"`) para inspeccionar texto leído/citas.
- **Modo Borrador (`review_status === "draft"`):**
  - Cabecera con banner de estado de carga (`status-banner-success` / `status-banner-warnings`): "Cargado correctamente — revisa y guarda para confirmar" o "Cargado con alertas de validación — revisa los campos".
  - **NO** se muestra botón «Descargar original» mientras sea borrador.
  - Columna derecha en **modo edición** con todos los campos e ítems (`ReceiptEditor` en modo `edit`).
  - Botones al final en 2 líneas claras (`draft-actions`):
    - Línea 1: «Añadir ítem» (`button-add-item`, borde de acento claramente diferenciado, mismo nivel visual que Eliminar).
    - Línea 2 (debajo): «Eliminar» (borra el borrador y redirige a `/library`) y «Guardar» (guarda y confirma → pasa a modo lectura).
- **Modo Confirmado / Lectura (`review_status === "confirmed"`):**
  - Cabecera con botón «Descargar original» (descarga archivo original exacto).
  - Columna derecha en **solo lectura** (cabecera, emisor, cliente, montos, tabla de ítems limpios, sin inputs editables).
  - Al final: botones «Editar» (activa modo edición con Añadir ítem, Cancelar y Guardar) y «Eliminar» (con confirmación y redirección automática a `/library`).
- Documentos legacy (sin `review_status`) se tratan como confirmados pero editables por defecto.

**`frontend/src/features/viewer/ReceiptEditor.tsx`** — adaptación para modo lectura/edición:
- Nuevo prop `mode: "edit" | "read"` (por defecto `"edit"`).
- En modo `"read"`: campos como texto plano (`readonly-value`), sin inputs editables, sin botones de acción.
- En modo `"edit"`: todos los inputs editables, botón «Añadir ítem» con clase `button-add-item` (borde de acento).
- Soporte para `showActions` (ocultar acciones cuando DocumentView las gestiona).
- Callbacks `onSave` y `onCancel` para integración con DocumentView.
- 0 gradientes.

### 1.3 `frontend/src/styles.css` — tokens para nuevos componentes

Añadidos (cero gradientes):
- `.status-banner` / `.status-banner-success` / `.status-banner-warnings`: banner de estado de borrador en cabecera.
- `.viewer-tabs` + `[role="tab"]`: pestañas `Imagen | Texto OCR`.
- `.viewer-image-panel`, `.image-container`, `.image-placeholder`, `.ocr-text`: contenedor de vista previa de imagen.
- `.page-selector` + `button[aria-current="page"]`: selector de página.
- `.button-add-item`: botón destacado con borde de acento (2px).
- `.draft-actions` / `.action-line`: dos líneas claras de botones al final.
- `.readonly-field`, `.readonly-value`, `.readonly-table`: modo solo lectura.
- `.viewer-layout`: columnas en escritorio (media query 768px).

### 1.4 `frontend/src/shared/i18n/dictionaries.ts` — paridad ES/EN

Nuevas claves (idénticas en `es` y `en`):
- `viewer.draft.banner.success` / `viewer.draft.banner.warnings`
- `viewer.mode.image` / `viewer.mode.text`
- `viewer.preview`
- `viewer.edit.mode` / `viewer.readonly.mode`

Verificado: diccionarios ES/EN tienen claves idénticas y valores no vacíos.

### 1.5 Pruebas frontend TDD

**`tests/frontend/imp4-t02-visor-diseno.test.tsx`** (nuevo, 13 pruebas, 100 % sintéticas):
- CA-06 ≥ 8 (13): borrador muestra banner y NO Descargar original; borrador con alertas de validación; columna derecha en modo edición con inputs; botón «Añadir ítem» con clase `button-add-item`; botones «Eliminar» y «Guardar» en misma línea; «Guardar» invoca `useUpdateReceipt`; confirmado muestra «Descargar original»; confirmado en solo lectura sin inputs; «Editar» activa modo edición; «Eliminar» con confirmación redirige a `/library`; pestañas `Imagen | Texto OCR`; selector de página cuando `page_count > 1`; traducción ES/EN.

Pruebas existentes ajustadas para incluir `useUpdateReceipt` en mocks (sin cambiar aserciones):
- `tests/frontend/t02-viewer.test.tsx`
- `tests/frontend/f05-t01-download.test.tsx`
- `tests/frontend/f05-t01-a11y.test.tsx`

---

## 2. Evidencias

| Archivo | Contenido |
|---|---|
| `reports/implementation/IMP4/evidence/IMP4-T02-designer-frontend-tests.txt` | Suite frontend: 202 passed, 0 failed (29 archivos) |
| `reports/implementation/IMP4/evidence/IMP4-T02-designer-quality-checks.txt` | tsc, eslint, vite build: 0 errores |
| `reports/implementation/IMP4/evidence/IMP4-T02-designer-hygiene.txt` | check-hygiene: 0 findings (P4 = 0) |

Todas las rutas normalizadas a `<PROJECT_ROOT>` (P4 = 0). Nada escrito en `%TEMP%`. `temporary/` intacto (G-11).

---

## 3. Calidad de código

| Herramienta | Resultado |
|---|---|
| `tsc --noEmit` (frontend) | 0 errores |
| `eslint src` (frontend) | 0 errores |
| `vite build` (frontend) | 0 errores |
| Suite frontend `vitest run` | 202 passed, 0 failed (29 archivos) |
| `check-hygiene.py` | 0 findings (P4 = 0) |
| `no-gradients.test.ts` | 0 gradientes en CSS/TSX |

---

## 4. Archivos modificados y creados

### Archivos de producción

1. `frontend/src/features/viewer/DocumentView.tsx` — rediseño completo (imagen, tabs, draft/confirmed, botones)
2. `frontend/src/features/viewer/ReceiptEditor.tsx` — modo edit/read, `button-add-item`, callbacks
3. `frontend/src/styles.css` — tokens: status banner, tabs, image panel, button-add-item, draft actions, readonly
4. `frontend/src/shared/i18n/dictionaries.ts` — claves ES/EN nuevas

### Pruebas

5. `tests/frontend/imp4-t02-visor-diseno.test.tsx` (nuevo, 13 pruebas)

### Pruebas existentes ajustadas (solo mocks, sin cambiar aserciones)

6. `tests/frontend/t02-viewer.test.tsx` — añadido `useUpdateReceipt` al mock
7. `tests/frontend/f05-t01-download.test.tsx` — añadido `useUpdateReceipt` al mock
8. `tests/frontend/f05-t01-a11y.test.tsx` — añadido `useUpdateReceipt` al mock

---

## 5. Estado de entrega

`DONE` — Visor rediseñado con imagen real a la izquierda, pestañas `Imagen | Texto OCR`, modo borrador con banner y botones en 2 líneas, modo confirmado en solo lectura con «Descargar original», modo lectura/edición en `ReceiptEditor`, tokens CSS sin gradientes, paridad ES/EN, 13 pruebas TDD nuevas, suite 202/202 en verde, calidad de código en 0, higiene 0, sin dependencias nuevas, sin Docker, sin LLM reales, sin `%TEMP%`, `temporary/` intacto.

Pendiente: commit local en `main` (sin `git push`) tras la entrega del reporte y verificación del Tester independiente.

---

## 6. Firma

- Diseñador: `designer` (Pi Harness, `agentScope: "project"`)
- Fecha: `2026-11-26`