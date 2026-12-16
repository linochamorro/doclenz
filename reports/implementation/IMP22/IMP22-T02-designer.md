# IMP22-T02 — Designer: versión en el Footer global y polling de reconexión

- **Bloque:** `P-05-IMP22` · **Tarea:** `IMP22-T02` · **Riesgo:** 2
- **Base:** `01050b0` · **Fecha:** `2026-12-16` · **Rol:** Designer
- **Skill:** `.agents/skills/impeccable/` (engine `0.1.5` no disponible → procedimiento manual `audit` + `polish` + `harden`)
- **P4 = 0** en archivos propios · **Sin commit ni push** · **G-12 cerrado**
- **Gates:** `temporary/` ausente y no recreado; `tests/.tmp/` ausente al cierre; sin Docker ni LLM reales; datos 100 % sintéticos.

## 1. Estado

**CONFORME (implementación y verificación de tarea)** para `CA-02` en el Footer global y la parte frontend de `CA-01` (polling tolerante), dentro de `frontend/`, `tests/frontend/`, `docs/architecture/04-api-and-component-contract.md` y evidencias `reports/implementation/IMP22/evidence/`. Pendiente la verificación independiente de `IMP22-T03` (Auditor/Tester/E2E) y la prueba real Windows del backend (`IMP22-T01`, en paralelo).

No se modificaron `backend/`, `tools/`, `VERSION`, `frontend/package.json`, `pnpm-lock.yaml`, `frontend/src/shared/api/schema.ts`, `tests/unit`, `tests/integration`, `tests/e2e`, `docs/sdd/`, `STATE.md` ni `dist-releases/`. Los cambios observados en el árbol de trabajo en `backend/`, `tools/`, `schema.ts` y contratos OpenAPI pertenecen a `IMP22-T01` en paralelo y no fueron tocados por Designer.

## 2. Archivos modificados / creados

| Archivo | Cambio |
|---|---|
| `frontend/src/shared/api/v1-planned-types.ts` | Nuevo `HealthResponse` (`status`, `db_backend`, `llm_enabled`, `version`). |
| `frontend/src/shared/api/endpoints.ts` | `health: () => route("health")` (ruta relativa `health`; el cliente antepone la base). |
| `frontend/src/shared/api/hooks.ts` | `keys.health = ["health"]`; `useHealth` (`request`, `retry: false`, `staleTime: 5 s`, `refetchInterval: 30 s`, `refetchOnWindowFocus: true`, `refetchIntervalInBackground: false`), `useHealthVersion`, `normalizeHealthVersion` y `requestHealthRefresh()` con suscriptores que invalidan `keys.health`. |
| `frontend/src/features/shell/Footer.tsx` | Muestra `DocLenz v<version>` en `[data-testid="footer-version"]` con `aria-label` traducido junto al selector ES/EN; fallback limpio a la versión de build leída de `frontend/package.json` mientras carga o falla. |
| `frontend/src/shared/i18n/dictionaries.ts` | Clave `footer.version.label` ES/EN con paridad tipada (`Versión de DocLenz: {version}` / `DocLenz version: {version}`). |
| `frontend/src/styles.css` | `.footer` flex con `flex-wrap`, `space-between`, `gap`, `min-width: 0`, `min-height: 48px`; `.footer-version` (13 px, `min-width: 0`, `overflow-wrap: anywhere`, `--color-muted-foreground`); `.footer .language-switch` (`max-width: 100%`). Cero gradientes. |
| `frontend/src/features/settings/components/SystemTab.tsx` | Constantes `UPDATE_HEALTH_POLL_INTERVAL_MS = 1500` y `UPDATE_HEALTH_POLL_MAX_ATTEMPTS = 60`; mantiene verificación `L05` de versión reconsultada; tolera fetch rechazado/errores transitorios sin error prematuro; timeout solo al agotar intentos; invalida `keys.health` vía `requestHealthRefresh()` al confirmar versión nueva (`applied` inmediato y reconexión). |
| `tests/frontend/imp22-t02-footer.test.tsx` (nuevo) | 14 pruebas TDD RED→GREEN (detalle en §4). |
| `tests/frontend/imp20-t02-update-ui.test.tsx` | Constantes esperadas 1500/60 y avance de timers con `UPDATE_HEALTH_POLL_INTERVAL_MS`; aserciones conservadas. |
| `tests/frontend/App.test.tsx`, `shell.test.tsx`, `i18n.test.tsx`, `t03-profiles.test.tsx`, `f05-t01-a11y.test.tsx`, `imp5-t03-ui.test.tsx` | Mocks de `shared/api/hooks` ampliados con `useHealthVersion` para el Footer; sin debilitar aserciones. |
| `docs/architecture/04-api-and-component-contract.md` | Nueva §24 con `HealthResponse`, `api/v1/health`, `keys.health`, Footer, invalidación tras actualización y polling tolerante. |
| `reports/implementation/IMP22/evidence/IMP22-T02-*` | 12 capturas PNG, `IMP22-T02-visual-metrics.json`, script reproducible `IMP22-T02-visual-check.py` y textos RED/GREEN/estáticos/sonda. |

## 3. Implementación

### CA-02 — `DocLenz v<version>` en el Footer de todas las páginas

- **Contrato y cliente:** `HealthResponse` tipa `status`, `db_backend`, `llm_enabled` y `version`; `endpoints.health()` devuelve la ruta relativa `health` y `useHealth` consume `GET api/v1/health` con `request` y `credentials: "include"`. `retry: false` evita reintentos durante el reinicio; la UI nunca se bloquea porque el Footer pinta el fallback de inmediato.
- **Fallback de build:** `Footer.tsx` importa `frontend/package.json` con `resolveJsonModule: true`; normaliza la versión (recorta y quita una `v` inicial). Mientras `/health` carga, falla o devuelve `version` vacía/ausente (servidor antiguo), se muestra `DocLenz v<versión de build>` sin `undefined` ni `vv…`.
- **Refresco tras actualización:** `useHealth` se suscribe a `requestHealthRefresh()` y ejecuta `queryClient.invalidateQueries({ queryKey: keys.health })`; `SystemTab` lo invoca al confirmar versión nueva. Además `useHealth` refresca cada 30 s con la ventana activa y al recuperar foco. El Footer cambia de versión sin recargar ni remontar.
- **Layout y accesibilidad:** `.footer` pasa a dos extremos (`space-between`, `flex-wrap`, `min-width: 0`, `min-height: 48px`); la versión queda a la izquierda y el grupo `Idioma / Language` a la derecha. `[data-testid="footer-version"]` conserva texto visible `DocLenz v1.0.1` y `aria-label` traducido. El Footer sigue presente en `/login` sin sesión (sin sidebar) y en todas las rutas autenticadas.
- **Tema/contraste:** texto de versión con `--color-muted-foreground` sobre `--color-surface`: 7.58:1 en Claro (#475569 sobre #FFFFFF) y 8.29:1 en Oscuro (#A8B6C8 sobre #111C2E), por encima de WCAG AA (4.5:1). Sin gradientes.

### CA-01 frontend — Polling de reconexión tolerante

- Ventana de ~90 s: `UPDATE_HEALTH_POLL_INTERVAL_MS = 1500` × `UPDATE_HEALTH_POLL_MAX_ATTEMPTS = 60`.
- Un `fetch` rechazado o error de red en `probeUpdateHealth()` devuelve `false` y el bucle continúa sin mostrar `update-apply-error`; un fallo al reconsultar `update/status` devuelve `null` y también continúa. El timeout `settings.system.update.error.restartTimeout` solo aparece al agotar los 60 intentos.
- Se mantiene `L05`: un `200` de health no basta; solo se declara `applied` cuando el `current_version` reconsultado coincide con `restartTargetVersion` (comparado con `formatVersion`). Al confirmar, se limpia el efecto/timer, se actualiza la versión mostrada y se invalida `keys.health` para el Footer.
- El temporizador se cancela al desmontar o cambiar de estado.

## 4. Evidencia visual (`impeccable`, procedimiento manual)

- **Sonda:** `IMP22-T02-impeccable-probe.txt` — `impeccable: engine 0.1.5 no disponible. Configura IMPECCABLE_BIN o instala el binario versionado con autorizacion explicita.` (exit 1). Se aplicó el procedimiento manual documentado (`audit` + `polish` + `harden`) sin instalar ni descargar engine.
- **Entorno:** `vite preview` del build real `frontend/dist` en `127.0.0.1:4173` y respuestas sintéticas interceptadas para `api/v1/health`, `api/v1/auth/me`, `api/v1/receipts/summary` y `api/v1/profiles` (sin backend real ni datos reales), Chromium/Edge headless con Playwright. El servidor se detuvo al terminar (puerto libre). Reproducible con `IMP22-T02-visual-check.py`.
- **Capturas (12):** `IMP22-T02-{login,home}-{light,dark}-{1366x768,1440x900,360x800}.png` (captura de página completa para mostrar el Footer también cuando la vista autenticada o móvil requiere scroll).
- **Mediciones (`IMP22-T02-visual-metrics.json`):**

| Vista / tema | Viewport | scrollHeight / innerHeight | Overflow horizontal | Footer alto | Texto versión | Contraste | Page errors / consola inesperada |
|---|---|---|---|---|---|---|---|
| Login Claro | 1366×768 | 768 / 768 (cabe) | 0 px | 52 px | DocLenz v1.0.1 | 7.58:1 | 0 / 0 |
| Login Claro | 1440×900 | 900 / 900 (cabe) | 0 px | 52 px | DocLenz v1.0.1 | 7.58:1 | 0 / 0 |
| Login Claro | 360×800 | 862 / 800 (scroll vertical móvil esperado) | 0 px | 52 px | DocLenz v1.0.1 | 7.58:1 | 0 / 0 |
| Login Oscuro | 1366×768 | 768 / 768 (cabe) | 0 px | 52 px | DocLenz v1.0.1 | 8.29:1 | 0 / 0 |
| Login Oscuro | 1440×900 | 900 / 900 (cabe) | 0 px | 52 px | DocLenz v1.0.1 | 8.29:1 | 0 / 0 |
| Login Oscuro | 360×800 | 862 / 800 (scroll vertical móvil esperado) | 0 px | 52 px | DocLenz v1.0.1 | 8.29:1 | 0 / 0 |
| Inicio Claro | 1366×768 | 799 / 768 | 0 px | 52 px | DocLenz v1.0.1 | 7.58:1 | 0 / 0 |
| Inicio Claro | 1440×900 | 900 / 900 | 0 px | 52 px | DocLenz v1.0.1 | 7.58:1 | 0 / 0 |
| Inicio Claro | 360×800 | 1394 / 800 (scroll normal) | 0 px | 52 px | DocLenz v1.0.1 | 7.58:1 | 0 / 0 |
| Inicio Oscuro | 1366×768 | 799 / 768 | 0 px | 52 px | DocLenz v1.0.1 | 8.29:1 | 0 / 0 |
| Inicio Oscuro | 1440×900 | 900 / 900 | 0 px | 52 px | DocLenz v1.0.1 | 8.29:1 | 0 / 0 |
| Inicio Oscuro | 360×800 | 1394 / 800 (scroll normal) | 0 px | 52 px | DocLenz v1.0.1 | 8.29:1 | 0 / 0 |

- **Notas de la revisión manual:** el Footer mantiene la altura de 52 px (la misma de su contenido y selector; `min-height: 48px`) y `/login` sigue cabiendo en una pantalla sin scroll a 1366×768 y 1440×900 en ambos temas. A 360×800 `/login` conserva 0 px de overflow horizontal; su scroll vertical es el comportamiento móvil ya definido (apilado). En `/login` anónimo el navegador registra únicamente el ruido esperado de red `401` de la sonda `auth/me` (6 eventos, uno por escenario), sin `pageerror` ni errores de consola inesperados; el resto de escenarios no genera consola de error.
- **Contraste y gradientes:** `backgroundImage` sin gradientes; `.footer` no usa gradientes y el test `imp22-t02-footer.test.tsx` verifica el CSS y el contraste. La versión y el selector ES/EN quedan separados a dos extremos sin solaparse (p. ej. 1366 px: versión hasta x=106 y selector desde x=1215).

## 5. TDD RED → GREEN

- **RED real:** `IMP22-T02-red.txt` — 1 archivo / 14 pruebas: **12 failed | 2 passed** antes de implementar (Footer sin `footer-version`, CSS/estilos y claves i18n ausentes, constantes previas 2000/45, sin refresco de versión; las 2 pruebas de tolerancia existentes ya pasaban con el comportamiento previo).
- **GREEN focalizado:** `IMP22-T02-green.txt` — 1 archivo / **14 pruebas passed**.
- **Suite frontend completa:** `IMP22-T02-green.txt` — **93 archivos / 785 pruebas passed** (92/771 previas + 14 nuevas; sin debilitar aserciones existentes).
- **Estáticos:** `IMP22-T02-static.txt` — `pnpm --dir frontend typecheck` 0, `lint` 0, `build` OK (solo aviso informativo de chunk > 500 kB, preexistente).
- **Cobertura de `imp22-t02-footer.test.tsx` (14):** (1) `GET api/v1/health` con credenciales y `DocLenz v1.0.2` + selector ES/EN; (2) fallback mientras carga sin bloquear; (3) fallback si falla; (4) normalización `v`/vacío; (5) `/login` sin sesión; (6) ruta autenticada de Inicio; (7) cambio de versión al invalidar `keys.health` sin remontar; (8) ES/EN y `aria-label`; (9) CSS/contraste; (10) paridad i18n; (11) constantes 1500×60; (12) tres `fetch` rechazados seguidos y luego health 200 + versión nueva; (13) integración `SystemTab` + `Footer` bajo fake timers con invalidación real; (14) timeout solo a los 60 intentos.

## 6. Higiene y límites

- `temporary/` ausente; `tests/.tmp/` ausente al cierre; 0 listeners en `4173`; sin archivos versionados en `dist-releases/`; sin commit ni push.
- **Riesgo / dependencia:** `version` en `GET api/v1/health` la aporta `IMP22-T01` (en paralelo; ya visible en el árbol de trabajo al cierre). El frontend tolera su ausencia con el fallback de build y no modificó `backend/`, `schema.ts` ni los contratos OpenAPI. Si T01 cambia el nombre o tipo de `version`, `HealthResponse` deberá sincronizarse.
- **Riesgo menor:** el fallback de build lee `frontend/package.json` en tiempo de build (hoy `1.0.1`); si el proceso de empaquetado de `v1.0.2` no actualiza `package.json`, el fallback mostraría la versión de build anterior solo mientras `/health` no responda (en cuanto responde, manda la versión del servidor).
- **Observación:** `Confirmar` actualización con `status=applied` inmediato también invalida `keys.health`; las pruebas existentes de `IMP22-T02` cubren el camino `restarting` + reconexión y el refresco directo.
- **No cubierto aquí:** prueba real del reinicio gestionado Windows (`managed=True`, `apply-update.ps1`) y E2E completos corresponden a `IMP22-T01`/`IMP22-T03`.
