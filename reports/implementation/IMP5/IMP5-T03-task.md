# IMP5-T03 — Lote, Biblioteca, Equipo, Settings, móvil, Perfiles y diferidos

- **Bloque:** `P-05-IMP5` · **Tarea:** `IMP5-T03` · **Riesgo:** 2
- **Roles:** `Developer` (fase 1: lote/Biblioteca/importación/errores) → `Designer` (fase 2: Equipo/Settings/Evals/móvil/Perfiles/diferidos) → `Tester`.
- **Base:** HEAD `ddbca6b` · **Fecha:** `2026-11-28` · **P4 = 0**.
- **Orden secuencial** para evitar conflictos en `dictionaries.ts` y `LibraryView.tsx`.

---

## 1. Paso 0

Ya declarado en `IMP5-T01-task.md §1` y `STATE.md`; vigente para T03.

---

## 2. Fase 1 — Developer

### 2.1 Lote (`A03`/`A04`/`M08`/`B01`/`B02`/`B06`)
- `A03`: `LibraryView.handleImport` envía `as_draft: true`; los documentos del lote no aparecen en Inicio/Biblioteca hasta «Guardar lote».
- `A04`: en `ImportReviewView`, «Volver a cargar» en fila `ok`/`warnings` **sube el archivo nuevo como draft y reemplaza la fila**; elimina el anterior solo si la subida tuvo éxito; nunca borra descartando el archivo.
- `M08`: errores explícitos con rollback de fila si falla eliminar y aviso si falla «Guardar lote» (0 `catch {}`).
- `B01`: contador «Omitidos» separado de «Fallidos».
- `B02`: progreso del lote honesto (indeterminado/etapas), no fijo en 0.
- `B06`: revocar `ObjectURL` de miniaturas al desmontar/actualizar.

### 2.2 Biblioteca (`M07`)
- Pasar filtro `boleta`/`factura` como `profile_id` a `useDocuments`, resetear a página 1 al cambiar filtro y corregir el mensaje de página vacía (no «Todavía no hay documentos» si hay datos en otras páginas).

### 2.3 Importación y errores (`D08`/`U05`)
- `D08`: mapear códigos de error de petición de `ImportFolderDialog` con `reasonTranslationKey`/claves específicas.
- `U05`: mapear `INVALID_UPLOAD`, `INVALID_IMAGE`, `PDF_TOO_MANY_PAGES`, etc. en `uploadErrorKey` con mensajes ES/EN claros.

### 2.4 Tipos
- Añadir `chunks` a `DocumentDetail` en `v1-planned-types.ts` (el backend ya lo devuelve) y `DocumentChunkDto` con `page_number/chunk_index/char_start/char_end/content`.

### 2.5 Pruebas
- ≥ 8 pruebas frontend nuevas/actualizadas para lote, filtro servidor, errores y miniaturas en `tests/frontend/imp5-t03-lote.test.tsx`.
- RED → GREEN → REFACTOR; suite completa `pnpm test -- --run`; `typecheck`; `lint`. No build (Designer).

---

## 3. Fase 2 — Designer

### 3.1 Equipo (`M04`/`B03`)
- Contar solo activos en el límite/“X de 4”; distinguir inactivos (filtro o sección) y permitir alta si < 4 activos; contraseña ≥ 12 con mensaje específico; corregir `thead` duplicado/columna activo.

### 3.2 Settings (`M03`/`B05`)
- `SystemTab`: usar `backup_id`/`integrity_verified` (sin `undefined`); traducir `disabled` del proveedor LLM en ES/EN.

### 3.3 Evals/i18n (`M12`/`M13`)
- `EvalsView`: diferenciar error de carga vs «sin métricas» y feedback al ejecutar.
- i18n de citas/tipos/estados en ES/EN; sin mezcla.

### 3.4 Móvil (`M05`)
- `390×844`: eliminar overflow horizontal de Inicio (`+112 px`) y Visor (`+147 px`) con `min-width: 0` y scroll interno; verificar `scrollWidth <= clientWidth`.

### 3.5 Perfiles y limpieza (`B07`/`B08`)
- Retirar `ProfilesView` y el selector legacy «Perfil» de `SearchFilters`; ocultar hamburguesa inerte en `/login`; corregir `aria-label` de paginación; `LoginRoute` con `isLoading`.

### 3.6 Diferidos (`D03`/`D06`/`U03`)
- `D03`: validar descripción obligatoria de ítems en `ReceiptEditor` (sin sustituir por «-»).
- `D06`: `frontend/public/favicon.svg` + `<link rel="icon">`.
- `U03`: bloquear pregunta vacía en `QueryPanel`.

### 3.7 Pruebas
- ≥ 8 pruebas frontend nuevas/actualizadas en `tests/frontend/imp5-t03-ui.test.tsx`.
- Suite completa, `typecheck`, `lint`, **`build`**; higiene 0.

---

## 4. Propiedad

| Fase | Archivos |
|---|---|
| Developer | `frontend/src/features/library/{LibraryView.tsx,ImportReviewView.tsx,components/ImportFolderDialog.tsx}`, `frontend/src/features/receipts/{receiptModel.ts,importFolder.ts}`, `frontend/src/shared/api/v1-planned-types.ts`, `tests/frontend/imp5-t03-lote.test.tsx`. |
| Designer | `frontend/src/features/team/TeamView.tsx`, `frontend/src/features/settings/components/SystemTab.tsx`, `frontend/src/features/evals/EvalsView.tsx`, `frontend/src/features/search/components/{SearchFilters.tsx,CitationLink.tsx?}`, `frontend/src/features/query/QueryPanel.tsx`, `frontend/src/features/viewer/ReceiptEditor.tsx`, `frontend/src/App.tsx`, `frontend/src/styles.css`, `frontend/src/shared/i18n/dictionaries.ts`, `frontend/public/favicon.svg`, `frontend/index.html`, `tests/frontend/imp5-t03-ui.test.tsx`. |

Sin solapamiento entre fases.

---

## 5. Criterios (`CA-06`, `CA-07`)

- `CA-06`: lote/Biblioteca/Equipo/Settings/Evals/i18n (≥ 12 pruebas).
- `CA-07`: móvil 0 overflow, Perfiles/diferidos, suite frontend 0 failed, tsc/eslint/build 0 (≥ 8 pruebas).
- Tester independiente verifica en vivo (Playwright) lote `as_draft` oculto hasta guardar, recarga real, filtros, equipo, settings, móvil y diferidos.

---

## 6. Límites

Prohibido: datos reales; `tests/` desde Tester; `git push` (G-12); dependencias (G-8); Docker (G-7); LLM reales (G-5); `%TEMP%`; borrar `temporary/` (G-11); tocar `backend/`, `tests/e2e/`, `docs/images/`, `IMP/`/`IMP2/` salvo lo indicado.
