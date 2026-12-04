# IMP11-T02 — Auditoría estática y de seguridad independiente (`P-05-IMP11`)

- **Bloque:** `P-05-IMP11` · **Tarea:** `IMP11-T02` (auditoría) · **Rol:** `auditor`
- **Fecha:** `2026-12-04` · **Riesgo:** 2 · **Idioma:** español (tú)
- **HEAD auditado:** `8c5dcc5` · **Base del diff:** `e611c05` · **Raíz lógica:** `<PROJECT_ROOT>`
- **Alcance:** revisión estática del diff `e611c05..8c5dcc5` (producto `3a1cff9`, loop `85e4a13`, arnés E2E `8c5dcc5`) y de las evidencias committed de `IMP11-T01`/`IMP11-T02`.
- **Cobertura:** `SUFFICIENT` para el código, contratos, alcance y seguridad del diff; `LIMITED` para el comportamiento en tiempo de ejecución (no se ejecutaron Gate E2E, servidores, `pytest`, `vitest`, `tsc`, `eslint` ni `build`; el Tester los corre en paralelo).
- **P4 = 0:** este reporte y sus evidencias no contienen rutas absolutas del host, secretos, tokens ni datos reales. No se modificó producto, pruebas, contratos, `STATE.md`, `docs/sdd/tasks.md` ni `docs/images/`.

---

## 1. Resumen ejecutivo

`P-05-IMP11` implementa los tres ajustes del paquete con una trazabilidad TDD real y sin tocar dependencias, CI, Docker, LLM ni datos reales:

- **`CA-01` (pan):** el delta es correcto (`scroll = inicio − delta`), hay captura/liberación de puntero, `pointercancel`, botón primario, exclusión de táctil, `draggable={false}`, `user-select: none` acotado al arrastre y ningún `tabIndex`/foco nuevo. A ≤100 % los handlers retornan antes de `preventDefault`, por lo que no interceptan.
- **`CA-02` (botón único):** en `?from=import-review` queda un solo `Guardar`/`Save` con `keep_draft=true`; no hay referencias de producto a `saveToBatch`, `saveAndConfirm` ni `removeBatchDocument`. `Guardar lote` sigue confirmando todo y `removeBatchDocuments` limpia el lote persistido deduplicando, sin tocar `skipped`/`failed` y solo tras `confirmBatch` exitoso.
- **`CA-03` (fecha de carga):** `DocumentSummaryResponse.created_at` ya estaba expuesto en `e611c05` (0 drift); la UI usa `<time dateTime>` y `formatUploadedAt` sin reinterpretar zona; la Biblioteca separa `Fecha de emisión` de `Fecha de carga`; el Excel añade `Fecha de carga` como columna 22 con ancho 18 y `selectinload(Receipt.document)` sin N+1 (guardia falsificada: 7 vs 4 SELECT).

**Conteo de hallazgos:** `0 CRITICAL` · `0 HIGH` · `1 MEDIUM` · `2 LOW` · `5 INFO`.

**Dictamen:** **`READY_WITH_CONCERNS`**.

No hay bloqueante de seguridad ni de contrato. La `MEDIUM` (`A01`) es un desfase de presentación horaria: la app muestra el reloj UTC almacenado como si fuera hora local (en Lima, +5 h), de forma consistente en visor, Biblioteca y Excel. No se emite `RIESGO ACEPTADO`; cualquier aceptación explícita sin corregir exige decisión de Lino con ID `G-10`. El dictamen funcional `PASSED` de `CA-01..CA-03` corresponde al Tester independiente, que corre en paralelo.

---

## 2. Alcance, método y verificaciones ejecutadas

### 2.1 Commits revisados

| Commit | Contenido | Revisión |
|---|---|---|
| `3a1cff9` | Producto IMP11: Excel, pan, botón único, fecha de carga, i18n, estilos, contrato de UI y pruebas | `git show` / diff completo |
| `85e4a13` | Loop 1: `removeBatchDocuments` y limpieza del lote persistido | diff completo + pruebas |
| `8c5dcc5` | Arnés E2E: `S59`, `S64`, `S65`, `S70` y evidencias | diff completo + artefactos |

`git log --oneline e611c05..HEAD` devuelve exactamente estos 3 commits. `git remote -v` está vacío: **0 `git push`**. `git status --short` solo muestra `?? .pi/` (local no versionado). `temporary/` conserva sus 165 entradas (no se escribió ni borró nada, `G-11`).

### 2.2 Comprobaciones ejecutadas por el Auditor

| Comprobación | Comando | Resultado |
|---|---|---|
| Higiene P4 | `uv run --project backend python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** |
| Contratos | `uv run --project backend python tools/scripts/export-contracts.py --check` | **0 drift**, hashes válidos |
| Lint backend | `uv run ruff check .` (cwd `backend/`) | **0** |
| Tipos backend | `uv run mypy --strict app` (cwd `backend/`) | **0** en **87 archivos** |
| Alcance | `git diff --name-only e611c05..8c5dcc5` | Solo producto, pruebas, contrato de UI, paquete y reportes/evidencias IMP11 |
| Rutas prohibidas | `git diff --name-only ... -- STATE.md docs/sdd/tasks.md docs/images pyproject uv.lock package.json pnpm-lock .github` | **Vacío** |
| Whitespace | `git diff --check e611c05..HEAD` | Solo espacios en blanco (ver `A05`, INFO) |
| Lint de tests (fuera del DoD) | `ruff check` sobre `battery.py` y las pruebas del diff | 9 hallazgos **preexistentes** en `battery.py`; 0 en las líneas nuevas de IMP11 |

No se ejecutaron servidores, Gate E2E, `pytest` completo, `vitest`, `tsc`, `eslint`, `build`, `uv audit` ni `pnpm audit`: el encargo lo prohíbe para no colisionar con el Tester. Se revisaron las evidencias committed (`IMP11-T02-e2e-*`, `IMP11-T01-*`).

### 2.3 Evidencias de auditoría

- `reports/implementation/IMP11/evidence/IMP11-T02-auditor-static.txt` — higiene, contratos, ruff, mypy y `diff --check`.
- `reports/implementation/IMP11/evidence/IMP11-T02-auditor-scope.txt` — HEAD/base, archivos, rutas prohibidas, remoto y confinamiento.
- `reports/implementation/IMP11/evidence/IMP11-T02-auditor-checks.txt` — rutas muertas, botón único, limpieza del lote, Excel, fecha, pan y lectura de evidencias E2E.
- `reports/implementation/IMP11/evidence/IMP11-T02-auditor-timezone.txt` — corroboración del desfase UTC/local de `A01`.
- `reports/implementation/IMP11/evidence/IMP11-T02-auditor-contrast.txt` — ratio WCAG de `.view-meta` y `.cell-timestamp` en Claro/Oscuro.

### 2.4 Evidencias del bloque revisadas

- `IMP11-T01-dev-{export-red,export-green,nplus1-falsification,backend-canonical,backend-inverted,contracts-hygiene,static-backend}.txt`
- `IMP11-T01-designer-{red,tests,green,static,hygiene}.txt` y `IMP11-T01-designer-loop1-{red,green,static,hygiene}.txt`
- `IMP11-T02-e2e-{results.json,results.txt,console.json,console.txt,pytest.txt,green.txt}`

---

## 3. Hallazgos

### 3.1 Tabla resumen

| ID | Severidad | Ubicación | Hallazgo | Estado |
|---|---|---|---|---|
| `A01` | **MEDIUM** | `backend/app/modules/receipts/export.py:207-212,251`; `frontend/src/shared/ui/timestamp.ts:9-21`; `backend/app/adapters/db/models.py:152-154` | La fecha de carga se muestra con el reloj UTC almacenado, sin convertir a hora local (en Lima, +5 h) | ABIERTO · `CORROBORATED` |
| `A02` | **LOW** | `frontend/src/features/library/ImportReviewView.tsx:789-797`; `backend/app/modules/ingestion/schemas.py:196-199` | La limpieza retira todos los ids enviados, no solo los confirmados; `ignored_ids` no se considera | ABIERTO · `INDICATIVE` |
| `A03` | **LOW** | `frontend/src/features/library/ImportReviewView.tsx:358,552-661`; `IMP11-T02-e2e.md` §7 | La decisión de duplicados es estado local y se pierde al volver del visor; ahora ocurre en cada «Guardar» | ABIERTO · `CORROBORATED` |
| `A04` | INFO | `frontend/src/features/viewer/ReceiptEditor.tsx:27-30,541,571-579`; `DocumentView.tsx:781-791` | La rama `save("confirmed")`/`ReceiptSaveOutcome` ya no tiene consumidor en el lote | ABIERTO · `CORROBORATED` |
| `A05` | INFO | `docs/architecture/04-api-and-component-contract.md:148`; `tests/e2e/battery.py:6081`; `IMP11-T01-designer.md:239` | Blancos al final de archivo y un espacio final; no afectan funcionalidad ni higiene P4 | ABIERTO · `CORROBORATED` |
| `A06` | INFO | `tests/e2e/battery.py` (S29); `IMP11/evidence/IMP5-T04-dev-bootstrap.*` | El escenario S29 sigue escribiendo evidencia con nombre histórico `IMP5-T04` dentro de IMP11 | ABIERTO · `CORROBORATED` |
| `A07` | INFO | `frontend/src/shared/i18n/dictionaries.ts:278,960`; `ImportReviewView.tsx:981` | `library.table.date` pasa de «Fecha» a «Fecha de emisión» y también relabela la ficha del lote (semánticamente correcto) | ABIERTO · `CORROBORATED` |
| `A08` | INFO | `frontend/src/features/library/importReviewBatch.ts:32-58` | `saveImportReviewBatch` silencia fallos de `sessionStorage`; `loadImportReviewBatch` no protege `getItem`; si falla la limpieza, el lote confirmado podría reaparecer o abortar la navegación | ABIERTO · `INDICATIVE` |

### 3.2 Detalle por hallazgo (7 campos)

#### A01 — `MEDIUM` — fecha de carga mostrada en UTC como si fuera local

1. **Problema:** `documents.created_at` se persiste con `func.now()` (UTC en SQLite/PostgreSQL) y la UI/Excel imprimen el reloj almacenado sin conversión. Un comprobante subido a las `00:13` locales en Lima aparece como `2026-12-04 05:13` en el visor, la Biblioteca y el Excel.
2. **Ubicación:** `backend/app/modules/receipts/export.py:207-212` y `:251` (`_timestamp_text`); `frontend/src/shared/ui/timestamp.ts:9-21` (`formatUploadedAt`); `frontend/src/features/viewer/DocumentView.tsx:541-546` (`<time dateTime>`); `frontend/src/features/library/LibraryView.tsx:345`; origen en `backend/app/adapters/db/models.py:152-154`.
3. **Causa:** `Document.created_at` usa `server_default=func.now()` (UTC). `_timestamp_text` aplica `strftime` directo, `formatUploadedAt` extrae los campos `YYYY-MM-DD HH:MM` del ISO con una regex y `<time>` conserva el ISO crudo. No hay política de zona en backend ni en frontend (`Grep` de `Intl.DateTimeFormat`/`toLocaleString`: 0 resultados).
4. **Impacto:** el metadato de `CA-03` es legible y consistente entre superficies, pero puede mostrar una hora equivocada para el usuario (5 h de adelanto en Perú y, cerca de medianoche, incluso el día siguiente). Afecta la confianza en «fecha y hora de subida» y probablemente la validación de Lino. No hay pérdida ni corrupción de datos; el instante almacenado es correcto.
5. **Evidencia (`CORROBORATED`):** `IMP11-T02-auditor-timezone.txt`; `IMP11-T02-e2e.md:73` registra `created_at = 2026-12-04T05:13:33`, mientras `IMP11-T02-e2e-results.json` tiene `generated_at = 2026-12-04 00:07:38` y el archivo se escribió a las `00:13:47` locales; el equipo está en `UTC-05:00`. La prueba `imp11-t01-upload-date.test.tsx:252-262` fija el comportamiento sin conversión.
6. **Remediación:** definir una política única (recomendado: serializar UTC con zona explícita y convertir a la zona local del usuario/equipo con `Intl.DateTimeFormat` en UI y `ZoneInfo("America/Lima")` o la zona configurada en Excel; alternativa: almacenar/emitir hora local deliberadamente). Añadir TDD con un instante UTC conocido y una zona distinta de UTC, y actualizar `S70`/evidencia Excel. Recomendación: **`REMEDIATE`** antes de la validación de Lino; si el CTO decide **`DEFER`** a `P-05b`, dejar la decisión explícita (sin `RIESGO ACEPTADO` ni `G-10`).
7. **Estado:** ABIERTO.

#### A02 — `LOW` — limpieza basada en la petición, no en la respuesta de `confirm-batch`

1. **Problema:** tras un `confirmBatch` exitoso, `handleSaveBatch` llama `removeBatchDocuments(documentIds)` con **todos** los ids solicitados. El backend puede ignorar ids (`ignored_ids`: inexistentes, ya confirmados, sin comprobante o ajenos) y el frontend no los distingue.
2. **Ubicación:** `frontend/src/features/library/ImportReviewView.tsx:789-797`; `frontend/src/features/library/importReviewBatch.ts:67-94`; contrato `backend/app/modules/ingestion/schemas.py:196-199`; comportamiento `backend/app/modules/ingestion/routes.py:1327-1337,1350-1353`.
3. **Causa:** la limpieza local se keyed por la petición; se ignora `ConfirmBatchResponse.document_ids`/`ignored_ids`.
4. **Impacto:** acotado. Si el ignorado es un documento ya confirmado o eliminado, retirarlo del lote es correcto; si fuese un documento ajeno o no confirmable, desaparecería del resumen local sin explicación (el backend sigue siendo autoritativo y no hay escalada). No destruye datos.
5. **Evidencia (`INDICATIVE`):** lectura de código; `S65` solo cubre el camino feliz; las pruebas `imp11-t01-single-save.test.tsx:344-435` no simulan `ignored_ids`.
6. **Remediación:** usar la respuesta para retirar solo `document_ids` confirmados y decidir explícitamente qué hacer con `ignored_ids` (404/ya confirmado ⇒ retirar; ajeno/pendiente ⇒ conservar y avisar), con prueba. Recomendación: **`REMEDIATE`** (cambio pequeño) o **`DEFER`** a `P-05b`.
7. **Estado:** ABIERTO.

#### A03 — `LOW` — la decisión de duplicados se pierde al volver del visor

1. **Problema:** `duplicates` es estado local de `ImportReviewView`. Al entrar a «Ver completo» y volver con el único `Guardar`, la vista se remonta y la decisión («Cargar nuevamente»/«Reemplazar») se pierde; el usuario debe re-resolverla antes de `Guardar lote`.
2. **Ubicación:** `frontend/src/features/library/ImportReviewView.tsx:358` (estado), `:552-661` (re-chequeo al montar); flujo de retorno en `frontend/src/features/viewer/DocumentView.tsx:781-791`; comportamiento declarado en `IMP11-T02-e2e.md` §7 y medido en `S65` (`duplicates_resolved_before_batch = 1`).
3. **Causa:** la decisión no se persiste ni se eleva; la navegación al visor desmonta la vista. Es una limitación preexistente de IMP7/IMP10 que el nuevo flujo de botón único hace más frecuente (antes, «Guardar y confirmar» podía cerrar el documento).
4. **Impacto:** fricción de UX y riesgo de confusión en lotes con duplicados; **no** permite confirmar sin decisión porque `unresolvedDuplicateCount > 0` bloquea `Guardar lote` (`:784-787`). No hay pérdida de datos.
5. **Evidencia (`CORROBORATED`):** `S65` re-resuelve el duplicado antes de `Guardar lote`; `IMP11-T02-e2e.md` §7 lo reconoce como comportamiento preexistente.
6. **Remediación:** persistir la decisión por `document_id` en `sessionStorage` o mantener viva la vista de revisión (p. ej. estado en un provider/route layout), con prueba de ida/vuelta. Recomendación: **`DEFER`** a `P-05b` (UX), salvo que Lino lo considere bloqueante al validar lotes con duplicados.
7. **Estado:** ABIERTO.

#### A04 — `INFO` — rama `confirmed` del editor sin consumidor en el lote

1. **Problema:** `ReceiptSaveOutcome` sigue siendo `"draft" | "confirmed"` y `save(outcome)` conserva la rama `keep_draft: outcome === "draft"`, pero ningún botón del lote llama `save("confirmed")`; `DocumentView.onSaved` ya ignora el outcome.
2. **Ubicación:** `frontend/src/features/viewer/ReceiptEditor.tsx:27-30,541,571-579`; `frontend/src/features/viewer/DocumentView.tsx:781-791`.
3. **Causa:** se conservó el tipo por compatibilidad del `onSaved` anterior.
4. **Impacto:** solo mantenimiento; no hay ruta de UI que confirme desde el visor. `tsc`/`eslint` pasan.
5. **Evidencia (`CORROBORATED`):** búsqueda de `save("confirmed")` en `frontend/src`: 0 referencias; el único `save("draft")` está en `ReceiptEditor.tsx:831`.
6. **Remediación:** estrechar el tipo a `"draft"` para el modo lote o eliminar la rama muerta cuando el `onSaved` deje de necesitar el outcome. Recomendación: **`DEFER`** a `P-05b` (limpieza).
7. **Estado:** ABIERTO.

#### A05 — `INFO` — blancos al final de archivo y un espacio final

1. **Problema:** `git diff --check` reporta `new blank line at EOF` en `docs/architecture/04-api-and-component-contract.md:148` y `tests/e2e/battery.py:6081`, y un espacio final en `IMP11-T01-designer.md:239`; las evidencias de salida cruda de pytest también conservan espacios.
2. **Ubicación:** las rutas anteriores.
3. **Causa:** edición manual y captura literal de salidas.
4. **Impacto:** solo estilo/trazabilidad; `check-hygiene.py` no lo considera y no afecta al producto.
5. **Evidencia (`CORROBORATED`):** `IMP11-T02-auditor-static.txt` §5.
6. **Remediación:** limpiar en el cierre documental o dejar como está si el CTO prioriza no tocar archivos ya auditados. Recomendación: **`DEFER`** (housekeeping).
7. **Estado:** ABIERTO.

#### A06 — `INFO` — nombre histórico de la evidencia de S29

1. **Problema:** el escenario `S29` escribe `IMP5-T04-dev-bootstrap.{json,txt}` en el directorio de evidencias; en IMP11 quedan dentro de `IMP11/evidence/`.
2. **Ubicación:** `tests/e2e/battery.py` (S29) y `reports/implementation/IMP11/evidence/IMP5-T04-dev-bootstrap.*`.
3. **Causa:** nombre fijado en un bloque anterior y reutilizado para trazabilidad.
4. **Impacto:** solo claridad del inventario de evidencias; no hay efecto funcional ni de seguridad.
5. **Evidencia (`CORROBORATED`):** los dos archivos están committed con ese nombre y el reporte E2E §6 lo documenta.
6. **Remediación:** parametrizar el stem por `DOCLENZ_E2E_EVIDENCE_STEM` o documentar la excepción de forma permanente. Recomendación: **`DEFER`** a `P-05b`.
7. **Estado:** ABIERTO.

#### A07 — `INFO` — la clave compartida `library.table.date` relabela también el lote

1. **Problema:** al pasar `library.table.date` de «Fecha»/«Date» a «Fecha de emisión»/«Issue date», la ficha de `/import-review` (`ImportReviewView.tsx:981`) también cambia de etiqueta.
2. **Ubicación:** `frontend/src/shared/i18n/dictionaries.ts:278,960`; `frontend/src/features/library/ImportReviewView.tsx:981`.
3. **Causa:** la clave era compartida entre Biblioteca y la ficha del lote.
4. **Impacto:** el nuevo texto es semánticamente más correcto (es la fecha de emisión del comprobante), pero es un cambio visible fuera de `/library` no listado en el alcance. Sin riesgo funcional.
5. **Evidencia (`CORROBORATED`):** búsqueda de `library.table.date`: solo esos dos consumidores.
6. **Remediación:** si se quiere alcance estricto, crear una clave propia para la ficha del lote; si se acepta el texto, documentarlo en el contrato de UI. Recomendación: **`DEFER`** (documentación/copy).
7. **Estado:** ABIERTO.

#### A08 — `INFO` — robustez de `sessionStorage` al limpiar el lote

1. **Problema:** `saveImportReviewBatch` captura cualquier error de `sessionStorage` y no informa; `loadImportReviewBatch` llama `getItem` **fuera** del `try` (solo protege el `JSON.parse`). Si la escritura de limpieza falla tras un `Guardar lote` exitoso, el lote confirmado puede reaparecer al recargar `/import-review` y reenviarse a `confirm-batch`; si `getItem` lanza (storage bloqueado), la limpieza puede abortar después de una confirmación ya efectiva.
2. **Ubicación:** `frontend/src/features/library/importReviewBatch.ts:32-58`; llamada de limpieza en `ImportReviewView.tsx:797`.
3. **Causa:** la persistencia local es best-effort por diseño y la lectura no está envuelta.
4. **Impacto:** muy acotado (cuota/almacenamiento deshabilitado); el backend sigue siendo idempotente para documentos ya confirmados y no hay pérdida de datos, solo reenvío/ruido o un mensaje de error tardío.
5. **Evidencia (`INDICATIVE`):** lectura de código; no hay prueba de fallo de storage.
6. **Remediación:** envolver `getItem` en `try` y devolver `null`, propagar un booleano/error de limpieza y avisar (o limpiar el resumen en memoria); prueba con `getItem`/`setItem` que lanzan. Recomendación: **`DEFER`** a `P-05b`.
7. **Estado:** ABIERTO.

---

## 4. Evaluación por criterio de aceptación

### 4.1 `CA-01` — drag-to-pan

- **Activación y delta:** `canPan = zoom > ZOOM_DEFAULT` (`DocumentView.tsx:403`); `handlePanStart` exige `button === 0`, `pointerType !== "touch"`, `preventDefault` y `setPointerCapture` (`:409-428`); `handlePanMove` asigna `startLeft - (clientX - startX)` y `startTop - (...)` (`:434-443`); `handlePanEnd` atiende `pointerup`/`pointercancel`, libera captura con `hasPointerCapture` y limpia estado (`:446-461`).
- **≤100 %:** los handlers retornan antes de `preventDefault`; la prueba `imp11-t01-pan.test.tsx:232-255` fija `scrollLeft/scrollTop` y verifica que no se llama `setPointerCapture`; el E2E `S64` mide cursor `auto`, `data-can-pan=false` y arrastre sin cambio.
- **Estado y CSS:** `data-can-pan`/`data-dragging` (`:689-695`); `draggable={false}` (`:705`); `grab`/`grabbing`, `max-height: 640px`, `overscroll-behavior: contain` y `user-select: none` solo al arrastrar (`styles.css:2466-2479`). Los controles y límites 50–300/reset no cambian (`DocumentView.tsx:637-681`).
- **Foco:** el contenedor conserva `role="tabpanel"` y **no** recibe `tabIndex` (`:683-695`; prueba `imp11-t01-pan.test.tsx:222-230`). No hay trampa de foco.
- **Regresión:** `S64` cubre 1440×900 y 360×800, Claro/Oscuro, 50–300 %, reset por página y overflow 0; `IMP11-T02-e2e.md:30-48` resume las mediciones reales (delta +140/+140, retorno −100/−100, móvil +70/+70).
- **Conformidad estática:** sin defecto bloqueante. Limitación conocida: el pan es solo de puntero; el contenido sigue siendo accesible a 100 % y las barras de scroll/zoom siguen operables (no se añadió equivalencia de teclado para no crear foco nuevo). Se registra como INFO de alcance, no como incumplimiento de `CA-01`.

### 4.2 `CA-02` — botón único y limpieza del lote

- **Un único botón:** `ReceiptEditor.tsx:822-839` pinta un solo `button-primary` con `common.save`; en lote ejecuta `save("draft")` (`:831`), que envía `keep_draft: true` (`:571-579`). Fuera del lote ejecuta `save()` y no envía `keep_draft` (confirmación implícita del backend, `routes.py:881-882`; prueba `imp10-t02-viewer.test.tsx:491` y E2E `S40`).
- **Sin rutas muertas:** 0 referencias de producto a `saveToBatch`, `saveAndConfirm` y `removeBatchDocument`; solo quedan menciones en aserciones de test/reportes históricos. `DocumentView.onSaved` ya no ramifica por outcome: invalida, marca `Editado` y navega a `/import-review` (`DocumentView.tsx:781-791`).
- **`Guardar lote`:** `ImportReviewView` conserva badge/contador y `handleSaveBatch` envía todos los `document_ids` (`:762-793`); la prueba `imp11-t01-single-save.test.tsx:344-361` y `S65` lo verifican.
- **Limpieza:** `removeBatchDocuments` deduplica con `Set`, solo descuenta documentos presentes, conserva `skipped`/`failed` por spread y devuelve los documentos restantes (`importReviewBatch.ts:67-94`). Se invoca **después** de `confirmBatch` exitoso (`ImportReviewView.tsx:797`); el `catch` no retira nada (`:805-813`). Pruebas: confirmación con skipped/failed (`:363-390`), error (`:392-417`), duplicados/ausentes (`:419-435`).
- **Observaciones:** `A02` (ignored_ids) y `A03` (decisión de duplicados) no bloquean el criterio; la confirmación sin decisión sigue bloqueada por `:784-787`.
- **Conformidad estática:** conforme; el `PASSED` funcional corresponde al Tester.

### 4.3 `CA-03` — fecha de carga

- **Contrato:** `DocumentSummaryResponse.created_at: datetime | None` ya existía en `e611c05` (`schemas.py:36-46`); el listado lo copia (`routes.py:645-663`); `schema.ts:100-111` ya lo tenía. `export-contracts.py --check` = 0 drift; no se regeneró `schema.ts`.
- **Visor:** `formatUploadedAt` (`timestamp.ts:9-21`) y `<time dateTime={detail.created_at}>` (`DocumentView.tsx:541-546`); si falta/invalida no se renderiza. La prueba `imp11-t01-upload-date.test.tsx:252-281` cubre ES/EN/ausencia.
- **Biblioteca:** columna `Fecha de carga`/`Uploaded` separada de `Fecha de emisión`/`Issue date` (`LibraryView.tsx:333-334,345,377`), `—` sin dato, `.table-scroll` y `.cell-timestamp` (`styles.css:669-675`, `:2466`); pruebas `:284-330`; E2E `S70` en 1440 y 360×800 Oscuro/EN con overflow 0.
- **Excel:** columna 22 al final (`export.py:44-48`), 22 anchos con 18 (`:64-87`), `selectinload(Receipt.document)` (`:149`), `_timestamp_text` (`:207-212`) y valor por fila (`:251`); fechas 5/7 y montos 16-20 intactos (`:255-261`). Guardia anti-N+1 `test_export_loads_documents_without_per_receipt_queries` y falsificación 7 vs 4 (`IMP11-T01-dev-nplus1-falsification.txt`).
- **i18n/a11y:** nuevas claves `viewer.uploadedAt` y `library.table.uploaded` con consumidor; paridad ES/EN por prueba (`imp11-t01-upload-date.test.tsx:333-349`); `<time>` semántico; sin colores nuevos (tokens existentes). Contraste calculado: `.view-meta` 7.24–9.09:1 y `.cell-timestamp` 15.59–17.85:1 (AA/AAA en ambos temas; evidencia `IMP11-T02-auditor-contrast.txt`).
- **Observación:** `A01` (UTC/local) es la única `MEDIUM`; no invalida la exposición ni el formato pedido, pero sí la hora percibida por el usuario.

---

## 5. Seguridad, higiene y alcance

- **Superficie:** no hay endpoints, migraciones, autenticación, RBAC, uploads, OCR, LLM ni Docker nuevos. El cambio es presentacional + una columna de export + estado local del lote.
- **Datos:** 100 % sintéticos en pruebas y E2E; no hay datos reales en el diff, reportes ni evidencias. `created_at` es un metadato del propio documento, no un dato de terceros.
- **Secretos/P4:** `check-hygiene = 0`; sin rutas absolutas del host, sin prefijos de sistema de archivos web, sin claves, tokens ni hashes. Las evidencias nuevas usan `<PROJECT_ROOT>`.
- **Dependencias:** 0 cambios en `backend/pyproject.toml`, `uv.lock`, `package.json` o `pnpm-lock.yaml`; no se ejecutaron `uv audit`/`pnpm audit` (Tester).
- **Alcance:** el diff de producto son exactamente `backend/app/modules/receipts/export.py` y los seis archivos frontend/I18n/estilos/timestamp esperados, más `docs/architecture/04-api-and-component-contract.md`, el paquete, pruebas y reportes/evidencias IMP11. **No** se tocaron `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `.github`, `data/` ni `temporary/`.
- **Git:** 3 commits locales, sin remoto y sin `git push`; `temporary/` intacto; `tests/.tmp` no se modificó desde el Auditor.
- **Riesgo de seguridad:** ninguno nuevo identificado. El único riesgo relevante del bloque es funcional/UX (`A01`).

---

## 6. Calidad de pruebas y TDD

- **RED/GREEN real:** backend `5 failed / 9 passed` → `14 passed` (`IMP11-T01-dev-export-red/green.txt`); frontend `20 failed / 11 passed (31)` → 48/48 focalizado y 486/486 suite (`IMP11-T01-designer-red/tests/green.txt`); loop 1 `1 failed / 6 passed (7)` → 8/8 y 489/489 (`IMP11-T01-designer-loop1-red/green.txt`). Los fallos RED son de comportamiento (cabecera ausente, `Fecha de carga` no encontrada, botones viejos, `data-testid` ausente), no de importación.
- **Guardia anti-N+1 efectiva:** la prueba cuenta SELECT reales y exige igualdad con 1 y con 4 comprobantes; al retirar `selectinload(Receipt.document)` falla con `assert 7 == 4` (`IMP11-T01-dev-nplus1-falsification.txt`). No es una guardia vacua.
- **Sin debilitar IMP10/IMP7:** las modificaciones legacy son de etiqueta (`Guardar en el lote` → `Guardar`) y de semántica del flujo (test 10 de IMP10 se sustituye porque «confirmar individual» ya no existe por diseño). Las nuevas pruebas mantienen `keep_draft=true`, ausencia de `review_status`, navegación a `/import-review`, no invocación de `confirmBatch` y conservación de `skipped`/`failed`. No se han convertido aserciones de ausencia en `PASSED`: donde se comprueba que no existen los botones viejos (`S65`, test 7) también se exige el flujo positivo completo (un `Guardar`, draft, Editado, `Guardar lote`, `/library`, storage vacío).
- **Cobertura esperada:** `S64` mide pan real en 1440/360 y Claro/Oscuro; `S65` mide el flujo de lote completo; `S70` mide visor/Biblioteca ES-EN/360/Excel; las pruebas unitarias cubren ≤100 %, captura, `pointercancel`, CSS, i18n, `—`, nulo y N+1. La limitación del Auditor es no haber re-ejecutado esas suites (cobertura `LIMITED` en runtime), tal como pidió el encargo.

---

## 7. Residuales, diferidos y notas de proceso

- **Resuelto respecto de IMP10 (`A05` del bloque anterior):** `removeBatchDocument` desaparece; `removeBatchDocuments` deduplica, conserva `skipped`/`failed` y la navegación ya no depende de un conteo de pendientes. La decisión de duplicados sigue siendo local (`A03` aquí), pero está bloqueada hasta resolverla.
- **Diferidos a `P-05b` sin `G-10`:** `A02` (usar `ignored_ids`), `A03` (persistir decisión de duplicados), `A04` (limpiar tipo muerto), `A05` (whitespace), `A06` (nombre de evidencia S29), `A07` (clave compartida de fecha), `A08` (fallo silencioso de storage). Ninguno es `CRITICAL`/`HIGH` y ninguno se declara aceptado.
- **No bloqueantes para el cierre:** la única `MEDIUM` (`A01`) requiere decisión de CTO/Lino: corregir antes de la validación o diferir de forma explícita. Si se difiere, la prueba y la evidencia actuales fijan el comportamiento actual (UTC) y deberán actualizarse al cambiarlo.
- **Proceso:** `IMP11-T02-e2e.md` declara `HEAD 85e4a13` y el arnés quedó committed en `8c5dcc5`; es coherente (la corrida se hizo sobre el producto de `85e4a13` y el test se versionó después). El Auditor no re-ejecutó el Gate; la conformidad funcional final depende del Tester.

---

## 8. Dictamen

**`READY_WITH_CONCERNS`** — `0 CRITICAL` / `0 HIGH`.

- `CA-01`, `CA-02` y `CA-03` están implementados y cubiertos por TDD y evidencia E2E committed, sin rutas muertas ni regresiones de alcance.
- La `MEDIUM A01` (hora UTC mostrada como local) es el único asunto material; no es de seguridad ni de contrato, pero puede afectar la percepción de «fecha y hora de subida» en la validación manual de Lino. Recomendación: **`REMEDIATE`** antes de validar o **`DEFER`** explícito a `P-05b` con decisión del CTO; sin `RIESGO ACEPTADO` ni `G-10`.
- Las `LOW`/`INFO` no bloquean el cierre y se proponen para `P-05b`/housekeeping.
- La verificación funcional independiente (`PASSED` de `CA-01..CA-03`, Gate E2E, suites completas y teardown de puertos) queda en manos del Tester en `IMP11-T02`; este dictamen no la sustituye.

- Auditor (OpenCode Harness, sesión hija) · `2026-12-04`
