# IMP4-T02 — Contratos OpenAPI/TS + Barra de progreso + `DropZone` limpio + Visor lectura/edición con imagen

- **Bloque:** `P-05-IMP4` (autorizado en Pi Harness, 2026-11-26) · **Riesgo:** 2
- **Paquete:** `docs/sdd/packages/P-05-IMP4-ux-draft-preview-batch.md` · **Criterios:** `CA-04`, `CA-05`, `CA-06`
- **Roles:** Designer + Developer · Tester verifica independiente → `IMP4-T02-tester.md`
- **Depende de:** `IMP4-T01` (PASSED, commit `2ce9ecf`)
- **Estado:** `EN CURSO — Paso 0 verificado` · **Fecha:** `2026-11-26`
- **P4 = 0** (ruta exacta del proyecto solo en prompts en memoria; datos 100 % sintéticos)

---

## 1. Paso 0 — Verificación obligatoria

Contratos, roles y skills leídos (developer, designer, tester, auditor con `agentScope: "project"`). Todos los 4 agentes locales disponibles.

Ámbito de escritura exclusivo (T02):
- Contratos: `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json`, `frontend/src/shared/api/{schema.ts, v1-planned-types.ts, endpoints.ts, hooks.ts}`
- Frontend: `frontend/src/features/library/`, `frontend/src/features/viewer/`, `frontend/src/features/shell/`, `frontend/src/App.tsx`, `frontend/src/shared/i18n/dictionaries.ts`, `frontend/src/styles.css`
- Pruebas: `tests/frontend/` (escritas por Developer/Designer; Tester solo verifica)

Línea base: Git 27 commits limpios en `main` (hasta `2ce9ecf`), sin push; `check-hygiene.py = 0`; `temporary/` intacto (G-11); sin Docker/G-7, LLM reales/G-5, dependencias nuevas/G-8, `%TEMP%`.

---

## 2. Alcance (CA-04, CA-05, CA-06)

### 2.1 Contratos OpenAPI/TS sin drift (CA-04)
- Regenerar `openapi-v1.json` con los nuevos esquemas de `IMP4-T01` (`review_status` en respuestas de documento, `as_draft` en `FolderImportRequest`, `/preview`, `confirm-batch`).
- Regenerar `frontend/src/shared/api/schema.ts` desde el OpenAPI actualizado.
- Actualizar `docs/architecture/contracts-manifest.json`, `v1-planned-types.ts`, `endpoints.ts`, `hooks.ts` si aplica.
- `export-contracts.py --check = 0` y guardia SHA-256 `4/4`.

### 2.2 Barra de progreso y `DropZone` estilizado (CA-05)
- `client.ts`: añadir `requestWithProgress` usando `XMLHttpRequest` con `upload.onprogress` (porcentaje real de subida + fase de procesamiento OCR).
- `DropZone.tsx`: reemplazar `<input type="file">` nativo crudo por botón estilizado limpio («Seleccionar archivo», manteniendo accesibilidad y `<input>` oculto/asociado), conservar advertencia de carga única (1 archivo por vez y aviso al soltar múltiples) y mostrar **barra de progreso** visible (`role="progressbar"`, porcentaje/etapa) mientras sube.
- Al subir un documento individual desde `LibraryView.tsx`, enviar `review_status: "draft"`:
  - `201`: navegar inmediatamente al visor de revisión del documento (sin mostrarlo antes en la tabla de Biblioteca).
  - `422 UNREADABLE_RECEIPT`: no se guarda en BD, navegar a vista de revisión de archivo ilegible (`/unreadable-review`) pasando el `File` en memoria para mostrar **imagen local del documento original**, alerta clara en cabecera y botón **«Volver a cargar»** + **«Volver a Biblioteca»**.
  - `422 NOT_A_RECEIPT` o `415 UNSUPPORTED_MEDIA_TYPE`: mantener rechazo claro actual.

### 2.3 Visor rediseñado (CA-06)
- `DocumentView.tsx` y `ReceiptEditor.tsx`:
  - Columna izquierda: visualización real de la **imagen del comprobante** (`GET /api/v1/documents/{id}/preview` vía `requestBlob` autenticado con revocación limpia de ObjectURL, selector de página si `page_count > 1`) y pestaña/toggle secundario **`Imagen | Texto OCR`**.
  - **Modo Borrador (`draft`):**
    - Cabecera con banner de estado de carga («Cargado correctamente — revisa y guarda para confirmar» o «Cargado con alertas de validación — revisa los campos»).
    - **NO** mostrar botón **«Descargar original»** mientras sea borrador.
    - Columna derecha en **modo edición** con todos los campos e ítems.
    - Botones al final en 2 líneas:
      - Línea 1: **«Añadir ítem»** bien remarcado (estilo destacado/borde de acento).
      - Línea 2 (debajo): **«Eliminar»** (borra el borrador y redirige a `/library`) y **«Guardar»** (guarda y confirma → pasa a modo lectura).
  - **Modo Confirmado / Lectura (`confirmed`):**
    - Cabecera con botón **«Descargar original»** (descarga archivo original exacto).
    - Columna derecha en **solo lectura** (cabecera, emisor, cliente, montos, tabla de ítems limpios, sin inputs editables).
    - Al final: botones **«Editar»** (activa modo edición con Añadir ítem, Cancelar y Guardar) y **«Eliminar»** (con confirmación y redirección automática a `/library`).

### 2.4 Pruebas frontend TDD (`tests/frontend/`), 100 % datos sintéticos
- Cubrir barra de progreso + botón limpio en `DropZone`, flujo borrador vs confirmado (presencia/ausencia de *Descargar original*, modo lectura vs edición, layout de botones *Añadir ítem*/*Eliminar*/*Guardar*, redirección al eliminar), pestaña `Imagen | Texto OCR` y vista de archivo ilegible con imagen local + botón *Volver a cargar* (≥ 8 pruebas CA-05 + ≥ 8 pruebas CA-06).
- Suite frontend: `0 failed`.

---

## 3. Límites (PROHIBIDO en P-05-IMP4)
100 % datos sintéticos; NO `F05-T05`; NO borrar `temporary/` (G-11); NO `git push` ni remoto (G-12); NO dependencias nuevas (G-8); NO Docker (G-7); NO APIs LLM reales (G-5); NO `%TEMP%`; NO rutas de host absolutas; NO `RIESGO ACEPTADO` sin `G-10`; el `tester` NUNCA edita `backend/`, `frontend/` ni `tests/`; commits solo con reportes completos y `check-hygiene = 0`; NO sobreescribir `reports/implementation/IMP2/evidence/`.

---

## 4. Criterios de aceptación (CA)
| ID | Criterio | Verifica | Reporte |
|---|---|---|---|
| `CA-04` | Contratos regenerados sin drift (`export-contracts.py --check = 0`) y guardia SHA-256 `4/4` | Tester | `IMP4-T02-tester.md` |
| `CA-05` | `DropZone` con botón estilizado y barra de progreso real; flujo borrador `draft` (sin *Descargar original*, *Añadir ítem* remarcado, *Eliminar*/*Guardar* debajo); imagen ilegible con vista previa local + alerta + *Volver a cargar* sin guardar en BD (≥ 8 pruebas frontend) | Tester | `IMP4-T02-tester.md` |
| `CA-06` | Visor `confirmed`: imagen/PDF real a la izquierda (pestaña `Imagen | Texto OCR`), datos solo lectura a la derecha, *Descargar original* en cabecera, *Editar*/*Eliminar* (redirige a `/library`) al final (≥ 8 pruebas frontend) | Tester | `IMP4-T02-tester.md` |

---

## 5. DoD de la tarea (cierre Architect)
- Tester `PASSED` en `IMP4-T02-tester.md` (re-collect y reejecución, aritmética real).
- `reports/implementation/IMP4/IMP4-T02-developer.md` y `-designer.md` completos con evidencias en `evidence/`.
- `check-hygiene.py = 0` tras cada escritura; `export-contracts.py --check`, guardia SHA-256, `tsc`, `eslint`, `pnpm build` en 0.
- Commit local en `main` (sin push) tras reportes completos.
- Actualizar `docs/sdd/tasks.md` y `STATE.md`; pasar a `IMP4-T03`.
