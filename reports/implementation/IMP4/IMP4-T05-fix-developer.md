# IMP4-T05-fix · Developer Report — lote y archivo ilegible (FIX-01, FIX-04, FIX-03)

**Tarea:** `IMP4-T05-fix` — bloque `P-05-IMP4`, correcciones priorizadas de la auditoría adversaria (Opción A).
**Rol:** Developer (sesión hija independiente) · **Fecha:** `2026-11-27` · **HEAD base:** `e32d16a`
**Estado:** `DONE` (entrega en working tree; el Architect ejecuta el commit coordinado)
**Alcance exclusivo:** `frontend/src/features/library/ImportReviewView.tsx` (`FIX-01`/`D01`, `FIX-04`/`D02`), `frontend/src/features/library/UnreadableReviewView.tsx` (`FIX-03`/`D10`), `tests/frontend/imp4-t05-fix-lote.test.tsx`.
**P4 = 0** en los archivos de esta entrega (rutas normalizadas a `<PROJECT_ROOT>`; datos 100 % sintéticos; sin `%TEMP%`; `temporary/` intacto). Sin Docker, sin LLM reales, sin dependencias nuevas, sin `git push`.

---

## 1. Resumen ejecutivo

Se corrigieron los 3 defectos asignados con ciclo TDD real:

1. **FIX-01 / D01 — «Volver a cargar» ya sube el archivo elegido.** En filas `failed`/`skipped` se abre el selector, se hace `POST /documents` con `useUploadDocument` (`profile_id: "auto"`, `title: file.name`, borrador) y al recibir `DocumentDetailResponse` la fila original se sustituye por una fila real (`kind` según `validation_warnings_json`, `documentId`, tipo, número, emisor, fecha, total, miniatura). «Guardar lote» la incluye y los contadores se recalculan (importados +1, fallidos −1). Si la subida falla, se muestra el error real y la fila original queda intacta.
2. **FIX-04 / D02 — F5 ya no resucita filas eliminadas.** Al hidratar desde `sessionStorage`, cada fila con `documentId` se reconcilia con `GET /documents/{id}`: 404 ⇒ se elimina la fila, se ajustan `total_found`/`imported` y se reescribe el lote persistido; existe ⇒ se refrescan sus datos. La miniatura solo se solicita para documentos vigentes (0 peticiones de `preview` para el eliminado).
3. **FIX-03 / D10 — primera vista de `/unreadable-review` con imagen válida.** El `File` recuperado se cachea en `useRef` para que el doble efecto de `StrictMode` recree un `ObjectURL` válido en lugar de consumir dos veces la clave de un solo uso. Solo se revoca el último URL al desmontar; el `<img>` conserva un `blob:` no revocado en la primera carga.

Resultados: **RED 4/4 fallidas** sobre el código base, **GREEN 4/4** con el parche, **suite frontend 238/238 (32 archivos, 0 failed)**, `typecheck` 0, `lint` 0, `check-hygiene.py = 0 findings (P4 = 0)`.

---

## 2. Causa raíz por defecto

### FIX-01 (`D01`) — «Volver a cargar» mentía

`handleReload()` creaba un `<input type="file">`, pero para `failed`/`skipped` solo hacía `{ ...r, kind: "warnings" }` sobre la fila. Nunca llamaba a la API, no había `documentId`, ni borrador, ni miniatura: la fila dejaba de contar como fallida y «Guardar lote» la ignoraba (`documentIdsCount` exige `documentId`). Es decir, la UI afirmaba una recarga que no ocurría.

### FIX-04 (`D02`) — reconstrucción ciega desde `sessionStorage`

El efecto de montaje reconstruía `rows` con `buildRows(loadBatch())` sin consultar la BD. Tras eliminar un borrador (DELETE real) y pulsar F5, el resumen persistido seguía conteniendo el `document_id` y la fila reaparecía apuntando a un documento inexistente; además se disparaba `preview?thumbnail=true` para él, generando 404 de miniatura.

### FIX-03 (`D10`) — clave de un solo uso vs. StrictMode

El efecto de montaje hacía `takeUnreadableFile(fileKey)` (consume y borra del `Map`) y revocaba el `ObjectURL` en su cleanup. `StrictMode` ejecuta setup → cleanup → setup: la segunda ejecución ya no encontraba el `File`, marcaba `missingFile` y el `blob:` de la primera quedaba revocado antes de que el `<img>` cargara (`naturalWidth = 0`, 2×2 px).

---

## 3. Archivos y cambios

| Archivo | Líneas clave | Cambio |
|---|---|---|
| `frontend/src/features/library/ImportReviewView.tsx` | 11-24 imports; 27-42 `ReviewRow` (+`issuerName`/`issueDate`/`totalAmount`); 110-190 helpers (`sortRows`, `toSummary`, `buildReloadedRow`, `mergeDetail`); 200-206 estado/refs; 247-321 reconciliación FIX-04; 336-382 `handleReload` FIX-01; 466-470 error visible; 513-522 emisor/fecha/total | Reconciliación con API, subida real, reemplazo de fila, contadores y persistencia coherentes |
| `frontend/src/features/library/UnreadableReviewView.tsx` | 11 import `useRef`; 33-70 caché del `File` recuperado + `latestUrlRef` y revocación solo al desmontar | Primera vista con `ObjectURL` válido bajo `StrictMode` |
| `tests/frontend/imp4-t05-fix-lote.test.tsx` | nuevo (4 pruebas) | Regresiones FIX-01/01-error, FIX-04 y FIX-03 con `StrictMode` real |

No se tocó `backend/`, contratos OpenAPI/TS, `tests/e2e/`, `docs/`, `STATE.md`, `docs/sdd/tasks.md`, dependencias, ni archivos del Designer. Se mockeó exclusivamente la capa HTTP (`shared/api/client`: `request`, `requestBlob`, `requestWithProgress`, `take/storeUnreadableFile`) y `URL.createObjectURL/revokeObjectURL` (no implementados por jsdom para `File`); no se usó `page.route` ni se simuló el navegador.

---

## 4. TDD: RED → GREEN → REFACTOR

### RED (evidencia `IMP4-T05-fix-dev-red.txt`)

Comando: `cd frontend && pnpm test -- --run ../tests/frontend/imp4-t05-fix-lote.test.tsx` con el código de `e32d16a` restaurado temporalmente (backup en `temporary/imp4-t05-fix-dev/` y restauración garantizada en `finally`).

Resultado: **4 tests / 4 failed**, cada uno por el comportamiento defectuoso actual:

| Test | Fallo RED |
|---|---|
| 1 · subida real y Guardar lote | `expected "vi.fn()" to be called 1 times, but got 0 times` (`requestWithProgress` nunca se llamó) |
| 2 · error visible conservando fila | `Unable to find role="alert"` (no había subida ni mensaje) |
| 3 · reconciliación 404 | `expected <span …>boleta-eliminada.pdf</span> to be null` (la fila resucitada seguía) |
| 4 · StrictMode/ObjectURL | `expected <p class="form-error" role="alert">No se encontró el archivo…</p> to be null` |

### GREEN (evidencia `IMP4-T05-fix-dev-green.txt`)

Mismo comando tras el parche: **1 archivo / 4 tests passed / 0 failed**, exit `0`.

Cobertura de las pruebas:
1. El selector dispara `POST /documents` una vez con `FormData` (`profile_id=auto`, `title=boleta-sunat.png`, `review_status=draft`); la fila original desaparece, la nueva muestra tipo/número/emisor/miniatura/acciones; contadores `3/2/1`; `confirm-batch` recibe `["doc-1","doc-new"]`.
2. Error `422 UNREADABLE_RECEIPT`: alerta visible con el copy real, fila original y contadores intactos.
3. `doc-2` responde 404: fila eliminada, `Archivos encontrados: 2`, `Importados: 1`, `requestBlob` solo para `doc-1`, lote persistido sin `doc-2`; al remontar (F5) no se vuelve a consultar `doc-2`.
4. `StrictMode`: sin `missingFile`, `<img>` con `src` final no revocado; al desmontar se revoca exactamente ese URL.

### REFACTOR

- Se añadió `rowsRef` (espejo sincrónico de `rows`) para que la subida asíncrona reemplace por identidad/nombre+tipo y nunca opere sobre una lista obsoleta ni resucite filas ya reconciliadas.
- Se centralizó el orden y el resumen derivado en `sortRows()` / `toSummary()`, reutilizados por reemplazo y persistencia.
- Se evitó duplicar la hidratación bajo `StrictMode` con `hydratedRef`.
- Sin cambios de comportamiento tras el refactor; focused + `typecheck` + `lint` re-verificados en verde.

---

## 5. Verificaciones ejecutadas

| Verificación | Comando | Exit | Resultado |
|---|---|---|---|
| Pruebas focalizadas | `cd frontend && pnpm test -- --run ../tests/frontend/imp4-t05-fix-lote.test.tsx` | `0` | 1 archivo · 4 passed · 0 failed |
| Suite frontend completa | `cd frontend && pnpm test -- --run` | `0` | **32 archivos · 238 passed · 0 failed** |
| Typecheck | `cd frontend && pnpm run typecheck` | `0` | `tsc --noEmit` sin errores |
| Lint | `cd frontend && pnpm run lint` | `0` | `eslint src` sin errores |
| Build | **no ejecutado** (por instrucción: otro subagente comparte `dist/`; lo ejecuta el Tester) | — | — |
| Higiene | `uv run --project backend python tools/scripts/check-hygiene.py` | `0` | **0 findings (P4 = 0)**; barrido acotado de la entrega = 0 |

Desglose aritmético: la suite del working tree actual suma **238 pruebas en 32 archivos, 238/238 passed (0 failed, 0 skipped)**, e incluye las **4 pruebas nuevas de esta entrega** (`imp4-t05-fix-lote.test.tsx`, 4/4) y las pruebas nuevas del Designer en paralelo (`imp4-t05-fix-visor.test.tsx`). Línea base documentada de `IMP4-T04`: 223 pruebas; el incremento restante corresponde a `IMP4-T05`. Ninguna prueba de esta entrega se omitió.

Evidencias normalizadas (`reports/implementation/IMP4/evidence/`):
- `IMP4-T05-fix-dev-red.txt` — RED real con 4/4 fallos y sus aserciones.
- `IMP4-T05-fix-dev-green.txt` — GREEN focalizado 4/4.
- `IMP4-T05-fix-dev-suite.txt` — suite completa 238/238.
- `IMP4-T05-fix-dev-typecheck.txt` — exit 0.
- `IMP4-T05-fix-dev-lint.txt` — exit 0.
- `IMP4-T05-fix-dev-hygiene.txt` — global (con hallazgos ajenos) + barrido acotado de mis archivos = 0.

Todas las rutas se normalizaron a `<PROJECT_ROOT>` y se eliminaron códigos ANSI antes de guardar. Nada se escribió en `%TEMP%`.

---

## 6. Higiene (P4 = 0) y notas de coordinación

- `check-hygiene.py` (global): **0 findings (P4 = 0)**, exit `0`, verificado tras la última escritura de evidencia (`IMP4-T05-fix-dev-hygiene.txt`).
- Barrido acotado de esta entrega (2 fuentes + test + reporte + 6 evidencias): **0 findings**.
- Durante la ejecución se observaron 4 hallazgos temporales en evidencias del Designer en paralelo; el subagente Designer los normalizó y el barrido global final quedó en 0. **No se editaron archivos ajenos.**
- **Ajuste de coordinación aplicado:** no se ejecutó `git add` ni `git commit` (otro subagente trabaja en el mismo repo). La entrega queda en el working tree con la lista exacta de archivos de §3/§7.

---

## 7. Archivos de la entrega (working tree, para el commit coordinado)

Creados:
- `tests/frontend/imp4-t05-fix-lote.test.tsx`
- `reports/implementation/IMP4/IMP4-T05-fix-developer.md`
- `reports/implementation/IMP4/evidence/IMP4-T05-fix-dev-red.txt`
- `reports/implementation/IMP4/evidence/IMP4-T05-fix-dev-green.txt`
- `reports/implementation/IMP4/evidence/IMP4-T05-fix-dev-suite.txt`
- `reports/implementation/IMP4/evidence/IMP4-T05-fix-dev-typecheck.txt`
- `reports/implementation/IMP4/evidence/IMP4-T05-fix-dev-lint.txt`
- `reports/implementation/IMP4/evidence/IMP4-T05-fix-dev-hygiene.txt`

Modificados:
- `frontend/src/features/library/ImportReviewView.tsx`
- `frontend/src/features/library/UnreadableReviewView.tsx`

(No se modificó ningún otro archivo. `temporary/imp4-t05-fix-dev/` contiene solo el backup efímero usado para capturar el RED y no forma parte del commit.)

---

## 8. Riesgos y limitaciones declaradas

| ID | Riesgo | Mitigación / estado |
|---|---|---|
| R1 | FIX-04 hace **N GET** de detalle (uno por fila con `documentId`) al hidratar; en F5 el documento eliminado produce un 404 de red esperado (no de miniatura) | Se limita a una vez por montaje (`hydratedRef`); tras el 404 se reescribe el lote persistido, por lo que siguientes F5 ya no consultan ese id. Lotes acotados (≤200 archivos, típicamente <10). |
| R2 | El 404 de reconciliación aparece como «Failed to load resource» en la consola del navegador (ruido de red, esperado por diseño) | Es la sonda solicitada por el contrato (`endpoints.document(id)` + `request`); no es una excepción JS ni afecta a miniaturas. El Tester debe contarlo como red esperada, no como defecto. |
| R3 | `toSummary()` usa `receipt_type` de la fila; si el detalle no trae recibo usa `"boleta"` como valor de reconstrucción local | Solo afecta al `sessionStorage` local, nunca a la BD ni a la API; los documentos confirmados en lote usan `document_id`, no el tipo. |
| R4 | `total_found` se decrementa al descartar un documento inexistente para mantener la coherencia visual del resumen | Decisión explícita: el resumen refleja la revisión vigente (filas restantes), no el recuento histórico de la carpeta. |
| R5 | La subida de FIX-01 no muestra barra de progreso por fila | `useUploadDocument` expone progreso, pero el encargo pedía reemplazo y error visible; el botón queda deshabilitado por fila durante la subida. Mejora diferible a `P-05b`. |
| R6 | Build no ejecutado por esta sesión | Instrucción explícita: otro subagente comparte `dist/`. Tester ejecutará `pnpm build`. |
| R7 | Higiene global | Resuelta: `check-hygiene.py = 0 findings` al cierre; sin archivos ajenos modificados |

---

## 9. Desviaciones respecto del enunciado

| # | Enunciado | Ejecutado | Motivo |
|---|---|---|---|
| 1 | `cd frontend && pnpm test -- --run tests/frontend/imp4-t05-fix-lote.test.tsx` | `cd frontend && pnpm test -- --run ../tests/frontend/imp4-t05-fix-lote.test.tsx` | El `include` de `vite.config.ts` es `../tests/frontend/**`; desde `frontend/` la ruta `tests/...` no resuelve. Equivalente funcional. |
| 2 | Commit local en `main` con archivos de la entrega | **Sin `git add` ni `git commit`**; todo queda en el working tree | Ajuste de coordinación del usuario: otro subagente trabaja en paralelo y el commit lo hará el Architect para evitar colisiones de índice. |
| 3 | `pnpm run build` | No ejecutado | Instrucción explícita: otro subagente comparte `dist/`; el Tester ejecutará el build. |
| 4 | Evidencia RED capturada antes del parche | RED capturado restaurando temporalmente `HEAD:e32d16a` en los 2 archivos (backup en `temporary/imp4-t05-fix-dev/`, restauración en `finally`), ejecutando la prueba y restaurando el parche | Permite evidencia RED auténtica y reproducible sin `git stash` ni tocar el índice. Estado final verificado con `git diff --stat`. |
