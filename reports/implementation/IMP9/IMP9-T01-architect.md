# IMP9-T01 — Cierre del Architect — Sesión de 8 h y «Seleccionar archivos»

- **Bloque:** `P-05-IMP9` (correctivo solicitado por Lino) · **Tarea:** `IMP9-T01` · **Riesgo:** 2
- **HEAD:** `dec6694` (+ loop LOW `605ab24`) · **Base:** `70acfec` · **Fecha:** `2026-12-02` · **P4 = 0**
- **Dictamen:** **`PASSED`**

## Causas raíz corregidas
1. **Cierre de sesión en lotes largos:** el token/cookie duraban 15 minutos fijos y no había refresco; el primer `401` cerraba sesión y el login volvía siempre a Inicio, perdiendo el contexto de `/import-review`.
   - **Fix:** `TOKEN_TTL_SECONDS = 8 h` (28 800 s) aplicado a `exp`, `expires_in` y `Max-Age`; `RequireAuth` guarda `pathname + search`, `LoginRoute` vuelve a esa ruta tras el login y `safeInternalPath` rechaza rutas externas, barras invertidas y caracteres de control.
2. **Aviso de Chrome al importar:** el diálogo «¿Enviar todos los archivos…?» es el aviso nativo de `webkitdirectory`; con el modal solo-carpeta aparecía en cada lote.
   - **Fix (decisión de Lino):** se restauró «Seleccionar archivos» (`multiple accept`) junto a «Seleccionar carpeta», con resumen por origen, checkbox de subcarpetas solo para carpeta y una pista de que la selección de archivos evita ese aviso.

## Verificación
- Backend **694+694** canónico/invertido; prueba de `expires_in=28800`, `Max-Age=28800` y `exp−iat=28800`.
- Frontend **421/421**; retorno a `/import-review`, rutas externas ignoradas y login directo a `/`.
- Gate E2E **65/65** (S56 con subida real de archivos sueltos y S63 con expiración simulada + recuperación del lote), 0 `pageerror`, 0 HTTP 5xx.
- `ruff`/`mypy --strict`/`tsc`/`eslint`/`build` 0; contratos 0 drift/guardia 4/4; higiene 0; teardown 0.

## Residuales (diferidos a `P-05b`, sin `G-10`)
- Título del modal «Importar carpeta» (copy neutral pendiente) y regla opcional de `/login` en `safeInternalPath`.
- Sin *idle timeout* adicional: la sesión dura 8 h desde el login; sesiones inactivas no se renuevan.
- `S63` simula el vencimiento borrando la cookie (no espera 8 h reales).

- Architect: `architect` (OpenCode Harness) · `2026-12-02`
