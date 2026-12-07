# IMP13-T02 — Designer · Pases A y B (cards, LLM fuera, export único, «← Atrás» y Respaldo/Recuperación)

- **Bloque:** `P-05-IMP13` · **Tarea:** `IMP13-T02` (Pases A y B) · **Rol:** `designer` · **Fecha:** `2026-12-06`
- **Base Git:** `f780c9c` (sin commit ni push)
- **Alcance ejecutado:** Pase A `CA-01`, `CA-02`, `CA-04` y `CA-05`; Pase B `CA-03` (UI) con TDD RED → GREEN en `tests/frontend/`.
- **Fuera de alcance (intacto):** `backend/`, contratos OpenAPI/`schema.ts`, `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `temporary/`, dependencias, commit/push.
- **Estado:** `DONE` (Pase A + Pase B). La UI de Respaldo/Recuperación consume los contratos reales de `IMP13-T01`.
- **P4 = 0** en archivos propios · `temporary/` intacto (`G-11`) · 0 `git push` (`G-12`).
- **Nota de alcance:** este reporte no se autoaprueba; el dictamen corresponde a Tester/Auditor en `IMP13-T03`.

## 1. Skill `impeccable`: modo y engine

| Campo | Valor |
|---|---|
| Modos aplicados | `audit` → `harden` → `polish` sobre `ReceiptEditor.tsx`, `styles.css` y cabeceras de las vistas internas |
| `engine-probe` | **no disponible** — `.agents/skills/impeccable/scripts/impeccable.cmd engine-probe` devuelve `engine 0.1.5 no disponible` (exit 1); no se instaló ni descargó nada |
| Procedimiento | Manual: inventario de tokens, cálculo WCAG reproducible, sonda Playwright de overflow/consola y capturas Claro/Oscuro |
| Cobertura no ejecutada | Detector automático (engine ausente); `critique` pertenece al Auditor |
| Límite de autoridad | La autoauditoría no aprueba la tarea |

Se conserva la dirección visual aprobada: Navy, `Lexend`/`Source Sans 3`, superficies planas, **cero gradientes**, mismos layout y navegación. No hubo rediseño material: los cards y el botón «Atrás» refuerzan la jerarquía existente.

## 2. CA-01 — Cards del Visor (`ReceiptEditor.tsx` + `styles.css`)

### 2.1 Estructura

Cada sección es ahora un `<section className="receipt-card">` con:

- `receipt-card-header`: cabecera con `h3` propio, `id` y `aria-labelledby`.
- `receipt-card-body`: cuerpo con padding consistente.
- Cards: `receipt-card-header` (Cabecera), `receipt-card-issuer` (Emisor), `receipt-card-customer` (Cliente), `receipt-card-amounts` (Montos) y `receipt-card-items` (Ítems). Total medido: **5 cards**.

Cada par etiqueta + valor/campo es una celda `field receipt-cell`:

- fondo `--color-tint`, borde `1px solid var(--color-border)`, radio `--radius` y padding `10px 12px`;
- etiqueta en mayúsculas de 12 px con `--color-muted-foreground`;
- valor de lectura en `.readonly-value` con `overflow-wrap: anywhere`; direcciones conservan `readonly-value-multiline`;
- edición conserva `input`/`select`/`textarea`, `htmlFor` por campo, `aria-invalid`, `aria-describedby`, `textarea rows={2}` y los layouts `field-full`/`field-two-thirds`.
- Total de celdas medidas en la sonda: **20**.

La tarjeta de Ítems mantiene la tabla completa, la descripción multilínea y «Añadir ítem»; el scroll horizontal vive dentro de `.table-scroll`, sin desbordar la página.

### 2.2 A11y y temas

- Encabezados `h3` reales; cada card es una región nombrada por su `aria-labelledby`.
- Etiquetas asociadas a sus campos en edición y valores con `aria-readonly` en lectura.
- Contraste WCAG 2.1 calculado (ver `evidence/IMP13-T02-contrast.txt`): mínimo **6.92:1** en Claro y **7.63:1** en Oscuro para etiquetas; valores 16.30:1 / 14.35:1; cabeceras 15.05:1 / 13.36:1.
- Tokens existentes de `P-05-IMP12` reutilizados; no se introdujeron colores nuevos.

### 2.3 Viewports y overflow

Sonda real Playwright + Vite + API mockeada (`evidence/IMP13-T02-ui-probe.py` y `.txt`):

| Captura | Overflow horizontal | Cards | Celdas |
|---|---|---|---|
| Claro 1440×900 | 0 | 5 | 20 |
| Claro 1440×900 edición | 0 | 5 | 20 |
| Claro 360×800 | 0 | 5 | 20 |
| Oscuro 1440×900 | 0 | 5 | 20 |
| Oscuro 1440×900 edición | 0 | 5 | 20 |
| Oscuro 360×800 | 0 | 5 | 20 |

`pageerrors = 0`, `console.errors = 0`. Capturas: `IMP13-T02-viewer-{light,dark}-{1440,360}[-edit][-bottom].png`.

## 3. CA-02 — Retirar «Proveedor LLM»

- Eliminada la sección visual `settings-llm-heading`, el estado calculado y el helper `llmStatusKey` con `LLM_PROVIDER_KEYS` en `SystemTab.tsx`.
- Eliminadas 8 claves i18n sin consumidor por idioma: título, estado, «Desactivado (modo local)», tres proveedores, proveedor desconocido y nota de solo lectura.
- El backend y los adaptadores permanecen intactos y apagados bajo `G-5`.
- Pruebas: `t04-settings` y `imp5-t03-ui` ahora afirman la **ausencia** del panel y de las claves, conservando «Respaldo» como sección visible.

## 4. CA-04 — Export único en Búsqueda

- Retirado `search-selection-export` de la barra de selección.
- Queda **un único** botón `Exportar a Excel` (`data-testid="search-export"`) junto al encabezado `Resultados`, en el estado inicial y con resultados.
- Con 0 seleccionados: `disabled`, `title` y aviso visible `Selecciona al menos un comprobante para exportar` (`data-testid="search-export-hint"`).
- Con ≥ 1 seleccionado: se habilita y envía solo `document_ids` de los resultados seleccionados **con comprobante confirmado**; se retiró el export global por filtros de esta vista.
- Pruebas nuevas (`imp13-t02-export-unico`): 0 seleccionados, ≥ 1 con exclusión de resultados sin ficha, selección parcial y paridad i18n. Actualizadas `imp6-t02-ui` y `imp12-t02-paseb-export` sin debilitar el contrato del payload.

## 5. CA-05 — «← Atrás» universal y preservación de Búsqueda

### 5.1 Componente reutilizable

`frontend/src/shared/ui/BackButton.tsx`:

- `navigate(-1)` si el router tiene historial (`location.key !== "default"` o `history.state.idx > 0`); si se abrió directo, usa `fallback`.
- `onBack` permite interceptar el clic (visor → «Cambios sin guardar»).
- Presente en las cabeceras de `/documents/:id`, `/import-review`, `/unreadable-review`, `/search`, `/library`, `/evals`, `/settings` y `/team`, con fallback `/library` (`/library` cae a `/home`).
- En el visor, la cabecera muestra «← Atrás» y respeta el regreso contextual al lote; el pie conserva «← Volver a Biblioteca» / «← Volver a Revisión de lote» para el destino explícito.

### 5.2 Persistencia de Búsqueda

`frontend/src/features/search/searchState.ts` (clave `doclenz.searchState.v1`) persiste `query`, `filters`, `submitted` y `page`:

- se guarda al ejecutar una búsqueda y al cambiar de página;
- al abrir una cita/resultado desde Búsqueda se marca `restoreOnReturn: true` con la página activa (`CitationLink`/`ResultCard`/`SelectionQueue`);
- al volver, `SearchView` rehidrata el estado, dispara la consulta con la misma página y **limpia el marcador**; entrar desde el sidebar no resucita búsquedas viejas;
- los filtros y el texto se restauran en los campos; la caché de React Query reutiliza los resultados cuando aplica.
- `/import-review` queda intacto: su lote sigue en `sessionStorage` y «← Atrás» vuelve al lote.

### 5.3 Pruebas

- `imp13-t02-back` (5): historial real, fallback directo, interceptación `onBack`, EN y `hasBackHistory`.
- `imp13-t02-search-restore` (4): persistencia, marcado al abrir, restauración exacta y no-resurrección desde sidebar.
- Actualizados `imp6-t02-ui`, `imp7-t02-ui`, `imp12-t02-pase-a` y `imp12-t02-contrast` para el nuevo botón sin perder coberturas de diálogo, lote y traducciones.

## 6. TDD y verificación

### RED (real, antes de implementar)

- `imp13-t02-cards`: 4/4 failed (`receipt-card-*` y `receipt-cell` inexistentes).
- `imp13-t02-back`: suite failed (`BackButton` no existía).
- `imp13-t02-export-unico`: 4/4 failed (`search-export` y aviso inexistentes; barra duplicaba el export).
- `imp13-t02-search-restore`: suite failed (`searchState` no existía).

Detalle en `evidence/IMP13-T02-designer-red.txt`.

### GREEN

- Nuevas: cards 4/4, export 4/4, back 5/5, restore 4/4.
- Actualizadas: `imp6-t02-ui` 27/27, `imp7-t02-ui` 14/14, `imp12-t02-pase-a` 10/10, `imp12-t02-paseb-export` 3/3, `imp5-t03-ui` 20/20, `t04-settings` 8/8, `imp12-t02-contrast` 10/10.
- Suite frontend completa: **70/70 archivos, 558/558 pruebas** (línea base IMP12: 539; +18 de este bloque y 1 de una sesión paralela).
- Evidencias: `IMP13-T02-designer-green-focused.txt`, `IMP13-T02-designer-green-suite.txt`.

### Estáticos

- `pnpm typecheck` → 0.
- `pnpm lint` → 0.
- `pnpm build` → 0 (aviso de chunk > 500 kB preexistente).
- Evidencia: `IMP13-T02-designer-static.txt`.
- Contrato de UI actualizado en `docs/architecture/04-api-and-component-contract.md` §16.

### Higiene

`check-hygiene.py` acotado a los **79 archivos propiedad del Designer** (código, pruebas, `docs/architecture/04-api-and-component-contract.md`, este reporte y evidencias): **0 hallazgos (P4 = 0)**. El barrido global puede mostrar hallazgos intermitentes en volcados `*-raw.txt`/`*-baseline.txt` que generan otras sesiones en paralelo; no pertenecen a este alcance y se reportan para su normalización antes del cierre. Detalle: `IMP13-T02-designer-hygiene.txt`.

## 7. Incidencias

No se detectaron defectos funcionales nuevos. Observaciones no bloqueantes:

1. **Tabla de Ítems en 360 px:** mantiene scroll horizontal interno (comportamiento previo de `.table-scroll`); la página no desborda. Sin cambio en esta tarea.
2. **Restauración de Búsqueda:** las citas son enlaces `<a>` que recargan la página; por eso la restauración depende de `sessionStorage` y de `navigate(-1)`/historial del navegador. Cubierto por pruebas y por el fallback a `/library`.
3. **Fecha en `input[type=date]`:** el navegador headless muestra formato local (`mm/dd/yyyy`) según su locale; no afecta el valor persistido.

## 8. Residuales del Pase A

- **CA-03 UI Respaldo/Recuperación** en `SystemTab.tsx`: ubicación `<ruta de almacenamiento>/.backups/`, botón «Crear respaldo», lista real con fecha/tamaño, «Descargar», sección «Recuperación» solo `admin`, selección `.zip` o respaldo local, confirmación con respaldo preventivo y estados de progreso/éxito/error. Depende de `IMP13-T01` y contratos regenerados.
- TDD de CA-03 UI (lista, descarga, confirmación, éxito/error, RBAC) y verificación final de estáticos/higiene.
- Ajustes E2E de `CA-01..CA-07` corresponden a `IMP13-T03` (no se tocó `tests/e2e/`).
- Higiene del alcance Designer verificada en 0; los volcados `*-raw`/`*-baseline` de sesiones paralelas deben normalizarse antes del cierre global.

## 9. Pase B — `CA-03` UI Respaldo y Recuperación

### 9.1 Respaldo

- `SystemTab.tsx` muestra la ubicación derivada de `settings.storage_path` (`<storage_path>/.backups/`) sin exponer otras rutas del host.
- Lista real con `useBackups` (`GET <API>/settings/backups`): nombre, fecha local (`formatUploadedAt`), tamaño legible (`formatFileSize`, separador decimal por idioma) y `Descargar` por fila.
- `useDownloadBackup` descarga `GET <API>/settings/backups/{filename}/download` con `requestBlob`, respeta el `Content-Disposition` y usa `saveBlobAs`; estado `Descargando…`, `aria-busy`, éxito con nombre y error traducido.
- `Crear respaldo` conserva la confirmación existente; al terminar ejecuta `refetch` y `useBackup` invalida la lista, cuota y configuración.
- Estados de lista: carga, error y vacío explícitos.

### 9.2 Recuperación (solo `admin`)

- Sección `data-testid="settings-restore-section"` visible solo con `canManageSystem(user)`.
- Origen mediante `fieldset`/`legend`: respaldo local (lista) o archivo `.zip`; muestra el elegido con nombre y tamaño.
- Confirmación obligatoria en `role="dialog"` con focus trap y aviso de respaldo preventivo; el botón `Restaurar` queda deshabilitado sin elección.
- `useRestoreBackup` envía `multipart/form-data` con `backup_name` o `file` a `POST <API>/settings/restore`; invalida documentos, resumen, búsquedas, cuota, configuración y respaldos. La vista hace `refetch` de la lista al terminar.
- Éxito muestra `restored_documents`, `restored_receipts` y `pre_restore_backup`, más el aviso de que los datos cambiaron. Error con clave estable por estado: 401, 403, 409, 422 (y 404) mediante `restoreErrorKey`.

### 9.3 API y tipos

- `endpoints.backups`, `endpoints.downloadBackup(filename)` y `endpoints.restore`.
- `keys.backups`; hooks `useBackups`, `useDownloadBackup`, `useRestoreBackup`.
- Tipos `BackupArtifact`, `BackupListResponse` y `RestoreResponse` reexportados desde el OpenAPI regenerado.

### 9.4 TDD Pase B

- **RED real** (implementación apartada con `git stash`):
  - `imp13-t02-paseb.test.tsx`: **9/10 failed** (sin lista, sin descarga, sin `formatFileSize`, sin Recuperación ni `restoreErrorKey`).
  - `imp13-t02-paseb-api.test.ts`: **4/4 failed** (`useBackups`/`useDownloadBackup`/`useRestoreBackup` inexistentes).
- **GREEN:** `imp13-t02-paseb` **10/10**, `imp13-t02-paseb-api` **4/4**.
- Mocks legacy actualizados sin debilitar: `t04-settings` 8/8, `f05-t01-a11y` 4/4, `imp5-t02-auth-quota` 10/10, `imp5-t03-ui` 20/20 e `imp5-t03-pagination-backup` 4/4.
- Suite frontend final: **72/72 archivos, 572/572 pruebas**.

### 9.5 Estáticos y capturas

- `pnpm typecheck` 0, `pnpm lint` 0, `pnpm build` 0 (aviso de chunk > 500 kB preexistente).
- Capturas nuevas Claro/Oscuro 1440×900 y 360×800: `IMP13-T02-settings-backup-*` y `IMP13-T02-settings-restore-*` (3 filas, Recuperación visible, **0 overflow**, 0 `pageerror`, 0 `console.error`).
- Captura dañada regenerada: `IMP13-T02-viewer-dark-1440-edit.png` con firma PNG válida (`89 50 4E 47`), 0 overflow.
- Evidencias: `IMP13-T02-paseb-ui-probe.py/.txt`, `IMP13-T02-designer-paseb-red.txt`, `IMP13-T02-designer-paseb-green-focused.txt`, `IMP13-T02-designer-paseb-green-suite.txt`, `IMP13-T02-designer-paseb-static.txt`, `IMP13-T02-designer-paseb-captures.txt`, `IMP13-T02-designer-paseb-hygiene.txt`.

### 9.6 A11y, i18n y temas

- Labels asociadas (`settings-restore-backup`, `settings-restore-file`), `fieldset`/`legend`, foco atrapado en ambos diálogos, `role="status"`/`role="alert"`, `aria-label` por descarga y `aria-busy` durante operaciones.
- Claves ES/EN completas con paridad tipada; sin cadenas hardcodeadas.
- 0 overflow en 1440×900 y 360×800 en Claro y Oscuro; sin gradientes.

### 9.7 Residuales del Pase B

- Gate E2E Human-Like de `CA-01..CA-07` en `IMP13-T03` (no se tocó `tests/e2e/`).
- La restauración real modifica datos: la validación en vivo de zip-slip/zip-bomb y RBAC pertenece al Tester/Auditor de `IMP13-T03`.
- Higiene: `check-hygiene.py` global **0 findings (P4 = 0)**; barrido acotado de 94 archivos del Designer también en 0.

## Addendum Loop 1 (`2026-12-06`) — Gate E2E S80: H-01 y H-02

### Incidencia 1 — H-01: recarga completa al abrir una cita

- **Identificación:** `INC-L1-H01` · `2026-12-06` · `IMP13-T02` · Loop 1 · alcance `CitationLink.tsx` y `DocumentView.tsx`.
- **Problema:** `CitationLink` usaba un `<a href>` plano; al abrir una cita el navegador recargaba la app, `history.state.idx` quedaba en 0 y «← Atrás» caía a `/library` en vez de volver a `/search`, dejando `restoreOnReturn: true` sin consumir.
- **Causa:** navegación documental completa en lugar de SPA; el fallback del visor solo conocía Biblioteca/lote.
- **Solución:** `CitationLink` usa `Link` de React Router cuando hay contexto de router (mantiene el `href` real y el fallback `<a>` en pruebas aisladas); `onOpen` se ejecuta solo en clic primario sin modificadores, respetando ctrl/meta/shift/alt. En `DocumentView`, si `loadSearchRestore()` está activo y no se viene del lote, el fallback de «← Atrás» es `/search`; `?from=import-review` sigue mandando y el pie conserva `/library` o `/import-review`.
- **Verificación:** `imp13-t02-loop1` 2/2 (SPA + modificadores), `imp12-t02-pase-a` 12/12 (fallback `/search` y prioridad del lote), suite completa 73/73 archivos y 577/577 pruebas.
- **Pendientes:** reejecutar `S80` en el Gate E2E de `IMP13-T03` para confirmar la vuelta a Búsqueda con filtros/página y la navegación real del historial.
- **Aprendizaje candidato:** toda cita o enlace interno que marque estado de restauración debe usar `Link` y reservar el `<a>` plano solo para contextos sin router.

### Incidencia 2 — H-02: fallback de Biblioteca a una ruta inexistente

- **Identificación:** `INC-L1-H02` · `2026-12-06` · `IMP13-T02` · Loop 1 · alcance `LibraryView.tsx` y revisión de `BackButton`.
- **Problema:** `/library` usaba `fallback="/home"`; la ruta real de Inicio es `/`, por lo que un acceso directo + «← Atrás» terminaba en `NotFound`.
- **Causa:** el fallback se escribió como nombre lógico de vista y no como ruta del router.
- **Solución:** `fallback="/"` en Biblioteca. Revisados los demás `BackButton`: `/library`, `/`, `/search`, `/import-review` y los fallbacks contextuales del visor; todos existen en `App.tsx`.
- **Verificación:** `imp12-t02-paseb-export` 4/4 (nuevo caso de fallback a Inicio); suite completa 577/577; `check-hygiene.py` 0.
- **Pendientes:** ninguno propio; el Gate E2E de `IMP13-T03` debe cubrir el acceso directo a `/library`.
- **Aprendizaje candidato:** validar los `fallback` contra la tabla de rutas real en la misma prueba que cubre el botón.

### Verificación del Loop 1

- RED real: `imp13-t02-loop1` 2/2 failed, `imp12-t02-pase-a` 1/12 failed y `imp12-t02-paseb-export` 1/4 failed.
- GREEN: 2/2, 12/12 y 4/4; suite **73/73 archivos, 577/577 pruebas**.
- `pnpm typecheck` 0, `pnpm lint` 0, `pnpm build` 0 (aviso de chunk preexistente).
- `check-hygiene.py`: **0 findings (P4 = 0)**.
- Evidencias: `IMP13-T02-loop1-{red,green,suite,static,hygiene}.txt`.
- Sin servidores levantados; sin commit/push; `backend/`, contratos, `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/` y `temporary/` intactos.

