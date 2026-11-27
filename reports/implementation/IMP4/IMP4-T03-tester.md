# IMP4-T03 — Tester independiente (CA-07)

**Proyecto:** DocLenz · **Bloque:** `P-05-IMP4` · **Tarea:** `IMP4-T03` · **Criterio:** `CA-07`
**Rol:** Tester (independiente) · **Fecha:** 2026-11-26 · **Veredicto CA-07:** `PASSED`
**Ruta del reporte:** `reports/implementation/IMP4/IMP4-T03-tester.md`

---

## 1. Entrada verificada

- `AGENTS.md`, `STATE.md` (fase actual: bloque `P-05-IMP4`, tareas `IMP4-T01`..`IMP4-T04`).
- `docs/sdd/packages/P-05-IMP4-ux-draft-preview-batch.md` (CA-07, alcance T03).
- `reports/implementation/IMP4/IMP4-T03-task.md` (estado: `EN CURSO — Paso 0 verificado`).
- `reports/implementation/IMP4/IMP4-T03-designer.md` (Diseñador: COMPLETADO, 19 pruebas CA-07).
- Código de producto inspeccionado (solo lectura): `frontend/src/features/library/components/ImportFolderDialog.tsx`, `frontend/src/features/library/ImportReviewView.tsx`, `frontend/src/features/library/LibraryView.tsx`, `frontend/src/shared/i18n/dictionaries.ts`, `frontend/src/styles.css`.
- Pruebas permanentes inspeccionadas (solo lectura): `tests/frontend/imp4-t03-designer.test.tsx`.
- El tester **no editó** `backend/`, `frontend/` ni `tests/`.

---

## 2. Verificación 1 — TDD / excepción G-9 (observación de proceso)

`IMP4-T03-task.md` no registra excepción `G-9`. El historial de git muestra un único commit de cierre
(`2f04be8 IMP4-T03: CA-07 visual — ImportFolderDialog sin perfil + progreso, ImportReviewView renovado`)
sin partición cronológica `RED → GREEN → REFACTOR` visible.

Esta verificación es de proceso y **no es requisito numérico de CA-07** (cuyo umbral es `≥ 8` pruebas frontend + suite `0 failed`). Se deja como **observación**, no bloquea el veredicto de CA-07. Los datos son 100 % sintéticos y no hay rutas absolutas de host ni `%TEMP%` involucradas.

---

## 3. Verificación 2 — Recolección y reejecución de T03 por `archivo::test`

**Archivo re-colectado:** `tests/frontend/imp4-t03-designer.test.tsx` (agrupado bajo `IMP4-T03 · CA-07`).

Comando: `vitest run --reporter=verbose ../tests/frontend/imp4-t03-designer.test.tsx` (desde `frontend/`).

Resultado: **1 test file passed, 19 tests passed, 0 failed**.

| # | Prueba (`describe > it`) | Resultado |
|---|---|---|
| 1 | ImportFolderDialog sin perfil > no muestra selector de perfil documental (ES) | passed |
| 2 | ImportFolderDialog sin perfil > no muestra selector de perfil documental (EN) | passed |
| 3 | ImportFolderDialog sin perfil > mantiene visibles los límites del lote (ES) | passed |
| 4 | ImportFolderDialog sin perfil > mantiene visibles los límites del lote (EN) | passed |
| 5 | ImportFolderDialog sin perfil > muestra barra de progreso cuando está cargando | passed |
| 6 | ImportFolderDialog sin perfil > barra de progreso tiene atributos de accesibilidad | passed |
| 7 | ImportFolderDialog sin perfil > envía payload sin `profile_id` | passed |
| 8 | ImportFolderDialog sin perfil > cero gradientes en el código fuente del diálogo | passed |
| 9 | ImportReviewView ordenado > muestra resumen con cargados bien, alertas y fallidos (ES) | passed |
| 10 | ImportReviewView ordenado > ordena filas: ok primero, luego warnings, al final failed/skipped | passed |
| 11 | ImportReviewView ordenado > filas importadas tienen contenedor de miniatura | passed |
| 12 | ImportReviewView ordenado > fila con alertas muestra motivo y botón Volver a cargar | passed |
| 13 | ImportReviewView ordenado > fila fallida muestra estado y motivo traducido + Volver a cargar | passed |
| 14 | ImportReviewView ordenado > fila cargada correctamente muestra botón Ver completo | passed |
| 15 | ImportReviewView ordenado > botón Guardar lote visible | passed |
| 16 | ImportReviewView ordenado > paridad ES/EN de claves de import-review | passed |
| 17 | ImportReviewView ordenado > accesible en Claro y Oscuro, sin gradientes en styles.css | passed |
| 18 | ImportReviewView ordenado > muestra badge de estado correcto para cada tipo de fila | passed |
| 19 | ImportFolderDialog ES/EN paridad > claves de importFolder tienen traducción en ES y EN | passed |

**Aritmética CA-07:** 19 pruebas T03 ≥ 8 exigidas ✅ (re-colectado por `archivo::test`, sin duplicar conteos).

Evidencia: `reports/implementation/IMP4/evidence/IMP4-T03-tester-recollect.txt`.

---

## 4. Verificación 3 — Suite frontend completa (`vitest run`)

Comando: `vitest run` (desde `frontend/`; 30 archivos de prueba en `tests/frontend/`).

Resultado: **Test Files 30 passed (30) · Tests 223 passed (223) · 0 failed**.

Suite frontend = `0 failed` ✅ (requisito CA-07).

No hubo fallos ni aserciones de ausencia; todas las pruebas ejercitan comportamiento real (renderizado, payload, i18n, temas claro/oscuro, orden de filas).

Evidencia: `reports/implementation/IMP4/evidence/IMP4-T03-tester-full-suite.txt`.

---

## 5. Verificación 4 — Calidad e higiene (re-ejecución independiente)

- `tsc --noEmit`: **0 errores** (exit 0).
- `eslint src`: **0 errores** (exit 0).
- `vite build`: **OK** (dist generada, 0 errores de compilación).
- `check-hygiene.py`: **0 findings (P4 = 0)** — sin rutas absolutas de host, sin `%TEMP%`, sin secretos.

---

## 6. Verificación 5 — Contenido de CA-07 muestreado contra el producto

| Requisito CA-07 | Donde se verifica | Estado |
|---|---|---|
| `ImportFolderDialog` sin selector de perfil documental | tests 1-2 (ES/EN) | ✅ |
| Límites del lote visibles (200 archivos, 50 MB, 512 MB, 5 niveles) | tests 3-4 (ES/EN) | ✅ |
| Barra de progreso visible con `role="progressbar"` y `aria-*` | tests 5-6 | ✅ |
| Payload de carpeta sin `profile_id` (solo `folder_path`, `recursive`) | test 7 | ✅ |
| `/import-review` resumen superior (encontrados/importados/alertas/fallidos) | test 9 | ✅ |
| Listado ordenado: ok primero, luego warnings, al final failed/skipped | test 10 | ✅ |
| Miniaturas reales por fila (`preview?thumbnail=true` vía blob) | test 11 + `ImportReviewView.tsx` | ✅ |
| *Ver completo*, *Volver a cargar*, *Eliminar* por fila importada | tests 14, 12-13, 18 | ✅ |
| *Volver a cargar* en filas fallidas/omitidas con motivo traducido | tests 12-13 | ✅ |
| *Guardar lote* (confirm-batch + navegación a `/library`) | test 15 + `ImportReviewView.tsx` | ✅ |
| Paridad ES/EN (claves `library.importFolder.*` ≥ 20, `view.importReview.*`) | tests 16, 19 | ✅ |
| WCAG AA Claro/Oscuro, 0 gradientes | tests 8, 17 + `styles.css` | ✅ |

Nota menor (no bloqueante): en `dictionaries.ts` persiste la clave sin usar `library.importFolder.field.profile` ("Perfil documental" / "Document profile"); el diálogo **no la renderiza** (tests 1-2 pasan), por lo que CA-07 se cumple. Se recomienda eliminar la clave huérfana en una limpieza posterior.

---

## 7. Veredicto

**CA-07: `PASSED`**

- 19 pruebas frontend T03 (re-colectadas por `archivo::test`, 19 passed / 0 failed) ≥ 8 exigidas.
- Suite frontend completa: 223 passed / 0 failed.
- Calidad: `tsc` 0, `eslint` 0, `vite build` OK, `check-hygiene.py` 0 findings (P4 = 0).

---

## 8. Teardown y límites

- El tester no inició servidor ni proceso propio; **0 listeners en 8000/5173** al finalizar.
- No se escribió en `%TEMP%`; evidencias únicamente bajo `reports/implementation/IMP4/evidence/`.
- `temporary/` intacto (G-11); sin `git push` ni remoto (G-12); sin APIs LLM reales (G-5); sin Docker (G-7).
- Separación de activos respetada: tester solo escribió su reporte y evidencias.
