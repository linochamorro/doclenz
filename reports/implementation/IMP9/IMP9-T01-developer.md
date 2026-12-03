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

## 10. E2E — `S56` de dos orígenes y `S63` de sesión de jornada

- **Base Git:** `d888787` (`feat(IMP9-T01): restore multi-file import alongside folder selection`), sin `git push`.
- **Alcance:** solo `tests/e2e/battery.py` (+ este reporte y `reports/implementation/IMP9/evidence/IMP9-T01-e2e-*`). Sin `backend/`, `frontend/src/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `temporary/`, `IMP/` ni `IMP2/`. Sin dependencias, sin Docker, sin datos reales.
- **Muletas:** 0 `page.route`, 0 `context.route`, 0 mocks/overrides, 0 `force`, 0 `nth()` posicional. Ningún escenario se declara `PASSED` por una aserción de ausencia: las ausencias exigidas (`sin checkbox`, `sin error de carpeta`, `0 peticiones`) acompañan siempre a un efecto positivo verificado (resumen real, fila restaurada, URL final, cookie real).

### 10.1 Adaptación de `S56` (`IMP8 CA-04` → `IMP9 CA-04`)

El escenario ya no puede afirmar que el modal es «solo de carpeta»: el producto restaurado expone dos orígenes con el mismo peso visual. Se reescribió como `s56_import_origins` y se reintrodujo el helper:

```python
def _select_import_files(page, paths):
    page.locator('[data-testid="import-files-input"]').set_input_files([str(p) for p in paths])
```

| Bloque | Verificación real |
|---|---|
| Controles | `Seleccionar archivos` y `Seleccionar carpeta` existen una vez y son visibles; ambos inputs son `type=file` + `multiple`; el de carpeta lleva `webkitdirectory`; el de archivos **no** y declara `accept=".pdf,.png,.jpg,.jpeg,.webp"` |
| Pistas | Dos `.import-origin-note`: `#import-folder-hint` conserva «confirmación local» y `#import-files-hint` añade «Evita la confirmación del navegador»; cada botón apunta a su pista con `aria-describedby` |
| Archivos sueltos | `[factura_pdf, boleta_png, text_txt]` → grupo `Archivos seleccionados` con «Archivos soportados: 2» e «Archivos ignorados: 1», sin «Carpeta:», sin `role=alert`, sin el texto «no corresponde a una carpeta válida», sin checkbox de subcarpetas y con límites 200 / 50 MB / 512 MB **sin** «5 niveles» |
| Carpeta | Carpeta temporal propia con los mismos 3 archivos → «Carpeta: {nombre}», 2 soportados + 1 ignorado, checkbox `#import-folder-recursive` visible y límites con «5 niveles»; la ruta manual sigue plegada y vacía |
| Cierre | `Cancelar` desmonta el diálogo, deja `import_requests == []` y `_total` sin cambios |

El `data-testid` del Gate (`import-folder-input`) se conserva y se suma `import-files-input`; no se tocó ningún otro `data-testid` (`import-progress`, `import-duplicate-*`, `import-save-blocked`).

### 10.2 `S63` — sesión de 8 h, `401` real y retorno al lote

Escenario nuevo `s63_session_recovery` (sin esperas artificiales):

1. **Login por UI** con captura de la respuesta real `POST /api/v1/auth/login`: `status=200`, `expires_in == 28800`. El `Set-Cookie` se lee con `response.all_headers()` (ver §10.4) y se parsea **sin devolver el valor**: nombre `doclenz_session`, `Max-Age=28800`, `HttpOnly`, `SameSite=Lax`, `Path=/api/v1`; el detalle exportado marca `value_exposed: false`. Además el contexto confirma la cookie con `httpOnly=True`, `sameSite="Lax"` y `path="/api/v1"`.
2. **Lote real**: carpeta temporal con `factura-sesion.pdf` → `/import-review` con su fila y el resumen en `sessionStorage` (`doclenz.importReviewBatch`), con el `document_id` del lote.
3. **Expiración simulada** (equivalente a que venza `Max-Age`): `context.clear_cookies()` + `page.reload()` → `POST /api/v1/auth/me` responde **401 real**, la app redirige a `/login` y `window.history.state.usr.from == "/import-review"`. No se esperan 8 horas ni se altera el reloj.
4. **Re-login con el mismo usuario** → URL final `/import-review` (no Inicio), fila del lote restaurada y `sessionStorage` con el mismo `document_id`.
5. **Visita directa a `/login`** sin `state.from` → sigue aterrizando en `/`.
6. **Limpieza**: `sessionStorage` sin `doclenz.importReviewBatch` y borrado de los borradores por API; `_total` vuelve al valor inicial.

### 10.3 Gate completo — tabla de corridas

Comando contractual (idéntico en las cuatro corridas):

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP9/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP9-T01-e2e
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

| # | Nodos | Resultado | Duración | Causa / nota | Evidencia |
|---|---|---|---|---|---|
| 1 | 65 | **64 passed / 1 failed** | `295.41 s` | `S63`: `Set-Cookie vacío`. Causa raíz: `response.headers` del navegador omite `Set-Cookie` por seguridad | `IMP9-T01-e2e-loop1-gate-failed.txt` |
| 2 | 65 | **65 passed / 0 failed** | `320.13 s` | Se cambia a `response.all_headers()`; verde tras la corrección | `IMP9-T01-e2e-loop2-gate.txt` |
| 3 | 65 | **65 passed / 0 failed** | `314.38 s` | Ajuste de detalle: `row_restored` se capturaba tras navegar a `/` (salía `False` aunque la aserción pasaba) y `me_statuses` mezclaba el 401 con los 200 posteriores; se congelan ambas fotos | (*superada por la final*) |
| 4 | 65 | **65 passed / 0 failed** | `291.12 s` | Corrida final sobre el árbol exacto que se commitea (solo cambió el literal de higiene de §10.4) | `IMP9-T01-e2e-gate.txt`, `IMP9-T01-e2e-results.json` |

- **Nodos:** 63 `SCENARIOS` (`S00`–`S29`, `S31`–`S63`) + `S30` + `test_e2e_screenshots` = **65**; cuadra con `SCENARIOS` (63) + `S30` + capturas.
- **Resultado batería:** `counts = {total: 64, passed: 64, failed: 0, screenshots: 16}` (`S00`–`S63`).
- **Escenarios nuevos/adaptados:** `S56 PASSED` (3.44 s) y `S63 PASSED` (5.00 s); `S57`–`S62`, `S30` y capturas sin cambios y en verde.

### 10.4 Fallos y causas raíz (loop 1/3)

| ID | Síntoma | Causa raíz | Corrección |
|---|---|---|---|
| `E2E-IMP9-01` | `S63` falla con `AssertionError: Set-Cookie vacío` | En Playwright, `response.headers` **excluye** las cabeceras de seguridad tipo `Set-Cookie`; la cabecera real solo aparece en `response.all_headers()` | `login_response.all_headers().get("set-cookie")` + selección de la línea `doclenz_session=…` y parseo de atributos sin exponer el valor |
| `E2E-IMP9-02` | `details.return_to_interrupted_route.row_restored = False` con el escenario en verde | El detalle se calculaba con un locator ya desmontado (después de navegar a `/`), no en el momento de la aserción | Se congela `restored_rows = restored_row.count()` justo tras la aserción y `expiry_me_statuses = list(me_statuses)` antes del re-login |
| `E2E-IMP9-03` | `check-hygiene.py` marca `tests/e2e/battery.py: host path` (falso positivo) | Los comentarios citaban `auth/me` con barra inicial, dos segmentos POSIX que el escáner interpreta como ruta del host | Se normalizan a `POST /api/v1/auth/me` (misma ruta que consume el Gate), sin cambios de comportamiento |

No hubo defectos de producto: los tres hallazgos son del arnés/evidencia. Ningún escenario se relajó para pasar.

### 10.5 Consola, red y teardown

| Comprobación | Resultado |
|---|---|
| `S55` (salud global dentro de la corrida) | `console_errors: 0`, `page_errors: 0`, `http_5xx: 0` |
| Consola final acumulada | 75 eventos, **los 75** `Failed to load resource` (4xx esperados: 66×401, 4×404, 2×415, 3×422); **0** `console.error` de la app, **0** `pageerror` |
| Red | **0** respuestas HTTP 5xx; los 401 incluyen los `auth/me` de expiración simulada y los `auth/login` fallidos de `S04` |
| Teardown | `port 8000: 0 listeners`, `port 5173: 0 listeners`, `workdir removed: yes`, capturas reescritas: solo las 2 del Visor |
| `docs/images/` | restaurado tras la corrida (`git checkout -- docs/images`); 16 capturas verificadas, 2 renovadas y devueltas a su versión versionada |
| `temporary/`, `IMP/`, `IMP2/` | intactos (sin cambios en Git) |
| `python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** |

Evidencias de la corrida final: `IMP9-T01-e2e-gate.txt` (pytest normalizado a `<PROJECT_ROOT>`), `IMP9-T01-e2e-results.json`/`.txt`, `IMP9-T01-e2e-console.json`/`.txt`, `IMP9-T01-e2e-green.txt` e `IMP9-T01-e2e-hygiene.txt`. `S29` genera además `IMP5-T04-dev-bootstrap.json`/`.txt` en el directorio de evidencias vigente (comportamiento preexistente del escenario). En `IMP9-T01-e2e-loop1-gate-failed.txt` se normalizó un único acento degradado por la página de códigos de la consola (`Ý` → `í`) sin alterar el mensaje.

### 10.6 Residuales

- Los 404 de red de la corrida final son `documents/{id}` y `documents/{id}/preview` de escenarios preexistentes que borran un comprobante abierto en el visor; no provienen de `S56` ni de `S63`.
- `S63` simula el vencimiento borrando la cookie (el `401` es real); no espera 8 horas ni manipula relojes, y no cubre un refresco silencioso porque el producto no lo tiene (`IMP9-T01` parte A).
- El aviso nativo de Chrome al elegir carpeta no puede automatizarse: el Gate verifica la explicación en la UI y el origen alternativo «Seleccionar archivos», no el diálogo del navegador.


- Developer (OpenCode Harness, sesión hija) · `2026-12-02`
