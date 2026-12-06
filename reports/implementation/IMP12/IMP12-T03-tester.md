# IMP12-T03 — Verificación independiente (Tester)

- **Bloque:** `P-05-IMP12` · **Tarea:** `IMP12-T03` · **Rol:** `tester` (sesión hija separada)
- **Base:** `e1bfcd3` · **HEAD verificado:** `0501fb5` (producto `6e709b9`) · **Fecha:** `2026-12-05`
- **Paquete:** `docs/sdd/packages/P-05-IMP12-impeccable-ui-bulk-edit-native-picker.md`
- **Alcance de la verificación:** `CA-01`..`CA-06` en vivo + Gate E2E + regresión de suites/estáticos/contratos/auditorías + higiene, teardown y alcance.
- **P4 = 0** · `0` `git push` (sin remoto configurado) · `temporary/` usado solo como scratch del Tester.
- **Dictamen:** **`CONFORME / PASSED`**.

## 1. Independencia y entorno

| Campo | Valor |
|---|---|
| Navegador | `msedge` real (Playwright headless) |
| Servidores | Uvicorn `8000` + Vite `5173` reales, arrancados desde el arnés con SQLite aislada en `tests/.tmp/` |
| Datos | 100 % sintéticos (`admin`/`user` del `seed` E2E); 0 datos reales |
| Mocks | `0` `page.route`, `0` `context.route`, `0` clics `force`, `0` overrides de rate-limit |
| Picker | `DOCLENZ_DISABLE_NATIVE_PICKER=1` para forzar el contrato headless de `CA-02` |
| Scratch | `temporary/imp12-t03-tester/` (solo scripts y volcados del Tester) |

No se editó producto, pruebas permanentes, contratos, `STATE.md`, `docs/sdd/` ni `docs/images/`. Todas las cifras de abajo se reejecutaron de forma independiente sobre `0501fb5`.

## 2. Verificación en vivo `CA-01`..`CA-06` (Playwright real)

Evidencia: `evidence/IMP12-T03-tester-live.txt`, `evidence/IMP12-T03-tester-live-results.json` y capturas `evidence/IMP12-T03-tester-ui-{light,dark}-{1440,360}.png`.

| CA | Criterio verificado | Resultado | Evidencia destacada |
|---|---|---|---|
| **CA-01** | Bordes/contraste ≥3:1 en botones secundarios e inputs; foco visible; «Límites del lote» tintado con borde + acento; jerarquía/tarjetas/tablas en 8 vistas; 0 overflow; Claro/Oscuro × 1440×900/360×800 | **PASSED** | 13 controles medidos por combinación (52 totales): mínimo **4.76:1** en Claro y **3.59:1** en Oscuro; «Volver a Biblioteca» **5.93:1 / 7.97:1**; límites con fondo `rgb(241,245,249)` vs página `rgb(248,250,252)` (Claro) y `rgb(22,35,58)` vs `rgb(11,18,32)` (Oscuro), borde completo `solid` + acento lateral `4px`; texto del bloque **6.92:1 / 7.63:1**, título **16.3:1 / 14.35:1**; foco `:focus-visible` real con `outline: solid 2px`; overflow **0** en Inicio, Biblioteca, Diálogo, Revisión, Visor, Búsqueda, Evals, Configuración y Equipo; **0 `pageerror`**, **0 HTTP 5xx**; 4 capturas Claro/Oscuro (1440/360) |
| **CA-02** | `pick-folder` responde `supported:false` sin 500; fallback al `webkitdirectory` en un gesto; preview real por API sin rutas; importación real; cancelar no envía | **PASSED** | `POST /api/v1/system/pick-folder` → **200** `{supported:false, cancelled:false, folder_path:null}`; la UI pasa a `data-picker-source="input"` con `webkitdirectory`+`multiple`; preview API de carpeta sintética → `folder_name` saneado, **2 soportados / 1 ignorado** (`UNSUPPORTED_EXTENSION`), solo basenames y **sin rutas del servidor** en la respuesta ni en el DOM; importación real **2 POST `import-batch`** (3 encontrados / 2 importados / 1 omitido); segunda apertura cancelada = **0 peticiones** y total sin cambios |
| **CA-03** | «Revisar»/«Review»; «Aceptar y guardar todo el lote»/«Accept & save all» arriba y abajo con mismo bloqueo y misma acción; «← Volver a Biblioteca» en lote y carga individual | **PASSED** | Botón por fila **«Revisar»**; ambos botones de aceptar con el mismo texto, visibles y ambos `disabled` con 1 duplicado sin decisión (`import-save-blocked`); al decidir «Cargar nuevamente» ambos se habilitan; el **inferior** confirma el lote y el **superior** confirma otro lote limpio (misma acción real, `review_status="confirmed"` verificado por API); regreso **«← Volver a Biblioteca»** visible arriba y abajo en `/import-review` y en cabecera + pie (`button-back`) del visor individual |
| **CA-04** | Exportar 2 seleccionados desde `/search` y `/library` → XLSX real solo con esas 2 filas, 2 hojas y «Fecha de carga» | **PASSED** | Descargas reales desde ambas vistas; `openpyxl`: hojas `["Comprobantes","Ítems"]`, columna **«Fecha de carga»**, exactamente **2 filas** y los mismos números (`B010-00092001`, `B010-00092002`) en `/search` y `/library` |
| **CA-05** | Edición masiva admin y user con RBAC (`forbidden`), solo campos marcados, `is_manually_edited`/`updated_by`, refresco sin perder búsqueda | **PASSED** | Admin: 2 seleccionados, 9 checkboxes desmarcados, referencia del primer comprobante precargada, aplica `issuer_name` → «2 comprobantes actualizados.», ambos con `issuer_name` nuevo, `is_manually_edited=true` y `updated_by=<admin>`; `currency`/`customer_name` intactos (solo el campo marcado); la consulta sigue en el input y las tarjetas se refrescan; `user`: aviso «1 seleccionados no se modificarán por permisos.», resultado `updated=1`/`forbidden=1`, propio actualizado con `updated_by=<user>` y ajeno intacto |
| **CA-06** | Sin «Puntuación»/«Score» en tarjetas y `score` presente en `/api/v1/search` | **PASSED** | `/search` ES: 0 «Puntuación:»; EN: 0 «Score:»; `POST /api/v1/search` devuelve `score` numérico en todos los ítems (2/2) |

**Consola y red (vivo):** `0 pageerror`, `0 HTTP 5xx`; **10** mensajes de consola, todos del navegador por el sondeo `401` de `/api/v1/auth/me` previo al login (esperado); 4xx de API = solo esos `401`.

## 3. Gate E2E Human-Like (comando del encargo)

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP12/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP12-T03-tester-e2e
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

- Resultado: **`77 passed in 531.93s` · 0 failed · 0 skipped** (`75` escenarios de la batería + `S30` + `test_e2e_screenshots`).
- `S71`..`S75` (`CA-01`..`CA-06` del paquete) **PASSED** dentro del Gate; el mínimo de contraste de `S71` coincide con la medición independiente (4.76:1 Claro / 3.59:1 Oscuro).
- Consola/red del Gate: **0 `pageerror`, 0 HTTP 5xx**; 4xx esperados `401×91`, `404×5`, `415×2`, `422×3`; 101 eventos de consola del navegador por esas respuestas, sin `console.error` propio.
- Teardown: `port 8000: 0 listeners`, `port 5173: 0 listeners`, `workdir removed: yes`; solo se reescribieron las 2 capturas del Visor y `docs/images/` quedó restaurado (`git status` limpio).
- Evidencias: `IMP12-T03-tester-e2e-{results,console}.{json,txt}`, `IMP12-T03-tester-e2e-green.txt`, `IMP12-T03-tester-gate-e2e.txt`.

## 4. Regresión backend y frontend

| Suite | Comando | Resultado |
|---|---|---|
| Backend canónico | `uv run python -m pytest ../tests/unit ../tests/integration ../tests/evals -q` (desde `backend/`) | **766 passed, 3 skipped** (384.35 s), exit 0 |
| Backend invertido | `... ../tests/evals ../tests/integration ../tests/unit -q` | **766 passed, 3 skipped** (405.08 s), exit 0 |
| Frontend | `pnpm test` | **539 passed (539) en 66 archivos**, exit 0 |
| Typecheck | `pnpm run typecheck` | 0 errores |
| Lint | `pnpm run lint` | 0 errores |
| Build | `pnpm run build` | OK (`built in 25.32s`; solo el aviso preexistente de tamaño de chunk) |

Aritmética backend: `726` previos + `40` nuevas (`39` de `IMP12-T01` + `1` anti-N+1 del Loop 1) = **766**; los `3 skipped` son preexistentes (PostgreSQL/entorno). Evidencia: `IMP12-T03-tester-suites.txt`, `IMP12-T03-tester-static.txt`.

## 5. Contratos estáticos y auditorías

| Comprobación | Comando | Resultado |
|---|---|---|
| Ruff canónico | `cd backend && uv run ruff check .` | `All checks passed!` (exit 0) |
| Ruff focalizado IMP12 | `uv run --project backend ruff check --config backend/pyproject.toml tests/unit/test_imp12_*.py tests/integration/ingestion/test_imp12_*.py` | `All checks passed!` (exit 0) |
| Mypy strict | `cd backend && uv run mypy --strict` | `Success: no issues found in 91 source files` |
| Contratos | `python tools/scripts/export-contracts.py --check` | 0 drift, hashes válidos |
| Guardia + consistencia | `pytest tests/unit/test_contract_guard.py tests/unit/test_imp12_contracts.py tests/unit/test_route_consistency.py tests/unit/test_imp6_contracts.py` | **19 passed** · guardia **4/4** |
| `operationId` únicos | script del Tester sobre `docs/architecture/openapi-v1.json` | **39 operaciones, 39 únicas, 0 duplicados** |
| `uv audit` | `uv audit --project backend` | 0 vulnerabilidades (74 paquetes) |
| `pnpm audit` | `pnpm audit --json` | **1 LOW** `minimatch` (dev: eslint/@eslint/config-array/typescript-estree; vulnerable `>=11.0.6 <=11.0.9`, parche `>=11.0.10`). No se parchea; deuda `D-02` de `P-05b` |

## 6. Higiene, teardown y alcance

| Comprobación | Resultado |
|---|---|
| `check-hygiene.py` (tras escribir todas las evidencias) | **0 findings (P4 = 0)** |
| Rutas de host en `IMP12-T03-tester-*` | 0 (normalizadas a `<PROJECT_ROOT>`/`<HOST_PATH>`) |
| Puertos 8000/5173 | **0 listeners**; sin procesos Vite/Uvicorn del producto |
| `reports/implementation/IMP/` | **66 archivos / 343 578 bytes** (idéntico antes y después) |
| `reports/implementation/IMP2/` | **39 archivos / 494 216 bytes** (idéntico antes y después) |
| `temporary/` | existente e intacto (solo se añadió `temporary/imp12-t03-tester/`) |
| `docs/images/` | restaurado tras el Gate (2 capturas del Visor revertidas) |
| `git push` | **0**; el repositorio no tiene remoto configurado |
| Alcance `e1bfcd3..0501fb5` | **136 archivos**: backend sistema/ingesta/receipts (13), frontend UI/api/i18n/styles (18), tests backend (6), tests frontend/e2e (29), contratos y docs de arquitectura (3), paquete SDD (1), reportes/evidencias IMP12 (66). **Sin** `STATE.md`, `docs/sdd/tasks.md`, `docs/images/` ni archivos de dependencias |

Evidencia: `IMP12-T03-tester-hygiene.txt`, `IMP12-T03-tester-scope.txt`.

## 7. Skill `impeccable` (evidencia adicional)

| Campo | Valor |
|---|---|
| Modos | `audit` + `harden` (procedimiento manual) |
| Detector | `engine-probe`: **no disponible** (`engine 0.1.5`); no se instaló ni descargó nada |
| Cobertura | Contraste real por `getComputedStyle` en 4 combinaciones tema/viewport; foco por teclado; overflow global y de diálogo; extremos: entorno headless, RBAC ajeno, duplicado bloqueado, cancelación, sesión ausente (`401`), ancho 360 px |
| No ejecutado | Lector de pantalla real, alto contraste del SO, RTL/CJK (fuera de alcance), estados de error forzados de red (no se simulan con mocks) |

## 8. Observaciones no bloqueantes

| ID | Observación | Causa / alcance | Impacto | Recomendación |
|---|---|---|---|---|
| `O-01` | El borde superior/derecho/inferior de «Límites del lote» usa `--color-border-strong` (#94A3B8): **2.34:1** Claro y **2.07:1** Oscuro, por debajo de 3:1 | El paquete pide para ese bloque tinte + borde completo + acento lateral (cumplido: acento `4px`, texto 6.92:1/7.63:1, título 16.3:1/14.35:1); el ≥3:1 se exige a botones e inputs (cumplido). El Designer documentó este token como separador de superficie, no borde de control | Ninguno sobre el criterio aprobado; el bloque se distingue por tinte y acento | Si el CTO adopta literalmente el ≥3:1 para la caja, cambiar el borde a `--color-control-border` en `P-05b` |
| `O-02` | `ruff` invocado desde la raíz sin `--config backend/pyproject.toml` reporta **49 findings preexistentes** en archivos de `tests/` no modificados (`I001`, `RUF100`, `FURB157`, `PREF102`) | Descubrimiento de configuración de `ruff 0.17.6` desde la raíz; los archivos señalados están sin cambios en `e1bfcd3..0501fb5` y ya contenían el patrón `# noqa: E402` | 0 sobre el producto; `ruff` canónico (`backend/`) y el focalizado IMP12 dan 0 | Alinear el comando del CI/DoD con `--config backend/pyproject.toml` en `P-05b` |
| `O-03` | Con solo 2 comprobantes, `/library` no renderiza paginación | `total > PAGE_SIZE` es la condición correcta del producto | Ninguno; la paginación se midió en el Gate `S71` con la biblioteca poblada (**4.76:1**) | — |
| `O-04` | `pnpm audit` LOW `minimatch` (dev) | Deuda ya registrada `D-02` | Solo toolchain de desarrollo (eslint); no llega al bundle | Actualizar a `>=11.0.10` en `P-05b` (no se parchea aquí) |
| `O-05` | Árbol con `?? .pi/` y `?? reports/audits/IMP12/` | `.pi/` es local no versionado; la auditoría la escribe el subagente Auditor en paralelo | Ninguno; no se tocan desde Tester | El cierre de `IMP12-T03` los incorpora/ignora según corresponda |

Ningún fallo de producto quedó abierto: no hay `DEFECTO` que reproduzca una violación de `CA-01`..`CA-06`.

## 9. Evidencias (`reports/implementation/IMP12/evidence/`)

- `IMP12-T03-tester-live.txt` / `IMP12-T03-tester-live-results.json` — 6/6 escenarios en vivo, ratios, overflow, consola/red y teardown.
- `IMP12-T03-tester-ui-light-1440.png`, `-ui-dark-1440.png`, `-ui-light-360.png`, `-ui-dark-360.png` — capturas reales Claro/Oscuro en 1440×900 y 360×800.
- `IMP12-T03-tester-gate-e2e.txt` — salida del Gate (77/77).
- `IMP12-T03-tester-e2e-results.{json,txt}`, `-e2e-console.{json,txt}`, `-e2e-green.txt` — resultados, consola, red y teardown del Gate.
- `IMP12-T03-tester-suites.txt`, `IMP12-T03-tester-static.txt` — backend canónico/invertido, frontend, estáticos, contratos y auditorías.
- `IMP12-T03-tester-scope.txt`, `IMP12-T03-tester-hygiene.txt` — alcance, activos, higiene y teardown.

## 10. Dictamen

**`CONFORME / PASSED`** — `CA-01`, `CA-02`, `CA-03`, `CA-04`, `CA-05` y `CA-06` verificados en vivo sobre `0501fb5`, con Gate E2E **77/77**, backend **766+3** en ambos órdenes, frontend **539/539**, estáticos/contratos/auditorías en verde, `check-hygiene = 0 (P4 = 0)`, teardown completo, activos intactos, alcance sin archivos prohibidos y **0 push**. Las observaciones `O-01`..`O-05` son no bloqueantes y quedan documentadas con su alcance para `P-05b`.
