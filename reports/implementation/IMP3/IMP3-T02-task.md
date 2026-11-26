# IMP3-T02 — Contratos OpenAPI/TS + topes en UI + página de revisión `/import-review`

- **Bloque:** `P-05-IMP3` (autorizado en Pi Harness, 2026-11-25) · **Riesgo:** 2
- **Paquete:** `docs/sdd/packages/P-05-IMP3-batch-review-igv-limits.md` · **Criterios:** `CA-03`, `CA-04`, `CA-05`
- **Roles:** Developer + Designer · Tester verifica → `IMP3-T02-tester.md`
- **Depende de:** `IMP3-T01` (PASSED, commit `28acf8a`)
- **Estado:** `EN CURSO — Paso 0 verificado` · **Fecha:** `2026-11-25`
- **P4 = 0** (ruta exacta del proyecto solo en prompts en memoria; datos 100 % sintéticos)

---

## 1. Paso 0 — Verificación obligatoria

### 1.1 Contratos y skills
Leídos íntegramente los contratos de rol (`architect.md`, `developer.md`, `designer.md`, `tester.md`) en `.agents/roles/` y las skills `browser-qa`, `impeccable`, `root-cause-diagnosis`, `performance-review` en `.agents/skills/`. Pi Harness tiene acceso operativo real a los contratos y a invocación de subagentes independientes (sin suplantar a Tester).

### 1.2 Ámbito de escritura exclusivo (T02)
- Contratos: `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json`, `frontend/src/shared/api/schema.ts`, `frontend/src/shared/api/v1-planned-types.ts`
- Frontend: `frontend/src/features/library/components/DropZone.tsx`, `frontend/src/features/library/components/ImportFolderDialog.tsx`, `frontend/src/features/shell/Views.tsx`, `frontend/src/features/library/` (nueva página `/import-review`), `frontend/src/shared/i18n/dictionaries.ts`, `frontend/src/styles.css`
- Pruebas: `tests/frontend/`

### 1.3 Línea base
- Git: 24 commits limpios en `main` hasta `28acf8a`, sin push ni remoto (G-12).
- `check-hygiene.py = 0 findings`; `temporary/` intacto (G-11); sin Docker (G-7), LLM reales (G-5), dependencias nuevas (G-8) ni `%TEMP%`.
- Suite backend: 497 passed / 3 skipped / 0 failed en ambos órdenes (IMP3-T01 cerrado).

---

## 2. Alcance (CA-03, CA-04, CA-05)

### 2.1 Contratos OpenAPI/TS sin drift (CA-03)
- Regenerar `docs/architecture/openapi-v1.json` con `FolderImportResponse.imported_items` (lista de `FolderImportSuccessItem` con `document_id`, `name`, `receipt_type`, `receipt_number`, `validation_warnings`), manteniendo `imported`, `total_found`, `imported_documents`, `skipped`, `failed` (retrocompatibilidad).
- Regenerar `frontend/src/shared/api/schema.ts` desde el OpenAPI actualizado.
- Actualizar `docs/architecture/contracts-manifest.json` y `frontend/src/shared/api/v1-planned-types.ts` si aplica (`ImportFolderSummary.imported_items`).
- Ejecutar `export-contracts.py --check = 0` y guardia SHA-256 `4/4`.

### 2.2 Notificaciones de tope en `DropZone` (CA-04)
- Mostrar claramente en el texto/tarjeta que solo se sube **1 documento por vez**.
- En `handleDrop`: si `event.dataTransfer.files.length > 1`, activar una **notificación/advertencia visible** (`role="status"` o `role="alert"`) indicando que se arrastraron varios archivos y **solo se procederá a cargar un documento** (el primero, `files[0]`).

### 2.3 Indicador de límites de lote en `ImportFolderDialog` (CA-04)
- Mostrar de forma visible los topes del lote: **máximo 200 archivos**, **50 MB por archivo**, **512 MB en total por lote**, hasta **5 niveles** de subcarpetas.

### 2.4 Página de revisión post-lote `/import-review` (CA-05)
- Al completarse `importFolder` (`POST /api/v1/documents/import-folder`), guardar el resultado del lote (memoria/contexto o `sessionStorage` acotado) y navegar automáticamente a `/import-review` (cerrando el modal).
- Ruta de **1 segmento** (`/import-review`) para cumplir P4 en `check-hygiene.py`.
- La página muestra:
  - Resumen superior del lote (encontrados, importados, omitidos, fallidos) y botón para volver a Biblioteca (`/library`).
  - Listado/tabla con **cada archivo** y su **estado al costado**:
    - **Importado correctamente** (`validation_warnings.length === 0`): badge positivo (*«Cargado correctamente»*) y **solo botón `Editar`** (enlaza al visor `/documents/:id`).
    - **Con alertas de validación** (`validation_warnings.length > 0`): badge de advertencia mostrando qué campo/alerta requiere revisión (`warningTranslationKey`) + botones **`Aceptar`** (marca ítem como autorizado en la revisión) y **`Editar`** (enlaza al visor).
    - **Fallido / Omitido** (`failed` / `skipped`): estado y motivo traducido (ej. `UNREADABLE_RECEIPT`, `NOT_A_RECEIPT`, formato no admitido).
- Paridad completa ES/EN en `dictionaries.ts`, cero gradientes, WCAG AA Claro/Oscuro.

### 2.5 Pruebas frontend TDD (`tests/frontend/`)
- Cubrir advertencia multi-archivo en `DropZone` (≥ parte de ≥ 5 pruebas CA-04).
- Cubrir aviso de límites en `ImportFolderDialog` (200 archivos, 50 MB, 512 MB, 5 niveles).
- Cubrir navegación a `/import-review` y renderizado/acciones (`Aceptar`+`Editar` en alertas vs solo `Editar` en correctos vs estado en ilegibles/fallidos) (≥ 6 pruebas CA-05).
- Suite frontend: `0 failed`. Todo con datos 100 % sintéticos.

---

## 3. Límites (PROHIBIDO en P-05-IMP3)
100 % datos sintéticos; NO `F05-T05`; NO borrar `temporary/` (G-11); NO `git push` ni remoto (G-12); NO dependencias nuevas (G-8); NO Docker (G-7); NO APIs LLM reales (G-5); NO `%TEMP%`; NO rutas de host absolutas en código/reportes/evidencias (usar `<PROJECT_ROOT>` / `<VENV>`); NO `RIESGO ACEPTADO` sin `G-10`; commits solo con reportes completos y `check-hygiene = 0`.

---

## 4. Criterios de aceptación (CA)
| ID | Criterio | Verifica | Reporte |
|---|---|---|---|
| `CA-03` | Contratos regenerados sin drift (`export-contracts.py --check = 0`) y guardia SHA-256 `4/4` | Tester | `IMP3-T02-tester.md` |
| `CA-04` | `DropZone` tope 1 doc + advertencia multi-archivo; `ImportFolderDialog` límites lote (200/50 MB/512 MB/5 niveles) (≥ 5 pruebas frontend) | Tester | `IMP3-T02-tester.md` |
| `CA-05` | Página `/import-review` abierta al finalizar lote; estado por archivo (`Editar` en OK, `Aceptar`+`Editar` en alertas, motivo en ilegibles/fallidos); paridad ES/EN + WCAG AA (≥ 6 pruebas frontend + suite `0 failed`) | Tester | `IMP3-T02-tester.md` |

---

## 5. DoD de la tarea (cierre Architect)
- Tester `PASSED` en `IMP3-T02-tester.md` (re-collect y reejecución, aritmética real).
- `reports/implementation/IMP3/IMP3-T02-developer.md` y `-designer.md` completos con evidencias en `evidence/`.
- `check-hygiene.py = 0` tras cada escritura; `ruff`, `mypy --strict`, `tsc`, `eslint`, `pnpm build`, `export-contracts.py --check`, guardia SHA-256 en 0.
- Commit local en `main` (sin push) tras reportes completos.
- Actualizar `docs/sdd/tasks.md` y `STATE.md`; pasar a `IMP3-T03`.
