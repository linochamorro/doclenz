# `FINAL-T03` — Verificación independiente Tester (`P-05-FINAL`, `v1.0.0`)

**Rol:** Tester independiente (OpenCode Harness) · **Fecha:** `2026-12-20` · **Producto congelado:** `HEAD 097579a` (`feat(FINAL-T01): seal v1.0.0 and finalize portfolio README`). **Paquete:** `docs/sdd/packages/P-05-FINAL-v1-0-0-readme-screenshots-github-release.md` (`CA-01`..`CA-04`, §2). **Datos:** 100 % sintéticos; sin Docker, sin LLM reales, sin `git push`; puerto `8000` preexistente del usuario no leído, no detenido ni tocado.

## 1. Dictamen (7 campos)

| Campo | Valor |
|---|---|
| 1. Tarea / rol | `FINAL-T03` — Tester independiente (adaptación E2E `v1.0.0`, 16 capturas reales, verificación integral y paquetes) |
| 2. Fecha / base verificada | `2026-12-20` · `HEAD 097579a` |
| 3. Veredicto | **`CONFORME / PASSED`** |
| 4. Criterios verificados | `CA-01`..`CA-04`: **4/4 PASSED** (`CA-05` publicación `G-12` queda fuera del alcance del Tester y la ejecuta el Architect en `FINAL-T03`; sin commit ni push) |
| 5. Evidencia ejecutada | Generador `tests/e2e/test_final_screenshots.py` (Playwright real: **16/16** PNG `1440×900` `v1.0.0`); Gate E2E **110/110 escenarios (111 nodos)**; 6 suites dedicadas adaptadas + rama forzada sin `dist-releases/`; backend **1283+1283** (+5 skipped) canónico e invertido; frontend **104 archivos / 860 pruebas**; reales Windows **3/3**; estáticos, contratos, paquetes e higiene |
| 6. Hallazgos bloqueantes | **0** (`0 CRITICAL/HIGH/MEDIUM`) |
| 7. Riesgos / observaciones | Sin riesgos bloqueantes. Observaciones no bloqueantes: (a) nombres históricos de funciones `*_106_to_107` conservados en `tests/e2e/` aunque constantes, paquetes y ciclos se actualizaron a `0.9.9 → 1.0.0` y `1.0.1` (cosmético); (b) `tools/dist/README-INSTALACION.txt` conserva menciones históricas `v1.0.2`–`v1.0.7` y declara el instalador `DocLenz v1.0.0` (coincide con `I01` INFO del Auditor); (c) las capturas de Búsqueda, Evals y Configuración usan viewport CSS ampliado con DPR menor para renderizar un PNG final `1440×900` que muestre todos los controles/resultados, y en la captura de Configuración se oculta la línea de ruta local absoluta del respaldo por P4/privacidad sin alterar producto; (d) cambios locales de `tests/e2e/` y `docs/images/` pendientes de que el Architect publique en `FINAL-T03` |

## 2. Resultados por criterio (`CA-01`..`CA-04`)

| CA | Resultado | Verificación independiente |
|---|---|---|
| `CA-01` Sello definitivo `v1.0.0` | **PASSED** | `1.0.0` sincronizado en `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` (`doclenz-backend`, `uv lock --check` OK, 76 paquetes), `frontend/package.json`, fallback `backend/app/core/version.py` y `README.md`; `Footer.tsx` usa `package.json` + `GET /api/v1/health` real; `frontend/dist` reconstruido en `1.0.0` (mismos assets `index-HVNkSxLD.js` / `index-DdU6HP2D.css`, sin `1.0.7` ni controles retirados). Contratos: `export-contracts.py --check` = «Contratos sincronizados y hashes válidos», guardia **4/4** (`test_contract_guard.py`), **49 `operationId`** únicos. |
| `CA-02` `README.md` definitivo | **PASSED** | Verificación del `README.md` de `HEAD 097579a`: **0** coincidencias de `LLM`, `AI Evals`, `ingeniería de IA` / `ingenieria de IA`, `Docker`, `Frase exacta`, `SUNAT`; sin «Modo Híbrido/Léxico/Semántico»; apertura aprobada, sección «Por qué construí este proyecto» y 4 viñetas, badges correctos (Licencia MIT, Versión `1.0.0`, Python 3.12, React + TypeScript, SQLite + `pgvector`, sin Docker), panel «Panel de evaluaciones (*Evals*)», Búsqueda con «Buscar en:» (7 opciones), «Búsqueda exacta (distingue tildes)», Tipo/Fechas/Montos y «Limpiar filtros», versión `1.0.0`; **16** referencias de imagen coinciden con los 16 PNG de `docs/images/`; **0 enlaces locales rotos**; Auditor confirmó texto aprobado y 25 destinos relativos válidos. |
| `CA-03` 16 capturas reales `v1.0.0` | **PASSED** | Generador permanente `tests/e2e/test_final_screenshots.py` (Playwright real Edge/Chromium headless, backend Uvicorn real + `frontend/dist` real en puerto efímero, SQLite/almacén sintéticos bajo `tests/.tmp`, login real y datos 100 % sintéticos; 0 mocks de API). Ejecutado de nuevo tras el Gate E2E: **16/16 PNG** exactos en `docs/images/`, todos `1440×900`, PNG válidos y legibles, `DocLenz v1.0.0` visible en footer, 0 `#search-phrase`, 0 `#search-mode`, 0 «Frase exacta», 0 «Modo» como control, 0 «SUNAT», 0 «Proveedor LLM». Detalle en §3. `docs/images/` contiene exactamente los 16 `imp-*.png` finales (sin temporales ni extras). |
| `CA-04` Verificación integral + paquetes | **PASSED** | Gate E2E **110/110 escenarios (111 nodos)**, 0 `pageerror`, 0 HTTP 5xx, 0 mocks de API; dedicadas adaptadas todas verdes; backend canónico/invertido **1283+1283** (+5 skipped); frontend **104 archivos / 860 pruebas**; reales Windows **3/3**; `ruff`, `mypy --strict` (95), `typecheck`, `lint`, `build`, `uv lock --check`, `uv audit`, `pnpm audit`, contratos 0 drift/guardia 4/4/49 `operationId`; `test_imp23_legacy_bridge.py` y `test_imp23_scripts_and_release.py` verdes; paquetes finales íntegros; `check-hygiene.py = 0 (P4 = 0)`; `temporary/` y `tests/.tmp/` ausentes; `reports/` solo con los reportes finales autorizados; **0** listeners propios; sin commit ni push. |

## 3. Detalle de las 16 capturas reales `v1.0.0` (`docs/images/`)

Generadas sobre `HEAD 097579a` con `frontend/dist` de `v1.0.0` y backend real; escenas en Español, Claro y Oscuro, footer `DocLenz v1.0.0` visible en las 16:

| Archivo | Bytes | Tamaño | Escena verificada |
|---|---:|---|---|
| `imp-01-login-light.png` | 148 501 | 1440×900 | Login en 2 columnas sin «SUNAT», footer `DocLenz v1.0.0` |
| `imp-01-login-dark.png` | 148 059 | 1440×900 | Login oscuro en 2 columnas, footer `DocLenz v1.0.0` |
| `imp-02-home-summary-light.png` | 62 770 | 1440×900 | Inicio con resumen real: 4 comprobantes (2 boletas / 2 facturas), PEN 4130.00, recientes y accesos rápidos |
| `imp-02-home-summary-dark.png` | 63 206 | 1440×900 | Inicio oscuro con resumen real y recientes |
| `imp-03-library-receipts-light.png` | 89 069 | 1440×900 | Biblioteca: contador «Mostrando 4 comprobantes», orden por emisión descendente y fechas `DD-MM-AAAA` (emisión/carga) |
| `imp-03-library-receipts-dark.png` | 89 742 | 1440×900 | Biblioteca oscura con contador, orden por emisión y fechas `DD-MM-AAAA` |
| `imp-04-import-folder-light.png` | 42 436 | 1440×900 | Diálogo «Importar carpeta» en 2 columnas (límites + selección), carpeta sintética con 2 soportados / 1 ignorado |
| `imp-04-import-folder-dark.png` | 42 705 | 1440×900 | Diálogo «Importar carpeta» oscuro en 2 columnas con resumen de selección |
| `imp-05-viewer-receipt-items-light.png` | 105 530 | 1440×900 | Visor real de factura sintética: cards «Datos del comprobante», «Cabecera» y «Emisor», zoom `100 %` con controles y fechas `DD-MM-AAAA` (`14-05-2026`, `28-05-2026`) |
| `imp-05-viewer-receipt-items-dark.png` | 106 359 | 1440×900 | Visor oscuro con cards, zoom y fechas `DD-MM-AAAA` |
| `imp-06-search-citations-light.png` | 64 854 | 1440×900 | Búsqueda: «Buscar en:» (7 opciones), «Búsqueda exacta (distingue tildes)», Tipo, Fecha desde/hasta, Monto mínimo/máximo, «Limpiar filtros», consulta real y tarjeta de resultado con resaltado y cita `[Factura F001-00012345 — Inversiones Ñandú S.A.C., pág. 1, frag. 0]` |
| `imp-06-search-citations-dark.png` | 65 384 | 1440×900 | Búsqueda oscura con todos los controles, resultado y cita verificable |
| `imp-07-evals-light.png` | 80 873 | 1440×900 | Panel Evals explicativo («¿Qué es Evals?», «Qué revisa Evals»), historial con IDs diarios `20261221-02` / `20261221-01`, estado Completada y métricas OCR/Extracción/Recuperación/Citas |
| `imp-07-evals-dark.png` | 82 064 | 1440×900 | Panel Evals oscuro explicativo con IDs diarios `AAAAMMDD-XX` y métricas |
| `imp-08-settings-team-light.png` | 60 971 | 1440×900 | Configuración → Sistema con Respaldo (lista `doclenz-backup-20261220-01.zip`), Recuperación (origen local / cargar `.zip`) y Actualización del sistema (`Versión actual: v1.0.0`, seleccionar `.zip`, aplicar); sin «Proveedor LLM»; navegación «Equipo» visible |
| `imp-08-settings-team-dark.png` | 61 649 | 1440×900 | Configuración oscura con Respaldo, Recuperación y Actualización `.zip` `v1.0.0`, sin «Proveedor LLM» |

Nota de composición: las escenas de Búsqueda, Evals y Configuración se renderizaron con viewport CSS `1920×1200`/`1800×1125` y `deviceScaleFactor 0.75`/`0.80` para obtener PNG finales `1440×900` con formulario, resultado/cita y secciones completas; el generador fija el footer real al pie del encuadre y oculta solo en la captura de Configuración la línea de ruta local absoluta del respaldo (P4/privacidad), sin modificar producto ni API. El generador se ejecutó al final del Gate para dejar las 16 imágenes finales sobre `v1.0.0` (el Gate reescribió `imp-05-*` y fue regenerado).

## 4. Gate E2E y pruebas dedicadas

- **Gate E2E Human-Like (`tests/e2e/test_e2e_battery.py`):** **111 passed** en `880.88 s` = **110/110 escenarios** + test de capturas; evidencia `FINAL-T02-e2e-results.json`: `counts={total:110, passed:110, failed:0, screenshots:16}`, **0 `pageerror`**, **0 HTTP 5xx**, **0 mocks de API** (el único `page.route` del arnés es el aborto controlado de `login-hero.png` para el escenario de fallback visual del Login); capturas `16/16` (2 renovadas por la batería y restauradas después por el generador, 14 verificadas); teardown `port 18071: 0 listeners`, `port 18072: 0 listeners`, `workdir removed: yes`; evidencia en `tests/.tmp/e2e-gate` eliminada junto con todo `tests/.tmp/`. Puertos propios `18071`/`18072` liberados.
- **Generador de capturas (`tests/e2e/test_final_screenshots.py`):** ejecutado como script final (`{"count": 16, "version": "1.0.0"}`) y como prueba `pytest` (**1 passed**, 75.13 s).
- **Dedicadas adaptadas (solo `tests/e2e/`, aserciones conservadas):**
  - `test_imp20_production.py`: **6 passed** (`210.93 s`) + rama forzada `DOCLENZ_IMP23_FORCE_NO_DIST_RELEASES=1` (`test_imp24_ca03_real_release_update_106_to_107_8000`): **1 passed** (`57.91 s`); puerto de producción aislado `18081`, `dist-releases/` real y rama sintética sin `dist-releases/` verificadas.
  - `test_imp23_clean_copy.py`: **3 passed** (`223.55 s`).
  - `test_imp23b_clean_install_update.py`: **1 passed** (`119.16 s`).
  - `test_imp24_progress_exact_search.py` + `test_imp24b_search_field.py`: **3 passed** (`145.77 s`).
  - `test_imp25_search_cleanup_autoreload.py`: **2 passed** (`87.48 s`).
  - Adaptación aplicada: versión viva `1.0.0`, versión previa sintética `0.9.9`, siguiente sintética `1.0.1` en `test_imp20_production.py`; paquetes finales `doclenz-update-v1.0.0.zip` / `doclenz-installer-v1.0.0.zip` con tamaños/SHA-256 finales; evidencia por defecto redirigida de `reports/` a `tests/.tmp` (`run_battery.py` y `support/bootstrap_probe.py`); sin debilitar búsqueda, «Limpiar filtros», `no-cache`, recarga automática, RBAC, datos intactos ni 0 prohibidos. El único ajuste de marcadores `README-INSTALACION.txt` en `test_imp20_production.py` alinea las aserciones con el texto real de `v1.0.0` (`v1.0.4, v1.0.5, v1.0.6 y v1.0.7` + `DocLenz v1.0.0`).

## 5. Suites, estáticos y contratos

| Verificación | Resultado |
|---|---|
| Backend canónico (`tests/unit tests/integration tests/evals`) | **1283 passed, 5 skipped** (`733.15 s`) |
| Backend invertido (`tests/evals tests/integration tests/unit`) | **1283 passed, 5 skipped** (`928.08 s`) |
| Frontend completo (`pnpm test -- --run`) | **104 archivos / 860 pruebas passed** (`96.28 s`) |
| Focalizados backend T01 + legacy/scripts | **72 passed** (`test_imp20_production_mode.py`, `test_imp20_updater.py`, `test_imp23_scripts_and_release.py`, `test_imp23_legacy_bridge.py`) |
| Focalizados frontend T01 | **2 archivos / 19 pruebas passed** (`imp22-t02-footer.test.tsx`, `imp23-t02-footer.test.tsx`) |
| Reales Windows aislados (`test_imp23b_managed_windows.py`, `test_imp22_managed_windows.py`) | **3 passed** (`209.60 s`) |
| `ruff check .` (desde `backend/`) | **0 errores** |
| `mypy --strict` | **0 errores** (95 archivos) |
| `pnpm typecheck` / `pnpm lint` / `pnpm build` | **0** / **0** / **0** (2 258 módulos; aviso informativo de chunk >500 kB) |
| `uv lock --check` / `uv audit` / `pnpm audit` | **0** (76 paquetes) / **0** (75 paquetes) / **0** |
| `export-contracts.py --check` + guardia + `operationId` | **0 drift**, **4/4**, **49 únicos** |
| README / versión / secretos | `1.0.0` en `VERSION`, `pyproject.toml`, `uv.lock`, `package.json`, `version.py` y `README.md`; 0 términos prohibidos; 0 enlaces locales rotos; 0 secretos reales en árbol/HISTORIAL (escaneo rápido propio sin hallazgos + cobertura completa del Auditor en `reports/audits/FINAL/FINAL-auditor.md`) |

## 6. Paquetes finales (`dist-releases/`, no versionado)

`dist-releases/` contiene exactamente 2 ZIP `v1.0.0` intactos (recalculados tras toda la verificación):

| Paquete | Bytes | SHA-256 | Verificación |
|---|---:|---|---|
| `doclenz-update-v1.0.0.zip` | **1 052 936** | `0f5900c3aa2830f13f7dcae84df9a7a354897ead28f3ad0a9198dcc6355731b2` | `testzip` OK; **118 entradas** = `manifest.json` + **117 archivos**; manifiesto `app=doclenz`, `version=1.0.0`, `format_version=1`; **117/117** SHA-256 y tamaños válidos; 0 no listados/faltantes; **0 prohibidos** (`tests/`, `reports/`, `data/`, `temporary/`, `.git/`, `.pi/`, `node_modules/`, `*.db`, `*.pem`, etc.; `.env.example` permitido está presente); `VERSION=b"1.0.0\n"`; `tools/dist/README-INSTALACION.txt` presente e idéntico al repo; bundle JS `index-HVNkSxLD.js` en `1.0.0`, sin `1.0.7` ni controles retirados |
| `doclenz-installer-v1.0.0.zip` | **1 051 451** | `967257bc74a6f4bcafd360118954de172946c28b51e1bb73a7a76e8aa1773b31` | **4 entradas exactas**: `Instalar-DocLenz.bat`, `README-INSTALACION.txt`, `scripts/install-doclenz.ps1`, `doclenz-update-v1.0.0.zip`; payload embebido **idéntico byte a byte** al update (1 052 936 B, mismo SHA-256); `README-INSTALACION.txt` idéntico al repo |

## 7. Higiene, teardown y cierre

- `tools/scripts/check-hygiene.py`: **0 findings (`P4 = 0`, sin secretos ni archivos indexados prohibidos)** tras escribir este reporte y al cierre.
- `temporary/`: **ausente**. `tests/.tmp/`: **ausente** (eliminado tras Gate y generador; sin residuos propios; el Auditor no dejó residuos en `tests/.tmp`).
- `reports/`: solo `reports/audits/FINAL/FINAL-auditor.md` y este `reports/implementation/FINAL/FINAL-T03-tester.md`; sin `evidence/`, `IMP25`, archivos T01 ni archivos sueltos; no se borró ni modificó el reporte del Auditor.
- `0` listeners/procesos propios al cierre (puertos `18071`, `18072`, `18081`, `18082`, `5173` libres); puerto `8000` preexistente del usuario no leído, no detenido ni tocado.
- Ámbito de escritura respetado: solo `tests/e2e/` (9 archivos adaptados + `test_final_screenshots.py`), `docs/images/imp-*.png` (16 capturas finales) y este reporte. Sin cambios en `backend/`, `frontend/` (fuera de `frontend/dist` ignorado por build), `README.md`, `VERSION`, `tools/`, `dist-releases/`, `docs/` (salvo `docs/images/`), `STATE.md`, `temporary/`, `.pi/` ni instalación real en disco `C:`.
- **Sin commit ni push** (el Architect publica en `FINAL-T03`); árbol de trabajo con los cambios locales de `tests/e2e/`, `docs/images/` y reportes finales para revisión.

## Addendum CI (2026-12-21)

**Alcance:** seguimiento de cierre `FINAL-T02` tras el fallo de CI en `786d58c`; solo apéndice append-only, sin modificar el cuerpo original ni producto, tests, `tools/`, `dist-releases/`, `STATE.md`, `docs/` u otros reportes.

- **Commits revisados (`786d58c..20a1837`):** `f506ce6`, `866da94`, `051200c`, `20a1837` (49 archivos: `.github/workflows/ci.yml`, 2 migraciones y 46 pruebas; sin cambios de lógica de aplicación fuera de portabilidad SQL). Remediaciones verificadas: booleanos SQL portables `TRUE`/`FALSE` en `c1d2e3f4a5b6`; `CAST(:rule_json AS json)` condicional para PostgreSQL; `ERRCODE = 'check_violation'` en triggers de `a7ef2dbdf480`; CI con `--basetemp "$RUNNER_TEMP/..."` y provisión local de OCR antes de pruebas SQLite; ajustes de imports/orden ruff, `waitFor` en `tests/frontend/imp10-t02-api.test.tsx`, limpieza de symlink POSIX, bootstrap hermético, `next(...)` en stream, expectativa de catálogo de perfiles PostgreSQL a **2** (coherente con el esquema de 2 perfiles) y expectativas de API mount sin debilitar cobertura (sin eliminación de aserciones funcionales ni de casos).
- **CI run `50709620863`:** verificado con `gh run view` sobre `headSha 20a1837c6525560d225bb61e50a98d2ff25710a0`: estado `completed`, conclusión **`success`**; 4/4 jobs en **`success`** (`PostgreSQL 16 con pgvector (adaptador)`, `Backend sobre SQLite local (sin Docker)`, `Higiene del repositorio (P4 = 0)`, `Frontend (typecheck, lint, pruebas y build)`).
- **Paquetes finales regenerados (`dist-releases/`, exactamente 2 ZIP, solo lectura):**
  - `doclenz-update-v1.0.0.zip` — **1 053 029 B**, SHA-256 `fc0defbf7fc6afb8761838835f04cdc6e806d2a3e11df344c8212a565c70db12`; `testzip` OK; **118 entradas** = `manifest.json` + **117 archivos**; manifiesto `version=1.0.0`, `format_version=1`, `app=doclenz`; **117/117** SHA-256 y tamaños válidos; **0 prohibidos**; `VERSION=1.0.0`; incluye las 4 migraciones y las corregidas `a7ef2dbdf480_core_persistence_schema.py` y `c1d2e3f4a5b6_receipts_and_receipt_catalog.py` idénticas byte a byte al árbol (`check_violation`, `CAST(:rule_json AS json)`, `TRUE`/`FALSE`).
  - `doclenz-installer-v1.0.0.zip` — **1 051 553 B**, SHA-256 `5bd164aca85f6dcb61c9c2004b562663ea1ffe720edd42d58cec36685853eb28`; **4 entradas exactas** (`Instalar-DocLenz.bat`, `README-INSTALACION.txt`, `scripts/install-doclenz.ps1`, `doclenz-update-v1.0.0.zip`); payload embebido **idéntico byte a byte** al update (mismo SHA-256 `fc0defbf...c70db12`).
- **Focalizados ejecutados:** backend **60 passed** (`39.90 s`) en `tests/unit/test_imp25_static_cache.py`, `tests/unit/test_contract_guard.py`, `tests/integration/test_persistence_sqlite.py`, `tests/unit/test_sqlite_url_normalization.py`, `tests/unit/ingestion/test_folder_path_policy.py`, `tests/unit/ingestion/test_ocr_adapter.py`; frontend **1 archivo / 10 pruebas passed** (`3.43 s`) en `tests/frontend/imp10-t02-api.test.tsx`; 0 fallos.
- **Higiene / teardown:** `check-hygiene.py = 0 findings (P4 = 0)` tras escribir este apéndice; `temporary/` y `tests/.tmp/` ausentes al cierre; 0 listeners/procesos propios; sin cambios en producto/tests/tools/dist-releases/docs ni otros reportes; sin commit ni push. Único archivo modificado por este seguimiento: este apéndice en `reports/implementation/FINAL/FINAL-tester.md`.
- **Dictamen:** se mantiene **`CONFORME / PASSED`** para `FINAL-T02` (`v1.0.0`, paquetes finales e integral) y el CI de `20a1837` queda confirmado en verde.
