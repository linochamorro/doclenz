# P-05-IMP24b — Cierre del bloque (Architect) y guía corta para Lino: actualización directa `v1.0.5 → v1.0.6` (sin reinstalar)

**Bloque:** `P-05-IMP24b` — Selector «Buscar en:» por campo estructurado + fix de «Búsqueda exacta» (exclusión de `document_title` obsoleto y resaltado de frase completa) + release `v1.0.6`.
**Paquete:** `docs/sdd/packages/P-05-IMP24b-exact-search-title-and-highlight-fix.md` · **Tareas:** `IMP24B-T01` (Developer + Designer) + `IMP24B-T02` (Auditor + Tester + Architect).
**Harness:** OpenCode · **Fecha:** `2026-12-18` · **Base:** `abbd9c2` · **Producto:** `6cff68c` + commit de cierre · **P4 = 0**.
**Dictamen:** **`CONFORME / PASSED`** (`CA-01`..`CA-03`), **0 CRITICAL / 0 HIGH / 0 MEDIUM** del Auditor independiente y **CONFORME / PASSED** del Tester independiente.

---

## 1. Resultado por criterio

| CA | Criterio | Veredicto | Evidencia clave |
|---|---|---|---|
| `CA-01` | Parámetro `field` («Buscar en») + exclusión de `document_title` en backend | **PASSED** | `POST api/v1/search` acepta query param opcional retrocompatible `field: Literal["all","issuer_name","issuer_ruc","customer_name","customer_doc_number","receipt_number","items"] = "all"` y conserva `exact: bool = False`; `SearchField` en `backend/app/domain/search.py`, propagado por `routes.py`/`SearchQuery` a `run_search`. Con `exact=True` (cualquier `field`) compara `needle=q.strip().casefold()` preservando tildes solo contra los valores del campo elegido; `field="all"` usa solo los 6 campos reales (`issuer_name`, `issuer_ruc`, `customer_name`, `customer_doc_number`, `receipt_number`/`series`/`correlative`/`series-correlative`, `items.description`) y **excluye `document_title`, `issuer_address` y `customer_address`**. Con `exact=False` + `field != "all"` busca solo en ese campo normalizando tildes (`NFKD` sin diacríticos + `casefold`) sin contaminar otros campos; con `exact=False` + `field="all"` conserva el flujo híbrido RRF actual. Solo `confirmed` con `JOIN Receipt`, todos los filtros activos, `total` exacto, orden determinista, paginación `<=1000`, sin FTS5 ni embeddings en caminos estructurados; RBAC/422 intactos. Caso real verificado en unitarias, integración API y en vivo: `issuer_name="BOTICA PROCERES FARMA"` + `document.title="Boleta B001-00025891 — BOTICA PRÓCERES FARMA"` **excluido** con `exact=True` y `q="BOTICA PRÓCERES FARMA"` en `field="all"` y `field="issuer_name"`; aislamiento positivo/negativo en los 6 campos. Título de `SearchResult` y cita derivados del `Receipt` actual (`receipt_display_title`), reflejando el `issuer_name` real tras editar y no el título obsoleto. |
| `CA-02` | Selector «Buscar en:» + checkbox visible bajo la barra + frase completa en `SafeHighlight` | **PASSED** | En `SearchFilters.tsx`, `.search-scope-row` queda directamente bajo `input#search-query` y fuera del fieldset (visible sin desplegar filtros): `<select id="search-field" data-testid="search-field">` con «Buscar en:» / «Search in:» y exactamente 7 opciones ES/EN (`Todos los campos`/`All fields`, `Razón social del emisor`/`Issuer legal name`, `RUC del emisor`/`Issuer RUC`, `Nombre del cliente`/`Customer name`, `Documento del cliente`/`Customer document`, `N.º de comprobante`/`Receipt number`, `Productos / ítems`/`Products / items`) y una única instancia `<input id="search-exact" data-testid="search-exact" type="checkbox">` con «Búsqueda exacta (distingue tildes)» / «Exact match (accent-sensitive)» (`label htmlFor`, `aria-describedby`, operable con teclado). `searchState.ts` persiste/restaura `field` y `exact` en `sessionStorage` con sanitización estricta (`field` solo en los 7 valores válidos, si no `"all"`; `exact` solo `true`) y se restauran con «← Atrás» solo con `restoreOnReturn`. `SearchView` envía `field` en `baseRequest`; `endpoints.search(exact, field)` emite `?exact=true` y/o `?field=<valor>` y `toSearchWire` los excluye del cuerpo JSON; `keys.search` distingue la combinación. Con `exact=True`, `SearchView` pasa `[query.trim()]` a `SafeHighlight`: `<mark>` solo con la frase completa `BOTICA PRÓCERES FARMA`, nunca `BOTICA`/`FARMA` sueltos; con `exact=False` conserva `termsFromQuery`. En vivo Playwright real (0 mocks): controles visibles/únicos/etiquetas ES/EN, caso real de título obsoleto excluido, aislamiento de 6 campos en API y UI, normalización por campo, híbrido conservado, persistencia «← Atrás», edición en lote de 1 resultado, título coherente tras editar, 360×800 Claro/Oscuro ES/EN con overflow `0`, 0 `pageerror`, 0 HTTP 5xx. `docs/architecture/04-api-and-component-contract.md §26` actualizado. |
| `CA-03` | Bump `1.0.6`, contratos y paquetes en `dist-releases/` | **PASSED** | Versión `1.0.6` sincronizada en `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` (`uv lock --check` = 0, 76 paquetes), `frontend/package.json`, `_FALLBACK_VERSION` de `backend/app/core/version.py` y `tools/dist/README-INSTALACION.txt`; Footer lee `package.json` sin hardcodes. Contratos regenerados: `docs/architecture/openapi-v1.json` y `contracts-manifest.json` con `field` enum 7/default `all` y `exact` default `false` en `api/v1/search`; `--check` = 0 drift, guardia 4/4, 49 `operationId` únicos. `dist-releases/` limpio de `v1.0.5` y con exactamente los 2 ZIP `v1.0.6` no versionados (tabla §3). Actualización real aislada `v1.0.5 → v1.0.6` en 1 solo paso (tabla §2). |

---

## 2. Actualización real aislada `v1.0.5 → v1.0.6` en 1 paso (sin reinstalar)

Verificada por el Tester independiente en copia aislada bajo `tests/.tmp` a partir del payload embebido del instalador final `doclenz-installer-v1.0.6.zip`:

- Arranque silencioso `v1.0.5` (`VERSION=1.0.5`, venv aislado, `.env` sintético, SQLite/almacén/usuarios/documentos/recibos sintéticos, respaldo preexistente, accesos directos, `HF_HUB_OFFLINE=1`): health `1.0.5` en `11.844 s`, `MainWindowHandle=0`; uploads reales PNG/JPG `201`, `confirm-batch 2/2`, Evals `201`.
- `apply-update.ps1` instalado sustituido por centinela antes de aplicar; `POST api/v1/settings/update/apply` con archivo real y `confirm=true`: `200 restarting` (`previous_version=1.0.5`, `target_version=1.0.6`, `backup_created=true`) en `10.937 s`; PID viejo muere en `1.250 s`; health `1.0.6` en `13.797 s`; PID nuevo `MainWindowHandle=0`.
- Barra de progreso observada: `validating 15 % → applying 40 % → waiting 45..53 % monótona → completed 100 %`; ARIA correcta; botón «Aplicar actualización» deshabilitado tras éxito; 360×800 Oscuro/EN sin overflow.
- Footer y Sistema `DocLenz v1.0.6` sin recargar y tras recargar; `VERSION=1.0.6`; centinela ausente y `apply-update.ps1` final = ZIP; 5 archivos `tools/dist/` del payload copiados (incluido `README-INSTALACION.txt`) y excluidos ausentes; `$job`/`.update-staging` limpios sin `update-error.log`.
- `.env`, usuarios, 5 documentos, 5 recibos y respaldo preexistente intactos + respaldo preventivo nuevo (total 2); accesos directos migrados.
- Búsqueda tras reiniciar: exacta con/sin tilde `1/1`; `field=issuer_name` exacto `1`, normalizado sin tilde `2`, `items` aislado `0`; en UI `<mark>` solo de la frase completa; `Detener-DocLenz.bat` exit `0`; 0 listeners, 0 `pageerror`/5xx.
- Prueba complementaria `test_imp24_progress_exact_search.py`: 2 passed (actualización real `1.0.5 → 1.0.6` en `5.438 s`, PID viejo `0.563 s`, health `13.782 s`, barra `15→40→45..52→100`, búsqueda exacta/por campo/frase completa).

---

## 3. Paquetes finales en `dist-releases/` (no versionados)

| # | Archivo | Tamaño | SHA-256 |
|---|---|---:|---|
| 1 | `doclenz-update-v1.0.6.zip` | **1 052 751 B** | `65695fc7ae86c89cbececde590c036147f23df4624b3eff3e36c057abaa8e042` |
| 2 | `doclenz-installer-v1.0.6.zip` | **1 051 215 B** | `27d7429dde1f44f74ba3b0adb6cd927a805dd09c2e8cab3ad764e478bf4ca7fe` |

- **`doclenz-update-v1.0.6.zip`:** manifiesto `format_version=1`, `app="doclenz"`, `version="1.0.6"`; `VERSION=1.0.6`; **118 entradas = manifiesto + 117 archivos**; **117/117** SHA-256/tamaños OK; **0 prohibidos**; 0 excluidos; 0 rutas fuera de whitelist; ausentes `tools/dist/Generar-Release.bat`, `tools/dist/Instalar-DocLenz.bat` y `tools/dist/install-doclenz.ps1`; presente `tools/dist/README-INSTALACION.txt`; 117/117 archivos idénticos al árbol y `frontend/dist` reconstruido (`index-CWxqxa61.css`, `index-CtolBhUi.js`, `favicon.svg`, `index.html`, `login-hero.png`).
- **`doclenz-installer-v1.0.6.zip`:** **4 entradas exactas** (`Instalar-DocLenz.bat`, `README-INSTALACION.txt`, `scripts/install-doclenz.ps1`, `doclenz-update-v1.0.6.zip`); payload embebido **1 052 751 B**, SHA-256 `65695fc7...8e042`, **idéntico byte a byte** al update; 118/117 entradas; 117/117 hashes; 0 prohibidos; parser PowerShell 5.1 válido, sin `Invoke-Expression`.
- `dist-releases/` contiene exactamente los 2 ZIP, ignorado por Git (0 archivos versionados); árbol versionado en `1.0.6`.

---

## 4. Guía corta para Lino — actualizar directo `v1.0.5 → v1.0.6` (sin reinstalar)

> **No necesitas instalador limpio ni borrar datos.** Esta actualización se aplica en **un solo paso** sobre tu instalación `v1.0.5` actual y conserva tus comprobantes, usuarios, `.env` y respaldos.

1. **Prepara el paquete:** copia `dist-releases/doclenz-update-v1.0.6.zip` a una ubicación accesible. Debe pesar **1 052 751 bytes** y su SHA-256 es `65695fc7ae86c89cbececde590c036147f23df4624b3eff3e36c057abaa8e042` (opcional: `Get-FileHash -Algorithm SHA256`).
2. **Abre DocLenz `v1.0.5`** e inicia sesión como administrador.
3. Ve a **Configuración → Sistema → Actualización del sistema** y pulsa **«Seleccionar archivo .zip»**; elige `doclenz-update-v1.0.6.zip`.
   - Debe inspeccionarlo y mostrar la tarjeta **`v1.0.5 → v1.0.6`**, **117 archivos** e **«Integridad SHA-256 verificada»**.
4. Pulsa **«Aplicar actualización»**, confirma el respaldo preventivo y espera. Verás la **barra de progreso** por etapas: `15 %` validando y creando respaldo → `40 %` aplicando y reiniciando → `45 %–90 %` esperando reconexión → `100 %` completada. Al terminar, el botón «Aplicar actualización» queda deshabilitado para ese archivo. El reinicio es silencioso (sin ventana negra de consola).
5. **Verifica `v1.0.6`:**
   - En **Configuración → Sistema** debe verse **«Versión actual: v1.0.6»** y en el Footer **`DocLenz v1.0.6`** (si la UI tardara unos segundos, recarga la página).
   - Tus comprobantes, usuarios, `.env`, `data/` y respaldos siguen intactos; aparece un respaldo preventivo nuevo en **Configuración → Sistema → Respaldos**; `.update-staging/` quedó limpio y no existe `update-error.log`.
   - **Buscar en + Búsqueda exacta en `/search`:** justo debajo de la barra de búsqueda verás el selector **«Buscar en:»** (`Todos los campos`, `Razón social del emisor`, `RUC del emisor`, `Nombre del cliente`, `Documento del cliente`, `N.º de comprobante`, `Productos / ítems`) y el checkbox **«Búsqueda exacta (distingue tildes)»** (sin tener que abrir filtros).
   - Prueba el caso real: con **Búsqueda exacta** marcada y consulta `BOTICA PRÓCERES FARMA` (en `Todos los campos` o en `Razón social del emisor`), un comprobante cuyo `issuer_name` real es `BOTICA PROCERES FARMA` sin tilde ya **no** aparece aunque su título antiguo dijera `BOTICA PRÓCERES FARMA`; solo sale el que realmente tiene `PRÓCERES`. El texto resaltado es la frase completa `BOTICA PRÓCERES FARMA` (no palabras sueltas).
   - Con un campo concreto y **Búsqueda exacta** desmarcada, `PROCERES` encuentra también `PRÓCERES`; al abrir un resultado y volver con «← Atrás» se conservan el campo elegido, el checkbox y la consulta.
6. **Si algo falla:** captura el mensaje visible y, si existiera, el contenido de `.update-staging/<job>/update-error.log` (sin compartir contraseñas ni datos reales). No borres `data/` ni `.env`: el actualizador hace rollback automático y relanza DocLenz; el respaldo preventivo permite recuperar desde **Configuración → Sistema → Recuperación**. El instalador `doclenz-installer-v1.0.6.zip` es solo para una instalación limpia nueva (no lo necesitas para actualizar).

---

## 5. Verificación independiente e higiene

- **Auditor:** `reports/audits/IMP24b/IMP24b-auditor.md` — **`READY_WITH_CONCERNS`, 0 CRITICAL / 0 HIGH / 0 MEDIUM**; `CA-01`..`CA-03` conformes en su alcance; **1 LOW** y **1 INFO** no bloqueantes, sin `G-10`:
  - `L01` (`LOW`, `DEFER`): consulta compuesta **solo** por frase entre comillas (`query=""` + `phrase` no vacío) devuelve 0 resultados en `exact=True` o `field != "all"` porque `run_structured_search` retorna antes de evaluar `phrase`; en exacto el resaltado incluye las comillas. Caso borde no bloqueante con alternativa (quitar comillas, usar «Frase exacta» o incluir un término). No contradice el contrato ni los casos aprobados.
  - `I01` (`INFO`, `DEFER`): residual heredado de `IMP24` (`L02`): `matched_items`/extracto en modo exacto siguen usando normalización sin tildes; no afecta conjunto de resultados, `total`, título, cita ni paginación.
  - Paquetes recalculados independientemente: tamaños/SHA-256/entradas/hashes/0 prohibidos/excluidos/README/payload embebido idéntico/`frontend/dist` reconstruido; pruebas focales propias backend **146 passed** y frontend **8 archivos / 60 passed**; estáticos `ruff` 0, `mypy --strict` (95) 0, `tsc` 0, `eslint` 0, `build` 0, `uv lock --check` 0 (76), `uv audit` 0, `pnpm audit` 0, contrato 0 drift/guardia 4/4 (49 `operationId`).
- **Tester:** `reports/implementation/IMP24b/IMP24B-T02-tester.md` — **`CONFORME / PASSED`** sobre `6cff68c`:
  - **CA-01/CA-02 en vivo:** `tests/e2e/test_imp24b_search_field.py` **1 passed** (39.99 s), backend real aislado v1.0.6, 4 comprobantes sintéticos; selector/checkbox visibles bajo la barra, 7 opciones ES/EN, caso real de título obsoleto excluido en `Todos los campos` y `Razón social del emisor`, aislamiento de los 6 campos (positivo 1 / cruzado 0), normalización sin tilde por campo, híbrido conservado, `<mark>` solo de la frase completa, «← Atrás», edición en lote de 1 resultado, título coherente tras editar, 360×800 Claro/Oscuro ES/EN overflow `0`, 16 búsquedas sin `exact`/`field` en JSON, 0 `pageerror`, 0 HTTP 5xx, 0 mocks.
  - **CA-03 actualización real aislada `v1.0.5 → v1.0.6`:** `test_imp23b_clean_install_update.py` **1 passed** (111.10 s) y `test_imp24_progress_exact_search.py` **2 passed** (103.72 s) con barra `15→40→45..53→100 %`, `200 restarting` 10.937 s, PID viejo 1.250 s, health 1.0.6 13.797 s, `MainWindowHandle=0`, Footer/Sistema v1.0.6, centinela ausente, 5 archivos `tools/dist/`, datos intactos, búsqueda tras reiniciar, `Detener-DocLenz.bat` exit 0.
  - **Gate E2E Human-Like:** **110/110 escenarios — 111/111 nodos PASSED** (`810.24 s`), 0 `pageerror`, 0 HTTP 5xx (193 eventos de red), 0 mocks de API, 16 capturas `docs/images` con 2 renovadas del Visor restauradas a HEAD, teardown 0 listeners en puertos propios (`18000`/`15173`), workdir eliminado.
  - **E2E dedicadas:** `test_imp20_production.py` **6 passed** (440.01 s) + rama forzada sin `dist-releases/` **1 passed** (46.19 s); `test_imp23_clean_copy.py` **3 passed** (178.40 s; incidencia transitoria de descarga FastEmbed documentada y superada en reintento y corrida final); `test_imp23b_clean_install_update.py` **1 passed**; `test_imp24_progress_exact_search.py` **2 passed**; `test_imp24b_search_field.py` **1 passed**.
  - **Suites/estáticos:** focalizados backend **74 passed**; frontend **7 archivos / 57 passed**; reales Windows **3 passed**; backend canónica e invertida **1282 passed, 5 skipped** (base 1235 + 47 nuevas: 26 unit + 21 integración); frontend completo **102 archivos / 843 pruebas passed**; `ruff`, `mypy --strict` 95 archivos 0, `tsc` 0, `eslint` 0, `build` 0, `uv lock --check` 0 (76), `uv audit` 0, `pnpm audit` 0; contratos 0 drift, guardia 4/4, **49 `operationId`**.
- **Higiene/teardown:** `check-hygiene.py = 0 (P4=0)`; `temporary/` y `tests/.tmp/` ausentes; `dist-releases/` exactamente 2 ZIP `v1.0.6` intactos e ignorados por Git; `docs/images/` 16 PNG `imp-*`; 0 listeners propios; el puerto `8000` preexistente de la instalación real de Lino no fue leído, iniciado, detenido ni tocado; `<CLEAN_INSTALL_ROOT>` no tocado; **0 push** (`G-12` cerrado); `.pi/` preexistente fuera de Git.

---

## 6. Pendientes no bloqueantes y parada

- **LOW/INFO de `IMP24b`:** `L01` (frase entre comillas como única consulta en modo estructurado) e `I01` (presentación de `matched_items`/extracto en modo exacto, heredado de `IMP24`); ambos `DEFER`, sin `G-10`.
- **Deuda previa:** `IMP24` (`L02`/`I01`/`I02`), `IMP23b` (`L01`/`L02`, `I01`–`I03`), diferidos `H-10`–`H-12` y `P-05b-prep` (`L01` timeout de lote y `L03` reparse en `tools/uv` preexistente).
- **`G-12` continúa CERRADO** (sin remoto ni `git push`); tras la validación manual de Lino (`v1.0.5 → v1.0.6`) y la revisión del CTO se decidirá la publicación y el cierre de `F05-T06`.

---

## 7. Firma

- Architect: `architect` (OpenCode Harness) · `2026-12-18`
- Datos de prueba 100 % sintéticos · Sin Docker · Sin LLM reales · `temporary/` y `tests/.tmp/` ausentes · Sin `git push` (`G-12` cerrado) · `<CLEAN_INSTALL_ROOT>` no tocado.
