# IMP4-T03 — `ImportFolderDialog` sin Perfil + barra de progreso + `/import-review` con miniaturas y «Guardar lote»

- **Bloque:** `P-05-IMP4` (autorizado en Pi Harness, 2026-11-26) · **Riesgo:** 2
- **Paquete:** `docs/sdd/packages/P-05-IMP4-ux-draft-preview-batch.md` · **Criterio:** `CA-07`
- **Roles:** Designer + Developer · Tester verifica independiente → `IMP4-T03-tester.md`
- **Depende de:** `IMP4-T02` (PASSED, commit `c745d33`)
- **Estado:** `EN CURSO — Paso 0 verificado` · **Fecha:** `2026-11-26`
- **P4 = 0** (ruta exacta del proyecto solo en prompts en memoria; datos 100 % sintéticos)

---

## 1. Paso 0 — Verificación obligatoria

Contratos, roles y skills leídos (developer, designer, tester, auditor con `agentScope: "project"`). Todos los 4 agentes locales disponibles.

Ámbito de escritura exclusivo (T03):
- `frontend/src/features/library/components/ImportFolderDialog.tsx` (eliminar selector Perfil, mantener límites, barra de progreso)
- `frontend/src/features/library/ImportReviewView.tsx` (renovar: resumen, miniaturas, acciones, Guardar lote)
- `frontend/src/shared/i18n/dictionaries.ts` (ES/EN)
- `frontend/src/styles.css` (0 gradientes, WCAG AA)
- `frontend/src/App.tsx` (rutas de 1 segmento: `/import-review`, `/unreadable-review`)
- `tests/frontend/` (escritas por Developer/Designer; Tester solo verifica)

Línea base: Git 28 commits limpios en `main` (hasta `c745d33`), sin push; `check-hygiene.py = 0`; `temporary/` intacto (G-11); sin Docker/G-7, LLM reales/G-5, dependencias nuevas/G-8, `%TEMP%`.

---

## 2. Alcance (CA-07)

### 2.1 `ImportFolderDialog` sin Perfil + progreso (CA-07)
- **Eliminar** el selector legacy «Perfil documental» del modal (clasificación ya es automática).
- Mantener visibles los límites del lote (`200` archivos, `50 MB`, `512 MB`, `5` niveles).
- Mostrar una **barra de progreso** visible con estado de carga mientras se procesa la carpeta (enviando `as_draft: true`).

### 2.2 Renovación de `/import-review` (CA-07)
- Resumen superior: estado general (cuántos se cargaron bien, cuántos con alertas, cuántos no se cargaron por error/ilegibilidad).
- Listado con scroll ordenado: **primero los cargados bien**, luego los que tienen alertas, y al final los ilegibles/fallidos/omitidos.
- Cada tarjeta/fila de documento cargado (`draft`) muestra:
  - **Miniatura pequeña** del documento (`GET /api/v1/documents/{id}/preview?thumbnail=true` vía blob autenticado).
  - **Estado** de obtención de datos + vista abreviada (tipo, número, emisor, fecha, total).
  - Botones al costado:
    - **«Ver completo»**: abre la vista completa del documento (misma experiencia que carga individual en modo borrador, con botón para volver a `/import-review`).
    - **«Volver a cargar»**: permite seleccionar un archivo de reemplazo (elimina el borrador anterior y sube el nuevo en su lugar).
    - **«Eliminar»**: elimina ese borrador del lote y de la lista.
- Cada fila ilegible/fallida muestra su estado y motivo traducido + botón **«Volver a cargar»** (para subir un archivo de reemplazo directo a ese lote).
- Botón final **«Guardar lote»**: confirma todos los borradores del lote vía `POST /api/v1/documents/confirm-batch` y navega a `/library` (donde todos ya quedan confirmados y al abrir cualquiera se ve en modo lectura con imagen + datos de BD + *Editar* / *Eliminar*).

### 2.3 Paridad ES/EN, WCAG AA Claro/Oscuro, 0 gradientes (CA-07)

### 2.4 Pruebas frontend TDD (`tests/frontend/`), 100 % datos sintéticos
- Cubrir `ImportFolderDialog` sin selector de perfil + barra de progreso, `/import-review` ordenado con resumen, miniaturas reales, *Ver completo*, *Volver a cargar*, *Eliminar*, *Guardar lote*, paridad ES/EN, WCAG AA (≥ 8 pruebas CA-07).
- Suite frontend: `0 failed`.

---

## 3. Límites (PROHIBIDO en P-05-IMP4)
100 % datos sintéticos; NO `F05-T05`; NO borrar `temporary/` (G-11); NO `git push` ni remoto (G-12); NO dependencias nuevas (G-8); NO Docker (G-7); NO APIs LLM reales (G-5); NO `%TEMP%`; NO rutas de host absolutas; NO `RIESGO ACEPTADO` sin `G-10`; el `tester` NUNCA edita `backend/`, `frontend/` ni `tests/`; commits solo con reportes completos y `check-hygiene = 0`; NO sobreescribir `reports/implementation/IMP2/evidence/`.

---

## 4. Criterios de aceptación (CA)
| ID | Criterio | Verifica | Reporte |
|---|---|---|---|
| `CA-07` | `ImportFolderDialog` sin selector de perfil + barra de progreso; `/import-review` ordenado con resumen, miniaturas reales, *Ver completo*, *Volver a cargar*, *Eliminar* y *Guardar lote*; paridad ES/EN y WCAG AA (≥ 8 pruebas frontend + suite frontend `0 failed`) | Tester | `IMP4-T03-tester.md` |

---

## 5. DoD de la tarea (cierre Architect)
- Tester `PASSED` en `IMP4-T03-tester.md` (re-collect y reejecución, aritmética real).
- `reports/implementation/IMP4/IMP4-T03-developer.md` y `-designer.md` completos con evidencias en `evidence/`.
- `check-hygiene.py = 0` tras cada escritura; `tsc`, `eslint`, `pnpm build` en 0.
- Commit local en `main` (sin push) tras reportes completos.
- Actualizar `docs/sdd/tasks.md` y `STATE.md`; pasar a `IMP4-T04`.
