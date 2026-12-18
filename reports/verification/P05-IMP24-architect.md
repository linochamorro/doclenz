# P-05-IMP24 — Cierre del bloque (Architect) y guía corta para Lino: actualización directa `v1.0.4 → v1.0.5` (sin reinstalar)

**Bloque:** `P-05-IMP24` — Barra de progreso aproximado en Actualización del sistema + «Búsqueda exacta» sensible a tildes en `/search` + release `v1.0.5`.
**Paquete:** `docs/sdd/packages/P-05-IMP24-update-progress-and-exact-search.md` · **Tareas:** `IMP24-T01` (Developer) + `IMP24-T02` (Designer) + `IMP24-T03` (Auditor + Tester + Architect).
**Harness:** OpenCode · **Fecha:** `2026-12-17` · **Base:** `d82ba97` · **Producto:** `67d96e0` + commit de cierre · **P4 = 0**.
**Dictamen:** **`CONFORME / PASSED`** (`CA-01`..`CA-03`), **0 CRITICAL / 0 HIGH / 0 MEDIUM** del Auditor independiente y **CONFORME / PASSED** del Tester independiente.

---

## 1. Resultado por criterio

| CA | Criterio | Veredicto | Evidencia clave |
|---|---|---|---|
| `CA-01` | Barra de progreso aproximado durante la actualización del sistema | **PASSED** | `SystemTab.tsx`: bloque `role="status"` + `aria-live="polite"` con `<progress value max=100 aria-valuenow aria-valuemin aria-valuemax>`; etapas `15 %` validando y creando respaldo → `40 %` aplicando y reiniciando → polling `45 %→90 %` esperando reconexión → `100 %` completada pintada con `flushSync` antes del banner final; error y timeout limpian la barra; «Aplicar actualización» queda deshabilitado para el archivo ya aplicado hasta seleccionar otro `.zip`. En vivo con Playwright real durante la actualización gestionada se observó `validating 15 % → applying 40 % → waiting 45..58 % monótona → completed 100 %`, ES/EN, Claro/Oscuro, 360 px con overflow `0`. |
| `CA-02` | Opción «Búsqueda exacta (distingue tildes)» en `/search` | **PASSED** | Backend: `POST api/v1/search` acepta query param opcional `exact: bool = False`; con `exact=true` omite FTS5 y canal semántico (0 llamadas a `embed()`), consulta solo `confirmed` con `JOIN Receipt`, aplica todos los filtros activos del DTO (`profile_id`, `date_eq`/`date_from`/`date_to` sobre `coalesce(issue_date, document_date)`, `amount_min`/`amount_max`, `phrase`), compara subcadena literal con `q.strip().casefold()` **preservando tildes** sobre `issuer_name`, `issuer_ruc`, `issuer_address`, `customer_name`, `customer_doc_number`, `customer_address`, `series`, `correlative`, `Document.title` y descripciones de ítems; `total` exacto, orden determinista y paginación `page_size <= 1000`. Frontend: checkbox accesible ES/EN, `exact` persistido en `searchState.ts` y restaurado con «← Atrás», `?exact=true` solo como query (fuera del cuerpo JSON), `SafeHighlight` respeta tildes (`PRÓCERES` resalta `PRÓCERES`/`próceres`, nunca `PROCERES`). En vivo: 24 documentos sintéticos (22 con `BOTICA PRÓCERES FARMA`, 1 sin tilde, 1 solo-OCR); `exact=true` → `total=22` excluyendo sin tilde y solo-OCR; `exact` desmarcado → `total=24`; filtros (boleta `1`, fechas `6`, montos `4`), paginación `20→2`, resaltado, «← Atrás» y edición en lote sobre 1 resultado exacto verificado (solo el seleccionado cambia, el resto y el sin tilde intactos). |
| `CA-03` | Bump `1.0.5` + paquetes y actualización directa `v1.0.4 → v1.0.5` en 1 paso sin reinstalar | **PASSED** | Versión `1.0.5` sincronizada en `VERSION`, `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json` y fallback `backend/app/core/version.py`; Footer lee `package.json` sin `1.0.3` hardcodeado. Copia aislada equivalente `v1.0.4` actualizada en 1 solo paso con `doclenz-update-v1.0.5.zip` real (barra de progreso observada, `200 restarting` `4.547 s`, PID viejo muere `0.578 s`, health `1.0.5` en `25.344 s`, `MainWindowHandle=0`, Footer/Sistema `DocLenz v1.0.5`, `VERSION=1.0.5`, centinela del worker instalado ausente, `apply-update.ps1` = ZIP, 5 archivos `tools/dist/` copiados, `$job`/`.update-staging` limpios, `.env`, usuarios, documentos, recibos y respaldos intactos + respaldo preventivo, búsqueda exacta `1/1` por tilde tras reinicio, `Detener-DocLenz.bat` exit 0, 0 listeners). |

---

## 2. Qué se entregó

1. **Backend `exact=true` (`IMP24-T01`):**
   - `backend/app/modules/search/routes.py`: `exact: Annotated[bool, Query()] = False` en `POST api/v1/search` y propagación a `run_search(..., exact=exact)`.
   - `backend/app/modules/search/service.py`: `run_exact_search`, `exact_match_needle` (`strip().casefold()`, conserva diacríticos) y `receipt_matches_needle` (subcadena literal sobre campos estructurados + ítems); filtros estructurados activos, solo `confirmed`, anclaje al primer chunk real, orden determinista (`issue_date` desc con nulos al final → `created_at` desc → `id` desc), `total` exacto y paginación; `q` vacío mantiene el camino de solo filtros; `exact=false` retrocompatible.
   - Contratos regenerados: `docs/architecture/openapi-v1.json` y `docs/architecture/contracts-manifest.json` (`exact` query param booleano opcional `default=false`; `SearchRequest`/`SearchResponse` sin cambios incompatibles; `schema.ts` sin cambio de contenido). `0` drift, guardia `4/4`, **49 `operationId`** únicos.
   - Pruebas TDD RED→GREEN: `tests/unit/search/test_imp24_exact_search_unit.py` (14) y `tests/integration/search/test_imp24_exact_search.py` (13) = **27** nuevas; backend canónico e invertido **1235 passed, 5 skipped**.
2. **Frontend (`IMP24-T02`):**
   - `frontend/src/features/settings/components/SystemTab.tsx`: barra de progreso determinada con etapas `15/40/45-90/100`, `flushSync` antes del banner, limpieza en error/timeout, botón deshabilitado tras éxito hasta nuevo `.zip`; helper `updateProgressPercentForAttempt` monótono y acotado.
   - `frontend/src/features/search/`: checkbox accesible `#search-exact` ES/EN, `exact` persistido y restaurado en `searchState.ts`, `SearchView` envía `exact=true` como query param (`endpoints.search(exact)`), `toSearchWire` elimina `exact` del cuerpo JSON, `ResultCard`/`SafeHighlight` propagan `exact` (`highlightFlags` `giu`/`gi`, tildes respetadas).
   - i18n ES/EN con paridad tipada; estilos sobrios sin gradientes con tokens Claro/Oscuro y 360 px sin overflow; `docs/architecture/04-api-and-component-contract.md §25` actualizado; Footer fallback `1.0.5`.
   - Pruebas TDD frontend RED→GREEN: `imp24-t02-update-progress.test.tsx` (8), `imp24-t02-exact-search-ui.test.tsx` (10), `imp24-t02-exact-search-api.test.tsx` (4); ajustes de regresión sin debilitar; frontend **100 archivos / 827 pruebas PASSED**.
3. **Versión y paquetes (`IMP24-T03`):**
   - `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` (`uv lock --check` 0), `frontend/package.json` y `_FALLBACK_VERSION` en `1.0.5`; `tools/dist/README-INSTALACION.txt` coherente con `1.0.5` y referencias históricas.
   - `dist-releases/` limpio de artefactos viejos y con **exactamente 2 ZIP** (no versionados, ignorados por Git): `doclenz-update-v1.0.5.zip` y `doclenz-installer-v1.0.5.zip`.
4. **Pruebas/automatización:**
   - Adaptadas sin debilitar: `tests/integration/ingestion/test_imp23b_managed_windows.py` (par real `1.0.5 → 1.0.6`, 2 passed) y pruebas de versión/Footer de backend y frontend; `test_imp22_managed_windows.py` sigue en verde (1 passed).
   - `tests/e2e/`: `battery.py` (S108/S109 a `1.0.5`), `support/constants.py` y `support/runtime.py` (puertos por defecto `8000`/`5173` sin cambios; overrides `DOCLENZ_E2E_API_PORT`/`DOCLENZ_E2E_UI_PORT` opcionales para aislar cuando un proceso preexistente del usuario ocupa `8000`), `test_imp20_production.py` (`1.0.5`/`1.0.6`, rama `dist-releases` v1.0.5 y rama forzada sin `dist-releases`), `test_imp23_clean_copy.py` (v1.0.5), `test_imp23b_clean_install_update.py` (ciclo UI `v1.0.4 → v1.0.5` con barra de progreso + búsqueda exacta + datos intactos) y nuevo `test_imp24_progress_exact_search.py` (CA-01/CA-02/CA-03 en vivo).

---

## 3. Paquetes finales en `dist-releases/` (no versionados)

| # | Archivo | Tamaño | SHA-256 |
|---|---|---:|---|
| 1 | `doclenz-update-v1.0.5.zip` | **1 051 422 B** | `b331957b0c51fe3f4cbcd994417e252696e694858bc098d169d48986e2bac7eb` |
| 2 | `doclenz-installer-v1.0.5.zip` | **1 049 825 B** | `269582a6f143dc28e9d1fbedaa2d9536fdac3e3f4c55ef6c66c6365643e49c06` |

- **`doclenz-update-v1.0.5.zip`:** manifiesto `format_version=1`, `app="doclenz"`, `version="1.0.5"`; `VERSION` empaquetado `1.0.5`; **118 entradas = manifiesto + 117 archivos**; **117/117** SHA-256/tamaños OK; **0 prohibidos**; 0 excluidos; ausentes `tools/dist/Generar-Release.bat`, `tools/dist/Instalar-DocLenz.bat` y `tools/dist/install-doclenz.ps1`; presente `tools/dist/README-INSTALACION.txt`; incluye el backend con `run_exact_search` y el bundle frontend con la barra de progreso y «Búsqueda exacta».
- **`doclenz-installer-v1.0.5.zip`:** **4 entradas exactas** (`Instalar-DocLenz.bat`, `scripts/install-doclenz.ps1`, `README-INSTALACION.txt`, `doclenz-update-v1.0.5.zip`); payload embebido **1 051 422 B**, SHA-256 `b331957b0c51fe3f4cbcd994417e252696e694858bc098d169d48986e2bac7eb`, **idéntico byte a byte** al update; 118/117; 117/117 hashes; 0 prohibidos; parser PowerShell 5.1 válido, sin `Invoke-Expression`.
- **Árbol Git en `1.0.5`:** `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` y `frontend/package.json` sincronizados; `dist-releases/` ignorado por Git (0 archivos versionados).

---

## 4. Guía corta para Lino — actualizar directo `v1.0.4 → v1.0.5` (sin reinstalar)

> **No necesitas instalador limpio ni borrar datos.** Esta actualización se aplica en **un solo paso** sobre tu instalación `v1.0.4` actual y conserva tus comprobantes, usuarios, `.env` y respaldos.

1. **Prepara el paquete:** copia `dist-releases/doclenz-update-v1.0.5.zip` a una ubicación accesible. Debe pesar **1 051 422 bytes** y su SHA-256 es `b331957b0c51fe3f4cbcd994417e252696e694858bc098d169d48986e2bac7eb` (opcional: `Get-FileHash -Algorithm SHA256`).
2. **Abre DocLenz `v1.0.4`** e inicia sesión como administrador.
3. Ve a **Configuración → Sistema → Actualización del sistema** y pulsa **«Seleccionar archivo .zip»**; elige `doclenz-update-v1.0.5.zip`.
   - Debe inspeccionarlo y mostrar la tarjeta **`v1.0.4 → v1.0.5`**, **117 archivos** e **«Integridad SHA-256 verificada»**.
4. Pulsa **«Aplicar actualización»**, confirma el respaldo preventivo y espera. Verás la **barra de progreso** por etapas: `15 %` validando y creando respaldo → `40 %` aplicando y reiniciando → `45 %–90 %` esperando reconexión → `100 %` completada. Al terminar, el botón «Aplicar actualización» queda deshabilitado para ese archivo. El reinicio es silencioso (sin ventana negra de consola).
5. **Verifica `v1.0.5`:**
   - En **Configuración → Sistema** debe verse **«Versión actual: v1.0.5»** y en el Footer **`DocLenz v1.0.5`** (si la UI tardara unos segundos, recarga la página).
   - Tus comprobantes, usuarios, `.env`, `data/` y respaldos siguen intactos; aparece un respaldo preventivo nuevo en **Configuración → Sistema → Respaldos**; `.update-staging/` quedó limpio y no existe `update-error.log`.
   - **Búsqueda exacta:** en `/search` marca **«Búsqueda exacta (distingue tildes)»** y busca `BOTICA PRÓCERES FARMA`: deben aparecer solo comprobantes con `PRÓCERES` con tilde (no los que dicen `PROCERES`). Al abrir un resultado y volver con «← Atrás» se conserva el modo exacto y la consulta.
6. **Si algo falla:** captura el mensaje visible y, si existiera, el contenido de `.update-staging/<job>/update-error.log` (sin compartir contraseñas ni datos reales). No borres `data/` ni `.env`: el actualizador hace rollback automático y relanza DocLenz; el respaldo preventivo permite recuperar desde **Configuración → Sistema → Recuperación**. El instalador `doclenz-installer-v1.0.5.zip` es solo para una instalación limpia nueva (no lo necesitas para actualizar).

---

## 5. Verificación independiente e higiene

- **Auditor:** `reports/audits/IMP24/IMP24-auditor.md` — **`READY_WITH_CONCERNS`, 0 CRITICAL / 0 HIGH / 0 MEDIUM**; `CA-01`..`CA-03` conformes en su alcance; **2 LOW** y **2 INFO** no bloqueantes, sin `G-10`:
  - `L01` `REMEDIATE`: inconsistencias documentales del paquete (`10/35/65/90/100` vs `15/40/45–90/100`, `GET` vs `POST`, filtros inexistentes en el DTO, conteo de pruebas de §25) — **remediado en el commit de cierre** actualizando `docs/sdd/packages/P-05-IMP24-update-progress-and-exact-search.md` (tabla §1, método `POST`, filtros reales del DTO, rutas de contratos) y `docs/architecture/04-api-and-component-contract.md §25` (10 pruebas), sin regenerar los paquetes `v1.0.5`.
  - `L02` `DEFER`: en modo exacto el filtro de inclusión es sensible a tildes, pero `matched_items`/extracto enriquecido (`structured.py`) sigue usando `normalize_text` (sin diacríticos); solo presentación; `total`, citas y paginación exactos.
  - `I01` `DEFER`: `run_exact_search` filtra en Python (aceptable para equipo local; revisar si crece el corpus).
  - `I02` `DEFER`: `aria-live="polite"` actualiza el porcentaje cada 1.5 s (potencial verbosidad en lectores de pantalla; cumple contrato).
  - Paquetes recalculados independientemente: tamaños/SHA-256/entradas/hashes/0 prohibidos/excluidos/README/payload idéntico; `frontend/dist` idéntico a rebuild independiente.
- **Tester:** `reports/implementation/IMP24/IMP24-T03-tester.md` — **`CONFORME / PASSED`** sobre `67d96e0`.
  - **CA-01/CA-03 real en copia aislada:** `v1.0.4` equivalente desde payload embebido del instalador final → VBS silencioso `0.672 s`, health `1.0.4` `19.625 s`, PID `7656` `MainWindowHandle=0`; update real `doclenz-update-v1.0.5.zip` en 1 paso (`200 restarting` `4.547 s`, PID viejo `0.578 s`, health `1.0.5` `25.344 s`, nuevo PID `3652` `MainWindowHandle=0`); progreso real `15→40→45..58→100 %` + banner + botón deshabilitado; Footer/Sistema `DocLenz v1.0.5` sin recargar y tras recargar; `VERSION=1.0.5`; centinela ausente; `apply-update.ps1` = ZIP; 5 archivos `tools/dist/` copiados; `$job`/`.update-staging` limpios; datos/usuarios/`.env`/respaldo intactos + respaldo preventivo; búsqueda exacta tras reinicio `1/1` por tilde; `Detener-DocLenz.bat` exit 0; 0 listeners.
  - **CA-02 en vivo:** 24 documentos sintéticos reales (22 con tilde, 1 sin tilde, 1 solo-OCR); `?exact=true` total `22`, sin exact total `24`; checkbox ES/EN por teclado; resaltado `<mark>` solo `PRÓCERES`; «← Atrás» restaura `20/22`; filtros boleta `1`, fechas `6`, montos `4`; paginación `20→2`; edición en lote de 1 seleccionado actualiza solo ese documento y la búsqueda exacta sigue coherente (`total=22`, nuevo emisor exact `1`); 360 Oscuro/EN overflow `0`; 0 `pageerror`, 0 HTTP 5xx.
  - **Gate E2E Human-Like:** **110/110 escenarios — 111/111 nodos PASSED** (`879.83 s`), 16/16 capturas canónicas, **0 `pageerror`**, **0 HTTP 5xx**, **0 mocks de API**, teardown 0 listeners en puertos propios/efímeros (Gate en `18000`/`15173` por proceso preexistente del usuario en `8000`; `5173` libre), workdir eliminado, `docs/images/` restaurado a 16 PNG `imp-*`.
  - **E2E dedicadas:** `test_imp20_production.py` 6/6 + rama forzada sin `dist-releases/` 1/1; `test_imp23_clean_copy.py` 3/3; `test_imp23b_clean_install_update.py` 1/1; `test_imp24_progress_exact_search.py` 2/2.
  - **Suites/estáticos:** backend canónico e invertido **1235 passed, 5 skipped**; frontend **100 archivos / 827 pruebas**; `ruff` 0; `mypy --strict` 95 archivos 0; `tsc` 0; `eslint` 0; `build` 0; `uv lock --check` OK (76); `uv audit` 0; `pnpm audit` 0; contratos 0 drift, guardia `4/4`, 49 `operationId`.
- **Higiene/teardown:** `check-hygiene.py = 0 (P4=0)`; `temporary/` y `tests/.tmp/` ausentes; `dist-releases/` exactamente 2 ZIP intactos e ignorados por Git; `docs/images/` 16 PNG `imp-*`; 0 listeners propios/efímeros y 0 procesos de prueba; el puerto `8000` permanece ocupado por el proceso preexistente de la instalación real de Lino, **no iniciado, leído, detenido ni tocado** por este bloque; `<CLEAN_INSTALL_ROOT>` no tocado; **0 push** (`G-12` cerrado), `.pi/` preexistente fuera de Git.

---

## 6. Pendientes no bloqueantes y parada

- **LOW/INFO de `IMP24`:** `L02` (presentación de `matched_items` en modo exacto), `I01` (rendimiento de filtrado en Python), `I02` (verbosidad de `aria-live`); `L01` documental remediado en este cierre. Sin `G-10`.
- **Deuda previa:** `IMP23b` (`L01`/`L02`, `I01`–`I03`), diferidos `H-10`–`H-12` y `P-05b-prep` (`L01` timeout de lote y `L03` reparse en `tools/uv` preexistente).
- **`G-12` continúa CERRADO** (sin remoto ni `git push`); tras la validación manual de Lino (`v1.0.4 → v1.0.5`) y la revisión del CTO se decidirá la publicación y el cierre de `F05-T06`.

---

## 7. Firma

- Architect: `architect` (OpenCode Harness) · `2026-12-17`
- Datos de prueba 100 % sintéticos · Sin Docker · Sin LLM reales · `temporary/` y `tests/.tmp/` ausentes · Sin `git push` (`G-12` cerrado) · `<CLEAN_INSTALL_ROOT>` no tocado.
