# IMP16-T01 — Designer: Login en 2 columnas, duplicados individuales, ruta «Cambiar» y fix de «Editar en lote»

- **Bloque:** `P-05-IMP16` · **Tarea:** `IMP16-T01` · **Riesgo:** 2
- **Rol:** Designer (sesión hija independiente, sin suplantación)
- **Base:** `2955c04` · **Fecha:** `2026-12-09` · **P4 = 0**
- **Alcance:** `frontend/`, `tests/frontend/`, `docs/architecture/04-api-and-component-contract.md` y este reporte. **Sin** `backend/`, contratos, `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/` ni `temporary/`. Sin commit ni push. Sin autoaprobación.

## 1. Contexto leído

`AGENTS.md`, `STATE.md`, `.agents/roles/designer.md`, `docs/sdd/packages/P-05-IMP16-login-split-single-dupes-storage-picker-bulk-fix.md`, `reports/implementation/IMP16/IMP16-T01-task.md`, `.agents/skills/impeccable/SKILL.md` + `references/{craft-floor,polish,audit}.md`, `docs/architecture/04-api-and-component-contract.md` y el código vigente de `LoginView`, `DocumentView`, `ReceiptEditor`, `SystemTab`, `SearchView`, `BulkEditDialog`, `hooks.ts`, `v1-planned-types.ts`, `dictionaries.ts` y `styles.css`.

## 2. Modo de la skill impeccable y engine

- **Modos aplicados:** `audit` (revisión de layout, responsive, theming, contraste, teclado/foco y consola) y `polish` (corrección de estados, jerarquía y detalle dentro de la dirección ya aprobada: Dirección A · Mesa de trabajo Navy, cero gradientes).
- **Engine:** `engine-probe` → `impeccable: engine 0.1.5 no disponible` (exit `127`). Se declara **no disponible** y se siguió el **procedimiento manual** de `references/`, sin instalar ni descargar binarios.
- **Suelo de calidad verificado manualmente:** función/contenido primero, jerarquía legible, tokens y temas coherentes, estados completos, reflow, teclado/foco, contraste medido, `prefers-reduced-motion` conservado y 0 errores de consola en la sonda real.

## 3. Entregas por criterio de aceptación

### `CA-01` — Login dividido en 2 columnas con hero y propuesta de valor

Archivos: `frontend/src/features/auth/LoginView.tsx`, `frontend/src/styles.css`, `frontend/src/shared/i18n/dictionaries.ts`.

- `.login-split` base de **una columna** (`grid-template-columns: minmax(0, 1fr)`) y desde `@media (min-width: 960px)` **dos columnas equilibradas** (`repeat(2, minmax(0, 1fr))`, 56 px de separación) centradas con `max-width: 1040px`; la tarjeta se limita a 420 px y se alinea al borde derecho de su columna.
- Izquierda (`[data-testid="login-hero"]`): media con `overflow: hidden`, 16/9 en móvil y 4/3 en escritorio; debajo, *eyebrow*, titular `h1`, resumen exacto del paquete y **3 puntos clave** (`[data-testid="login-hero-point"]`) en ES/EN.
- **Hero con fallback automático:** `<img src="/login-hero.png" data-testid="login-hero-image">` superpuesto al SVG `login-hero-fallback` (siempre montado). `onLoad` solo pasa a `data-hero-state="image"` si `naturalWidth > 0`; `onError` (o carga sin dimensiones) retira el `<img>` y conserva el SVG ⇒ **nunca imagen rota**.
- Derecha: la tarjeta «Iniciar sesión» conserva su `h2`, subtítulo, `#login-username`/`#login-password`, `required`/`aria-required`, validación cliente, `role="alert"` y estados de envío. El botón primario ocupa el ancho de la tarjeta.
- Claves i18n nuevas ES/EN con paridad tipada: `auth.hero.eyebrow`, `auth.hero.title`, `auth.hero.summary`, `auth.hero.point.{ocr,search,batch}`.
- Sin gradientes; el SVG usa tokens (`--color-muted`, `--color-surface`, `--color-primary`, `--color-accent`, `--color-border*`) y por tanto se adapta a Claro/Oscuro.

### `CA-02` — Detección de duplicados en carga individual

Archivos: `frontend/src/features/viewer/DocumentView.tsx`, `frontend/src/features/viewer/ReceiptEditor.tsx`, `frontend/src/shared/i18n/dictionaries.ts`.

- `DocumentView` habilita `duplicateCheck` **solo** con `review_status === "draft"` y **sin** `?from=import-review`; el flujo del lote queda intacto (no consulta y conserva `keep_draft`/regreso a `/import-review`).
- `ReceiptEditor` consulta `useCheckDuplicates({ document_ids: [documentId] })`:
  - al montar;
  - al editar `receipt_type`, `series` o `correlative` (agrupado 200 ms para no disparar una petición por tecla);
  - tras `Re-extraer datos` (token explícito, aunque la nueva lectura coincida).
  - Secuencia monotónica para descartar respuestas obsoletas y `mountedRef` para no pintar tras el desmontaje.
- Con coincidencias confirmadas se pinta `[data-testid="viewer-duplicate"]` (`.import-duplicate`, badge `Posible duplicado`) con una línea por existente: `Ya existe un comprobante confirmado: {número} · {emisor} · {fecha} · {total}` (misma clave que `/import-review`).
- Decisiones **no redundantes** dentro de un `role="group"` «Resolver duplicado»: `Conservar ambos` y `Reemplazar anterior` (`aria-pressed`; el segundo `disabled` con `aria-describedby` y motivo `view.importReview.duplicates.replaceBlocked` si `can_replace=false`). `Eliminar` sigue disponible en las acciones del editor para descartar el borrador.
- **Bloqueo de `Guardar`:** sin decisión el botón queda `disabled` con `aria-describedby` y el aviso `[data-testid="viewer-duplicate-save-blocked"]` (`viewer.duplicates.saveBlocked`); `save()` también aborta por defensa. La decisión se invalida si cambia la tupla SUNAT o el conjunto de coincidencias.
- **`Conservar ambos`:** guardado normal (sin `keep_draft`), confirma el nuevo y deja intacto el anterior.
- **`Reemplazar anterior`:** `PATCH .../receipt` con `keep_draft=true` y, solo si ese PATCH tuvo éxito, `confirm-batch` con `replace_pairs=[{ document_id, replace_document_id }]`. Si el PATCH falla se muestra el error de guardado y no se confirma nada; si falla `confirm-batch` el borrador editado **permanece**, el estado local no se descarta y el visor explica `viewer.duplicates.replaceError` (`[data-testid="viewer-duplicate-error"]`). Al éxito se invalida detalle/documentos y se muestra `viewer.duplicates.replaced` (`[data-testid="viewer-duplicate-replaced"]`), que sobrevive al refetch porque vive en `DocumentView`.
- Claves nuevas ES/EN: `viewer.duplicates.saveBlocked`, `viewer.duplicates.replaceError`, `viewer.duplicates.replaced`.

### `CA-03` — Ruta de almacenamiento solo con «Cambiar» + picker + confirmación

Archivo: `frontend/src/features/settings/components/SystemTab.tsx` (+ i18n y estilos).

- `#settings-storage-path` es `readOnly` con `aria-readonly="true"`, `aria-describedby` al hint y clase `input-readonly` (fondo `--color-muted`, texto `--color-muted-foreground`, cursor por defecto). El valor solo cambia al confirmar el picker o al refrescar la configuración.
- Botón `Cambiar`/`Change` (`[data-testid="settings-storage-change"]`) con estado `Abriendo selector…` y `aria-busy`; invoca `usePickFolder`.
- `supported:false` → aviso `[data-testid="settings-storage-unsupported"]`, sin diálogo, sin habilitar escritura y sin `PATCH`.
- Carpeta igual (comparación sin separador final ni mayúsculas, `sameFolder`) → `[data-testid="settings-storage-same"]`; carpeta distinta → `role="dialog"` «Cambiar la ruta de almacenamiento» (`aria-modal`, focus trap, Escape) con **ruta actual** y **nueva ruta**, `Cancelar` y `Confirmar cambio`.
- Confirmar → `PATCH settings/system` con `storage_path` y la **cuota vigente** (`quota_mb` del input si es válida; si no, la configurada), refresco por invalidación y confirmación `[data-testid="settings-storage-saved"]`. Un fallo mantiene el diálogo abierto con `role="alert"` y `settings.system.storagePath.saveError` para reintentar o cancelar.
- Respaldo y recuperación no cambian. Claves nuevas ES/EN: `settings.system.storagePath.{hint,change,opening,unsupported,same,error,confirmTitle,confirmDescription,current,new,confirmAction,saved,saveError}`.

### `CA-04` — Fix «Editar en lote»

Archivos: `frontend/src/features/search/SearchView.tsx`, `frontend/src/features/search/components/BulkEditDialog.tsx`.

- `openBulkEdit` congela `bulkDocumentIds = [...selectedIds]`; `handleBulkApply` usa **solo** ese snapshot (con guarda de lista vacía) y ya no `selectedIds`, que `clearSelection()` vacía tras guardar.
- **Exclusividad:** `setBulkResult(null)` antes de cada envío y al error; `setBulkError(false)` al éxito; el diálogo además renderiza `error && !result` / `result && !error`.
- Tras un éxito, `Aplicar a seleccionados` queda deshabilitado (`applied`) hasta marcar/desmarcar un campo o cambiar un valor; `Cerrar` limpia resultado, error y snapshot. La mutación ya invalidaba las búsquedas activas: `/search` se refresca con los mismos filtros y el resumen de actualizados permanece visible.

## 4. TDD RED → GREEN

Se escribieron primero 4 suites nuevas que fallaron por funcionalidad ausente (no por defectos de prueba):

- RED: **4 suites fallidas · 27 fallidas | 5 aprobadas (32)** → `reports/implementation/IMP16/evidence/IMP16-T01-red.txt`.
- GREEN: **4 suites · 32/32** → `reports/implementation/IMP16/evidence/IMP16-T01-green.txt`.

| Suite | CA | Pruebas |
|---|---|---|
| `tests/frontend/imp16-t01-login-split.test.tsx` | `CA-01` | 8 (hero/fallback/`naturalWidth`, 2 columnas y 0 gradientes en CSS, tarjeta intacta, ES/EN) |
| `tests/frontend/imp16-t01-single-duplicates.test.tsx` | `CA-02` | 10 (consulta al cargar/editar/re-extraer, bloqueo, decisiones, RBAC, reemplazo y fallo, lote intacto, EN) |
| `tests/frontend/imp16-t01-storage-path.test.tsx` | `CA-03` | 8 (readOnly, picker, headless, misma carpeta, diálogo/foco/Escape, PATCH con cuota, error, EN) |
| `tests/frontend/imp16-t01-bulk-edit.test.tsx` | `CA-04` | 6 (snapshot, reenvío sin `[]`, exclusividad error/éxito, cierre limpio) |

### Pruebas existentes actualizadas (sin debilitar)

Solo se añadieron stubs de los hooks nuevos a mocks que reemplazaban por completo `shared/api/hooks` (o que ahora invocan `usePickFolder`); ninguna aserción previa se relajó ni se eliminó:

- `imp13-t02-cards`, `imp8-t01-editor-layout`: `useCheckDuplicates` (respuesta vacía) y `useConfirmBatch`.
- `imp2-t02-clean-viewer`, `imp6-t02-ui`, `imp5-t03-ui`: ídem.
- `imp13-t02-paseb`, `imp14-t02-designer`, `imp5-t03-ui`: `usePickFolder`.
- `t04-settings`: `usePickFolder` en el mock de hooks.

Resultado: la suite completa sube de **600** a **632** pruebas y queda **632/632**.

## 5. Verificación estática y de suite

| Comprobación | Resultado | Evidencia |
|---|---|---|
| `pnpm typecheck` (`tsc --noEmit`) | 0 errores | `IMP16-T01-static.txt` |
| `pnpm lint` (`eslint src`) | 0 errores | `IMP16-T01-static.txt` |
| `pnpm build` (`tsc` + `vite build`) | 0 errores (aviso preexistente de chunk > 500 kB) | `IMP16-T01-static.txt` |
| `pnpm test` | **79 suites / 632 pruebas, 0 fallos** | `IMP16-T01-suite.txt` |
| `tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** | salida en este turno |
| `temporary/` (`G-11`) | **intacto**: no se leyó, escribió ni borró | `git status` sin cambios ahí |
| Commit/push | Ninguno | — |

## 6. QA visual (impeccable · manual) y accesibilidad

Sonda real con Chromium headless sobre el build de producción servido con `vite preview` (puerto 4180, backend ausente; `/login` no lo requiere). Teardown: el servidor se canceló al reiniciar la sesión; **0 listeners** en 4180.

| Viewport | Tema | Columnas | Overflow X | Hero | Puntos | `naturalWidth` | `pageerror` |
|---|---|---|---|---|---|---|---|
| 1440×900 | Claro | 2 | 0 (`scrollWidth = clientWidth = 1440`) | imagen | 3 | 1152×864 | 0 |
| 1440×900 | Oscuro | 2 | 0 | imagen | 3 | 1152×864 | 0 |
| 360×800 | Claro | 1 | 0 (`360/360`) | imagen | 3 | 1152×864 | 0 |
| 360×800 | Oscuro | 1 | 0 | imagen | 3 | 1152×864 | 0 |
| 1440×900 | Claro, `login-hero.png` bloqueado | 2 | 0 | **fallback SVG** | 3 | — | 0 |

- Capturas: `IMP16-T01-login-{light,dark}-{1440,360}.png` y `IMP16-T01-login-fallback-en-1440.png`.
- Fallback real verificado: `data-hero-state="fallback"`, SVG presente, `<img>` ausente y **0 imágenes rotas** (`document.images` con `naturalWidth === 0` y `src`).
- Contraste medido (tokens vigentes): Claro `accent/bg` 5.67:1, `muted-fg/bg` 7.24:1, `fg/surface` 17.85:1, `warning/surface` 5.02:1; Oscuro `accent/bg` 8.74:1, `muted-fg/bg` 9.09:1, `fg/surface` 15.59:1, `warning/surface` 10.23:1. Todo ≥ 4.5:1 (AA).
- Teclado/foco: el diálogo de ruta queda con foco dentro al abrirse y Escape cancela sin guardar (aserción automatizada); el login conserva el orden de tabulación y los inputs nativos. Cero gradientes en el bloque nuevo.
- Observación de dirección (no bloqueo): el `login-hero.png` provisto es una ilustración clara; sobre el tema Oscuro se percibe como una «figura» luminosa delimitada por el borde del contenedor. No afecta contraste ni legibilidad. Si Lino prefiere integrarla más, la alternativa lista es mostrar el SVG Navy/Slate en Oscuro con una regla CSS acotada (sin tocar el contrato de fallback).

## 7. Incidencias (append-only, 7 campos)

| ID | Fecha | Severidad | Contexto | Causa | Solución | Verificación | Límites |
|---|---|---|---|---|---|---|---|
| `IMP16-T01-I01` | 2026-12-09 | Baja | `check-hygiene.py` marcó `reports/implementation/IMP16/IMP16-T01-task.md` (host path) | El texto del task packet incluía el endpoint `settings/system` precedido de una barra inicial, que la regla P4 interpreta como ruta POSIX | Corrección táctica de higiene: se reescribió como `PATCH settings/system` sin cambiar el requisito | `check-hygiene.py` = 0 | Solo higiene; no altera alcance ni criterios |
| `IMP16-T01-I02` | 2026-12-09 | Info | `frontend/public/login-hero.png` (616 KB) aparece como archivo **no versionado** en el árbol | Asset provisto fuera de esta sesión (no generado aquí); `vite build` lo copia a `dist/` | Se conserva y se usa como hero real con fallback SVG | Sonda real: imagen 1152×864 carga; fallback cubierto bloqueando la petición | Corresponde a Architect/CTO decidir si se versiona; no se eliminó ni modificó |
| `IMP16-T01-I03` | 2026-12-09 | Info | La sonda usó `vite preview` sin backend: `/api/v1/auth/me` responde 500 | Entorno de captura sin Uvicorn | `/login` se renderiza igualmente; se esperó al hero antes de capturar | 0 `pageerror`, 1 `console.error` esperado por la API ausente | No es defecto de producto; el Gate E2E real es de `IMP16-T02` |

## 8. Límites y handoff (sin autoaprobación)

- No se verificó el flujo real de backend (RBAC de `can_replace`, atomicidad de `replace_pairs`, validación de espacio/permisos al cambiar la ruta): queda para el Tester con Uvicorn real. Los contratos se consumen tal como están congelados; no se tocó `backend/` ni `tests/e2e/`.
- El Gate E2E Human-Like, la auditoría estática y el dictamen independiente corresponden a `IMP16-T02`; este reporte **no aprueba** `CA-01..CA-04`.
- `docs/sdd/tasks.md`, `STATE.md`, `docs/images/` y `temporary/` no se modificaron.

## 9. Evidencias

`reports/implementation/IMP16/evidence/`:

- `IMP16-T01-red.txt` — resumen del run RED (27 fallidas | 5 aprobadas).
- `IMP16-T01-green.txt` — 32/32 con nombres de prueba.
- `IMP16-T01-suite.txt` — suite completa 632/632.
- `IMP16-T01-static.txt` — `typecheck`, `lint`, `build`.
- `IMP16-T01-login-light-1440.png`, `IMP16-T01-login-dark-1440.png`, `IMP16-T01-login-light-360.png`, `IMP16-T01-login-dark-360.png`, `IMP16-T01-login-fallback-en-1440.png`.

---

## §Addendum Loop 1 — `M01` (tupla local) y `L01` (fallo silencioso) en `CA-02`

**Contexto:** Auditor/Tester Loop 1 (HEAD `9d17982`, producto `72cd552`). Defecto `M01`: el visor reenviaba `check-duplicates` solo con `{document_ids:[id]}`, así que editar `receipt_type/series/correlative` **sin guardar** no detectaba el duplicado y se podía confirmar. `L01`: si la consulta fallaba, el error era silencioso (comentario «un fallo conserva la última foto»).

**Alcance:** solo `frontend/` (+ `tests/frontend/` + este reporte). **No** se tocó `backend/`, contratos, `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/` ni `temporary/`. Sin commit ni push. Sin autoaprobación.

### 1. Cambios

| Archivo | Cambio |
|---|---|
| `frontend/src/shared/api/v1-planned-types.ts` | Nuevo `DuplicateCandidate { document_id; receipt_type: "boleta" \| "factura"; series; correlative }`; `DuplicateCheckRequest` pasa a `Frozen["DuplicateCheckRequest"] & { candidates?: DuplicateCandidate[] }` (**no** se editó `schema.ts`; el Developer lo regeneró en paralelo con el mismo campo) |
| `frontend/src/features/viewer/ReceiptEditor.tsx` | Cada consulta (carga, edición agrupada de tupla y tras `Re-extraer datos`) envía `{ document_ids:[documentId], candidates:[{ document_id, receipt_type, series, correlative }] }` con los valores **locales** del formulario vía `duplicateCandidateRef`; nuevo estado `duplicateCheckError`; aviso `role="alert"` con `Reintentar`; `Guardar` bloqueado (`aria-describedby`) mientras el estado es desconocido; `save()` aborta por defensa; el éxito limpia el aviso |
| `frontend/src/shared/i18n/dictionaries.ts` | ES/EN: `viewer.duplicates.checkError`, `viewer.duplicates.retry`, `viewer.duplicates.saveBlockedUnknown` |
| `frontend/src/styles.css` | `.viewer-duplicate-check-error` (borde `--color-destructive`, superficie y texto del tema, *wrap* del botón; sin gradientes) |
| `tests/frontend/imp16-t01-single-duplicates.test.tsx` | Prueba 1 y **prueba 4 endurecida** para exigir `candidates` con la tupla editada; +2 pruebas (11: duplicado detectado tras editar a una tupla confirmada con `Guardar` bloqueado; 12: error de consulta visible, `Guardar` bloqueado y `Reintentar`) |

**Nota de precisión:** el backend del `Loop 1` (paralelo) interpreta `candidates` y normaliza (recorta) la tupla; el frontend no altera lo que el usuario escribió, solo lo envía.

**Defensa añadida al detectar el contrato en paralelo:** la lectura de la respuesta usa `response?.items ?? []`, para que una respuesta vacía/malformada no se confunda con un fallo de red (un fallo real es un rechazo de la promesa y sí activa `L01`).

### 2. TDD RED → GREEN

- **RED** (pruebas nuevas/actualizadas antes del fix): **4 fallidas | 8 aprobadas (12)** → `IMP16-T01-loop1-red-frontend.txt`.
  - Falla 1 y 4: recibido `{document_ids:["doc-1"]}` sin `candidates` (`M01`).
  - Falla 11: no se detectaba el duplicado al editar la tupla local.
  - Falla 12: no existía aviso de error (`L01`).
- **GREEN** (suite focalizada): **12/12** → `IMP16-T01-loop1-green-frontend.txt`.

### 3. Suite y estáticos

| Comprobación | Resultado | Evidencia |
|---|---|---|
| `pnpm test` (79 suites) | **634/634** (antes 632; +2 nuevas) | `IMP16-T01-loop1-suite-frontend.txt` |
| `pnpm typecheck` | 0 | `IMP16-T01-loop1-static-frontend.txt` |
| `pnpm lint` | 0 | `IMP16-T01-loop1-static-frontend.txt` |
| `pnpm build` | 0 (aviso preexistente de *chunk* > 500 kB) | `IMP16-T01-loop1-static-frontend.txt` |
| `tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** | salida en este turno |
| `temporary/` (`G-11`) | **intacto**: no se leyó, escribió ni borró | `git status` sin cambios ahí |

### 4. Límites del Loop 1

- No se ejecutó el Gate E2E ni QA en vivo con Uvicorn: el flujo real de `candidates` extremo a extremo corresponde al Tester independiente (`IMP16-T02`). La prueba 11 usa el contrato del backend (la respuesta depende de `candidates`) pero contra hooks mockeados.
- `imp-t02-auth-ux` (test 14, ES/EN del footer) falló **una vez** por carga concurrente de otro subagente; pasó aislado (20/20) y en la repetición completa (634/634). Sin relación con `ReceiptEditor`.
- La consulta en vuelo no bloquea `Guardar` (solo el estado de error); bloquear también el *debounce* rompería pruebas legacy de validación por campo y excede el alcance autorizado de `L01`. Queda como observación para el Auditor.
- Este addendum **no aprueba** `CA-02`; el dictamen es del Auditor/Tester.

### 5. QA visual del aviso (sin gradientes, tokens vigentes)

- Estructura `flex` con `flex-wrap`, mensaje con `flex: 1 1 240px` y `Reintentar` (`button-secondary button-compact`) al lado o debajo en 320–360 px; sin desbordamiento horizontal.
- Contraste calculado con los tokens vigentes (texto del borde/mensaje sobre superficie): borde y texto `--color-destructive` sobre `--color-surface` → Claro `#DC2626/#FFFFFF` ≈ **4.83:1**, Oscuro `#F87171/#111C2E` ≈ **6.17:1**. El texto del mensaje usa `--color-surface-foreground` (17.85:1 Claro / 15.59:1 Oscuro). Todo ≥ 4.5:1 (AA).
- El aviso vive antes de las tarjetas del comprobante, con `role="alert"` (anuncio inmediato) y el bloqueo referenciado por `aria-describedby` desde `Guardar`.

### 6. Evidencias del Loop 1

`reports/implementation/IMP16/evidence/`:

- `IMP16-T01-loop1-red-frontend.txt` — RED 4 fallidas | 8 aprobadas (12).
- `IMP16-T01-loop1-green-frontend.txt` — 12/12 con nombres de prueba.
- `IMP16-T01-loop1-suite-frontend.txt` — suite completa 634/634.
- `IMP16-T01-loop1-static-frontend.txt` — `typecheck`, `lint`, `build`.
- `IMP16-T01-loop1-{red,green-focused,static-backend,contracts-hygiene-pre}.txt` — evidencia del Developer en paralelo (backend/contratos), conservada sin modificar.
