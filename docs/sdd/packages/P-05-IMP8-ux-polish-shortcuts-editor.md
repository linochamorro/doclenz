# Paquete P-05-IMP8 — Accesos rápidos reales en Inicio, progreso vivo en carga individual, campos completos en Visor y modal exclusivo de carpeta

- **Proyecto:** DocLenz
- **Fase:** P-05-IMP8 (pulido final de UX previo a `P-05b`)
- **Base verificada:** `HEAD b2b566c` (`P-05-IMP7` cerrado y aprobado por CTO)
- **Autorización:** Lino (2026-12-02)
- **Política de metodología:** SDD + TDD estricto, cero regresiones sobre `P-05-IMP7`, Gate E2E Human-Like real en Playwright CLI, Auditor estático y `check-hygiene.py = 0 (P4 = 0)`.
- **Gates vigentes:** `G-5` cerrado (0 llamadas LLM reales), `G-7` cerrado (0 Docker), `G-11` cerrado (NO borrar `temporary/`), `G-12` cerrado (NO hacer `git push`).

---

## 1. Objetivo

Resolver 4 detalles de UX detectados en la validación manual previa al cierre `P-05b` (alcance 100 % frontend, sin cambios disruptivos de contratos backend):

1. **Accesos rápidos reales en Inicio (`/home`):** que **`Subir comprobante`**, **`Importar carpeta`** y **`Buscar`** ejecuten directamente la acción solicitada (abrir el selector de archivo, abrir el modal/flujo de importar carpeta o ir a Búsqueda con foco en el buscador), en vez de limitarse a redirigir pasivamente a Biblioteca.
2. **Progreso visual vivo en carga individual (`DropZone`):** evitar que la barra quede estática y que el texto de estado se repita dos veces durante el OCR.
3. **Campos largos totalmente legibles en el editor/visor (`ReceiptEditor`):** ampliar `Razón social del emisor`, `Dirección del emisor`, `Nombre del cliente`, `Dirección del cliente` (y `Descripción` en ítems) para que puedan leerse y editarse por completo sin truncarse.
4. **Modal «Importar carpeta» exclusivo para carpetas (`ImportFolderDialog`):** retirar el botón «Seleccionar archivos» del modal para que solo permita seleccionar carpeta, manteniendo el progreso real archivo por archivo de `P-05-IMP7`.

---

## 2. Requisitos y criterios de aceptación (`CA-01` a `CA-04`)

### `CA-01` — Accesos rápidos reales en Inicio (`HomeView.tsx`)
- **`Subir comprobante`:** al hacer clic en Inicio, abrir directamente el explorador nativo de archivos (`<input type="file" accept=".pdf,.png,.jpg,.jpeg,.webp" />` dentro del gesto de clic del usuario). Al elegir un archivo, subirlo con el flujo estándar de carga individual (`as_draft=true`), mostrando feedback de progreso y abriendo el visor (`/documents/:id` o `/unreadable-review`) al completar.
- **`Importar carpeta`:** al hacer clic en Inicio, abrir directamente el modal **`Importar carpeta`** (o abrir el selector/flujo de importación de carpeta inmediatamente sin obligar al usuario a buscar otro botón en Biblioteca) manteniendo todo el flujo de progreso real, detección de duplicados y `/import-review`.
- **`Buscar`:** navegar a `/search` y enfocar automáticamente el campo `#search-query`.

### `CA-02` — Progreso dinámico real y sin texto duplicado en carga individual (`DropZone.tsx`)
- En la carga de un documento individual (desde Biblioteca o desde Inicio):
  - Eliminar la duplicación de texto (actualmente «Procesando el documento (OCR)...» aparece dos veces).
  - Mostrar etapas visibles y barra animada/progresiva real para que nunca parezca congelada:
    1. **Subiendo archivo…** (`0 % → 35 %`, usando el progreso real de `XMLHttpRequest.upload.onprogress`).
    2. **Procesando OCR y extrayendo datos…** (`35 % → 92 %`, con avance progresivo suave e indicador animado visible mientras el servidor ejecuta el OCR).
    3. **Completado (`100 %`)** antes de navegar al visor.
  - Mostrar porcentaje numérico claro y nombre saneado del archivo; mantener accesibilidad (`role="status"`, `aria-live="polite"`, `aria-valuenow`).

### `CA-03` — Campos largos completamente visibles en el visor/editor (`ReceiptEditor.tsx` y `styles.css`)
- Reorganizar la grilla de **`Emisor`** y **`Cliente`** en `ReceiptEditor.tsx` (tanto en modo edición como en modo lectura) para que los campos de texto largo nunca se corten en columnas estrechas:
  - **Emisor:**
    - `RUC del emisor` en columna compacta + `Razón social del emisor` con ancho amplio (o fila completa `grid-column: 1 / -1` en pantallas medianas/estrechas).
    - `Dirección del emisor` a **ancho completo (`grid-column: 1 / -1`)**, usando `<textarea rows={2}>` (o equivalente multilínea sin recorte) en modo edición y texto completo con salto de línea (`white-space: normal; overflow-wrap: anywhere`) en modo lectura.
  - **Cliente:**
    - `Tipo de documento` y `Número de documento` en fila superior.
    - `Nombre del cliente` a **ancho completo (`grid-column: 1 / -1`)**.
    - `Dirección del cliente` a **ancho completo (`grid-column: 1 / -1`)**, usando `<textarea rows={2}>` en modo edición y texto completo en modo lectura.
  - **Ítems:** asegurar que la columna `Descripción` tenga prioridad de ancho y permita leer/editar la descripción completa cómodamente (p. ej. `<textarea rows={2}>` o ancho generoso sin recortar a pocos caracteres).
- Verificar 0 overflow horizontal en 1440×900 y 360×800, temas Claro y Oscuro, ES y EN.

### `CA-04` — Modal «Importar carpeta» exclusivo para carpetas (`ImportFolderDialog.tsx`)
- Retirar el botón **`Seleccionar archivos`** y su `<input type="file" multiple>` de `ImportFolderDialog.tsx`.
- Mantener únicamente **`Seleccionar carpeta`** (`<input type="file" webkitdirectory multiple />`) con la nota discreta de confirmación local del navegador, el checkbox de subcarpetas (`Incluir subcarpetas (recursivo)`), el resumen previo de DocLenz (carpeta, soportados/ignorados, límites `200 / 50 MB / 512 MB`), el progreso real archivo por archivo (`0 % → 100 %`) y la sección plegable de ruta manual por compatibilidad.
- Actualizar las pruebas unitarias y E2E correspondientes para reflejar esta decisión explícita sin reducir cobertura de progreso, duplicados ni regreso a `/import-review`.

---

## 3. Plan de tareas sugerido

1. **`IMP8-T01` (Frontend — `HomeView`, `DropZone`, `ReceiptEditor`, `ImportFolderDialog` + TDD):**
   - Implementación con `Designer`/`Developer` bajo TDD (RED→GREEN) en `tests/frontend/`.
   - Actualizar pruebas E2E afectadas por la retirada de «Seleccionar archivos» en el modal de carpeta y añadir cobertura E2E de `CA-01..CA-04`.
2. **`IMP8-T02` (Auditoría estática + Gate E2E Human-Like + cierre documental):**
   - Revisión ligera del `Auditor` (a11y, i18n, temas Claro/Oscuro, 0 regressions de seguridad/higiene).
   - Verificación independiente del `Tester` con Playwright CLI real (Gate E2E Human-Like sin muletas cubriendo `CA-01..CA-04` + regresión completa), `pytest` canónico e invertido, `vitest`, `tsc`, `eslint`, `pnpm build`, `ruff`, `mypy --strict`, `uv audit`, `pnpm audit`, `check-hygiene.py = 0 (P4 = 0)` y teardown de puertos 8000/5173.
   - Reportes en `reports/implementation/IMP8/`, `reports/audits/IMP8/` y cierre en `reports/verification/P05-IMP8-architect.md` + actualización de `STATE.md`.

---

## 4. Criterios de salida de `P-05-IMP8`

- `CA-01` a `CA-04` `PASSED` por Tester independiente con evidencia real.
- `Auditor`: sin `CRITICAL`/`HIGH`.
- Backend, frontend, Gate E2E Human-Like, lint/typecheck/build, `uv audit`/`pnpm audit`, contratos (0 drift, guardia 4/4) y `check-hygiene.py = 0 (P4 = 0)` en verde.
- `temporary/` intacto (`G-11`), `0` `git push` (`G-12`), árbol limpio (salvo `.pi/` local no versionado).
- Pausa para revisión del CTO y validación manual de Lino antes de abrir `P-05b`.
