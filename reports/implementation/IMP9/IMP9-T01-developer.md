# IMP9-T01 — Developer · sesión de 8 h y retorno a la ruta interrumpida

- **Bloque:** `P-05-IMP9` · **Tarea:** `IMP9-T01` (parte A) · **Rol:** `developer` · **Fecha:** `2026-12-02`
- **Base Git:** `70acfec` (`docs(P-05-IMP8): cierra accesos rapidos, progreso vivo y campos completos`), sin `git push`.
- **Alcance:** parte A del contrato — TTL de sesión de 8 h y regreso a la ruta interrumpida. El modal de importación (parte B) queda **intacto** para el Designer. Sin tocar `tests/e2e/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `temporary/`, `IMP/` ni `IMP2/`.
- **P4 = 0** · 100 % datos sintéticos · Sin dependencias nuevas · Sin Docker · Sin APIs LLM · Sin `G-10`.

## 1. Causa raíz confirmada

1. **Backend:** `TOKEN_TTL_SECONDS = 15 * 60` (900 s) alimentaba el claim `exp`, el `expires_in` de la respuesta y el `max_age` de la cookie `doclenz_session`. No existe refresco: cuando un lote de OCR supera los 15 min, la siguiente petición devuelve `401`, `client.ts` notifica `onUnauthorized` y `AuthProvider` limpia la sesión.
2. **Frontend:** `RequireAuth` redirigía a `/login` sin conservar la ubicación y `LoginRoute` volvía siempre a `/`. Aunque `sessionStorage` (`doclenz.importReviewBatch`) sobrevive, el usuario aterrizaba en Inicio y perdía el acceso directo a `/import-review` con su lote.

Reproducción RED: la prueba backend midió `expires_in = 900`; las pruebas frontend vieron `state.usr.from = undefined` y ninguna vista de «Revisión de lote» tras el login.

## 2. Cambios implementados

### 2.1 Backend

| Archivo | Cambio |
|---|---|
| `backend/app/modules/auth/routes.py` | `TOKEN_TTL_SECONDS = 8 * 60 * 60` (28 800 s) |

Una sola constante sigue alimentando las tres superficies, por lo que quedan alineadas sin duplicar valores:

- claim `exp = now + TOKEN_TTL_SECONDS`;
- `LoginResponse.expires_in = TOKEN_TTL_SECONDS`;
- `Set-Cookie: doclenz_session …; Max-Age=TOKEN_TTL_SECONDS`.

No se modificó `session_version`, CSRF/`Origin`, `HttpOnly`, `SameSite=Lax`, `Secure`, `Path=/api/v1`, algoritmo ni formato del token.

### 2.2 Frontend

| Archivo | Cambio |
|---|---|
| `frontend/src/features/auth/RequireAuth.tsx` | Captura `useLocation()` y navega a `/login` con `state={{ from: pathname + search }}` usando `replace` |
| `frontend/src/App.tsx` | `LoginRoute` lee `location.state.from`, valida que sea ruta interna y vuelve a ella tanto si ya hay sesión como tras `onSuccess`; sin `from` vuelve a `/` |

Guardia anti open-redirect (`safeInternalPath`): solo acepta `string` que empiece por `/` y **no** por `//`. Cualquier otro valor (`undefined`, `https://…`, `//evil…`) cae en `/`. Se conserva el `replace` para que «atrás» no vuelva al formulario de login.

### 2.3 Documentación

`docs/architecture/04-api-and-component-contract.md`: nota «Sesión de jornada (`IMP9-T01`)» con el TTL, las tres superficies alineadas y la ausencia de refresco silencioso; el contrato de sesión del frontend documenta la ruta de origen, la validación de rutas internas y el retorno tras el login.

## 3. TDD — RED → GREEN

### 3.1 RED real

| Suite | Comando | Resultado |
|---|---|---|
| Backend | `uv run --project backend python -m pytest -c backend/pyproject.toml tests/integration/test_auth_rbac.py -k workday_session -q --no-header` | **1 failed**: `assert 900 == 28800` |
| Frontend | `pnpm --dir frontend test -- --run ../tests/frontend/imp9-t01-session-return.test.tsx` | **2 failed / 3 passed**: `state.usr.from` es `undefined`; no aparece «Revisión de lote» |

Evidencia: `reports/implementation/IMP9/evidence/IMP9-T01-dev-session-red.txt`.

### 3.2 GREEN

| Suite | Comando | Resultado |
|---|---|---|
| Backend focalizado | igual al RED | **1 passed / 0 failed** |
| Frontend focalizado | igual al RED | **5 passed / 0 failed** |

### 3.3 Cobertura añadida

Backend (`tests/integration/test_auth_rbac.py`, `test_login_issues_a_workday_session_of_eight_hours`):

- `expires_in == 28_800`;
- `Set-Cookie` contiene `Max-Age=28800`, `HttpOnly`, `SameSite=Lax`, `Path=/api/v1`;
- el JWT decodificado cumple `exp - iat == 28_800` con `iss`/`aud` exigidos.

Frontend (`tests/frontend/imp9-t01-session-return.test.tsx`, 5 casos):

1. ruta protegida sin sesión (`/import-review?batch=sintetico-1`) → `/login` con `state.from` que incluye `pathname + search`;
2. login correcto → vuelve a `/import-review` y **conserva el resumen del lote** de `sessionStorage` (fila sintética visible);
3. `from` externo `https://evil.example/steal` → se ignora y va a `/`;
4. `from` externo `//evil.example/steal` → se ignora y va a `/`;
5. visita directa a `/login` → sigue volviendo a `/`.

No había pruebas legacy que asumieran 900 s: la búsqueda en `tests/` solo encontró `max-age=0` (logout) y `expires_in: 3600` en mocks de frontend que no validan el TTL real.

## 4. Verificación backend

```text
uv run --project backend python -m pytest -c backend/pyproject.toml tests/unit tests/integration tests/evals -q --basetemp tests/.tmp/pytest-imp9-t01-canonical
```

| Orden | Resultado |
|---|---|
| Canónico (`unit`, `integration`, `evals`) | **694 passed, 3 skipped, 0 failed** en `452.15 s` |
| Invertido (`evals`, `integration`, `unit`) | **694 passed, 3 skipped, 0 failed** en `395.51 s` |

Evidencias: `IMP9-T01-dev-session-backend-canonical.txt` e `IMP9-T01-dev-session-backend-inverted.txt` (rutas del host normalizadas a `<PROJECT_ROOT>`).

## 5. Verificación frontend

| Comando | Resultado |
|---|---|
| `pnpm --dir frontend test -- --run` | **51 archivos / 409 tests passed / 0 failed** (línea base 404 + 5 nuevas) |
| `pnpm --dir frontend typecheck` | **0 errores** |
| `pnpm --dir frontend lint` | **0 errores** |
| `pnpm --dir frontend build` | **OK** (solo el aviso preexistente de chunk > 500 kB) |

Evidencias: `IMP9-T01-dev-session-frontend-suite.txt`, `IMP9-T01-dev-session-static-frontend.txt`.

## 6. Estáticos, contratos e higiene

| Comprobación | Resultado |
|---|---|
| `uv run ruff check .` (backend) | **0** |
| `uv run mypy --strict` (backend) | **0** en 87 archivos |
| `python tools/scripts/export-contracts.py --check` | **0 drift** |
| `tests/unit/test_contract_guard.py` | **4 passed** |
| `python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** |

Evidencias: `IMP9-T01-dev-session-static-backend.txt`, `IMP9-T01-dev-session-contracts.txt`, `IMP9-T01-dev-session-hygiene.txt`.

**Nota de higiene:** `check-hygiene.py` marcó dos rutas `auth/login` sin prefijo en `IMP9-T01-task.md` e `IMP9-T02-task.md` como «host path» (falso positivo del patrón POSIX). Se normalizaron a la ruta real `POST /api/v1/auth/login`, que además es la que consume el Gate E2E; sin cambios de alcance.

## 7. Archivos tocados

| Archivo | Cambio |
|---|---|
| `backend/app/modules/auth/routes.py` | TTL de 28 800 s |
| `frontend/src/features/auth/RequireAuth.tsx` | `state.from` con `pathname + search` |
| `frontend/src/App.tsx` | retorno validado a la ruta interna de origen |
| `tests/integration/test_auth_rbac.py` | Prueba RED→GREEN del TTL de 8 h |
| `tests/frontend/imp9-t01-session-return.test.tsx` | 5 casos de retorno y anti open-redirect |
| `docs/architecture/04-api-and-component-contract.md` | Contrato de sesión de jornada y retorno |
| `reports/implementation/IMP9/IMP9-T01-task.md`, `IMP9-T02-task.md` | Ruta canónica `/api/v1/auth/login` (higiene) |
| `reports/implementation/IMP9/IMP9-T01-developer.md` | Este reporte |
| `reports/implementation/IMP9/evidence/IMP9-T01-dev-session-*` | RED, suites, estáticos, contratos e higiene |

## 8. Notas para el Designer (`IMP9-T01` parte B)

- El modal de importación no se tocó: `ImportFolderDialog.tsx`, `importFolder.ts`, i18n y pruebas `imp8-*` quedan como estaban.
- La clave `doclenz.importReviewBatch` y el contrato de `ImportFolderSummary` no cambian; `/import-review` sigue hidratando el lote al montar.
- `RequireAuth` ahora añade `state` de navegación (no afecta visualmente a `/login`). Si la parte B añade navegación propia, conserva `replace` para no dejar el login en el historial.

## 9. Notas para el paso E2E (sin tocar `tests/e2e/`)

- Aserción de TTL: `POST /api/v1/auth/login` responde `expires_in = 28800` y `Set-Cookie` incluye `Max-Age=28800`.
- Para simular la expiración con 8 h de TTL no se puede esperar: borra las cookies del contexto (`context.clearCookies()`), abre o recarga `/import-review` con un resumen en `sessionStorage` (`doclenz.importReviewBatch`), verifica el `401` → `/login`, inicia sesión y comprueba que vuelve a `/import-review` con el resumen restaurado.
- Ruta exacta del endpoint: `/api/v1/auth/login` (evita el falso positivo de higiene en la documentación del escenario).
- El `state.from` se persiste en `window.history.state.usr.from`; úsalo solo como diagnóstico, no como contrato de producto: el contrato visible es la URL final `/import-review`.
- Escenario C del contrato (`S56` + sesión) queda pendiente para ese paso; no se modificó el Gate ni sus `data-testid`.

- Developer (OpenCode Harness, sesión hija) · `2026-12-02`
