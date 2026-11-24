# IMP-T02 — Reporte del Designer (Auth, Header, Footer, Navegación e Inicio)

- **Bloque:** `P-05-IMP` · **Tarea:** `IMP-T02` · **Rol:** Designer · **Fecha:** `2026-11-23`
- **Criterio atendido:** `CA-06` (≥ 14 pruebas frontend, 0 fallos)
- **Estado:** `COMPLETADO` — entregable implementado, verificado y sin incidencias abiertas
- **Dirección visual:** A · Mesa de trabajo Navy · 0 gradientes · WCAG AA · ES/EN

---

## 1. Entregable

1. **Auth sin vista fantasma.** `onUnauthorized()` en `client.ts` notifica al `AuthProvider`
   sin duplicar la limpieza de sesión que ya hace el cliente ante `401`. El proveedor baja
   `isAuthenticated`, `user` e `isLoading` de forma atómica e idempotente; ante un error de
   `useMe()` distinto de `401` también cierra la sesión. Con token inicial, `isLoading`
   arranca en `true` y `RequireAuth` muestra carga en lugar de renderizar una vista protegida
   con `user = null`.
2. **`/login` dedicado.** Cualquier ruta sin sesión redirige a `/login`; la Shell no monta
   `<Sidebar />` en esa ruta. Superficie centrada con Topbar y Footer, sin gradientes.
3. **Topbar.** Retirado el selector de idioma y el avatar estático. Sin sesión: enlace
   `[👤 Login]` a `/login` con icono. Con sesión: botón con `display_name || username` y menú
   accesible (`role="menu"`, `Escape`, cierre al clic fuera, foco al primer ítem y retorno al
   disparador) con rol `Administrador`/`Usuario`, enlace a Configuración y Cerrar sesión → `/login`.
4. **Footer global.** Presente en `/login` y en el resto de la app; aloja `Español / English`
   con `aria-pressed` y persistencia vía `I18nProvider`.
5. **Navegación e Inicio.** `Perfiles` retirado de `NAV_ITEMS` y de las rutas; `/profiles`
   redirige a `/library`. `HomeView` consume `GET /api/v1/receipts/summary` con tarjetas de
   totales, boletas, facturas y acumulado por moneda, tabla de recientes y accesos rápidos,
   con estados normal, vacío accionable, carga y error.

## 2. Archivos

**Nuevos en `frontend/src/`**
- `shared/api/QueryProvider.tsx` — QueryClient compartido por App y arneses.
- `shared/api/v1-planned-types.ts` (tipos `CurrencyTotal`, `RecentReceipt`, `ReceiptSummary`, `MoneyValue`).
- `shared/routing/MemoryRouter.tsx` — reexport para arneses de pruebas.
- `features/shell/Footer.tsx` — footer global con selector de idioma.
- `features/home/HomeView.tsx` — resumen real de comprobantes (4 estados).

**Modificados en `frontend/src/`**
- `shared/api/client.ts` — canal `onUnauthorized()` + `notifyUnauthorized()`.
- `shared/api/endpoints.ts` — `receiptsSummary()`.
- `shared/api/hooks.ts` — `useReceiptsSummary()`.
- `features/auth/AuthProvider.tsx` — carga inicial y limpieza atómica de sesión.
- `features/shell/Topbar.tsx` — bloque de usuario y menú accesible.
- `features/shell/Sidebar.tsx` — sin cambios de lógica; hereda `NAV_ITEMS`.
- `features/shell/nav-items.ts` — sin `Perfiles` ni `VIEW_COPY`.
- `features/shell/Views.tsx` — solo `NotFoundView`.
- `App.tsx` — rutas protegidas, `/login` sin sidebar, Footer, `QueryProvider`.
- `shared/i18n/dictionaries.ts` — 24 claves nuevas por idioma (paridad ES/EN).
- `styles.css` — footer, menú de usuario, tarjetas/tabla/accesos del Inicio; 0 gradientes.

**Pruebas (`tests/frontend/`)**
- `imp-t02-auth-ux.test.tsx` (nuevo, 20 pruebas) · `App.test.tsx` · `shell.test.tsx` ·
  `i18n.test.tsx` · `f05-t01-a11y.test.tsx` (actualizados al nuevo shell autenticado).

## 3. Desglose aritmético de `CA-06`

Re-collect con `pnpm exec vitest list imp-t02-auth-ux` (detalle completo en
`evidence/IMP-T02-ui-green.txt`). Archivo: `../tests/frontend/imp-t02-auth-ux.test.tsx`.

| # | Prueba | Bloque |
|---|---|---|
| 1 | con token inicial muestra `isLoading=true`, `user=null` y NO renderiza la vista protegida | Auth |
| 2 | tras resolver `useMe` con éxito muestra la vista protegida y el usuario | Auth |
| 3 | ante `401` limpia token, `isAuthenticated` y `user` de inmediato | Auth |
| 4 | ante un error de `useMe` distinto de `401` también limpia la sesión | Auth |
| 5 | sin sesión, `/` redirige a `/login` y no se renderiza la Sidebar | Login |
| 6 | sin sesión, una ruta protegida (`/settings`) redirige a `/login` sin Sidebar | Login |
| 7 | `/login` conserva Topbar y Footer con el selector `Español / English` | Login |
| 8 | sin sesión el Topbar muestra `[👤 Login]` como enlace a `/login` con icono | Topbar |
| 9 | con sesión admin: nombre, menú con rol, Configuración y Cerrar sesión | Topbar |
| 10 | con sesión user: menú con rol `Usuario` y nombre visible | Topbar |
| 11 | el menú se cierra con `Escape` y devuelve el foco al disparador | Topbar |
| 12 | el menú se cierra al hacer clic fuera | Topbar |
| 13 | Cerrar sesión limpia la sesión y vuelve a `/login` | Topbar |
| 14 | el selector del Footer cambia ES/EN y persiste en localStorage | Footer |
| 15 | `Perfiles` no aparece en la navegación autenticada | Navegación |
| 16 | `/profiles` redirige a `/library` cuando hay sesión | Navegación |
| 17 | Inicio: tarjetas reales, tabla de recientes y accesos rápidos | Inicio |
| 18 | Inicio: estado vacío accionable | Inicio |
| 19 | Inicio: estado de carga | Inicio |
| 20 | Inicio: estado de error sin datos parciales | Inicio |

**Aritmética:** `CA-06 = N = 20 ≥ 14` · **0 fallos** · suite completa `115/115` en 22 archivos.

## 4. Evidencia

- `reports/implementation/IMP/evidence/IMP-T02-ui-red.txt` — primera ejecución RED y
  observaciones funcionales previas a la implementación.
- `reports/implementation/IMP/evidence/IMP-T02-ui-green.txt` — re-collect `archivo::test`
  y resultado de la suite completa.
- `reports/implementation/IMP/evidence/IMP-T02-ui-refactor.txt` — cambios de REFACTOR y
  reverificación en verde.
- `reports/implementation/IMP/evidence/IMP-T02-ui-frontend-checks.txt` — checks de frontend.

## 5. Checks

| Comando | Resultado |
|---|---|
| `pnpm typecheck` | salida vacía, `EXIT=0` |
| `pnpm lint` | salida vacía, `EXIT=0` |
| `pnpm test` | 22 archivos, 115 pruebas, 0 fallos |
| `pnpm build` | 2238 módulos, `EXIT=0` |
| `pnpm audit` | `No known vulnerabilities found`, `EXIT=0` |
| `uv run --project backend python tools/scripts/check-hygiene.py` | `0 findings` tras cada escritura de evidencia y tras este reporte |

La restricción de cero gradientes (`no-gradients.test.ts`) permanece en verde. El único
mensaje de entorno es el `ExperimentalWarning` de Node sobre `localStorage`, mitigado por
el sustituto instalado en `tests/frontend/setup.ts`.

## 6. Incidencias (7 campos)

### INC-01 — resolución de paquetes desde `tests/frontend/`
1. **ID:** `INC-01`.
2. **Severidad:** `MEDIA` (bloqueó la ejecución del suite nuevo; resuelta).
3. **Descripción:** el primer RED terminó con `Failed to resolve import "@tanstack/react-query"`
   y después con `Failed to resolve import "react-router-dom"` desde el archivo de pruebas.
4. **Causa raíz:** los arneses viven en `tests/frontend/`, fuera del árbol `node_modules` del
   frontend; el alias de `vite.config.ts` solo cubre `react` y `react-dom`, y ese archivo queda
   fuera de mi ámbito de escritura.
5. **Solución:** extraer `QueryProvider` a `frontend/src/shared/api/` y reexportar
   `MemoryRouter` desde `frontend/src/shared/routing/`; las pruebas importan ambos por ruta
   relativa. Sin tocar la configuración de Vite.
6. **Verificación:** `pnpm test imp-t02-auth-ux` pasó de error de resolución a 20/20 en verde;
   `pnpm typecheck` y `pnpm lint` en 0.
7. **Alcance:** `frontend/src/shared/api/QueryProvider.tsx`,
   `frontend/src/shared/routing/MemoryRouter.tsx` y `tests/frontend/imp-t02-auth-ux.test.tsx`.

### INC-02 — falso positivo de higiene por literales de expresiones regulares
1. **ID:** `INC-02`.
2. **Severidad:** `MEDIA` (gobernanza/P4; resuelta).
3. **Descripción:** `check-hygiene.py` devolvió `1 finding: tests/frontend/imp-t02-auth-ux.test.tsx: host path`.
4. **Causa raíz:** seis expresiones regulares insensibles a mayúsculas —para `login`, `avatar`,
   `subir`, `importar`, `buscar` y `cargando`— coinciden con el patrón de ruta POSIX absoluta
   del escáner (dos segmentos al escribir la barra final antes de la bandera `i`).
5. **Solución:** sustituir las expresiones regulares por comparaciones de texto con `name`
   literal y `toLowerCase().includes("cargando")`; además, las rutas de API del mock se toman
   de `endpoints` en lugar de escribirse como cadenas.
6. **Verificación:** `check-hygiene.py = 0 findings` y suite completa `115/115` tras el cambio.
7. **Alcance:** `tests/frontend/imp-t02-auth-ux.test.tsx`; sin cambios en la configuración de higiene.

### INC-03 — carrera entre la aserción y la resolución de `useMe` / reintento
1. **ID:** `INC-03`.
2. **Severidad:** `BAJA` (inestabilidad de prueba; resuelta).
3. **Descripción:** tres pruebas nuevas leían el estado de carga transitorio en lugar del estado
   final; la del error, además, competía con el reintento por defecto de React Query ante un 500.
4. **Causa raíz:** `findByRole("status")` / `getByRole("heading")` se resolvían antes de que la
   promesa del endpoint `me` y la mutación de estado se drenaran; el reintento del query de resumen
   ocurre alrededor del segundo, cerca del timeout por defecto de `findByRole`.
5. **Solución:** esperar al botón del usuario resuelto antes de aseverar vistas protegidas, usar
   `findByText` para el estado vacío y ampliar a 4 s la espera del estado de error.
6. **Verificación:** suites aisladas y completa repetidas: 20/20 y 115/115 sin fallos.
7. **Alcance:** `tests/frontend/imp-t02-auth-ux.test.tsx` únicamente.

### INC-04 — acoplamiento con `schema.ts` regenerado en paralelo
1. **ID:** `INC-04`.
2. **Severidad:** `INFO` (sin acción pendiente).
3. **Descripción:** el Developer regenera `frontend/src/shared/api/schema.ts` en paralelo; el
   resumen de comprobantes necesita tipos nuevos.
4. **Causa raíz:** `schema.ts` está prohibido para este rol y su contenido podía cambiar durante
   la implementación.
5. **Solución:** definir `CurrencyTotal`, `RecentReceipt`, `ReceiptSummary` y `MoneyValue` en
   `v1-planned-types.ts`, propiedad de este rol; el hook consume esos tipos. No se editó `schema.ts`.
6. **Verificación:** `pnpm typecheck` y `pnpm build` en 0 antes y después de la regeneración.
7. **Alcance:** `frontend/src/shared/api/v1-planned-types.ts`, `endpoints.ts`, `hooks.ts`.

## 7. Límites

- No se emitieron dictámenes `PASSED` / `NO-PASSED`: competencia del Tester.
- No se modificaron `schema.ts`, `backend/`, `openapi-v1.json`, `contracts-manifest.json`,
  `STATE.md`, `docs/sdd/tasks.md`, reportes de otros roles ni `docs/`.
- Sin Git, Docker, LLM reales, `%TEMP%`, rutas del host, gradientes ni `RIESGO ACEPTADO`.
- No se inició `IMP-T03`; la edición de comprobantes y la Biblioteca quedan para esa tarea.
- La ruta real del proyecto no se escribe en este reporte ni en la evidencia (`P4 = 0`).

---

## 8. Addendum — LOOP 1/3 · hallazgo `TES-01` (append-only, 2026-11-23)

Sección añadida sin borrar ni reescribir el contenido anterior.

### TES-01 — aserción síncrona en el test 16 (7 campos)

1. **ID:** `TES-01` (reportado por el Tester; corrección del Designer en LOOP 1/3).
2. **Severidad:** `MEDIA` — defecto exclusivo de la prueba, no del producto; intermitente
   (1 fallo en 16 corridas).
3. **Descripción:** en `tests/frontend/imp-t02-auth-ux.test.tsx`, el test 16 «`/profiles`
   redirige a `/library`» comprobaba el `<h1>` de la Biblioteca con `getByRole("heading", …)`
   de forma síncrona justo después de `waitFor(pathname)`. Con caché fría, `LibraryView`
   renderiza `Cargando…` hasta que resuelve `useDocuments()`, por lo que la aserción podía
   ejecutarse antes del encabezado. El producto ya había redirigido correctamente (pathname y
   enlace activo en `/library`).
4. **Causa raíz:** el encabezado de `LibraryView` depende de una consulta de React Query; la
   redirección y el estado de carga son observables antes de que la consulta resuelva. La
   espera previa al botón del usuario y al pathname no cubría esa tercera resolución asíncrona.
5. **Solución:** cambiar únicamente esa aserción por su equivalente asíncrono:
   `expect(await screen.findByRole("heading", { name: "Biblioteca" })).toBeInTheDocument();`
   con un comentario que documenta la dependencia de `useDocuments()`. Sin tocar
   `frontend/src/**` ni otras pruebas. Revisado `INC-03` (test 20): ya era asíncrono con
   `findByRole` y timeout de 4 s; no requirió cambio.
6. **Verificación:** 8 corridas completas (dot, verbose y shuffle, cada una en proceso nuevo)
   y 4 corridas aisladas del test 16: **12/12 sin fallos**. Resultado detallado en
   `evidence/IMP-T02-flaky-fix.txt`. Tras cada escritura: `pnpm typecheck`, `pnpm lint`,
   `pnpm build` con `EXIT=0` y `check-hygiene.py = 0 findings`.
7. **Alcance:** `tests/frontend/imp-t02-auth-ux.test.tsx` (una línea de aserción y su
   comentario), `evidence/IMP-T02-flaky-fix.txt` y este addendum. Sin cambios en código de
   producto, `STATE.md`, `tasks.md`, reportes del Tester, backend, contratos, Git ni `temporary/`.

### Conteo de corridas de reverificación

| Tipo | Corridas | Resultado por corrida | Fallos |
|---|---|---|---|
| Completas `pnpm test -- --reporter=dot` | 3 (R1, R5, R7) | 22 archivos, 115/115 | 0 |
| Completas `pnpm test -- --reporter=verbose` | 2 (R2, R3) | 22 archivos, 115/115 | 0 |
| Completas `pnpm test -- --reporter=dot --sequence.shuffle` | 2 (R4, R8) | 22 archivos, 115/115 | 0 |
| Completas `pnpm test -- --reporter=verbose --sequence.shuffle` | 1 (R6) | 22 archivos, 115/115 | 0 |
| Aisladas del test 16 (dot y verbose) | 4 (I1–I4) | 1 archivo, 1/1, 19 omitidas | 0 |

Total: **8 corridas completas + 4 aisladas**, todas con `CA-06 = 20/20` dentro del suite nuevo
y `0 fallos` globales.
