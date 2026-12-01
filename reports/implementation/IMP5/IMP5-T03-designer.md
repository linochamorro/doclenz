# IMP5-T03 — Fase 2 Designer · Equipo, Settings, Evals/i18n, móvil, Perfiles y diferidos

- **Bloque:** `P-05-IMP5` · **Tarea:** `IMP5-T03` · **Riesgo:** 2
- **Rol:** Designer (fase 2) · **Fecha:** `2026-12-01` · **P4 = 0** · 100 % datos sintéticos
- **Base:** HEAD `0f921cd` (fase 1 Developer ya commiteada) · **Cierre:** commit local en `main` (sin push, `G-6`)
- **Alcance cerrado:** `M04`, `B03`, `M03`, `B05`, `M12`, `M13`, `M05`, `B07`, `B08` (parcial), `D03`, `D06`, `U03`.

---

## 1. Resultado

| ID | Entregable | Estado |
|---|---|---|
| `M04` | Equipo cuenta solo activos en «X de 4», bloquea alta con 4 activas y lista las inactivas aparte con «Reactivar» | **CORREGIDO** |
| `M04` | Contraseña nueva ≥ 12 con mensaje específico (`team.password.short`) y ayuda visible | **CORREGIDO** |
| `B03` | `thead` con una sola «Acciones» y columna «Activo» con título; sin cabecera duplicada | **CORREGIDO** |
| `M03` | Respaldo usa `backup_id`, `sha256` e `integrity_verified` del contrato generado; sin `undefined` | **CORREGIDO** |
| `B05` | Estado `disabled` del proveedor LLM traducido ES/EN (más `gemini`/`openai`/`deepseek`) | **CORREGIDO** |
| `M12` | Error de métricas ≠ «sin métricas»; feedback visible al ejecutar (éxito/error) | **CORREGIDO** |
| `M13` | Estados de corrida, tipo de comprobante y citas localizados ES/EN sin mezcla | **CORREGIDO** |
| `M05` | `390×844` y `320×640` con `scrollWidth == clientWidth` en Inicio, Visor, Equipo, Configuración, Evals y Login | **CORREGIDO** (medido) |
| `B07` | `ProfilesView` retirado, selector legacy «Perfil» eliminado, `/profiles` → `/library` | **CORREGIDO** |
| `B08` | Hamburguesa oculta en `/login`; `LoginRoute` respeta `isLoading` | **CORREGIDO** |
| `B08` | `aria-label` de paginación de Biblioteca | **PENDIENTE fuera de propiedad** (§7.1) |
| `D03` | Ítem sin descripción bloquea el guardado; nunca se envía «-» | **CORREGIDO** |
| `D06` | `frontend/public/favicon.svg` + `<link rel="icon">` en `index.html` | **CORREGIDO** |
| `U03` | Pregunta vacía bloqueada con aviso claro | **CORREGIDO** |

Dirección visual intacta: **A · Mesa de trabajo Navy**, 0 gradientes, temas claro/oscuro y ES/EN con paridad de claves.

---

## 2. Archivos

**Producto (propiedad Designer):**

- `frontend/src/features/team/TeamView.tsx`
- `frontend/src/features/settings/components/SystemTab.tsx`
- `frontend/src/features/evals/EvalsView.tsx`
- `frontend/src/features/search/components/SearchFilters.tsx`
- `frontend/src/features/query/QueryPanel.tsx`
- `frontend/src/features/viewer/ReceiptEditor.tsx`
- `frontend/src/App.tsx`
- `frontend/src/styles.css`
- `frontend/src/shared/i18n/dictionaries.ts`
- `frontend/public/favicon.svg` (nuevo)
- `frontend/index.html`

**Imports/limpieza exigidos por `B07`/`B08` (mínimos, sin tocar lógica de fase 1):**

- `frontend/src/features/search/SearchView.tsx` (deja de pedir `useProfiles` y de pasar `profiles` a `SearchFilters`)
- `frontend/src/features/shell/Topbar.tsx` (prop `showMenuButton` para no renderizar la hamburguesa sin sidebar)
- `frontend/src/features/profiles/ProfilesView.tsx` (**eliminado**)

**Pruebas:**

- `tests/frontend/imp5-t03-ui.test.tsx` (nuevo, 19 pruebas)
- `tests/frontend/t04-settings.test.tsx` (contrato real de respaldo)
- `tests/frontend/t03-search.test.tsx` (el tipo de comprobante sustituye al selector de perfil)
- `tests/frontend/t03-profiles.test.tsx` (reescrito: guardia de retirada de Perfiles)
- `tests/frontend/f05-t01-a11y.test.tsx` (retirado el caso del diálogo de Perfiles, ya inexistente)
- `tests/frontend/imp-t02-auth-ux.test.tsx` (`findByRole` porque `LoginRoute` espera `isLoading`)

**Documentación:** `docs/architecture/04-api-and-component-contract.md` (§5.2 corregido y §7 nuevo).

**Sin tocar:** `LibraryView.tsx`, `ImportReviewView.tsx`, `ImportFolderDialog.tsx`, `importFolder.ts`, `receiptModel.ts`, `adapters.ts`, `v1-planned-types.ts`, `backend/`, `tests/e2e/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `IMP`/`IMP2`, `temporary/`.

---

## 3. Decisiones de implementación

### 3.1 Equipo (`M04`/`B03`)

- `activeMembers`/`inactiveMembers` derivados de `is_active`; el contador y `canAddTeamMember(user, activeMembers.length)` usan **solo activos**. El total de inactivas se anuncia como texto secundario (`Inactivas: n`) dentro de `aria-live="polite"`.
- Las inactivas se muestran en `<section aria-labelledby>` con checkbox «Reactivar» (PATCH `is_active: true`) y borrado bajo la misma protección del único admin activo.
- Validación local `password.length < 12` antes del `mutateAsync` → `team.password.short`; el backend ya impone `NewPassword(min_length=12)`.
- Tabla activa con `aria-label="Cuentas activas"` y cabecera única: Nombre visible · Correo · Rol · Activo · Acciones.

### 3.2 Settings (`M03`/`B05`)

- `BackupArtifact = components["schemas"]["BackupResponse"]` (OpenAPI generado): se muestran `backup_id`, integridad («Sí/No») y prefijo `sha256`; se eliminó la dependencia de `job_id/status` que producía `undefined`.
- `llmStatusKey()` decide la etiqueta: `disabled` literal, `llm_enabled=false` o `null` → «Desactivado (modo local)»; proveedores conocidos → nombre traducido; proveedor desconocido → mensaje propio. Nunca se pinta el literal interno.

### 3.3 Evals/i18n (`M12`/`M13`)

- `detailQuery.isError` → `role="alert"` «No se pudieron cargar las métricas.», distinto de «Esta corrida aún no tiene métricas.».
- La ejecución tiene `runFeedback`: `role="status"` al completar y `role="alert"` al fallar; el botón mantiene su estado de carga.
- `statusLabel()` traduce `completed|running|pending|queued|failed|cancelled` y cae al código crudo solo si es desconocido.
- `ReceiptEditor` en lectura muestra `Boleta`/`Factura` traducido; `CitationLink` sigue construyendo `[título, pág./p., frag./chunk]` desde diccionarios.

### 3.4 Móvil (`M05`)

Diagnóstico real (Playwright, Chromium 153, `390×844`, API sintética): Inicio desbordaba **+124 px** (`documentElement.scrollWidth 514`) por `.home-layout` sin `minmax(0, 1fr)` y por `.home-cards` con `minmax(180px, 1fr)`; el Visor desbordaba **+185 px** (`scrollWidth 575`) porque, aun con `.table-scroll { overflow-x: auto }`, Chromium propagaba el overflow de la tabla de ítems al documento raíz.

Correcciones aplicadas:

- `.view`, `.panel`, `.viewer-grid`, `.library-grid`, `.evals-layout` y `.viewer-grid > *` con `min-width: 0`.
- `.home-layout { grid-template-columns: minmax(0, 1fr) }` y `.home-layout > * { min-width: 0 }`.
- `.home-cards` y `.home-quick-links` con `minmax(min(160px, 100%), 1fr)` (2 columnas a 390 px, 1 a 320 px, sin desbordar).
- `.table-scroll { position: relative; min-width: 0; max-width: 100% }`: conserva el scroll interno de tablas largas y elimina la fuga al `html` (verificado: `wrap.scrollWidth 551 > clientWidth 314` con `documentElement.scrollWidth == 390`).
- `overflow-wrap: anywhere` en `.view-header h1`, `.chunk` y `.ocr-text` para títulos/OCR sin espacios.

Resultado medido (`IMP5-T03-designer-overflow.json`): **0 overflow** y `scrollX = 0` en Inicio, Visor, Equipo, Configuración, Evals y Login para `390×844`, `320×640` y `1440×900`; las tablas mantienen `internalScroll: true` cuando exceden el ancho (Visor 390: 314 → 551).

### 3.5 Perfiles y limpieza (`B07`/`B08`)

- `ProfilesView.tsx` eliminado; `SearchFilters` perdió `profiles`, `profile_id` y el `<select>` «Perfil»; `SearchView` envía el tipo como `profile_id` y ya no consulta `useProfiles`.
- `/profiles` redirige a `/library` (se conserva la guardia de ruta) y el menú no ofrece Perfiles.
- `Topbar` recibe `showMenuButton`; en `/login` no existe botón de menú (la sidebar no se renderiza).
- `LoginRoute` muestra `role="status"` «Cargando…» mientras `isLoading` y solo después decide redirección/formulario.

### 3.6 Diferidos

- `D03`: `save()` valida `description.trim() !== ""` por ítem; el aviso aparece bajo el campo con `aria-invalid`/`aria-describedby` y el PATCH no se emite (no se genera «-»).
- `D06`: favicon SVG sobrio (Navy + documento + lente, sin gradientes) enlazado con `<link rel="icon" type="image/svg+xml">`; dev y `dist/` devuelven 200.
- `U03`: `handleSubmit`/`confirmSend` bloquean `question.trim() === ""`, muestran `query.question.required` y marcan `aria-invalid`; el aviso se limpia al escribir.

---

## 4. TDD (RED → GREEN → REFACTOR)

- **RED real:** `tests/frontend/imp5-t03-ui.test.tsx` con 17 pruebas iniciales → `17 failed (17)` (evidencia `IMP5-T03-designer-red.txt`). Fallos por causa correcta: contador con inactivas, cabecera duplicada, `backup_id` inexistente, proveedor `disabled`, estado de Evals crudo, ausencia de aviso en D03/U03, favicon ausente, reglas CSS sin `min-width`, `SearchFilters` exigiendo `profiles`, hamburguesa en `/login` y `LoginRoute` ignorando `isLoading`.
- **GREEN:** 19 pruebas en `imp5-t03-ui.test.tsx` (17 originales + 2 guardias i18n añadidas en refactor: tipo en solo lectura y cita ES/EN) → `19 passed`.
- **REFACTOR:** helpers puros y testeables `llmStatusKey()`, `statusLabel()`, `MIN_PASSWORD_LENGTH`; sin cambio de comportamiento. Se normalizaron evidencias (raíz absoluta → `<PROJECT_ROOT>`) y se documentó el contrato.

Cobertura de la suite nueva: activos/límite, inactivas, contraseña < 12, `thead`, respaldo, LLM ES/EN, error de métricas, feedback de ejecución, estados ES/EN, tipo en lectura, cita ES/EN, selector legacy ausente, `/profiles` + código muerto, `LoginRoute`, hamburguesa, D03, U03, favicon y reglas CSS anti-overflow.

### Pruebas existentes actualizadas (justificación)

| Archivo | Cambio | Motivo |
|---|---|---|
| `t04-settings.test.tsx` | Fixture y aserción al contrato real (`bkp-1`, integridad) | `M03`: el producto ya no consume `job_id/status` |
| `t03-search.test.tsx` | Selecciona «Tipo de comprobante» y espera `profile_id: "factura"` | `B07`: el selector «Perfil» dejó de existir |
| `t03-profiles.test.tsx` | Reescrito a 2 guardias (menú/ruta y filtros) | `B07`: `ProfilesView` ya no existe |
| `f05-t01-a11y.test.tsx` | Retirado el caso del diálogo de Perfiles | El diálogo se eliminó con el componente |
| `imp-t02-auth-ux.test.tsx` | `findByRole` en el test 14 | `B08`: `LoginRoute` espera `isLoading` |

Ninguna aserción vigente se debilitó: las que cubrían producto retirado se sustituyeron por guardias de la decisión (`/profiles` → Biblioteca, sin selector «Perfil»).

---

## 5. Verificación ejecutada

| Comando | Resultado | Evidencia |
|---|---|---|
| `cd frontend && pnpm test -- --run ../tests/frontend/imp5-t03-ui.test.tsx` | **19 passed (1 file)** | `IMP5-T03-designer-focused.txt` |
| `cd frontend && pnpm test -- --run` | **36 files / 289 tests passed** | `IMP5-T03-designer-suite.txt` |
| `cd frontend && pnpm run typecheck` | 0 errores (`tsc --noEmit`) | `IMP5-T03-designer-static.txt` |
| `cd frontend && pnpm run lint` | 0 errores (`eslint src`) | `IMP5-T03-designer-static.txt` |
| `cd frontend && pnpm run build` | `vite build` OK (2243 módulos; `dist/favicon.svg` presente) | `IMP5-T03-designer-static.txt` |
| `python temporary/imp5-t03/verify_ui.py` | 0 overflow / 0 `scrollX` / login sin hamburguesa | `IMP5-T03-designer-overflow.json`, `IMP5-T03-designer-overflow-run.txt` |
| `python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** | `IMP5-T03-designer-hygiene.txt` |

Verificación visual (Playwright, `es`, claro salvo indicado): `IMP5-T03-designer-{home,viewer,team,settings,evals,login}-390.png`, `IMP5-T03-designer-{team,settings,evals}-1440.png` y `IMP5-T03-designer-viewer-390-dark.png`. Comprobado en capturas: «3 de 4 activos / Inactivas: 2», «Estado Desactivado (modo local)», «Respaldo bkp-2f7c9a creado. Integridad verificada: Sí.» + SHA-256, «Completada» en Evals, login sin hamburguesa y 2×2 tarjetas en Inicio.

---

## 6. Accesibilidad e i18n

- `aria-live="polite"` en contadores; avisos con `role="alert"`/`role="status"`; `aria-invalid` + `aria-describedby` en contraseña de equipo, ítem sin descripción y pregunta vacía.
- Tabla activa con `aria-label`; sección de inactivas con `aria-labelledby`; checkbox «Reactivar» con `aria-label` que incluye el nombre.
- Paridad ES/EN verificada por `i18n.test.tsx` (mismas claves, sin vacíos). Se retiraron las claves de Perfiles y el selector legacy para no dejar restos.
- 0 gradientes (`no-gradients.test.ts` sigue en verde; el favicon tampoco usa gradientes).

---

## 7. Riesgos y pendientes

1. **`B08` · `aria-label` de paginación de Biblioteca (pendiente, fuera de propiedad).** El `<nav class="pagination">` de `frontend/src/features/library/LibraryView.tsx` sigue usando `aria-label={t("library.table.number")}` → «Comprobante». `LibraryView.tsx` pertenece al Developer de la fase 1 y el encargo prohíbe tocarlo, por lo que no se editó. Parche propuesto (1 línea + 1 clave): añadir `library.pagination.label` («Paginación de comprobantes» / «Receipts pagination») y usarla en ese `<nav>`. La paginación de Búsqueda ya usa `search.pagination.label` correctamente.
2. **`v1-planned-types.ts` · `BackupResponse` desalineado** (`job_id`/`status`/`created_at`). `SystemTab` consume el contrato generado `schema.ts` mediante un cast local documentado; conviene que el propietario de esos tipos los alinee para eliminar el cast.
3. **Evals · `created_at`** se muestra como ISO-8601 (`2026-11-28T10:00:00Z`). No es mezcla de idiomas (`M13`), pero formatearlo por locale sería una mejora de pulido posterior.
4. **Equipo · único admin.** La protección `soloAdmin` se calcula sobre admins **activos**; desactivar al único admin queda permitido por checkbox (el backend decide), pero su borrado sigue bloqueado. Decisión conservadora a validar por Tester.
5. **`D03` puede requerir edición manual** cuando el OCR deja descripciones vacías: el guardado se bloquea con aviso hasta completarlas (comportamiento pedido; no se inventan valores).
6. **Medición móvil con API simulada.** La verificación de overflow usa respuestas sintéticas en el navegador (0 backend real, `G-5` intacto). Tester debe replicar con Uvicorn + Vite reales y datos sintéticos.
7. **`position: relative` en `.table-scroll`** es la corrección mínima comprobada para la fuga de scroll al `html` en Chromium; no altera el scroll interno ni el diseño de tablas.

---

## 8. Límites respetados

- Sin cambios en `backend/`, `tests/e2e/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `IMP/`/`IMP2/`.
- Sin dependencias nuevas, sin Docker, sin LLM reales, sin `%TEMP%`, sin borrar `temporary/`.
- Sin `git push` (`G-12`); commit local en `main` tras `check-hygiene.py = 0`.
- Datos 100 % sintéticos (`ana@doclenz.local`, `bkp-2f7c9a`, corpus de Evals simulado).

---

- **Designer:** `designer` (OpenCode Harness, sesión hija independiente) · `2026-12-01`

---

## 9. Loop 1 — `TST-IMP5-T03-01` (overflow a 320×640) · append-only

- **Base del loop:** HEAD `e737e98` · **Fecha:** `2026-12-01` · `P4 = 0` · datos 100 % sintéticos.
- **Dictamen del Tester:** `NO-PASSED` por `M05` a `320×640`: `scrollWidth 353 / clientWidth 320` (**+33 px**) en las 6 vistas autenticadas; `390×844` y `360` en 0.

### 9.1 Reproducción

Con el nombre real del seed («Administrator») y API simulada en Playwright: **+33 px en Inicio, Visor, Biblioteca, Equipo, Configuración y Evals** (`documentElement.scrollWidth 353`), Login en 0. `.topbar` mide 320 px, pero `.topbar-actions` mide **180 px** y `.user-menu-trigger` **136 px** con borde derecho en `353 px`: los ítems flex no podían encogerse (`min-width: auto` del flex item + nombre sin truncado).

### 9.2 Corrección (CSS + markup mínimo)

- `styles.css`:
  - `.topbar-actions { min-width: 0 }`, `.user-menu { min-width: 0 }`.
  - `.user-login-link, .user-menu-trigger { min-width: 0; max-width: 100% }` y `svg { flex: 0 0 auto }`.
  - `.topbar-user-name { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap }`.
  - `.brand { min-width: 0 }`; `.brand-mark { flex: 0 0 auto }` y `.brand-name { flex: 0 0 auto; white-space: nowrap }` para que la marca nunca se recorte (la primera iteración truncaba «DocLenz» a «Do…» y se descartó).
  - `.menu-button, .theme-switch { flex: 0 0 auto }`.
  - `@media (max-width: 380px) { .user-menu-trigger .topbar-user-name { display: none } }`: bajo 381 px el botón queda **icono-only** (40 px) y la marca se conserva completa.
- `Topbar.tsx`: `aria-label={displayName}` y `title={displayName}` en `.user-menu-trigger`, y `className="topbar-user-name"` en los `<span>` del nombre y del enlace Login. **El menú no cambia**: Configuración y Cerrar sesión siguen visibles y operativos; el nombre sigue anunciándose al lector de pantalla aunque el texto esté oculto.

### 9.3 Medición después del fix

`IMP5-T03-designer-loop1-measure.txt` / `loop1-before.json` / `loop1-after.json` (valor = `scrollWidth − clientWidth`):

| Vista | 320 antes | 320 después | 360 antes | 360 después | 390 antes | 390 después |
|---|---|---|---|---|---|---|
| Inicio | +33 | **0** | 0 | **0** | 0 | **0** |
| Visor | +33 | **0** | 0 | **0** | 0 | **0** |
| Biblioteca | +33 | **0** | 0 | **0** | 0 | **0** |
| Equipo | +33 | **0** | 0 | **0** | 0 | **0** |
| Configuración | +33 | **0** | 0 | **0** | 0 | **0** |
| Evals | +33 | **0** | 0 | **0** | 0 | **0** |
| Login (solo 320) | 0 | **0** | — | — | — | — |

- A 320×640: `topbar 320`, `topbar-actions 84`, `trigger 40`, `scrollWidth 320 / clientWidth 320`, `scrollX 0`.
- Menú a 320: `aria-label` del trigger = «Administrator»; «Configuración» y «Cerrar sesión» visibles (`menu_320` en `loop1-after.json`).
- Login 320: overflow 0 y hamburguesa 0.
- Capturas: `IMP5-T03-designer-loop1-after-{home,viewer,library,team,settings,evals,login,menu}-320.png` y `IMP5-T03-designer-loop1-before-home-320.png` (defecto).

### 9.4 Pruebas y verificación

- **RED real:** con el CSS/Topbar previos (`git stash`) la prueba 18 falla (1 failed / 19 passed) → `IMP5-T03-designer-loop1-red.txt`.
- **GREEN:** `imp5-t03-ui.test.tsx` con la prueba 18 nueva (reglas `min-width:0`/`ellipsis`, media `max-width: 380px`, `aria-label`/`aria-haspopup` del trigger) → **20 passed** (`loop1-focused.txt`).
- **Suite completa:** **37 archivos / 294 pruebas passed** (`loop1-suite.txt`).
- `pnpm run typecheck` 0 · `pnpm run lint` 0 · `pnpm run build` OK 2243 módulos (`loop1-static.txt`).
- `check-hygiene.py = 0` (`loop1-hygiene.txt`).
- **Pendientes del §7 actualizados (sin reescribir el historial):** `B08` paginación quedó cerrado en `e737e98` (`library.pagination.label` + prueba `imp5-t03-pagination-backup`); `BackupResponse` de `v1-planned-types` también quedó alineado en `e737e98` y `SystemTab` ya no necesita el cast local (`backup_id`/`integrity_verified` se consumen tipados).

