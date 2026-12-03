# IMP9-T02 — Tester independiente · verificación final de `P-05-IMP9`

- **Bloque:** `P-05-IMP9` · **Tarea:** `IMP9-T02` (verificación independiente) · **Rol:** `tester` · **Fecha:** `2026-12-02`
- **HEAD verificado:** `605ab24` (`fix(IMP9-T02): harden internal return paths and cover file-origin upload in e2e`), sin `git push`.
- **Commits del bloque:** `5bd4060` (sesión de 8 h + retorno), `d888787` (dos orígenes), `dec6694` (S56/S63 y evidencias), `605ab24` (guardia `safeInternalPath` + envío real de archivos en `S56`).
- **Alcance de la verificación:** correcciones reportadas por Lino — cierre de sesión en lotes largos y aviso de carpeta al importar.
- **Método:** Playwright real sobre Uvicorn + Vite reales con SQLite aislada del arnés, 0 mocks, 0 `page.route`, 0 `context.route`, 0 `force`, 0 `nth()` posicional; suites y estáticos reejecutados de forma independiente.
- **P4 = 0** · 100 % datos sintéticos · Sin dependencias nuevas · Sin Docker · Sin APIs LLM · Sin `G-10` · **Sin editar producto, tests, contratos, `STATE.md` ni `docs/sdd`**.
- **Dictamen:** **`CONFORME / PASSED`**.

---

## 1. Entrada, independencia y límites

**Leído:** `AGENTS.md`, `STATE.md`, `.agents/roles/tester.md`, `reports/implementation/IMP9/IMP9-T01-task.md`, `IMP9-T01-developer.md`, `IMP9-T01-designer.md`, `IMP9-T02-task.md`, `IMP9-T02-developer.md`, `reports/audits/IMP9/IMP9-T02-auditor.md`, el diff `70acfec..605ab24` y la documentación `docs/architecture/04-api-and-component-contract.md` (§5, §6, §9, §10, §11).

**Independencia:** no se reutilizaron los escenarios, selectores ni aserciones del implementador para emitir el veredicto en vivo. Se escribió un script propio (`temporary/imp9-t02-tester/live_verify.py`) que solo reutiliza la infraestructura de arranque del arnés (`start_environment`/`stop_environment`, credenciales sintéticas y fixtures). El Gate se ejecutó con el comando contractual, sin cambios.

**Límites declarados:**
- El aviso nativo de Chrome/Edge al elegir carpeta **no es automatizable**. Se verificó que el input de archivos **no** es de carpeta (`webkitdirectory`/`directory` ausentes) y que el flujo de archivos sueltos **no** pasa por ese origen; el aviso de carpeta se documenta como comportamiento esperado del navegador, no como defecto.
- La expiración de 8 h no se espera ni se manipula el reloj: se simula el vencimiento con `context.clear_cookies()` + recarga, que produce un `401` **real**.
- No se editó `tests/` ni se añadieron dependencias; el único material efímero vive en `temporary/imp9-t02-tester/`.

> Transparencia de arnés: las tres primeras ejecuciones del script propio fallaron por **defectos de mi arnés** (expectativa de `max` del lote sin descontar el `.txt` omitido, extracción de la fase CSS y selector de la descripción dentro del modal). Corregidos sin tocar producto, la versión final pasó **9/9 dos veces consecutivas**.

---

## 2. Verificación en vivo (Playwright real, 0 mocks)

**Resultado: 9/9 checks PASSED en dos corridas consecutivas** (`temporary/imp9-t02-tester/live-results.json`; evidencia `IMP9-T02-tester-live.txt`).

| # | Check | Resultado real |
|---|---|---|
| S1 | Contrato de sesión (API) | `POST /api/v1/auth/login` → `200`, `expires_in=28800`; `Set-Cookie: doclenz_session` con `Max-Age=28800`, `HttpOnly`, `SameSite=Lax`, `Path=/api/v1`; JWT con `exp−iat=28800` e `iss`/`aud`; valor del token **no expuesto** |
| S2 | Recuperación del lote | Login UI `expires_in=28800`; cookie en contexto `httpOnly=true`, `sameSite=Lax`, `path=/api/v1`; lote real de 1 comprobante en `/import-review`; `clear_cookies` + recarga → `auth/me` **401 real** → `/login` con `history.state.usr.from="/import-review"`; re-login → URL final **`/import-review`**, fila restaurada y **mismos `document_id`** en `sessionStorage`; visita directa a `/login` → `/` |
| S3 | Archivos sueltos desde Biblioteca | Input `type=file multiple` **sin** `webkitdirectory`/`directory`, `accept=".pdf,.png,.jpg,.jpeg,.webp"`, `aria-hidden`, `tabindex=-1`; input de carpeta **sí** conserva `webkitdirectory`; resumen «Archivos soportados: 2» / «Archivos ignorados: 1», sin «Carpeta:», sin `role=alert`, sin checkbox, límites 200/50 MB/512 MB sin «5 niveles»; envío real → **2 POST `import-batch`** → `/import-review` con **3 encontrados / 2 importados / 1 omitido / 0 fallidos**; filas «Cargado correctamente» ×2 y `nota.txt` «Omitido»; limpieza y total restaurado |
| S4 | Modal desde Inicio | Ambos orígenes visibles; archivos sin `webkitdirectory`, carpeta con `webkitdirectory`; resumen «1 soportado / 0 ignorados»; «Cancelar» sin peticiones |
| S5 | Origen carpeta | `webkitdirectory` + nota de confirmación del navegador; checkbox recursivo visible; límites con «5 niveles»; ruta manual vacía; **progreso real** `[0, 1, 2]` (max 2, dos archivos procesados) y cierre al 100 %; resumen 3 encontrados / 2 importados / 1 omitido |
| S6 | Progreso individual (regresión) | Subida desde Biblioteca: progreso `[0, 35, 100]` con fases `uploading`/`processing`/`completed`, `POST /documents` **201**, navegación al visor; el borrador no cuenta en Biblioteca |
| S7 | `keep_draft` + regreso + guardado por lote | Guardar desde el visor → `/import-review` con `review_status="draft"` y emisor persistido; fila reconciliada; «Guardar lote» → `/library` con `review_status="confirmed"` |
| S8 | `safeInternalPath` | Inyectado `history.state.usr.from` con barra invertida (`/` + `\`), doble barra invertida, doble barra diagonal, URL absoluta externa `https`, NUL y TAB → **siempre `/`** con origen preservado; `/import-review?x=1` → **conservado**; `/` → `/` |
| S9 | i18n ES/EN y a11y | ES: «Seleccionar archivos»/«Seleccionar carpeta», pista «Evita la confirmación del navegador», descripción «Importa comprobantes sueltos o una carpeta local del equipo.»; EN: «Select files»/«Select folder», «Skips the browser confirmation», «Import individual documents or a local folder from this machine.», «Up to 200 files»; foco real en el botón y resumen con `role="group"` |

**Consola/red de la verificación en vivo:** 0 `pageerror`, 0 HTTP 5xx; 9 `console.error`, todos `Failed to load resource: 401` de la expiración simulada (esperados).

**Nota de UX observada (no defecto):** con el modal abierto, el selector de idioma del footer no es clicable porque el modal atrapa el foco; el cambio ES/EN se hizo cerrando y reabriendo el modal, y funciona en ambos idiomas.

---

## 3. Gate E2E Human-Like completo

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP9/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP9-T02-tester-e2e
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

| Métrica | Resultado |
|---|---|
| Nodos pytest | **65 passed / 0 failed** (`296.30 s`) |
| Batería | `counts = {total: 64, passed: 64, failed: 0, screenshots: 16}` |
| `S56` (dos orígenes) | **PASSED** `6.735 s` — `file_origin = {requests: 2, found: 3, imported: 2, skipped: 1, failed: 0}`, filas y limpieza; carpeta con nombre, checkbox y «5 niveles» |
| `S63` (sesión/retorno) | **PASSED** `5.109 s` — `expires_in=28800`, cookie 8 h, `401` real, retorno final `/import-review`, fila y lote restaurados |
| `S57`/`S58`/`S59`/`S61` | **PASSED** — progreso secuencial, duplicados/`replace_pairs`, `keep_draft`/regreso al lote, progreso individual |
| `S55` (salud) | **PASSED** — 0 `pageerror`, 0 HTTP 5xx |
| Consola | 0 `pageerror`; 75 eventos 4xx esperados (401/404/415/422); **0 HTTP 5xx** |
| Teardown | `port 8000: 0 listeners`, `port 5173: 0 listeners`, `workdir removed: yes` |

Evidencias: `IMP9-T02-tester-e2e.txt`, `IMP9-T02-tester-e2e-results.json`/`.txt`, `IMP9-T02-tester-e2e-console.json`/`.txt`, `IMP9-T02-tester-e2e-green.txt`.

---

## 4. Suites de regresión

| Suite | Comando | Resultado |
|---|---|---|
| Backend canónico | `pytest tests/unit tests/integration tests/evals` | **694 passed, 3 skipped, 0 failed** (`406.45 s`) |
| Backend invertido | `pytest tests/evals tests/integration tests/unit` | **694 passed, 3 skipped, 0 failed** (`378.58 s`) |
| Frontend | `pnpm --dir frontend test -- --run` | **52 archivos / 421 tests passed / 0 failed** |
| `typecheck` | `tsc --noEmit` | **0 errores** |
| `lint` | `eslint src` | **0 errores** |
| `build` | `tsc --noEmit && vite build` | **OK** (2247 módulos; solo el aviso preexistente de chunk > 500 kB) |

Evidencia: `IMP9-T02-tester-suites.txt`.

---

## 5. Estáticos, contratos y auditorías

| Comprobación | Resultado |
|---|---|
| `uv run ruff check .` (backend) | **All checks passed** |
| `uv run mypy --strict` (backend) | **0 issues en 87 archivos** |
| `export-contracts.py --check` | **0 drift** («Contratos sincronizados y hashes válidos») |
| `tests/unit/test_contract_guard.py` | **4 passed** |
| `uv audit` (74 paquetes) | **0 vulnerabilidades / 0 estados adversos** |
| `pnpm audit` | **0 vulnerabilidades** |

Evidencia: `IMP9-T02-tester-static.txt`.

---

## 6. Higiene, teardown y alcance

| Comprobación | Resultado |
|---|---|
| `check-hygiene.py` | **0 findings (P4 = 0)** tras cada escritura de evidencia |
| Teardown en vivo | 0 listeners en 8000/5173; workdir del arnés eliminado |
| Teardown del Gate | 0 listeners en 8000/5173; workdir eliminado |
| `docs/images/` | Restaurado con `git checkout -- docs/images` tras el Gate; **sin cambios en Git** (16 capturas verificadas por el Gate, 2 renovadas y devueltas) |
| `temporary/`, `IMP/`, `IMP2/` | Intactos (sin entradas de Git) |
| Push | **0** (`git remote -v` vacío; sin remoto configurado) |
| Alcance de `5bd4060`/`d888787`/`dec6694`/`605ab24` | Solo backend de auth y sus tests, frontend de auth, `App`, modal, i18n y tests, `tests/e2e`, `docs/architecture` y reportes/evidencias; **0** cambios en `docs/images`, `STATE.md` ni `docs/sdd/tasks.md` |
| Árbol de trabajo | `STATE.md` modificado y `.pi/` sin versionar por el Architect (fuera de los commits auditados; se cerrará en gobernanza, `I05`) |

Evidencias: `IMP9-T02-tester-hygiene.txt`, `IMP9-T02-tester-scope.txt`.

---

## 7. Contraste con el reporte del Auditor (`IMP9-T02-auditor.md`)

| ID | Estado tras la verificación |
|---|---|
| `A01` (copy del título «Importar carpeta») | La **descripción** ya menciona ambos orígenes (verificado ES/EN en S9); el **título** sigue siendo «Importar carpeta», diferido a `P-05b` tal como declaró el Developer. No bloquea: el modal expone ambos orígenes y sus pistas |
| `A02` (`safeInternalPath` acepta `/\host`) | **Corregido y verificado en vivo** (S8): `/\`, `\\`, `//`, URL externa, NUL y TAB → `/`; `/import-review?x=1` conservado |
| `A03` (`S56` no enviaba archivos sueltos) | **Corregido y verificado**: envío real con 2 POST `import-batch`, `/import-review` con 2 importados + 1 omitido y limpieza, tanto en vivo (S3) como en el Gate (`S56`) |
| `I01`–`I06` | Sin cambios de alcance; se confirman como observaciones no bloqueantes (`hash` no conservado, sin refresco deslizante/*idle timeout*, margen de 400 ms, `aria-label` duplicado, `.pi/`/`STATE.md`, TTL sin *idle timeout*) |

**Riesgo residual documentado (no bloqueante):** si la sesión venciera **a mitad** de una subida (antes de escribir el resumen en `sessionStorage`), el retorno llevaría a `/` o `/library`, no a `/import-review`, aunque los borradores ya creados persisten en servidor (`I02`). Es el caso extremo ya declarado y diferido, no una regresión del correctivo.

---

## 8. Dictamen

**`CONFORME / PASSED`.**

1. La sesión dura 8 h de forma coherente en las tres superficies (`exp`, `expires_in`, `Max-Age`), sin debilitar `HttpOnly`, `SameSite=Lax`, `Path`, `sv` ni CSRF; verificado por API y por cookie real del navegador.
2. Tras un `401` real por vencimiento, el producto conserva la ruta interrumpida y devuelve a `/import-review` con la fila y el lote restaurados; la visita directa a `/login` sigue yendo a Inicio.
3. «Seleccionar archivos» vuelve a existir sin `webkitdirectory` (por tanto sin el aviso nativo de carpeta), con envío real de 2 importados + 1 omitido; «Seleccionar carpeta» conserva `webkitdirectory`, nota, recursivo, resumen, progreso real y ruta manual.
4. La guardia de retorno rechaza las variantes ambiguas y controles sin romper rutas internas válidas; i18n ES/EN y a11y de ambos orígenes correctos.
5. Sin regresiones: Gate **65/65**, backend **694+3 skipped** en ambos órdenes, frontend **421/421**, estáticos/contratos/guardia/auditorías en 0, higiene **0** (P4 = 0), teardown **0** listeners, `temporary/` e `IMP/`/`IMP2/` intactos, `docs/images/` restaurado y **0 push**.

**Pendiente para el cierre (no del Tester):** renombrar el título del modal a un texto neutro (`A01`, `P-05b`) y cerrar `STATE.md`/`.pi/` en la gobernanza (`I05`).

---

## 9. Evidencias

| Archivo | Contenido |
|---|---|
| `IMP9-T02-tester-live.txt` | 9/9 checks en vivo con valores reales, consola/red y teardown |
| `IMP9-T02-tester-e2e.txt` | Gate completo: 65 nodos, S55–S63, detalle S56/S63, consola y teardown |
| `IMP9-T02-tester-e2e-results.json`/`.txt`, `-console.json`/`.txt`, `-green.txt` | Salidas del Gate con el stem del Tester |
| `IMP9-T02-tester-suites.txt` | Backend canónico/invertido y frontend |
| `IMP9-T02-tester-static.txt` | Ruff, mypy, typecheck, lint, build, contratos, guardia y auditorías |
| `IMP9-T02-tester-hygiene.txt` | Higiene, estado Git y teardown |
| `IMP9-T02-tester-scope.txt` | Alcance por commit y ausencia de rutas prohibidas |

- Tester (OpenCode Harness, sesión hija independiente) · `2026-12-02`
