# IMP-T02 — Contratos regenerados + Auth/Header/Footer/Navegación e Inicio

- **Bloque:** `P-05-IMP` · **Depende de:** `IMP-T01` · **Rol:** Developer + Designer · **Riesgo:** 2
- **Criterios:** `CA-05` (contratos), `CA-06` (≥14 pruebas frontend) · **Estado:** `PENDIENTE` · **Fecha:** `2026-11-23`

## 1. Objetivo
1. Regenerar `openapi-v1.json`, `frontend/src/shared/api/schema.ts` y `contracts-manifest.json` tras los cambios de IMP-T01; `export-contracts.py --check = 0` y guardia SHA-256 en verde.
2. **Auth sin vista fantasma:** `AuthProvider` limpia token, `isAuthenticated=false` y `user=null` ante `401`; mientras `useMe()` resuelve con token inicial, mostrar carga y **nunca** renderizar una vista protegida con `user=null`. `RequireAuth` redirige a `/login`.
3. **`/login` dedicado sin `<Sidebar />`**: superficie limpia y centrada (Dirección A, 0 gradientes), con `Topbar` y `Footer`. Sin sesión, cualquier ruta redirige a `/login`.
4. **Topbar:** retirar el selector de idioma; reemplazar el avatar estático por `[👤 Login]` (sin sesión) o `[👤 Display Name]` con menú accesible (rol `Administrador`/`Usuario`, enlace a Configuración y Cerrar sesión → `/login`). Teclado, `Escape` y cierre al clic fuera.
5. **Footer global** en `/login` y autenticado con selector accesible `Español / English` y persistencia.
6. **Navegación e Inicio:** retirar `Perfiles` de `NAV_ITEMS` y rutas (`/profiles` redirige a `/library`); `HomeView` real consume `GET /api/v1/receipts/summary` con tarjetas (totales, boletas, facturas, por moneda), tabla de recientes y accesos rápidos, con estados normal/vacío/carga/error.

## 2. Verificación
Tester re-collect con `archivo::test` para **CA-06 ≥ 14**, 0 fallos; CA-05 sin drift; `pnpm test/typecheck/lint/build` y higiene 0 tras cada escritura. Sin gradientes, WCAG AA y paridad ES/EN.

## 3. Límites
Sin Docker, LLM reales, push, `%TEMP%`, rutas de host, `RIESGO ACEPTADO` sin `G-10` ni commits sin reportes. No iniciar IMP-T03.
