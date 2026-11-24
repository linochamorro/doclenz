# IMP-T02 — Dictamen del Tester independiente

- **Bloque / tarea:** `P-05-IMP` / `IMP-T02` · **Rol:** Tester (independiente) · **Fecha:** `2026-11-23`
- **Criterios asignados:** `CA-05` (contratos) y `CA-06` (≥ 14 pruebas frontend, 0 fallos)
- **Ruta del proyecto:** solo en memoria (`P4 = 0` en disco; `<PROJECT_ROOT>` normalizado)
- **DICTAMEN GLOBAL:** **`NO-PASSED`** — `CA-05 PASSED` · `CA-06 NO-PASSED` (fallo intermitente observado, `TES-01`)
- **Loop:** 1 de 3 · **Estado:** devuelto al Architect con hallazgo accionable

---

## 1. Entrada e independencia

Leídos: `.agents/roles/tester.md` y contrato global; `AGENTS.md`, `STATE.md`; paquete `docs/sdd/packages/P-05-IMP-receipts-auth-ux.md` (CA-05/06 y §5); `reports/implementation/IMP/IMP-T02-task.md`, `-developer.md`, `-designer.md`, `IMP-T01-architect.md`; evidencias `IMP-T02-*.txt` y la prueba `tests/frontend/imp-t02-auth-ux.test.tsx`. No se presentan reportes ajenos como evidencia propia.

No se editó código de producto (`backend/`, `frontend/`), pruebas en `tests/`, `STATE.md`, `tasks.md`, ni reportes o evidencias de otros roles. Únicas escrituras: este reporte y `evidence/IMP-T02-tester-ca05.txt` / `-ca06.txt`. Sin Git de escritura, sin `%TEMP%`, sin rutas de host en salidas (normalizadas a `<PROJECT_ROOT>`), sin Docker, sin LLM reales, sin `git push`.

---

## 2. `CA-05` — Contratos regenerados sin drift y guardia SHA-256: **`PASSED`**

Reejecución propia (detalle en `evidence/IMP-T02-tester-ca05.txt`):

| Verificación | Comando propio | Resultado |
|---|---|---|
| Sin drift | `uv run --project backend python tools/scripts/export-contracts.py --check` | `Contratos sincronizados y hashes válidos`, **exit 0**, 0 drift (1/1) |
| Guardia | `uv run --project backend pytest tests/unit/test_contract_guard.py -v -c backend/pyproject.toml` | **4/4 PASSED**, 0 failed, exit 0 |
| Hashes SHA-256 | `Get-FileHash` sobre los tres artefactos | `8008eab4…a590`, `3e6f4730…17d2`, `a23b46d4…3bd` — **coinciden** con los reportados por el Developer (3/3) |
| DTOs comprobante | inspección de `frontend/src/shared/api/schema.ts` | `CurrencyTotal`, `ReceiptItemInput`, `ReceiptItemResponse`, `ReceiptPatchRequest`, `ReceiptResponse`, `ReceiptSummaryResponse`, `RecentReceipt` + `receipt?` en `DocumentDetailResponse` y `DocumentSummaryResponse` (**9/9**) |
| Superficie OpenAPI | inspección de `docs/architecture/openapi-v1.json` | `PATCH /api/v1/documents/{document_id}/receipt`, `GET /api/v1/receipts/summary`, códigos `UNSUPPORTED_MEDIA_TYPE` / `NOT_A_RECEIPT` / `UNREADABLE_RECEIPT` (**3/3**) |
| Higiene | `check-hygiene.py` | `0 findings (P4=0)`, exit 0 |

**Aritmética CA-05:** `1 + 4 + 9 + 3 + 3 = 20/20` comprobaciones, **0 fallos**. Sin duplicación de pruebas con CA-06 (la guardia es backend; la suite CA-06 es frontend). `git status` (solo lectura) confirma que los únicos artefactos de contrato modificados son los tres regenerados autorizados; `backend/app/**`, `backend/alembic/**`, `export-contracts.py` y `contract_integrity.py` intactos. El aviso `Duplicate Operation ID` de FastAPI es preexistente y no bloqueante (normalizado en evidencia).

---

## 3. `CA-06` — Auth, login, header, footer, navegación e Inicio: **`NO-PASSED`**

### 3.1 Re-collect `archivo::test` (20 ≥ 14 ✓)

`pnpm exec vitest list imp-t02-auth-ux` devuelve **20 items**, todos en `../tests/frontend/imp-t02-auth-ux.test.tsx` (desglose `archivo::test` completo en la evidencia). Agrupación por bloque, sin duplicar entre criterios:

| Bloque | Tests | Ítems |
|---|---|---|
| AuthProvider / vista fantasma | 1–4 | carga inicial `isLoading=true`/`user=null`, resolución con éxito, limpieza ante 401, limpieza ante error ≠ 401 |
| `/login` sin sidebar | 5–7 | `/` → `/login` sin Sidebar, `/settings` → `/login`, Topbar + Footer con selector ES/EN |
| Topbar | 8–13 | `[👤 Login]` con icono, menú admin (rol/Configuración/Cerrar sesión), menú user, `Escape` + foco, clic fuera, logout → `/login` |
| Footer | 14 | cambio ES/EN y persistencia en `localStorage` |
| Navegación | 15–16 | `Perfiles` ausente del nav, `/profiles` → `/library` |
| Inicio | 17–20 | tarjetas/tabla/accesos reales, vacío accionable, carga, error sin datos parciales |

**Aritmética:** `N = 20 ≥ 14` ✔.

### 3.2 Ejecución independiente — fallo observado (`TES-01`)

- **Corrida A** (primera, `--reporter=verbose`, caché fría): **`1 failed | 19 passed (20)`, exit 1**. Falló el test **16** (`/profiles` redirige a `/library`): `TestingLibraryElementError: Unable to find an accessible element with the role "heading" and name "Biblioteca"`.
- Estado real del DOM en ese instante: `window.location.pathname` ya era `/library`, el enlace nav «Biblioteca» tenía `aria-current="page"`, pero `<main>` mostraba `<p class="state-loading" role="status">Cargando…</p>`. Es decir: **la redirección ocurrió**, pero la aserción del encabezado se ejecutó antes de que `LibraryView` resolviera `useDocuments()` (`frontend/src/features/library/LibraryView.tsx:91-99` devuelve carga mientras `documentsQuery.isPending`; el `<h1>` aparece en la línea 116).
- Punto exacto: `tests/frontend/imp-t02-auth-ux.test.tsx:416` — `getByRole("heading", …)` **síncrono** tras `waitFor(pathname === "/library")`. Es la misma familia de carrera que el Designer documentó en `INC-03`, pero este test conserva la aserción síncrona.
- Repetición para acotar: `20/20` en 15 corridas posteriores (6 `dot`, 4 `verbose`, 5 `shuffle`) y `test 16` aislado `5/5`. Frecuencia observada: **1 de 16 corridas completas**. La fluctuación es temporal (caché fría / resolución de la query), no dependiente del orden.

**Consecuencia:** el criterio exige **0 fallos** y el contrato de rol prohíbe `PASSED` con fallos observados. Aun cuando el comportamiento del producto es correcto (la ruta cambia y el encabezado aparece al resolver), la suite entregada **no garantiza 0 fallos** en una reejecución válida: en la corrida A el test 16 **no llegó a verificar** la presencia de «Biblioteca». Corresponde abrir el loop correctivo.

### 3.3 Resto de gates (todos en 0)

| Verificación | Resultado |
|---|---|
| Suite completa `pnpm test -- --reporter=dot` | **22 archivos / 115 pruebas, 0 fallos**, exit 0 |
| `pnpm typecheck` (`tsc --noEmit`) | EXIT=0 |
| `pnpm lint` (`eslint src`) | EXIT=0 |
| `pnpm build` | 2238 módulos transformados, EXIT=0 |
| `pnpm audit` | `No known vulnerabilities found`, EXIT=0 |
| Cero gradientes | ✔ — 0 declaraciones `linear-gradient`/`radial-gradient`; solo 3 menciones en comentarios |
| Paridad ES/EN | ✔ — `i18n.test.tsx` («claves idénticas y valores no vacíos») PASSED en la suite 115/115; `>20` claves, `language.es="Español"`, `language.en="English"` |
| Higiene | `check-hygiene.py = 0 findings (P4=0)` tras cada escritura de evidencia y de este reporte |
| Teardown | 0 listeners en 8000/5173; 0 procesos propios activos |

### 3.4 Cláusula anti-aserción de ausencia

Las aserciones negativas de los tests 1, 3, 5, 6, 8, 11, 12, 15, 19 y 20 corresponden a **requisitos negativos explícitos** del paquete (no renderizar vista protegida con `user=null`, limpiar sesión ante 401, sin Sidebar en `/login`, avatar estático retirado, menú cerrado, `Perfiles` retirado, sin datos parciales en carga/error). No se aprobó ninguna ausencia que sustituya un efecto exigido. El único motivo del `NO-PASSED` es el fallo de ejecución de `TES-01`, no una aserción de ausencia.

---

## 4. Hallazgo `TES-01` (7 campos)

1. **ID:** `TES-01`.
2. **Severidad:** `MEDIA`. El comportamiento del producto es correcto; el defecto es de robustez de la prueba y rompe el umbral «0 fallos» del criterio. Sin impacto en producción, pero con riesgo de fallo intermitente en CI (arranque en frío).
3. **Descripción:** en la primera reejecución independiente de `tests/frontend/imp-t02-auth-ux.test.tsx` (`--reporter=verbose`) el test 16 «`/profiles` redirige a `/library` cuando hay sesión» falló: `1 failed | 19 passed (20)`, exit 1. Mensaje: `TestingLibraryElementError: Unable to find an accessible element with the role "heading" and name "Biblioteca"`. En el volcado del DOM la ruta ya era `/library` y el nav mostraba «Biblioteca» activo, pero `<main>` seguía en `<p role="status">Cargando…</p>`. Evidencia: `evidence/IMP-T02-tester-ca06.txt` §2.
4. **Causa raíz:** el test espera solo el cambio de `window.location.pathname` y después asevera con `getByRole(...)` **síncrono** (línea 416). `LibraryView` renderiza el `<h1>` únicamente cuando `documentsQuery.isPending` pasa a `false`; existe una ventana de carrera entre la navegación y la resolución de `useDocuments()`. En la corrida A (transform de Vite ~951 ms, caché fría) la aserción ganó la carrera. Categoría ya tratada parcialmente en `INC-03` del Designer, pero no corregida en este test.
5. **Solución propuesta (mínima, solo prueba):** en `tests/frontend/imp-t02-auth-ux.test.tsx` test 16, sustituir la aserción síncrona por una espera, p. ej. `expect(await screen.findByRole("heading", { name: "Biblioteca" })).toBeInTheDocument();` (o envolverla en `waitFor`). Sin tocar `frontend/src/**`, contratos ni backend. Reverificar en loop 2 con varias corridas completas del archivo (incluyendo `verbose` y una de caché fría) para acreditar 0 fallos estables; conservar este dictamen `NO-PASSED` y añadir addendum append-only.
6. **Verificación:** 19/20 en la corrida A; 20/20 en 15 corridas posteriores (6 `dot`, 4 `verbose`, 5 `shuffle`); test 16 aislado 5/5; suite completa 115/115; typecheck/lint/build/audit/higiene/teardown en 0. El Tester no editó códigos ni pruebas.
7. **Alcance:** `tests/frontend/imp-t02-auth-ux.test.tsx` (test 16) — único archivo a corregir por el Designer. Sin cambios en `frontend/src/**`, `backend/**`, contratos, `STATE.md` ni `tasks.md`.

---

## 5. Dictamen final

| Criterio | Dictamen | Base |
|---|---|---|
| `CA-05` | **`PASSED`** | 20/20 comprobaciones, 0 fallos, 0 drift, hashes coherentes, DTOs y superficie OpenAPI verificados, higiene 0 |
| `CA-06` | **`NO-PASSED`** | Re-collect 20 ≥ 14 ✔ y gates en 0, pero `TES-01`: 1 fallo real observado en reejecución independiente → umbral «0 fallos» no garantizado |
| **Global `IMP-T02`** | **`NO-PASSED`** | Criterio `CA-06` insatisfecho; procede loop 1/3 con corrección mínima de prueba y re-verificación del Tester |

No hay revisiones obligatorias de Auditor pendientes para `IMP-T02` (riesgo 2; `CA-01` ya `PASSED` en `IMP-T01`). Se devuelve al Architect para que dirija al Designer la corrección de `TES-01`, conservando este dictamen en modo append-only.

---

## 6. Evidencias y límites

- `reports/implementation/IMP/evidence/IMP-T02-tester-ca05.txt` — reejecución CA-05 normalizada.
- `reports/implementation/IMP/evidence/IMP-T02-tester-ca06.txt` — re-collect `archivo::test`, desglose de 20 pruebas, corrida fallida normalizada, repeticiones, suite y gates.
- Higiene `check-hygiene.py = 0` ejecutada tras la escritura de cada evidencia y de este reporte (`P4 = 0`).
- Sin Git de escritura, `%TEMP%`, rutas de host, Docker, LLM reales, `RIESGO ACEPTADO` sin `G-10` ni inicio de `IMP-T03`.

---

## 7. Addendum — LOOP 2/3 · re-check tras `TES-01` (append-only, 2026-11-23)

Sección añadida al final sin borrar, reescribir ni alterar el dictamen `NO-PASSED` original ni las secciones 1–6. El dictamen de este addendum lo supersede sin sustituirlo. Ruta del proyecto solo en memoria (`P4 = 0`; `<PROJECT_ROOT>` normalizado).Únicas escrituras de este re-check: este addendum y `evidence/IMP-T02-tester-recheck.txt`. Sin Git de escritura, `%TEMP%`, rutas de host, Docker, LLM reales ni `IMP-T03`.

### 7.1 Verificaciones realizadas (5 puntos de la misión)

1. **Re-collect `archivo::test` de `CA-06`.** `pnpm exec vitest list imp-t02-auth-ux` → **20 ítems**, todos en `../tests/frontend/imp-t02-auth-ux.test.tsx`, numerados 1–20 (Auth 1–4, Login 5–7, Topbar 8–13, Footer 14, Navegación 15–16, Inicio 17–20). **Aritmética: `N = 20 ≥ 14` ✔**. Sin duplicación entre criterios: `CA-05` usa la guardia SHA-256 de backend (`tests/unit/test_contract_guard.py`), distinta de la suite frontend de `CA-06`.
2. **Reejecución independiente.** Detalle en `evidence/IMP-T02-tester-recheck.txt` §3–§5:
   - Completas (expected 115/115): **4/4**, 0 fallos — R1 `dot` con **caché fría** (tras `vitest run --clearCache`), R2 `dot` **shuffle**, R3 `verbose` **shuffle** (seed `1795487004315`), R4 `dot` canónica.
   - Archivo `CA-06` (expected 20/20): **2/2**, 0 fallos (`dot` y `verbose`).
   - Test 16 aislado (expected 1/1 + 19 omitidas): **3/3**, 0 fallos (`dot`, `verbose` con caché fría, `dot` shuffle).
   - **No se reprodujo** el fallo de `TES-01` en ninguna de las 9 corridas (4 completas + 2 de archivo + 3 aisladas), incluidas las de caché fría y shuffle.
3. **Alcance del cambio (solo la prueba).** Lectura directa del test 16 confirma la aserción asíncrona `expect(await screen.findByRole("heading", { name: "Biblioteca" })).toBeInTheDocument();` con su comentario sobre `useDocuments()` (línea 417), sustituyendo el `getByRole(...)` síncrono documentado en `IMP-T02-flaky-fix.txt`. `INC-03` (test 20) revisado: ya era asíncrono; sin cambios. El arbol de trabajo contiene la implementación íntegra de `IMP-T02` aún no commiteada (esperado), pero **ningún archivo bajo `frontend/src/**` tiene fecha de modificación ≥ 21:00**, mientras la prueba del fix se modificó a las 21:13 y su evidencia/addendum a las 21:18/21:20. Por lectura de archivo, evidencia y mtimes: **`frontend/src/**` no fue modificado por esta corrección**; los cambios presentes allí son los de la implementación original (reporte del Designer §2). Sin cambios en backend, contratos, `STATE.md` ni `tasks.md`.
4. **`CA-05` (ya `PASSED`).** `export-contracts.py --check` → «Contratos sincronizados y hashes válidos», **exit 0**, 0 drift (aviso preexistente `Duplicate Operation ID` normalizado, no bloqueante). Guardia `test_contract_guard.py -v -c backend/pyproject.toml` → **4/4 PASSED**, 0 failed. Verificado una vez en este re-check.
5. **Calidad, higiene y teardown.** `pnpm typecheck` 0 · `pnpm lint` 0 · `pnpm build` 0 (built in 6.22 s) · `pnpm audit` «No known vulnerabilities found» · `check-hygiene.py` **0 findings (P4=0)** · teardown **0 listeners** en 8000/5173 y **0 procesos propios**. Re-escaneadas las 14 aserciones negativas del archivo: todas responden a requisitos negativos explícitos del paquete y van acompañadas de aserciones positivas del efecto exigido. **Ningún `PASSED` se apoya en aserciones de ausencia.**

### 7.2 Conteo de corridas (resumen)

| Tipo | Corridas | Resultado por corrida | Fallos |
|---|---|---|---|
| Completas `dot` (1 caché fría, 1 shuffle, 1 canónica) | 3 (R1, R2, R4) | 22 archivos, 115/115 | 0 |
| Completa `verbose` shuffle (seed `1795487004315`) | 1 (R3) | 22 archivos, 115/115 | 0 |
| Archivo `imp-t02-auth-ux` (`dot`, `verbose`) | 2 (F1, F2) | 1 archivo, 20/20 | 0 |
| Test 16 aislado (1 caché fría, 1 shuffle, 1 dot) | 3 (I1, I2, I3) | 1/1, 19 omitidas | 0 |

**Total: 9 corridas, 0 fallos.** Criterio «0 fallos» de `CA-06` garantizado en reejecución válida.

### 7.3 `TES-01` y dictamen final

**`TES-01 RESUELTO`** (loop 2/3): el hallazgo era exclusivamente de robustez de la prueba (aserción síncrona en el test 16); la corrección mínima a `findByRole` elimina la carrera con `useDocuments()` sin tocar código de producto, y la re-verificación independente confirma no-regresión y no-reproducción.

| Criterio | Dictamen final | Base |
|---|---|---|
| `CA-05` | **`PASSED`** | `--check` 0 drift + guardia 4/4 (sin cambios respecto al loop 1) |
| `CA-06` | **`PASSED`** | Re-collect 20 ≥ 14 ✔; 115/115 × 4, 20/20 × 2 y test 16 1/1 × 3, 0 fallos; cambio acotado a la prueba; gates y cláusula anti-ausencia en regla |
| **Global `IMP-T02`** | **`PASSED`** | `TES-01` resuelto en loop 2/3; ambos criterios satisfechos sin fallos observados |

El dictamen `NO-PASSED` de la sección 5 se conserva íntegro como registro histórico del loop 1/3 y queda **supersedido** por este `PASSED`. Sin revisiones obligatorias de Auditor pendientes para `IMP-T02` (riesgo 2). No se editaron `STATE.md`, `docs/sdd/tasks.md` ni reportes de otros roles.
