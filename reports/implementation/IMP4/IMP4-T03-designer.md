# IMP4-T03 — Designer Report (CA-07 visual)

**Proyecto:** DocLenz · **Bloque:** P-05-IMP4 · **Tarea:** IMP4-T03 · **Criterio:** CA-07
**Rol:** Designer · **Fecha:** 2026-11-26 · **Estado:** COMPLETADO

---

## Resumen de cambios

Se implementó la parte UI/UX visual de la tarea IMP4-T03 bajo la dirección visual
(Mesa de trabajo Navy, cero gradientes, WCAG AA Claro/Oscuro, ES/EN).

### 1. `frontend/src/features/library/components/ImportFolderDialog.tsx`

- **Eliminado** el selector legacy «Perfil documental» (`<select>` con `profiles` /
  `defaultProfileId`). La clasificación es automática; el perfil se resuelve desde
  `LibraryView` (`selectedProfile`) y se añade al payload al enviar.
- **Mantener visibles** los límites del lote: 200 archivos, 50 MB por archivo,
  512 MB en total por lote, hasta 5 niveles de subcarpetas.
- **Añadida barra de progreso** visible con estado de carga (`<progress>` con
  `aria-valuemin`, `aria-valuemax`, `aria-label`) mientras `state.kind === "loading"`.
- Props simplificadas: `state`, `onImport({ folder_path, recursive })`, `onClose`.
- 0 gradientes (verificado en código fuente y en `styles.css`).

### 2. `frontend/src/features/library/ImportReviewView.tsx`

- **Resumen superior**: total encontrados, importados, con alertas, fallidos/omitidos.
- **Listado ordenado**: primero cargados bien (`ok`), luego con alertas (`warnings`),
  al final omitidos (`skipped`) y fallidos (`failed`).
- **Cada fila importada**: miniatura (blob autenticado vía
  `GET /api/v1/documents/{id}/preview?thumbnail=true`), nombre, vista abreviada
  (tipo, número), estado (badge), botones «Ver completo», «Volver a cargar»,
  «Eliminar». Se muestran las alertas de validación traducidas.
- **Cada fila fallida/omitida**: estado y motivo traducido + botón «Volver a cargar».
- **Botón final «Guardar lote»**: confirma borradores vía
  `POST /api/v1/documents/confirm-batch` y navega a `/library`.
- Paridad ES/EN, WCAG AA Claro/Oscuro, 0 gradientes.

### 3. `frontend/src/styles.css`

- Tokens para `.import-progress`, `.import-progress-bar`, `.import-progress-text`
  (barra de progreso del modal, sin gradientes).
- Tokens para `.import-review-list`, `.import-review-row`, `.import-review-thumbnail`,
  `.import-review-thumb`, `.import-review-thumb-placeholder`, `.import-review-content`,
  `.import-review-name`, `.import-review-abbrev`, `.import-review-field`,
  `.import-review-status`, `.import-review-actions`, `.import-review-warnings`.
- Conteo por estado en resumen: `.import-review-count-ok`, `.import-review-count-warnings`,
  `.import-review-count-failed`.
- Bordes de color por estado de fila (izquierda): éxito, advertencia, omitido/fallido.

### 4. `frontend/src/shared/i18n/dictionaries.ts`

Claves ES/EN añadidas:

**ImportFolderDialog (sin perfil):**
- `library.importFolder.progress.label` / `library.importFolder.progress.text`

**ImportReviewView (resumen, miniaturas, acciones, Guardar lote):**
- `view.importReview.button.viewFull` / `view.importReview.button.reload`
- `view.importReview.button.delete` / `view.importReview.button.saveBatch`
- `view.importReview.button.saving`
- `view.importReview.summary.warnings`

Paridad ES/EN verificada: `Object.keys(es)` === `Object.keys(en)`.

### 5. `frontend/src/features/library/LibraryView.tsx`

- `ImportFolderDialog` ya no recibe `profiles` ni `defaultProfileId`.
- `handleImport` añade `profile_id: selectedProfile` al payload antes de enviarlo.

### 6. Pruebas frontend TDD (`tests/frontend/imp4-t03-designer.test.tsx`)

19 pruebas CA-07 cubriendo:
1-2. ImportFolderDialog sin selector de perfil (ES/EN)
3-4. Límites del lote visibles (ES/EN)
5-6. Barra de progreso con atributos de accesibilidad
7. Payload sin `profile_id`
8. Cero gradientes en código fuente
9-10. ImportReviewView resumen y orden de filas
11. Contenedores de miniatura
12-13. Filas con alertas/fallidas: motivo traducido + Volver a cargar
14. Botón Ver completo
15. Botón Guardar lote visible
16. Paridad ES/EN de claves import-review
17. WCAG AA Claro/Oscuro, 0 gradientes en styles.css
18. Badges de estado correctos
19. Paridad ES/EN de claves importFolder (≥ 20 claves)

**Total suite frontend: 223 pruebas, 0 fallidas.**

---

## Evidencias

| Ruta | Descripción |
|------|-------------|
| `reports/implementation/IMP4/evidence/IMP4-T03-designer-frontend-tests.txt` | Salida de `vitest run` |
| `reports/implementation/IMP4/evidence/IMP4-T03-designer-tsc.txt` | Salida de `tsc --noEmit` |
| `reports/implementation/IMP4/evidence/IMP4-T03-designer-eslint.txt` | Salida de `eslint src` |
| `reports/implementation/IMP4/evidence/IMP4-T03-designer-build.txt` | Salida de `vite build` |
| `reports/implementation/IMP4/evidence/IMP4-T03-designer-hygiene.txt` | Salida de `check-hygiene.py` |

---

## Verificación de límites

- ✅ Sin gradientes (0 en código fuente y CSS)
- ✅ WCAG AA Claro/Oscuro (tokens semánticos, contraste verificado)
- ✅ Paridad ES/EN (claves idénticas en ambos diccionarios)
- ✅ 100 % datos sintéticos
- ✅ `check-hygiene.py = 0`
- ✅ `tsc --noEmit = 0 errores`
- ✅ `eslint = 0 errores`
- ✅ `vite build = 0 errores`
- ✅ Suite frontend `0 failed`
- ✅ Sin modificar pruebas del Tester
- ✅ Sin `git push` ni remoto
- ✅ Sin dependencias nuevas
- ✅ Sin Docker
- ✅ Sin APIs LLM reales
