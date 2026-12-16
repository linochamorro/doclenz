# IMP22-T02 — Designer: versión en el Footer global y polling de reconexión

- **Paquete:** `docs/sdd/packages/P-05-IMP22-windows-managed-update-and-footer-version.md`
- **Base:** `01050b0` · **Riesgo:** 2 · **Fecha:** `2026-12-16`
- **Ámbito exclusivo:** `frontend/src/features/shell/Footer.tsx`, `frontend/src/features/settings/components/SystemTab.tsx` (solo polling/reconexión y refresco del health), `frontend/src/shared/api/{hooks.ts,endpoints.ts,v1-planned-types.ts}` (si hace falta), `frontend/src/shared/i18n/dictionaries.ts`, `frontend/src/styles.css`, `tests/frontend/`, `docs/architecture/04-api-and-component-contract.md`, `reports/implementation/IMP22/IMP22-T02-*` y `evidence/IMP22-T02-*`.
- **No tocar:** `backend/`, `tools/`, `VERSION`, `frontend/package.json`, `pnpm-lock.yaml`, `frontend/src/shared/api/schema.ts`, `tests/unit`, `tests/integration`, `tests/e2e`, `docs/sdd/`, `STATE.md`, `dist-releases/`, `temporary/`.
- **Gates:** `temporary/` ausente y NO recrearlo; `tests/.tmp/` ausente al terminar; `G-12` cerrado; datos sintéticos. **P4:** en docs/evidencias escribe `api/v1/health` sin `/` inicial y evita rutas del host; `check-hygiene.py=0` al cierre.

## CA-02 — `DocLenz v<version>` en el Footer de TODAS las páginas
- Backend (T01, en paralelo) añadirá `version: string` a `GET api/v1/health` (público). Tipa `HealthResponse` en `v1-planned-types.ts` (`status`, `db_backend`, `llm_enabled`, `version`) y añade `health` a `endpoints.ts` (`route("health")`).
- Hook de salud (p. ej. `useHealthVersion` en `hooks.ts`, clave `keys.health = ["health"]`): `GET api/v1/health` con `request`, `retry: false` y sin bloquear la UI; expone `version`. Fallback limpio mientras carga/falla: versión de build del frontend (lee `frontend/package.json` vía import JSON con `resolveJsonModule: true`, o constante sincronizada; no debe quedar obsoleta). Refresco al reconectar/actualizar: invalida `keys.health` desde `SystemTab` al confirmar `applied`/nueva versión y/o `refetchInterval` moderado + `refetchOnWindowFocus`; al volver el servidor nuevo el Footer debe mostrar la versión nueva sin recargar.
- `Footer.tsx`: muestra siempre `DocLenz v<version>` (p. ej. `DocLenz v1.0.1`) en un elemento discreto y legible (`data-testid="footer-version"`; `aria-label` traducido o texto visible) junto al selector ES/EN (`language-switch`), en **todas** las rutas incluida `/login` (sin sesión), Claro/Oscuro. Estructura/estilos en `styles.css`: footer en dos extremos o centrado con separación, `flex-wrap`/`min-width: 0`, sin desborde en 360 px; **no romper la vista de 1 pantalla sin scroll de `/login`** en 1366×768 ni 1440×900 (no aumentar la altura del footer de forma que aparezca scroll; puede reutilizar la misma altura mínima de 48 px).
- No añadir gradientes; contraste WCAG AA en ambos temas; foco/teclado del selector intactos; textos ES/EN existentes o nuevas claves en paridad tipada.

## CA-01 frontend — Polling de reconexión tolerante
- En `SystemTab.tsx`: mantén la verificación de versión (`L05`: no declarar `applied` hasta que `current_version` reconsultado coincida con `restartTargetVersion`), amplía la ventana a ~90 s con intervalo ~1.5 s (`UPDATE_HEALTH_POLL_INTERVAL_MS = 1500`, `UPDATE_HEALTH_POLL_MAX_ATTEMPTS = 60` o equivalente 90 s) y asegura que un `fetch` rechazado / error de red transitorio durante el reinicio **no** marque error prematuro: se sigue sondeando hasta el máximo; `restartTimeout` solo al agotar los intentos. Al confirmar la versión nueva, invalida `keys.health` para refrescar el Footer (si el Footer usa esa clave).
- Actualiza pruebas existentes de `imp20-t02-update-ui`/`imp20-t02-loop2` afectadas por constantes/tiempos sin debilitar aserciones; añade pruebas de fallos transitorios de red (fetch rechazado varios ticks y luego 200/versión nueva) y de refresco de versión en Footer.

## Pruebas y verificación
- **TDD RED→GREEN** en `tests/frontend/` (nueva `imp22-t02-footer.test.tsx` + ampliaciones): Footer en `/login` y ruta autenticada mostrando `DocLenz v<version>` desde `/health` (mock), fallback antes de cargar/error, cambio de versión tras reconexión/refetch, ES/EN, 360/estilos; polling tolerante a red caída y timeout final; regresiones `App`/`i18n`/`imp-t02-auth-ux`/`imp17-t02-login`/`imp20-*` actualizadas sin debilitar.
- `pnpm --dir frontend typecheck`, `lint`, `build`, `test` completos en verde; `check-hygiene.py=0`; `temporary/` y `tests/.tmp/` ausentes.
- Revisión visual con `impeccable` (si engine 0.1.5 no está, procedimiento manual documentado): `/login` y una página autenticada, Claro/Oscuro, 1366×768, 1440×900, 360×800; verifica `scrollHeight <= innerHeight` en `/login` y 0 overflow horizontal; capturas/mediciones `IMP22-T02-*` con datos sintéticos (sin rutas del host).
- Actualiza `docs/architecture/04-api-and-component-contract.md` con §24 (Footer con versión + polling tolerante y contrato `health.version` en UI).
- Reporte `reports/implementation/IMP22/IMP22-T02-designer.md`.

Responde con: estado, archivos, RED/GREEN, suite/estáticos, capturas/mediciones e higiene, y riesgos.
