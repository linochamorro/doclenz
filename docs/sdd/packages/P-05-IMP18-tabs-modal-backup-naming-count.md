# Paquete P-05-IMP18 — Fix pestañas del visor en zoom, modal de carpeta sin scroll, nombres de respaldo `AAAAMMDD-XX`, contador en Biblioteca y limpieza de respaldo preventivo tras restore

- **Proyecto:** DocLenz
- **Fase:** P-05-IMP18 (5 ajustes puntuales previos a `P-05b`)
- **Base verificada:** `HEAD c0f21e0` (`P-05-IMP17` cerrado y aprobado por CTO)
- **Autorización:** Lino (2026-12-11)
- **Política de metodología:** SDD + TDD estricto, cero regresiones sobre `P-05-IMP17`, Gate E2E Human-Like real en Playwright CLI, Auditor estático y `check-hygiene.py = 0 (P4 = 0)`.
- **Gates vigentes:** `G-5` cerrado (0 llamadas LLM reales), `G-7` cerrado (0 Docker), `G-11` cerrado (**PROHIBIDO tocar o borrar `temporary/`**), `G-12` cerrado (NO hacer `git push`).

---

## 1. Objetivo

Resolver 5 ajustes concretos detectados en la validación manual de `P-05-IMP17`:

1. **Corregir las pestañas «Imagen» / «Texto OCR» en el Visor (`DocumentView.tsx` + `styles.css`):** centrar verticalmente el texto y evitar que flexbox aplaste u oculte la barra de pestañas al hacer zoom en la imagen.
2. **Eliminar el scroll vertical en el modal «Importar carpeta» durante la importación (`ImportFolderDialog.tsx` + `styles.css`):** aprovechar el ancho horizontal del modal en escritorio para que todo el contenido y los botones inferiores se vean completos sin scroll.
3. **Nombrar los respaldos con formato `doclenz-backup-AAAAMMDD-XX.zip` (`backup.py`):** fecha local `AAAAMMDD` + correlativo entero empezando en `01` por día.
4. **Mostrar el conteo de comprobantes mostrados al costado de «Filtrar por tipo» en Biblioteca (`LibraryView.tsx`).**
5. **No dejar un segundo respaldo «fantasma» en «Respaldos disponibles» tras una restauración exitosa (`backup.py`):** aislar el respaldo preventivo interno de `restore` y eliminarlo automáticamente cuando la restauración concluye con éxito (conservándolo solo en caso de rollback/error).

---

## 2. Requisitos y criterios de aceptación (`CA-01` a `CA-05`)

### `CA-01` — Pestañas «Imagen» y «Texto OCR» centradas e intactas al hacer zoom (`DocumentView.tsx` + `styles.css`)
- **Causa raíz:** en el contenedor `sticky` con `display: flex; flex-direction: column; max-height: calc(100vh - 6rem)`, `.viewer-tabs` y `.viewer-zoom-bar` carecían de `flex-shrink: 0`, por lo que al crecer la imagen con zoom (`125 %`..`300 %`) el flexbox comprimía las pestañas hasta ocultar el texto.
- **Solución:**
  - En `.viewer-tabs` y `.viewer-zoom-bar`: aplicar `flex-shrink: 0;` y altura mínima limpia (`min-height: 2.5rem`), con cada botón de pestaña centrado vertical y horizontalmente (`display: inline-flex; align-items: center; justify-content: center; line-height: 1.2;`).
  - En el contenedor exclusivo de la imagen (`.viewer-image-stage` / equivalente): aplicar `flex: 1 1 auto; min-height: 0; overflow: auto;` para que el zoom haga scroll interno únicamente sobre la imagen sin encoger ni tapar jamás las pestañas ni la barra de zoom (en `100 %`, `125 %`, `200 %`, `300 %`, Claro/Oscuro, 1440×900 y 360×800).

### `CA-02` — Modal «Importar carpeta» sin scroll vertical en escritorio durante la importación (`ImportFolderDialog.tsx` + `styles.css`)
- Ampliar y estructurar el modal en escritorio (`width: min(760px, 94vw)`) aprovechando el ancho horizontal (p. ej. grilla de 2 columnas para `Límites del lote` + selección/resumen de carpeta y espaciado vertical compacto) de forma que en estado normal, carpeta seleccionada **y durante la importación** (`Importando...` + barra de progreso + botones inferiores) **todo el modal sea 100 % visible sin requerir scroll vertical** en `1366×768` y `1440×900` (manteniendo 1 columna limpia en `360×800`).

### `CA-03` — Nombres de respaldo `doclenz-backup-AAAAMMDD-XX.zip` (`backend/app/modules/settings/backup.py`)
- Generar cada nuevo respaldo manual con nombre **`doclenz-backup-AAAAMMDD-XX.zip`** (ej. `doclenz-backup-20261211-01.zip`, `doclenz-backup-20261211-02.zip`, ..., `doclenz-backup-20261211-10.zip`), usando la fecha local actual `AAAAMMDD` y el siguiente correlativo entero disponible para esa fecha empezando en `01` (calculado de forma atómica bajo `storage._lock`).
- Actualizar el identificador devuelto (`backup_id` / `filename`) para que la confirmación en UI muestre el mismo identificador legible (`AAAAMMDD-XX` / `doclenz-backup-AAAAMMDD-XX.zip`).
- Mantener compatibilidad total de listado, descarga y restauración con archivos históricos que tengan formato UUID antiguo (`doclenz-backup-<hex>.zip`).

### `CA-04` — Contador de comprobantes mostrados junto a «Filtrar por tipo» en Biblioteca (`LibraryView.tsx`)
- Justo al costado de **`Filtrar por tipo`** en `LibraryView.tsx`, mostrar de forma clara el conteo de comprobantes actualmente visibles (ES/EN):
  - Cuando todos los comprobantes filtrados caben en la vista actual: p. ej. **`Mostrando {total} comprobantes`** (o singular `1 comprobante`).
  - Cuando está paginado: p. ej. **`Mostrando {shown} de {total}`** (ES) / **`Showing {shown} of {total}`** (EN).
- Debe actualizarse inmediatamente al cambiar entre `Todos` / `Boletas` / `Facturas`, al cambiar `Comprobantes por vista` (`10 / 25 / 50 / Todos`) o al eliminar comprobantes.

### `CA-05` — No mostrar el respaldo preventivo interno en «Respaldos disponibles» tras restaurar (`backend/app/modules/settings/backup.py`)
- **Causa raíz:** al restaurar un respaldo, `restore` creaba un respaldo preventivo automático dentro de la misma carpeta `.backups/` con nombre `doclenz-backup-<uuid>.zip` y lo dejaba ahí tras completar el restore, provocando que aparecieran 2 respaldos en «Respaldos disponibles» cuando el usuario solo había creado 1.
- **Solución:**
  - Guardar el respaldo preventivo temporal de `restore` con un prefijo interno separado (p. ej. `.pre-restore-<id>.zip` o subcarpeta `.backups/.pre-restore/`) que **no** se liste en `GET /api/v1/settings/backups`.
  - Una vez que la restauración y la verificación post-restore concluyan con **éxito**, **eliminar automáticamente** ese archivo preventivo temporal (conservándolo únicamente si ocurre un error que impida completar el rollback, para diagnóstico/recuperación).
  - Verificar mediante prueba TDD que crear 1 respaldo → eliminar documentos → restaurar ese respaldo deja **exactamente 1 respaldo** en `GET /api/v1/settings/backups` (y todos los documentos restaurados).

---

## 3. Plan de tareas sugerido

1. **`IMP18-T01` (Backend — formato `doclenz-backup-AAAAMMDD-XX.zip` + aislamiento/limpieza de respaldo preventivo en restore + TDD):**
   - `CA-03` y `CA-05` en `backend/app/modules/settings/backup.py` bajo TDD (RED→GREEN) en `tests/unit/` y `tests/integration/`.
2. **`IMP18-T02` (Frontend — fix flexbox pestañas del visor en zoom, modal de carpeta 2 columnas sin scroll y contador en Biblioteca + TDD):**
   - `CA-01`, `CA-02`, `CA-04` en `DocumentView.tsx`, `ImportFolderDialog.tsx`, `LibraryView.tsx`, `dictionaries.ts` y `styles.css` bajo TDD (RED→GREEN) en `tests/frontend/`.
   - Añadir escenarios E2E reales cubriendo `CA-01..CA-05`.
3. **`IMP18-T03` (Auditoría estática + Gate E2E Human-Like + cierre documental):**
   - Revisión del `Auditor` (integridad de backup/restore, a11y/i18n/Claro/Oscuro).
   - Verificación independiente del `Tester` con Playwright CLI real (Gate E2E Human-Like sin muletas cubriendo `CA-01..CA-05` + regresión completa; **prohibido tocar o borrar `temporary/`**), `pytest` canónico e invertido, `vitest`, `tsc`, `eslint`, `pnpm build`, `ruff`, `mypy --strict`, `uv audit`, `pnpm audit`, contratos 0 drift / guardia 4/4, `check-hygiene.py = 0 (P4 = 0)` y teardown de puertos 8000/5173.
   - Reportes en `reports/implementation/IMP18/`, `reports/audits/IMP18/` y cierre en `reports/verification/P05-IMP18-architect.md` + actualización de `STATE.md`.

---

## 4. Criterios de salida de `P-05-IMP18`

- `CA-01` a `CA-05` `PASSED` por Tester independiente con evidencia real.
- `Auditor`: sin `CRITICAL`/`HIGH`.
- Backend (canónico e invertido), frontend, Gate E2E Human-Like, lint/typecheck/build, `uv audit`, contratos (0 drift, guardia 4/4) y `check-hygiene.py = 0 (P4 = 0)` en verde.
- `temporary/` **no modificado** (`G-11` cerrado), `0` `git push` (`G-12` cerrado), árbol limpio (salvo `.pi/` local no versionado).
- Pausa para revisión del CTO y validación manual de Lino antes de abrir `P-05b`.
