# P-05-IMP25 — Cierre del bloque (Architect) y guía corta para Lino: actualización directa `v1.0.6 → v1.0.7` (sin reinstalar)

**Bloque:** `P-05-IMP25` — Simplificación de `/search` (sin «Frase exacta» ni «Modo»), botón «Limpiar filtros», `Cache-Control: no-cache` en `index.html` + recarga automática tras actualizar, depuración de `reports/` (Opción A) y release `v1.0.7`.
**Paquete:** `docs/sdd/packages/P-05-IMP25-search-cleanup-autoreload-reports-prune.md` · **Tareas:** `IMP25-T01` (Developer + Designer), `IMP25-T02` (Developer), `IMP25-T03` (Auditor + Tester + Architect).
**Harness:** OpenCode · **Fecha:** `2026-12-20` · **Base:** `b7f55a7` · **Producto:** `cd91319` + commit de cierre · **P4 = 0**.
**Dictamen:** **`CONFORME / PASSED`** (`CA-01`..`CA-05`), **0 CRITICAL / 0 HIGH / 0 MEDIUM / 0 LOW** del Auditor independiente y **CONFORME / PASSED** del Tester independiente.

---

## 1. Resultado por criterio

| CA | Criterio | Veredicto | Evidencia clave |
|---|---|---|---|
| `CA-01` | Simplificar UI de `/search` | **PASSED** | En `SearchFilters.tsx` y `SearchView.tsx` se retiraron de la UI visible «Frase exacta» (`#search-phrase`) y «Modo» (`#search-mode`, `MODES`, claves `search.filter.phrase`, `search.filter.mode`, `search.mode.*` en ES/EN). Controles visibles: Texto de búsqueda (`#search-query`), «Buscar en:» (`#search-field`, 7 opciones), checkbox «Búsqueda exacta (distingue tildes)» (`#search-exact`), y en Filtros: Tipo de comprobante, Fecha desde / hasta y Monto mínimo / máximo, más «Buscar» y «Limpiar filtros». `FilterValues`/`emptyFilters` solo conservan filtros visibles; `searchState.ts` ignora `phrase`/`mode` legacy sin romper. Contrato backend retrocompatible intacto: `SearchView` envía `mode: "hybrid"` fijo y `phrase` solo derivado de la sintaxis entre comillas (`parseQuery`) o `null`. Pruebas unit/frontend/E2E adaptadas sin debilitar cobertura; en vivo no existen `#search-phrase`, `#search-mode`, «Frase exacta» ni «Modo» en ES/EN, 360×800 Claro/Oscuro sin overflow. `docs/architecture/04-api-and-component-contract.md §27` actualizado. |
| `CA-02` | Botón «Limpiar filtros» / «Clear filters» | **PASSED** | Botón accesible `button[data-testid="search-clear-filters"]` junto a «Buscar», ES «Limpiar filtros» / EN «Clear filters» (`search.action.clear`, paridad tipada). Deshabilitado en estado limpio (sin texto, filtros, `field`, `exact` ni envío); habilitado con texto, cualquier filtro visible, cambio de campo, exacta o búsqueda enviada. Al pulsarlo limpia consulta, filtros a `emptyFilters()`, envío a `null` (vuelve a `search-initial` sin emitir nueva consulta), página, errores, `clearSearchState()` en `sessionStorage` y descarta la selección/cola/Diálogos al desmontar `SearchResults`. Verificado en Playwright real ES/EN, Claro/Oscuro y 360 px sin overflow, con búsqueda posterior y restauración «← Atrás» funcionales. |
| `CA-03` | Recarga automática tras actualizar + `no-cache` en `index.html` | **PASSED** | `backend/app/main.py` (`_file_response`) sirve `index.html` (raíz, rutas SPA, acceso directo, GET y HEAD) con `Cache-Control: no-cache, no-store, must-revalidate`, conservando `X-Content-Type-Options: nosniff`; los archivos de `assets/*` con hash mantienen caché normal (sin cabecera restrictiva). En `SystemTab.tsx`, al confirmar `100 %` (respuesta inmediata sin reinicio o polling que verifica la versión objetivo) guarda `target_version` en `sessionStorage` (`doclenz.updateAppliedNotice.v1`, helpers tolerantes a SSR/errores) y dispara recarga automática única mediante `reload` inyectable (por defecto `window.location.reload()`). Tras la recarga consume el aviso una vez, restaura `appliedVersion` y muestra `[data-testid="update-applied"]` con `v1.0.7`, con «Aplicar actualización» deshabilitado hasta `.zip` nuevo; error y timeout no guardan aviso ni recargan. Verificado en ciclo real aislado `v1.0.6 → v1.0.7` con recarga automática real del navegador (sin `Ctrl+F5`): barra `15 → 40 → 45..90 → 100 %`, banner restaurado, Footer/Sistema `DocLenz v1.0.7`, nueva UI de `/search` operativa, `200 restarting`, PID viejo muere, health `1.0.7`, `MainWindowHandle=0`, `VERSION=1.0.7`, centinela ausente, 5 archivos `tools/dist/` copiados, `$job`/`.update-staging` limpios, `.env`, usuarios, documentos, recibos y respaldo intactos + respaldo preventivo nuevo, `Detener-DocLenz.bat` exit 0, 0 listeners propios y 0 `pageerror`/5xx. |
| `CA-04` | Depuración de `reports/` (Opción A) | **PASSED** | Eliminados físicamente y del índice Git **3 663 archivos** (y `reports/intake/`) y **111 subdirectorios** de iteraciones pasadas (`F00..F05`, `IMP..IMP24b`, `P05b-prep`, `evidence/` y reportes T01). `reports/` queda únicamente con los 3 reportes finales vigentes: `reports/implementation/IMP25/IMP25-T03-tester.md`, `reports/audits/IMP25/IMP25-auditor.md` y `reports/verification/P05-IMP25-architect.md` (sin carpetas `evidence/` ni archivos sueltos). `tools/` y `tests/` intactos; `tests/unit/test_imp23_legacy_bridge.py` conservado justificadamente (el puente sigue en `tools/` y pasa 4/4). Las escrituras laterales de evidencia del Gate (`battery.py` IMP12/IMP13) se redirigieron a `ctx.recorder.evidence_dir` bajo `tests/.tmp` y se eliminaron; `check-hygiene.py = 0 (P4=0)`, contratos 0 drift y guardia 4/4 tras la limpieza. |
| `CA-05` | Bump `1.0.7` y paquetes en `dist-releases/` | **PASSED** | Versión `1.0.7` sincronizada en `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` (`uv lock --check` = 0), `frontend/package.json`, `backend/app/core/version.py` (`_FALLBACK_VERSION`) y `README.md`; `tools/` intacto. Contratos validados (`export-contracts.py --check` = 0 drift, guardia 4/4, 41 paths y 49 `operationId` únicos). `dist-releases/` limpio de `v1.0.6` y con exactamente los 2 ZIP `v1.0.7` no versionados (tabla §2). |

---

## 2. Paquetes finales en `dist-releases/` (no versionados)

| # | Archivo | Tamaño | SHA-256 |
|---|---|---:|---|
| 1 | `doclenz-update-v1.0.7.zip` | **1 052 901 B** | `a8b5a5f3d851e7e913322f54ca6fb4f23c1d05896dd42f4c652f31ac213f8a9c` |
| 2 | `doclenz-installer-v1.0.7.zip` | **1 051 350 B** | `ab0fcac7b43cec7daf5e99db8c0dc37ff26232e10e36bed5f454fa801e70670c` |

- **`doclenz-update-v1.0.7.zip`:** manifiesto `format_version=1`, `app="doclenz"`, `version="1.0.7"`; `VERSION=1.0.7`; **118 entradas = manifiesto + 117 archivos**; **117/117** SHA-256/tamaños OK; **0 prohibidos**; 0 excluidos; 0 rutas fuera de whitelist; ausentes `tools/dist/Generar-Release.bat`, `tools/dist/Instalar-DocLenz.bat` y `tools/dist/install-doclenz.ps1`; presente `tools/dist/README-INSTALACION.txt`; 117/117 archivos idénticos al árbol y a `frontend/dist` reconstruido (`index-DKG7FP-B.js`, `index-DdU6HP2D.css`, `favicon.svg`, `index.html`, `login-hero.png`).
- **`doclenz-installer-v1.0.7.zip`:** **4 entradas exactas** (`Instalar-DocLenz.bat`, `README-INSTALACION.txt`, `scripts/install-doclenz.ps1`, `doclenz-update-v1.0.7.zip`); payload embebido **1 052 901 B**, SHA-256 `a8b5a5f3...f8a9c`, **idéntico byte a byte** al update; 118/117 entradas; 117/117 hashes; 0 prohibidos; los 3 archivos exteriores idénticos al árbol.
- `dist-releases/` contiene exactamente los 2 ZIP, ignorado por Git (0 archivos versionados); árbol versionado en `1.0.7`.

---

## 3. Verificación independiente e higiene

- **Auditor:** `reports/audits/IMP25/IMP25-auditor.md` — **`READY_WITH_CONCERNS`, 0 CRITICAL / 0 HIGH / 0 MEDIUM / 0 LOW**; `CA-01`..`CA-05` conformes en su alcance; **2 INFO** no bloqueantes, `DEFER`, sin `G-10`:
  - `I01`: referencias históricas en documentos y `STATE.md` a reportes/evidencias podados; el cierre actualiza `STATE.md` a `v1.0.7` (los enlaces históricos de docs/specs quedan como registro con `DEFER`).
  - `I02`: `tools/dist/README-INSTALACION.txt` (y su copia empaquetada) conserva la mención histórica a `v1.0.6` porque `tools/` debía permanecer intacto en este paquete; `README.md`, `VERSION`, health y Footer están en `1.0.7`; `DEFER` al próximo paquete que autorice cambios en `tools/`.
  - Pruebas focales propias: backend **73 passed**; frontend **10 archivos / 90 pruebas passed**; `ruff` 0; `mypy --strict` 0 (95 archivos); `tsc` 0; `eslint` 0; `build` 0; `uv lock --check` 0; `uv audit` 0; `pnpm audit` 0; contratos 0 drift, guardia 4/4, 49 `operationId`; recálculo independiente de paquetes/hashes/entradas/117 archivos/payload embebido/`frontend/dist`.
- **Tester:** `reports/implementation/IMP25/IMP25-T03-tester.md` — **`CONFORME / PASSED`** sobre `cd91319`:
  - **CA-01..CA-03 en vivo:** Playwright real sin mocks de API en `/search` (controles permitidos, ausencia de «Frase exacta»/«Modo», ES/EN, 360×800 Claro/Oscuro sin overflow), «Limpiar filtros»/«Clear filters» (deshabilitado/habilitado, limpieza total y `sessionStorage`, selección/cola, retorno a `search-initial` sin nueva consulta), `Cache-Control: no-cache, no-store, must-revalidate` real en `index.html` y caché normal en `assets/*`, y actualización real aislada **`v1.0.6 → v1.0.7` en 1 paso** con recarga automática real del navegador (sin `Ctrl+F5`), banner restaurado `update-applied` con `v1.0.7`, botón deshabilitado, nueva UI operativa, datos/usuarios/`.env`/respaldos intactos + respaldo preventivo, `Detener-DocLenz.bat` exit 0 y 0 listeners.
  - **Nueva E2E IMP25 (`tests/e2e/test_imp25_search_cleanup_autoreload.py`):** **2 passed** (27.08 s y 61.84 s), Playwright real, 0 mocks de API.
  - **Gate E2E Human-Like (`tests/e2e/test_e2e_battery.py`):** **111 passed = 110/110 escenarios (111 nodos)**, 0 `pageerror`, 0 HTTP 5xx, 0 mocks, teardown 0 listeners en puertos propios (`8013`/`5183`), workdir eliminado, `docs/images/` restaurado a los 16 PNG `imp-*` de `HEAD`.
  - **E2E dedicadas:** `test_imp20_production.py` **6 passed** + rama forzada sin `dist-releases/` **1 passed**; `test_imp23_clean_copy.py` **3 passed**; `test_imp23b_clean_install_update.py` **1 passed**; `test_imp24_progress_exact_search.py` + `test_imp24b_search_field.py` **3 passed**.
  - **Suites/estáticos:** backend canónica e invertida **1283 passed, 5 skipped** (base 1282 + 1 nueva); frontend **104 archivos / 860 pruebas passed**; focalizados T01 + legacy/scripts **17 passed**; frontend focal IMP25 **17 passed**; reales Windows `managed=True` `1.0.6 → 1.0.7` en verde; `ruff` 0; `mypy --strict` 95 archivos 0; `tsc` 0; `eslint` 0; `build` 0; `uv lock --check` 0 (76); `uv audit` 0; `pnpm audit` 0; contratos 0 drift, guardia 4/4, **49 `operationId`**.
- **Higiene/teardown:** `check-hygiene.py = 0 (P4=0)`; `temporary/` y `tests/.tmp/` ausentes; `dist-releases/` exactamente 2 ZIP `v1.0.7` intactos e ignorados por Git; `reports/` únicamente con los 3 reportes finales; `docs/images/` 16 PNG `imp-*`; 0 listeners/procesos propios; el puerto `8000` preexistente de la instalación real de Lino no fue leído, iniciado, detenido ni tocado; `<CLEAN_INSTALL_ROOT>` no tocado; **0 push** (`G-12` cerrado); `.pi/` preexistente fuera de Git.

---

## 4. Guía corta para Lino — actualizar directo `v1.0.6 → v1.0.7` (sin reinstalar)

> **No necesitas instalador limpio ni borrar datos.** Esta actualización se aplica en **un solo paso** sobre tu instalación `v1.0.6` actual y conserva tus comprobantes, usuarios, `.env` y respaldos. Además, al terminar la interfaz se **recarga sola** para mostrarte la versión nueva sin `Ctrl + F5`.

1. **Prepara el paquete:** copia `dist-releases/doclenz-update-v1.0.7.zip` a una ubicación accesible. Debe pesar **1 052 901 bytes** y su SHA-256 es `a8b5a5f3d851e7e913322f54ca6fb4f23c1d05896dd42f4c652f31ac213f8a9c` (opcional: `Get-FileHash -Algorithm SHA256`).
2. **Abre DocLenz `v1.0.6`** e inicia sesión como administrador.
3. Ve a **Configuración → Sistema → Actualización del sistema** y pulsa **«Seleccionar archivo .zip»**; elige `doclenz-update-v1.0.7.zip`.
   - Debe inspeccionarlo y mostrar la tarjeta **`v1.0.6 → v1.0.7`**, **117 archivos** e **«Integridad SHA-256 verificada»**.
4. Pulsa **«Aplicar actualización»**, confirma el respaldo preventivo y espera. Verás la **barra de progreso**: `15 %` validando y creando respaldo → `40 %` aplicando y reiniciando → `45 %–90 %` esperando reconexión → `100 %` completada. Al terminar, el navegador **se recarga automáticamente** y muestra el aviso **«Actualización aplicada. Nueva versión: v1.0.7.»**; el botón «Aplicar actualización» queda deshabilitado para ese archivo hasta elegir otro `.zip`. El reinicio es silencioso (sin ventana negra de consola).
5. **Verifica `v1.0.7`:**
   - En **Configuración → Sistema** debe verse **«Versión actual: v1.0.7»** y en el Footer **`DocLenz v1.0.7`**.
   - Tus comprobantes, usuarios, `.env`, `data/` y respaldos siguen intactos; aparece un respaldo preventivo nuevo en **Configuración → Sistema → Respaldos**; `.update-staging/` quedó limpio y no existe `update-error.log`.
   - **Nueva búsqueda limpia en `/search`:** ya no verás «Frase exacta» ni «Modo»; solo **Texto de búsqueda**, el selector **«Buscar en:»** (7 opciones), el checkbox **«Búsqueda exacta (distingue tildes)»**, y en Filtros: **Tipo de comprobante**, **Fecha desde / hasta** y **Monto mínimo / máximo**, junto a **«Buscar»** y **«Limpiar filtros»**.
   - **«Limpiar filtros»** está deshabilitado cuando no hay nada que limpiar; tras escribir una búsqueda o elegir filtros, al pulsarlo borra la consulta, todos los filtros, la selección activa y el estado guardado, y te devuelve a la vista inicial limpia sin relanzar una búsqueda. Vuelve a buscar y verás los resultados normalmente (y «← Atrás» sigue restaurando tu búsqueda).
6. **Si algo falla:** captura el mensaje visible y, si existiera, el contenido de `.update-staging/<job>/update-error.log` (sin compartir contraseñas ni datos reales). No borres `data/` ni `.env`: el actualizador hace rollback automático y relanza DocLenz; el respaldo preventivo permite recuperar desde **Configuración → Sistema → Recuperación**. El instalador `doclenz-installer-v1.0.7.zip` es solo para una instalación limpia nueva (no lo necesitas para actualizar).

---

## 5. Pendientes no bloqueantes y parada

- **INFO de `IMP25`:** `I01` (referencias históricas en docs/specs a reportes podados; `STATE.md` actualizado en este cierre) e `I02` (`tools/dist/README-INSTALACION.txt` conserva mención histórica a `v1.0.6` porque `tools/` quedó intacto). Ambos `DEFER`, sin `G-10`.
- **Deuda previa:** diferidos `IMP24b` (`L01`, `I01`), `IMP24` (`L02`, `I01`, `I02`), `IMP23b` (`L01`, `L02`, `I01`–`I03`), `H-10`–`H-12` y `P-05b-prep` (`L01`, `L03`).
- **`G-12` continúa CERRADO** (sin remoto ni `git push`); tras la validación manual de Lino (`v1.0.6 → v1.0.7`) y la revisión del CTO se decidirá la publicación y el cierre de `F05-T06`.

---

## 6. Firma

- Architect: `architect` (OpenCode Harness) · `2026-12-20`
- Datos de prueba 100 % sintéticos · Sin Docker · Sin LLM reales · `temporary/` y `tests/.tmp/` ausentes · `reports/` únicamente con los 3 reportes finales · Sin `git push` (`G-12` cerrado) · `<CLEAN_INSTALL_ROOT>` no tocado.
