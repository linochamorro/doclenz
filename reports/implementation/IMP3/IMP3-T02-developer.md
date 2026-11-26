# IMP3-T02 — Developer (report de entrega)

**Bloque:** `P-05-IMP3` · **Tarea:** `IMP3-T02` · **Rol:** Developer · **Estado:** `DONE`
**Proyecto:** `<PROJECT_ROOT>` (backend en `<PROJECT_ROOT>/backend`, venv en `<VENV>`) · **Fecha:** `2026-11-25` · **Datos:** 100 % sintéticos · **P4 = 0**

## 1. Cambios realizados (ámbito exclusivo T02)

### Contratos OpenAPI/TS (CA-03)
- `docs/architecture/openapi-v1.json`: `FolderImportResponse` tiene `imported_items?: Array<FolderImportSuccessItem>` y el nuevo schema `FolderImportSuccessItem` (`document_id`, `name`, `receipt_type`, `receipt_number`, `validation_warnings`); se conservan `imported`, `total_found`, `imported_documents`, `skipped` y `failed` sin cambios (retrocompatibilidad).
- `frontend/src/shared/api/schema.ts`: regenerado desde el OpenAPI montado con `export-contracts.py` (incluye `imported_items` y `FolderImportSuccessItem`).
- `docs/architecture/contracts-manifest.json`: hashes SHA-256 actualizados (`openapi-v1.json`, `schema.ts`).
- `frontend/src/shared/api/v1-planned-types.ts`: nueva interfaz `ImportFolderSuccessItem` y `ImportFolderSummary.imported_items: ImportFolderSuccessItem[]`.

### CA-04 — Notificaciones de tope en UI
- `frontend/src/features/library/components/DropZone.tsx`: la tarjeta indica "Solo se sube 1 documento por vez"; en `handleDrop`, si `files.length > 1` se muestra un aviso visible (`role="alert"`: "Se detectaron {count} archivos. Solo se cargará el primero ({name}).") y solo se procesa `files[0]`.
- `frontend/src/features/library/components/ImportFolderDialog.tsx`: indica visiblemente los límites del lote (máx. 200 archivos, 50 MB por archivo, 512 MB en total por lote, hasta 5 niveles de subcarpetas).

### CA-05 — Página de revisión post-lote `/import-review`
- `frontend/src/App.tsx`: ruta de 1 segmento
  `<Route path="/import-review" element={<RequireAuth><ImportReviewView /></RequireAuth />} />`.
- `frontend/src/features/library/ImportReviewView.tsx` (nuevo): lee el resultado del lote de `sessionStorage` (clave acotada `doclenz.importReviewBatch`) y renderiza:
  - resumen superior (encontrados/importados/omitidos/fallidos) + botón "Volver a Biblioteca" (`/library`),
  - tabla fila a fila: importado sin alertas → badge "Cargado correctamente" y **solo `Editar`** (enlace a `/documents/:id`); importado con alertas → badge de advertencia, texto de cada alerta (clave `warningTranslationKey`), botones **`Aceptar`** (marca ítem como autorizado en la revisión) y **`Editar`**; omitido/fallido → estado y motivo traducido.
- `frontend/src/features/library/LibraryView.tsx`: tras `importFolder` éxito, guarda el resultado en `sessionStorage`, cierra el modal y navega a `/import-review`.
- `frontend/src/shared/i18n/dictionaries.ts`: claves nuevas ES/EN (`library.upload.*`, `library.importFolder.limits.*`, `view.importReview.*`); paridad tipada `es`/`en`.
- `frontend/src/styles.css`: estilos de la vista (superficies planas, 0 gradientes, tokens de tema claro/oscuro).
- `frontend/src/features/library/importFolder.ts`: helper `warningTranslationKey` para códigos de alerta de validación.

## 2. Pruebas TDD (RED → GREEN → REFACTOR)

Nuevo `tests/frontend/imp3-t02.test.tsx` (13 pruebas, 100 % datos sintéticos):

**CA-04 (≥ 5 → 6 pruebas):**
1. tarjeta indica "1 documento por vez" (ES).
2. tarjeta indica "1 documento por vez" (EN).
3. al soltar varios archivos: alerta visible `role="alert"`, solo `files[0]` se procesa (`onFile` 1 vez).
4. al soltar un archivo: sin alerta y se procesa ese archivo.
5. `ImportFolderDialog` muestra límites del lote (ES).
6. `ImportFolderDialog` muestra límites del lote (EN).

**CA-05 (≥ 6 → 7 pruebas):**
7. sin lote en `sessionStorage`: estado vacío + botón a Biblioteca.
8. resumen del lote + cada ítem con su estado (ES): solo `Editar` en correctos; `Aceptar` + `Editar` y texto de alerta en los que tienen advertencias.
9. `Aceptar` marca el ítem como "Autorizado en la revisión".
10. omitidos y fallidos muestran el motivo traducido.
11. `Editar` enlaza a `/documents/:id`.
12. "Volver a Biblioteca" navega a `/library` (ruta de 1 segmento).
13. paridad ES/EN de claves `view.importReview.*`.

RED (antes de los cambios): ruta `/import-review` inexistente, componente ausente, claves de diccionario faltantes, `navigate` sin `Router` en las pruebas de `LibraryView`, caída del `useNavigate`. GREEN: 13/13 pasan.

## 3. Calidad e higiene

| Comando | Resultado |
|---|---|
| `uv run --project backend python tools/scripts/check-hygiene.py` | 0 findings (P4 = 0) |
| `uv run --project backend python tools/scripts/export-contracts.py --check` | 0 (sin drift) |
| guardia SHA-256 (`tests/unit/test_contract_guard.py`) | 4/4 |
| `npx tsc --noEmit` (frontend) | 0 errors |
| `npx eslint src` (frontend) | 0 errors |
| `npx vite build` (frontend) | OK |
| `npx vitest run` (frontend) | 171 passed / 0 failed |
| `pytest tests/unit tests/integration` (backend, canónico) | 497 passed / 3 skipped / 0 failed |
| `pytest tests/integration tests/unit` (backend, invertido) | 497 passed / 3 skipped / 0 failed |

## 4. Evidencias (`reports/implementation/IMP3/evidence/`, rutas normalizadas)

- `IMP3-T02-evidence-check-hygiene.txt`
- `IMP3-T02-evidence-export-contracts-check.txt`
- `IMP3-T02-evidence-contract-guard.txt`
- `IMP3-T02-evidence-tsc.txt`
- `IMP3-T02-evidence-eslint.txt`
- `IMP3-T02-evidence-build.txt`
- `IMP3-T02-evidence-vitest-imp3-t02.txt`
- `IMP3-T02-evidence-vitest-full.txt`
- `IMP3-T02-evidence-backend-suite-canonical.txt`
- `IMP3-T02-evidence-backend-suite-inverted.txt`

## 5. Check-hygiene tras escritura de evidencias

Ejecutado tras cada escritura de evidencia; estado final: **0 findings (P4 = 0)**. Nada escrito en `%TEMP%`.

## 6. Commit

Commit local en `main` tras este reporte (sin `git push`, G-12).

## 7. Notas

- El contrato se regeneró desde `app.openapi()` (los modelos de backend de IMP3-T01 ya incluyen `imported_items`); no se editaron a mano los artefactos congelados.
- La operación ID duplicada preexistente (`delete_document...`, OBS-03 de P-05-IMP2) se mantuvo sin cambios (no es de esta tarea).
- No se tocó `F05-T05`, `temporary/`, Docker, APIs LLM reales ni dependencias nuevas.
