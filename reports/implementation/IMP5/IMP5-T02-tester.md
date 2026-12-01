# IMP5-T02 — Tester: verificación independiente (contratos, Cookie `HttpOnly` única, visor y cuota)

- **Bloque:** `P-05-IMP5` · **Tarea:** `IMP5-T02` · **Riesgo:** `2`
- **Rol:** `Tester` independiente (sesión hija separada, OpenCode Harness)
- **HEAD verificado:** `550bc3c` (`feat(IMP5-T02): cookie HttpOnly unica, visor auto-cargado y cuota real`)
- **Base de la tarea:** `1487c58` · **Fecha:** `2026-12-01` · **P4 = 0**
- **Datos:** 100 % sintéticos · Sin Docker · Sin LLM reales · Sin dependencias nuevas · Sin `%TEMP%` · `temporary/` intacto · 0 `git push`
- **Dictamen:** **CONFORME / PASSED** — `CA-04` y `CA-05` verificados con efecto real en vivo (23/23 checks) y estática; 0 fallos bloqueantes, 0 `RIESGO ACEPTADO`, sin `G-10`.

---

## 1. Alcance y método

**Leído:**

- Gobernanza y contratos: `AGENTS.md`, `STATE.md`, `.agents/roles/tester.md`, `docs/sdd/packages/P-05-IMP5-full-audit-remediation.md` (`IMP5-T02`, `CA-04`, `CA-05`).
- Encargo y entregas: `reports/implementation/IMP5/IMP5-T02-task.md`, `IMP5-T02-developer.md`, `IMP5-T02-designer.md`.
- Hallazgos de origen: `reports/verification/P05-IMP4-full-audit-architect.md` (`T07-A01`, `T07-A02`, `T07-A05`, `T07-M01`, `T07-M02`, `T07-M06`, `T07-B04`, `T07-A07`, `D07/D09`).

**Método:**

1. Verificación de `HEAD` y del diff `1487c58..550bc3c` (49 archivos, 0 en `backend/`).
2. Ejecución independiente de contratos congelados (`export-contracts.py --check`), guardia SHA-256, recálculo propio de hashes, conteo de `operationId` y contraste `openapi-v1.json` ↔ `schema.ts` ↔ `v1-planned-types.ts`.
3. Verificación en vivo con **Playwright CLI real** (Chromium, canal `msedge`) sobre **Uvicorn + Vite reales** arrancados con `tests/e2e/support/runtime.py` (`start_environment()`), SQLite aislada en `tests/.tmp`, seed sintético de `admin`/`user`, `LLM_ENABLED=false`, **0 mocks, 0 `page.route`**. Script efímero en `temporary/imp5-t02-tester/live_check.py`; **no se editó nada de `tests/`**.
4. Fixture sintético propio: PDF de 2 páginas con capa de texto y token único `ZZQXN2026` en la página 2 (818 054 bytes, `sha256 91721cb8…e9c845`), más el `boleta-sunat.png` sintético del harness para el segundo documento.
5. Re-ejecución independiente de la suite frontend, `typecheck`, `lint` y `build`; re-colecta aritmética de pruebas nuevas por `archivo::test`.
6. Comprobación de alcance, higiene (`check-hygiene.py` tras cada evidencia), secretos, teardown y Git.

---

## 2. Veredicto por criterio

| Criterio | Resultado | Evidencia principal |
|---|---|---|
| `CA-04` — contratos 0 drift, guardia `4/4`, 0 warnings de `operation_id` | **PASSED** | `export-contracts.py --check` → `Contratos sincronizados y hashes válidos`, exit 0; `test_contract_guard.py` → **4 passed**; 26 paths / 32 operaciones / **32 `operationId` únicos / 0 duplicados**; SHA-256 recalculado coincide para `openapi-v1.json` y `schema.ts` |
| `CA-05` — Cookie `HttpOnly` única, visor (`A01`/`A02`/`A05`/`M01`/`M02`/`M06`/`B04`), cuota real sin `403`, `≥ 12` pruebas | **PASSED** | 23/23 checks en vivo **sin mocks** + **20 pruebas frontend nuevas** (10 auth/cuota + 10 visor) + suite **258/258** |
| Contratos congelados coherentes backend ↔ frontend | **PASSED** | `chunk_index: number` (required) en `SearchResult` y `Citation` en OpenAPI, `schema.ts` y `v1-planned-types.ts`; `QuotaResponse` con `used_bytes`/`quota_bytes`/`used_mb`/`quota_mb`/`usage_ratio`/`alert_threshold`/`blocked` en las tres capas |
| Calidad estática frontend | **PASSED** | `pnpm test -- --run` **34 archivos / 258 passed / 0 failed**; `tsc --noEmit` 0; `eslint src` 0; `vite build` 0 (2243 módulos) |
| Alcance, higiene y teardown | **PASSED** | `check-hygiene = 0` (P4 = 0); 0 cambios en `backend/`, `tests/e2e/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `IMP/`, `IMP2/`; 0 listeners 8000/5173; 0 procesos propios; `temporary/` intacto; 0 remotos / 0 push |

**Conclusión:** `IMP5-T02` cumple `CA-04` y `CA-05` con efecto real verificado en navegador. Sin fallos que bloqueen.

---

## 3. `CA-04` — Contratos congelados

| Comprobación | Resultado | Evidencia |
|---|---|---|
| `export-contracts.py --check` | **exit 0**, sin drift, «Contratos sincronizados y hashes válidos» | `IMP5-T02-tester-contracts.txt` |
| Guardia SHA-256 (`tests/unit/test_contract_guard.py -q`) | **4/4 passed** | `IMP5-T02-tester-contracts.txt` |
| `operationId` duplicados | **32 totales / 32 únicos / 0 duplicados** (26 paths) | `IMP5-T02-tester-contracts.txt` |
| `contracts-manifest.json` | SHA-256 recalculado por el Tester: **coincide** en `docs/architecture/openapi-v1.json` y `frontend/src/shared/api/schema.ts` | `IMP5-T02-tester-contracts.txt` |
| `chunk_index` en `SearchResult`/`Citation` | Presente y `required` en OpenAPI y en `schema.ts`; `chunk_index: number` en `v1-planned-types.ts` (`:196`, `:234`) | `IMP5-T02-tester-contracts.txt`, `IMP5-T02-tester-static-source.txt` |
| `QuotaResponse` coherente | `alert_threshold`, `blocked`, `quota_bytes`, `quota_mb`, `usage_ratio`, `used_bytes`, `used_mb` en OpenAPI, `schema.ts` y alias `Frozen["QuotaResponse"]`; servido en vivo con `used_mb = 0.8` | `IMP5-T02-tester-contracts.txt`, `IMP5-T02-tester-live.json` |
| Warnings de OpenAPI | 0 (no aparece advertencia de `operation_id` duplicado al generar/validar) | `IMP5-T02-tester-contracts.txt` |

**Nota de alcance:** el commit no regenera contratos (T01 ya los sincronizó); la verificación confirma que siguen sincronizados y que el frontend consume el DTO correcto.

---

## 4. `CA-05` — Verificación en vivo (Playwright CLI real, 0 mocks)

Corrida única: **23 checks / 23 PASSED / 0 FAILED**, 61.3 s, Uvicorn + Vite reales, SQLite aislada, `LLM_ENABLED=false`, Chromium (canal `msedge`). Detalle completo en `IMP5-T02-tester-live.txt` / `.json`.

### 4.1 Cookie `HttpOnly` única (`D07`/`D09`)

| Comprobación | Resultado en vivo |
|---|---|
| Cookie de sesión | `doclenz_session` con `httpOnly: true`, `sameSite: Lax`, `path: /api/v1`; `secure: false` en HTTP local |
| `localStorage` | \(0\) `access_token`, \(0\) `doclenz.session`, \(0\) valores tipo JWT; única clave `doclenz.theme` |
| `auth/me` sin Bearer | 200 desde el contexto del navegador y desde `fetch` del propio navegador (cookie); usuario `admin` |
| Recarga | F5 en `/` mantiene la sesión y el header de usuario; no redirige a `/login` |
| Cabeceras enviadas | **69 peticiones a la API, 0 con `Authorization`** (ningún Bearer en el navegador) |
| Logout | Menú → *Cerrar sesión* llama al logout, redirige a `/login`, jar de cookies vacío y `auth/me` responde **401** después |
| Guardia de rutas | `/library` accesible con cookie; tras logout `/library` vuelve a `/login` |

> El único `401` observado es el `auth/me` **anónimo** de la primera carga de `/login` (comportamiento esperado de `AuthProvider`, que siempre resuelve la sesión). **0 respuestas `403`** en toda la corrida.

### 4.2 Visor (`A01`/`A02`/`B04`/`M01`/`M02`/`M06`)

| ID | Comprobación | Resultado en vivo |
|---|---|---|
| `A01` | Abrir `<UI>/documents/:id` **sin clic** en «Imagen» | Imagen real auto-cargada: `naturalWidth = 1190`, `naturalHeight = 1684`; 1 `/preview?page=1` HTTP 200 (598 388 bytes); pestaña «Imagen» `aria-selected=true`; **0** textos «No se encontró el documento»; 0 previews fallidos. Captura `IMP5-T02-tester-A01-auto-carga.png` |
| `A02` | PDF multipágina: pasar a «Página 2» | Petición **`?page=2`** (HTTP 200, 570 147 bytes) con **SHA-256 distinto** al de página 1 (`55e880f9…` vs `6200c574…`); imagen decodificada. Captura `IMP5-T02-tester-A02-pagina2.png` |
| `B04` | Cambiar de página en «Texto OCR» | **0** peticiones `/preview` al alternar páginas 1↔2 en modo texto |
| `M01` | Pestañas separadas | «Imagen»: 1 panel de imagen, **0** `chunk-list`, **1** selector de página. «Texto OCR»: **0** panel de imagen, `chunk-list` con fragmentos de la página, **1** selector único |
| `A05` | Cita de búsqueda | Búsqueda híbrida real devuelve la cita de página 2 con `chunk_index: 0` (DTO). El clic abre `<UI>/documents/:id?page=2&chunk=0`, activa «Texto OCR», «Página 2» con `aria-current=page` y resalta el fragmento correcto (texto con `ZZQXN2026`). El enlace usa el `chunk_index` del DTO: `deriveChunk()` eliminado (`0` ocurrencias). Prueba de no-inferencia: la cita contiene números en el texto (`ZZQXN2026`, `chars 0-150`) que habrían desviado el «último número», y aun así abrió el fragmento `0`. Captura `IMP5-T02-tester-A05-cita-chunk.png` |
| `M02` | Editar → cambiar emisor → Cancelar | Tras Cancelar, el campo vuelve a ser `SPAN` en modo lectura con el valor persistido `Comercial La Esquina S.A.C.`; F5 mantiene el mismo valor y la API real no cambió; «Emisor NO guardado» no aparece en ningún estado |
| `M06` | Navegar de documento A a B | De A (página 2, «Texto OCR») a B (1 página): visor en «Imagen», `?page=1` de B (HTTP 200, 71 535 bytes), imagen `blob:` decodificada, **0** paneles OCR, **0** selectores de página, **0** `chunk-highlight`; no queda estado visible de A |

### 4.3 Cuota real sin `403` (`A07`)

| Comprobación | Resultado en vivo |
|---|---|
| Subida real | Comprobante subido por la UI (DropZone) en estado `draft` (2 páginas) y segundo comprobante sintético por API; navegación al visor correcta |
| Cuota `admin` | `GET <API>/api/v1/settings/quota` = 200 · `used_mb = 0.8` · `quota_mb = 2048` · `usage_ratio = 0.000414` |
| Cuota `user` | Mismo endpoint = 200 · `used_mb = 0.8` (sin `403`) |
| `LibraryView` | Muestra «1 MB de 2048 MB usados (0 %)»; barra con datos reales (0 MB no) |
| `SystemTab` (admin) | Sin `undefined`; usa `settings/quota` para el uso real (7 llamadas en la sesión) y conserva `settings/system` solo para configuración |
| Rol `user` | En `/library` y `/settings`: **0** llamadas a `settings/system`, **0** respuestas `401`/`403` tras autenticarse, cuota real visible; pestaña «Sistema» no visible (`0`) |

Capturas: `IMP5-T02-tester-A07-cuota-library.png`, `IMP5-T02-tester-A07-SystemTab.png`, `IMP5-T02-tester-A07-cuota-user.png`.

### 4.4 Salud global de la corrida

| Comprobación | Resultado |
|---|---|
| HTTP `5xx` | **0** |
| Errores `4xx` inesperados | **0** (los 3 `401` son el `auth/me` anónimo inicial y el posterior al logout; ambos esperados) |
| Previews fallidos | **0** |

---

## 5. Pruebas frontend (re-colecta aritmética)

| Archivo | Pruebas |
|---|---|
| `tests/frontend/imp5-t02-auth-quota.test.tsx` | **10** |
| `tests/frontend/imp5-t02-viewer.test.tsx` | **10** |
| **Total nuevo (`CA-05` ≥ 12)** | **20** |

Re-colectadas por nombre de `it`/`test` (`archivo::test`, sin duplicar) en `IMP5-T02-tester-tests-collect.txt`. Cubren: `credentials: include` en `request`/`requestBlob`, `withCredentials` en XHR, sesión desde `auth/me` sin token local, 401 baja sesión, login/logout, `useQuota` sin `settings/system` para `user`, auto-carga sin clic, `?page=`, separación de pestañas, salto `?page&chunk`, Cancelar y cambio de documento. Además, 11 archivos de regresión fueron migrados de token local a cookie/cuota.

**Suite completa:** **34 archivos / 258 pruebas passed / 0 failed**.

---

## 6. Suites y estáticos (re-ejecutados por el Tester)

| Comprobación | Comando | Resultado |
|---|---|---|
| Suite frontend | `cd frontend && pnpm test -- --run` | **258 passed / 0 failed** (34 archivos) |
| Typecheck | `cd frontend && pnpm run typecheck` | **EXIT 0** (`tsc --noEmit`) |
| Lint | `cd frontend && pnpm run lint` | **EXIT 0** (`eslint src`) |
| Build | `cd frontend && pnpm run build` | **EXIT 0** (2243 módulos) |
| Higiene | `uv run --project backend python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** |

Evidencia: `IMP5-T02-tester-suite.txt`.

---

## 7. Alcance, cambios laterales y teardown

| Comprobación | Resultado |
|---|---|
| Diff `1487c58..550bc3c` | 49 archivos: `frontend/src/**` (auth, visor, búsqueda, cuota, estilos, i18n), `tests/frontend/**`, `docs/architecture/04-api-and-component-contract.md`, reportes/evidencias. **0 archivos en `backend/`** |
| `tests/e2e/`, `docs/images/` | Sin cambios (`git diff` vacío) |
| `STATE.md`, `docs/sdd/tasks.md` | Sin cambios en el commit |
| `IMP/` e `IMP2/` | Sin estado modificado |
| Dependencias | Sin cambios (`package.json`, `pnpm-lock.yaml`, `pyproject.toml`, `uv.lock`) |
| Secretos / datos reales | `check-hygiene = 0`; fixture 100 % sintético; evidencias normalizadas `<PROJECT_ROOT>`/`<UI>`/`<API>` |
| Listeners 8000/5173 | **0** |
| Procesos residuales | 0 de producto (los `node.exe` presentes son los MCP del harness, ajenos a DocLenz) |
| `temporary/` | Intacto; solo se añadieron `temporary/imp5-t02-tester/` (script, fixture, logs) |
| `%TEMP%` | Sin archivos de evidencia escritos por el Tester |
| Git | HEAD `550bc3c`; **0 remotos configurados, 0 `git push`** |

---

## 8. Observaciones no bloqueantes (sin `G-10`)

1. **Documentación de contrato incluida en el commit:** `docs/architecture/04-api-and-component-contract.md` (§5.3, contrato del visor y citas) lo declara el Designer en `IMP5-T02-designer.md §8`. No está en la lista de propiedad de `task.md §3`, pero no es una ruta prohibida (`docs/sdd`, `STATE.md`), es coherente con `A05` y no introduce código. Se deja constancia para el Architect.
2. **`LoginRoute` sin `isLoading`:** el Developer lo anota en `IMP5-T02-developer.md §7`. Con cookie válida, `/login` muestra el formulario un instante hasta que `auth/me` resuelve y redirige. Cosmético, no afecta `CA-05` (la verificación de sesión por recarga y rutas protegidas pasó). Candidato natural a `IMP5-T03`/`T04`.
3. **Redondeo de cuota en UI:** la API devuelve `used_mb = 0.8` y `LibraryView` muestra `Math.round` → «1 MB de 2048 MB». Es > 0 y consistente con el diseño; no es un `0` fijo.
4. **`chunk_index = 0`:** la cita de página 2 usa el primer chunk de esa página (índice 0-based del backend). El resaltado por efecto demuestra que es el fragmento correcto, y el enlace ya no deduce el índice del último número del texto.
5. **`401` anónimo esperado:** `AuthProvider` resuelve sesión siempre al montar; la primera carga de `/login` sin cookie produce un `401` de `auth/me`. No es `403` ni error de producto.

---

## 9. Dictamen (7 campos)

1. **Dictamen:** **CONFORME / PASSED** para `IMP5-T02` (`CA-04` y `CA-05`).
2. **Cobertura:** `SUFFICIENT` — contratos congelados + guardia + recálculo de hashes; 23 comprobaciones en vivo con navegador real sin mocks (cookie, visor completo, cita, multipágina, pestañas, Cancelar, cambio de documento, cuota `admin`/`user`); suite/typecheck/lint/build; alcance y teardown.
3. **Pruebas:** **20 pruebas frontend nuevas** para `CA-05` (10 auth/cuota + 10 visor) frente a `≥ 12`; suite completa **258/258**; contratos guardia **4/4**; 0 `operationId` duplicado.
4. **Residuales declarados (no bloqueantes, sin `G-10`):** `LoginRoute` con parpadeo cosmético (§8.2); `access_token` sigue en el **cuerpo** de la respuesta de login por alcance de T01 mientras el frontend lo ignora y no lo persiste; los `chunks` del detalle se tipan localmente en el visor (el contrato `DocumentDetailResponse` ya los expone).
5. **Calidad:** `export-contracts.py --check = 0` · guardia `4/4` · 0 warnings de `operation_id` · `tsc` 0 · `eslint` 0 · `pnpm build` 0 · `pnpm test` 0 failed.
6. **Seguridad/Higiene:** 0 cambios en `backend/` (salvo lo ya commiteado en T01, fuera de este commit), `tests/e2e/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `IMP/`, `IMP2/`; 0 secretos/datos reales; `check-hygiene = 0` (P4 = 0) tras cada evidencia; 0 push.
7. **Detención:** se detiene aquí. `IMP5-T02` puede cerrarse; el siguiente paso autorizado del bloque es `IMP5-T03`. No borrar `temporary/` (`G-11`); no `git push` (`G-12`).

---

## 10. Evidencias

| Archivo | Contenido |
|---|---|
| `evidence/IMP5-T02-tester-live.txt` | 23 checks en vivo con detalle por comprobación y teardown |
| `evidence/IMP5-T02-tester-live.json` | Volcado estructurado normalizado de la corrida |
| `evidence/IMP5-T02-tester-contracts.txt` | `--check`, guardia 4/4, `operationId`, hashes y coherencia DTO |
| `evidence/IMP5-T02-tester-suite.txt` | Suite 258/258, typecheck, lint y build |
| `evidence/IMP5-T02-tester-tests-collect.txt` | Re-colecta de las 20 pruebas nuevas |
| `evidence/IMP5-T02-tester-static-source.txt` | Comprobaciones estáticas de `client.ts`, `AuthProvider`, `CitationLink`, cuota y contratos |
| `evidence/IMP5-T02-tester-captures.txt` | Índice de capturas |
| `evidence/IMP5-T02-tester-A01-auto-carga.png` | Visor con imagen auto-cargada sin clic (1440×900, Claro) |
| `evidence/IMP5-T02-tester-A02-pagina2.png` | PDF multipágina en «Página 2» |
| `evidence/IMP5-T02-tester-A05-cita-chunk.png` | Cita `?page=2&chunk=0` con fragmento resaltado |
| `evidence/IMP5-T02-tester-A07-cuota-library.png` | Cuota real en Biblioteca (admin) |
| `evidence/IMP5-T02-tester-A07-SystemTab.png` | SystemTab sin `undefined` |
| `evidence/IMP5-T02-tester-A07-cuota-user.png` | Cuota real para `user`, sin `403` |
