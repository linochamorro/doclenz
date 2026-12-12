# IMP18-T02 — Designer: pestañas intactas, modal 2 columnas y contador

- **Bloque:** `P-05-IMP18` · **Tarea:** `IMP18-T02` · **Riesgo:** 2
- **Base:** `c0f21e0` · **Fecha:** `2026-12-11` · **Rol:** Designer
- **Skill:** `.agents/skills/impeccable/` · **P4 = 0** · **Sin commit ni push**
- **G-11:** `temporary/` no fue leído, tocado ni borrado.

## 1. Modo y engine

- **Engine `impeccable`:** `0.1.5` **no disponible** (`scripts/impeccable.cmd engine-probe` → «Configura IMPECCABLE_BIN o instala el binario versionado»). Se aplicó el procedimiento manual de la skill.
- **Modos usados:** `polish` (densidad y jerarquía del modal), `audit` (foco, ARIA y reflow) y `harden` (estados normal/seleccionada/importando, 360, Claro/Oscuro).
- **Fuente visual respetada:** Dirección A · Mesa de trabajo Navy, superficies planas, tokens semánticos y cero gradientes. No se rediseñó nada.

## 2. Archivos modificados

| Archivo | Cambio |
|---|---|
| `frontend/src/styles.css` | `flex-shrink/min-height` de pestañas y zoom, centrado de botones, modal 760 px con grilla de 2 columnas y contador responsive. |
| `frontend/src/features/library/components/ImportFolderDialog.tsx` | `form.import-folder-form` + `.import-folder-layout` con 2 columnas (límites / selección-resumen-progreso) y acciones a ancho completo. |
| `frontend/src/features/library/LibraryView.tsx` | Contador junto a «Filtrar por tipo» con `aria-live="polite"`. |
| `frontend/src/shared/i18n/dictionaries.ts` | Claves ES/EN `library.counter.all`, `library.counter.one`, `library.counter.paged` y compatibilidad `settings.system.restore.success.cleaned`. |
| `frontend/src/features/settings/components/SystemTab.tsx` | Tolera `pre_restore_backup` nullable del contrato regenerado por `IMP18-T01` (ver §8, I01). |
| `tests/frontend/imp18-t02-designer.test.tsx` | 12 pruebas TDD nuevas (CA-01, CA-02, CA-04). |
| `tests/frontend/imp17-t02-layout.test.tsx` | Actualizado al nuevo ancho de 760 px sin eliminar aserciones; helper `ruleFor` con coincidencia al inicio de línea. |

`DocumentView.tsx` no necesitó cambios de JSX: su marcado ya exponía `.viewer-tabs`, `.viewer-zoom` y `.image-container`; el defecto era exclusivamente de CSS flexbox.

## 3. CA-01 — Pestañas y zoom intactos al hacer zoom

### Implementación
- `.viewer-tabs` y `.viewer-zoom`: `flex-shrink: 0; min-height: 2.5rem`.
- Botones de pestaña: `display: inline-flex; align-items: center; justify-content: center; line-height: 1.2;` y `min-height: 2.5rem`.
- `.image-container` recibe `flex: 1 1 auto; min-height: 0; overflow: auto` (y el panel OCR en escritorio); es el único panel que absorbe el crecimiento del zoom.
- `.page-selector` también conserva `flex-shrink: 0` para no aplastarse.
- Zoom 50–300 % y drag-to-pan se mantienen sin cambios.

### Evidencia medida a 300 %
| Viewport / tema | Pestañas | Barra zoom | stage flex / min-height / overflow | Desborde global |
|---|---|---|---|---|
| 1440×900 Claro | 42 px, visible | 40 px, visible | `1 1 auto` / `0px` / `auto` | 0 |
| 1440×900 Oscuro | 42 px, visible | 40 px, visible | `1 1 auto` / `0px` / `auto` | 0 |
| 1366×768 Claro | 42 px, visible | 40 px, visible | `1 1 auto` / `0px` / `auto` | 0 |
| 1366×768 Oscuro | 42 px, visible | 40 px, visible | `1 1 auto` / `0px` / `auto` | 0 |
| 360×800 Claro | 42 px, visible | 40 px, visible | `1 1 auto` / `0px` / `auto` | 0 |
| 360×800 Oscuro | 42 px, visible | 40 px, visible | `1 1 auto` / `0px` / `auto` | 0 |

En 1440/1366 el `scrollHeight` del stage (2257/2168 px) supera su `clientHeight` (638/568 px): el zoom hace scroll **solo** dentro de la imagen; las pestañas y el zoom permanecen visibles. La prueba determinista recorre 100 → 125 → 200 → 300 % verificando pestañas, zoom y contenedor en cada paso.

## 4. CA-02 — Modal «Importar carpeta» sin scroll vertical

### Implementación
- `.import-folder-dialog`: `width: min(760px, 94vw)`, `max-width: calc(100vw - 32px)`, `max-height: calc(100vh - 32px)`, padding compacto 16/18 px.
- `.import-folder-layout`: grilla de 2 columnas en `≥768 px` (`minmax(0, 1fr) minmax(0, 1.2fr)`) y 1 columna en móvil.
- Columna izquierda: «Límites del lote». Columna derecha: selector de carpeta, nota, recursivo, ruta manual, selección/resumen, progreso y errores/éxito.
- `.form-actions` queda fuera de la grilla, a ancho completo.
- Se conservan picker nativo, fallback `webkitdirectory`, estados idle/loading/success/error y el foco inicial en «Seleccionar carpeta».

### Evidencia medida
| Estado / viewport | Ancho | Alto | scrollHeight = clientHeight | Columnas | Todo visible |
|---|---|---|---|---|---|
| Seleccionada 1440×900 | 760 | 410 | 408 = 408 | 319 + 383 px | límites, selección y botones |
| Seleccionada 1366×768 | 760 | 410 | 408 = 408 | 319 + 383 px | límites, selección y botones |
| Seleccionada 360×800 | 328 | 561 | 559 = 559 | 1 (290 px) | límites, selección y botones |
| Importando 1440×900 | 760 | 527 | 525 = 525 | 319 + 383 px | límites, selección, «Importando…», barra y botones |
| Importando 1366×768 | 760 | 527 | 525 = 525 | 319 + 383 px | límites, selección, «Importando…», barra y botones |
| Importando 360×800 | 328 | 679 | 677 = 677 | 1 (290 px) | límites, selección, «Importando…», barra y botones |

`noVerticalScroll = true` en los 6 escenarios (Claro y Oscuro). `docOverflow = 0` en todos.

## 5. CA-04 — Contador de comprobantes en Biblioteca

- Junto a «Filtrar por tipo»: `Mostrando {total} comprobantes` cuando todo cabe, `Mostrando {shown} de {total}` cuando hay paginación y `Mostrando 1 comprobante` en singular. EN: `Showing …`.
- `aria-live="polite"` + `aria-atomic="true"` en el nodo del contador.
- Se recalcula desde `total` y `documents.length` de la consulta, por lo que reacciona al filtro, a «Comprobantes por vista», al borrado y al refresco.
- En 360 envuelve en la barra sin desborde (`docOverflow = 0`, toolbar de 134 px).

| Viewport / tema | Texto medido | aria-live | Desborde global |
|---|---|---|---|
| 1440×900 Claro/Oscuro | `Mostrando 10 de 11` | `polite` | 0 |
| 1366×768 Claro/Oscuro | `Mostrando 10 de 11` | `polite` | 0 |
| 360×800 Claro/Oscuro | `Mostrando 10 de 11` | `polite` | 0 |

Los tres estados (`todos caben`, `1 comprobante`, `paginado`) y las variantes EN están cubiertos por pruebas deterministas.

## 6. TDD RED → GREEN

- **RED:** `12 tests | 9 failed | 3 passed`. Fallaron CA-01 CSS, CA-02 ancho/grilla/estructura y CA-04 contador en sus tres estados. Evidencia: `IMP18-T02-red.txt`.
- **GREEN focalizado:** `2 files | 18 tests passed` (12 nuevas + 6 heredadas de `imp17-t02-layout`). Evidencia: `IMP18-T02-green.txt`.
- **Suite completa:** `84 files | 682 tests passed` (base 670 + 12 nuevas). Evidencia: `IMP18-T02-suite.txt`.
- No se debilitó ninguna aserción: se actualizó el ancho esperado del modal heredado a 760 px y se mantuvieron las comprobaciones de sticky, zoom y picker.

## 7. Verificación estática

| Comando | Resultado |
|---|---|
| `pnpm typecheck` (`tsc --noEmit`) | 0 errores |
| `pnpm lint` (`eslint src`) | 0 errores |
| `pnpm build` (`tsc --noEmit && vite build`) | OK; solo el warning preexistente de chunk > 500 kB |
| `pnpm test` | 682/682 |

Evidencia: `IMP18-T02-quality.txt`.

## 8. Incidencias y handoff

### I01 — Contrato nullable de `pre_restore_backup` (resuelto)
1. **Defecto:** `tsc` falló en `SystemTab.tsx` porque `IMP18-T01` regeneró `RestoreResponse.pre_restore_backup` como `string | null`.
2. **Causa comprobada:** el contrato nuevo permite `null` cuando el respaldo preventivo ya se limpió; la UI interpolaba el valor como `string`.
3. **Solución:** rama de render con `settings.system.restore.success` (con respaldo) y `settings.system.restore.success.cleaned` (sin respaldo), ambas ES/EN.
4. **Verificación:** `pnpm typecheck` 0 y suite 682/682.
5. **Regresión:** ninguna; el caso con nombre de respaldo conserva el texto anterior.
6. **Límites:** no se modificó `backend/` ni los contratos; solo se adaptó la UI al contrato ya regenerado por T01.
7. **Estado:** cerrada.

### Handoff a `IMP18-T03`
- El escenario E2E heredado `S93` de `tests/e2e/battery.py` aún mide el ancho del modal en `660..690 px`. Con el nuevo contrato de 760 px ese rango debe actualizarse a ~760 px; **no se tocó `tests/e2e/` por prohibición expresa de esta tarea**.
- El contador nuevo no modifica contratos de API ni el payload de exportación.
- Higiene global: `check-hygiene.py` → **0 findings (P4 = 0)**. Evidencia: `IMP18-T02-hygiene.txt`.

## 9. Evidencias

- 24 capturas `IMP18-T02-*.png`: visor a 300 %, modal seleccionado y modal «Importando…» + contador, en Claro/Oscuro y 1440×900, 1366×768 y 360×800.
- `IMP18-T02-measurements.json`: mediciones deterministas de visor, modal y contador.
- `IMP18-T02-red.txt`, `IMP18-T02-green.txt`, `IMP18-T02-suite.txt`, `IMP18-T02-quality.txt`, `IMP18-T02-hygiene.txt`.
- Servidores reales con SQLite aislada en `tests/.tmp`; teardown: **0 listeners** en 8000/5173 y workdir eliminado.
- `temporary/` intacto; `IMP`/`IMP2` y `docs/images/` sin tocar; **0 push** y sin commit.

**No me autoapruebo.** La verificación independiente de CA-01, CA-02 y CA-04 queda para Tester/Auditor.
