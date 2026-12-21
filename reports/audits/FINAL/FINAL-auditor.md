# `FINAL-T02` — Auditoría final independiente de lanzamiento `P-05-FINAL` (`v1.0.0`)

- **Fecha:** `2026-12-20` · **Auditor:** independiente (OpenCode Harness) · **Paquete:** `docs/sdd/packages/P-05-FINAL-v1-0-0-readme-screenshots-github-release.md` (`CA-01`..`CA-05`, §2).
- **Base auditada:** `HEAD 097579a` (`feat(FINAL-T01): seal v1.0.0 and finalize portfolio README`), diff completo `155a6ce..097579a` (16 archivos, +250/−87). Árbol de trabajo al corte: Tester concurrente en solo lectura sobre `tests/e2e/` (9 archivos modificados + `tests/e2e/test_final_screenshots.py` nuevo) y `docs/images/` (16 PNG regenerados, `M`); 5 reportes antiguos/T01 eliminados en working tree (`D`, pendientes de commit); `reports/` queda vacío antes de este reporte.
- **Alcance de Auditor:** sello de versión, `README.md`, capturas (existencia/formato/nombres, no generación ni juicio visual), contratos, paquetes e hashes, estáticos, dependencias, secretos en `HEAD` e historial Git, pruebas focales propias, higiene y preparación de publicación. No ejecuta Gate E2E, suites completas, servidores ni Playwright; no toca producto, `tests/`, `README.md`, `tools/`, `dist-releases/`, `STATE.md`, `docs/`, `docs/images/`, otros reportes ni la instalación real; sin Docker, LLM reales, commits ni push.
- **Cobertura:** `SUFFICIENT` en estática, producto, contratos, paquetes, secretos, estáticos y pruebas focales; `LIMITED` en generación/verificación visual de capturas, Gate E2E Human-Like y suites completas, ejecutados por el Tester concurrente.
- **Gates:** `G-12` solo autorizado al Architect en `FINAL-T03`; `0` remotos configurados; sin `G-10`; ningún hallazgo marcado como `RIESGO ACEPTADO`.

---

## 1. Resumen ejecutivo

| Severidad | Cantidad | IDs |
|---|---:|---|
| `CRITICAL` | **0** | — |
| `HIGH` | **0** | — |
| `MEDIUM` | **0** | — |
| `LOW` | **1** | `L01` |
| `INFO` | **2** | `I01`, `I02` |
| **Total** | **3** | — |

- **Objetivo `0 CRITICAL / 0 HIGH / 0 MEDIUM`: CUMPLIDO.**
- **Veredicto por criterio:** `CA-01` **CONFORME** · `CA-02` **CONFORME** · `CA-03` **CONFORME** (alcance Auditor; capturas regeneradas por Tester en working tree, pendientes de commit en `FINAL-T03`) · `CA-04` **CONFORME** · `CA-05` **CONFORME** con `L01` no bloqueante (ver §3).
- **Dictamen de Auditor:** **`READY_WITH_CONCERNS`** (`0` `CRITICAL`/`HIGH`/`MEDIUM`; `L01` LOW `REMEDIATE` antes de publicar; `I01`/`I02` INFO `DEFER`; sin `G-10`).
- **Paquetes recalculados de forma independiente** (exactamente 2 en `dist-releases/`, ignorados por Git):
  - `doclenz-update-v1.0.0.zip` — **1 052 936 B**, SHA-256 `0f5900c3aa2830f13f7dcae84df9a7a354897ead28f3ad0a9198dcc6355731b2`; 118 entradas = `manifest.json` + 117 archivos; manifiesto `app=doclenz`, `version=1.0.0`, `format_version=1`; 117/117 SHA-256 y tamaños válidos; 0 prohibidos/fuera de manifiesto; `VERSION=1.0.0\n`; `tools/dist/README-INSTALACION.txt` presente; artefactos de versión internos en `1.0.0`; `frontend/dist/assets/index-HVNkSxLD.js` contiene `1.0.0` y no `1.0.7`; 0 hallazgos de secretos en el ZIP.
  - `doclenz-installer-v1.0.0.zip` — **1 051 451 B**, SHA-256 `967257bc74a6f4bcafd360118954de172946c28b51e1bb73a7a76e8aa1773b31`; 4 entradas exactas (`Instalar-DocLenz.bat`, `README-INSTALACION.txt`, `scripts/install-doclenz.ps1`, `doclenz-update-v1.0.0.zip`); payload embebido idéntico byte a byte al update (`1 052 936 B`, mismo SHA-256); `README-INSTALACION.txt` idéntico a `tools/dist/README-INSTALACION.txt`; 0 hallazgos de secretos.
- **Estáticos y dependencias:** `ruff` 0; `mypy --strict` 0 (95 archivos); `pnpm typecheck` 0; `pnpm lint` 0; `pnpm build` 0 (2 258 módulos; solo aviso de chunk >500 kB); `uv lock --check` OK (76 paquetes); `uv audit` 0 (75 paquetes, 0 `CRITICAL`/`HIGH`); `pnpm audit` 0; `export-contracts.py --check` OK (0 drift); guardia 4/4; 49 `operationId` únicos; `check-hygiene.py` 0 (`P4=0`).
- **Pruebas focales propias:** backend **88 passed, 2 skipped** (guardia 4; versión/updater/scripts 68; build-release/health-config 16 passed + 2 skipped); frontend **2 archivos / 19 passed**; 0 failed.
- **Higiene/teardown:** `temporary/` ausente; `tests/.tmp/` presente por el Tester concurrente y no tocado/borrado; sin residuos `final-auditor-*`; `0` listeners propios; sin scratch fuera del proyecto; único archivo escrito: este reporte; sin `evidence/`; sin commit/push.

---

## 2. Hallazgos

| ID | Severidad | Evidencia | Activo / escenario | Archivo:línea | Síntoma / causa | Impacto / probabilidad | Cobertura | Recomendación / corrección |
|---|---|---|---|---|---|---|---|---|
| `L01` | `LOW` | `CORROBORATED` | Árbol Git a publicar (`G-6b` Opción A) / un `git add -A` o `git add .` en `FINAL-T03` indexaría `.pi/` | `.gitignore` (sin entrada `.pi/`); `.git/info/exclude` | `.pi/` está sin rastrear y no ignorado: `git status --porcelain` muestra `?? .pi/`, `git check-ignore .pi` no coincide, `git ls-files .pi` = 0 y `git log --all -- .pi` = 0. Publicar archivos de harness no autorizados (sin secretos detectados en su contenido) | Impacto bajo (exposición documental/harness no autorizada); probabilidad baja (requiere staging amplio); confianza alta | `SUFFICIENT` | `REMEDIATE`: en `FINAL-T03` indexar solo rutas autorizadas y verificar `git ls-files .pi` vacío antes del commit/push, o añadir `.pi/` a `.git/info/exclude`/`.gitignore`. No borrar `.pi/` |
| `I01` | `INFO` | `CORROBORATED` | Artefactos de versión vs. menciones históricas | `tools/dist/README-INSTALACION.txt` (Actualizaciones); `docs/architecture/04-api-and-component-contract.md:310`; `docs/sdd/tasks.md:169-173`; fixtures sintéticos en `tests/` | Quedan menciones a `1.0.7`/versiones previas solo como registro histórico o fixture sintético (p. ej. `imp25-t01-update-autoreload.test.tsx`, pruebas `test_imp2x_*`); ningún artefacto de versión vigente (`VERSION`, `pyproject.toml`, `uv.lock` de `doclenz-backend`, `package.json`, `_FALLBACK_VERSION`, `README.md`, `tools/dist/README-INSTALACION.txt:59`) conserva `1.0.7` | Sin impacto funcional; coherencia histórica aceptable | `SUFFICIENT` | `DEFER`: no requiere acción para el lanzamiento; mantener como histórico |
| `I02` | `INFO` | `CORROBORATED` | `README.md` informativo (no prohibición `CA-02`) | `README.md:65` | La frase «si falla por red, DocLenz continúa con la búsqueda híbrida disponible en local» es ambigua frente al comportamiento degradado a búsqueda léxica sin embeddings (descrito en `tools/dist/README-INSTALACION.txt`) | Impacto documental mínimo; no altera producto ni incumple textos aprobados/prohibiciones | `SUFFICIENT` | `DEFER`: pulir redacción en una próxima pasada documental; no bloquea el sello |

**Nota de dictamen:** no se declara `RIESGO ACEPTADO`; no existe `G-10`. `L01` es no bloqueante y debe atenderse antes de publicar; `I01`/`I02` son informativos.

---

## 3. Veredicto por criterio de aceptación

| CA | Veredicto | Verificación independiente |
|---|---|---|
| `CA-01` | **CONFORME** | `1.0.0` sincronizado en `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` (`doclenz-backend`), `frontend/package.json`, `backend/app/core/version.py` (`_FALLBACK_VERSION = "1.0.0"`) y `tools/dist/README-INSTALACION.txt` (instalador `DocLenz v1.0.0`, con referencias históricas coherentes a `1.0.2`–`1.0.7`); `README.md` en `1.0.0` (7 apariciones, 0 de `1.0.7`); `frontend/src/features/shell/Footer.tsx` lee `frontend/package.json` sin versión hardcodeada; `uv lock --check` exit 0 (76 paquetes); `export-contracts.py --check` «Contratos sincronizados y hashes válidos»; `test_contract_guard.py` 4/4; 49 `operationId` únicos en `docs/architecture/openapi-v1.json`; sin residuos de `1.0.7` en artefactos de versión (`I01`). |
| `CA-02` | **CONFORME** | `README.md` real verificado con búsqueda insensible a mayúsculas: **0** coincidencias de `LLM`, `Docker`, `ingeniería de IA`/`ingenieria de IA`, `AI Evals`, `wrappers de chat`, `fecha exacta`, `Frase exacta`, `Modo Híbrido`/`Léxico`/`Semántico` (con y sin tilde). Apertura aprobada exacta y sección «Por qué construí este proyecto» con texto aprobado exacto + 4 viñetas exactas (`True`/`True`/`4×True`). 5 badges correctos (Licencia MIT, Versión 1.0.0, Python 3.12, React + TypeScript, SQLite + pgvector; sin Docker). Contiene «Panel de evaluaciones (*Evals*)», Búsqueda con «Buscar en:» y 7 opciones, «Búsqueda exacta (distingue tildes)», Tipo de comprobante, rango de fechas, rango de montos y «Limpiar filtros»; actualización ZIP con barra `15 %`/`40 %`/`45–90 %`/`100 %`, recarga automática y banner; frases de instalación conservadas. **16** referencias de imagen Markdown coinciden exactamente con los **16** archivos `docs/images/imp-*.png`; **25** destinos relativos únicos (26 enlaces) y **0** rotos. |
| `CA-03` | **CONFORME** (alcance Auditor; pendiente commit `FINAL-T03`) | Sobre las 16 imágenes regeneradas por el Tester en working tree (`docs/images/` con 16 `M` frente a `HEAD`): existen exactamente `imp-01-login-{light,dark}.png` … `imp-08-settings-team-{light,dark}.png`; nombres = conjunto referenciado en `README.md` (16/16, 0 diferencias); todas son PNG reales (firma `89504E470D0A1A0A`, 24bpp), decodifican sin error con `System.Drawing`, miden `1440×900`, pesan 42 436–148 501 B y tienen contenido no uniforme (6–37 colores distintos muestreados en rejilla). La generación Playwright real, el juicio visual/UI final y el Gate E2E corresponden al Tester concurrente y no fueron ejecutados por el Auditor; `tests/e2e/test_final_screenshots.py` solo se revisó en lectura (sintético, aislado, sin tocar puerto `8000`). |
| `CA-04` | **CONFORME** | Diff `155a6ce..097579a` revisado: 16 archivos; sin cambios de lógica de producto salvo constantes de versión; `README.md` y `README-INSTALACION.txt` reescritos; 5 pruebas adaptadas sin debilitar (`imp22/imp23` footer con versión vigente; `test_imp20_production_mode/updater`, `test_imp23_scripts_and_release` con versión `1.0.0`; `test_imp23b_managed_windows` con destino `1.0.0` y versión previa sintética `0.9.9`, conservando 118/117, manifiesto, centinela, `$job`, `MainWindowHandle=0`, health, datos/`.env`/respaldos intactos). Adaptaciones E2E concurrentes revisadas en solo lectura: bump coherente a `1.0.0` (previas sintéticas `0.9.9`), evidencias por defecto a `tests/.tmp`, sin debilitar aserciones; no ejecutadas. Estáticos, dependencias, secretos, paquetes y pruebas focales en §4–§6; `check-hygiene.py = 0 (P4=0)`. |
| `CA-05` | **CONFORME** con `L01` no bloqueante | `.gitignore` cubre `.env*` (salvo `.env.example`), `/data/`, `dist-releases/`, `temporary/`, `.tmp/`, claves/certificados; `git ls-files` = 0 para `.pi/`, `dist-releases/`, `.env`, `data/` y nombres sensibles (solo `.env.example`); `0` rutas sensibles en todo el historial (solo `.env.example`). Rutas autorizadas presentes: `AGENTS.md`, `STATE.md`, `.agents/`, `docs/sdd/` (38 archivos), `docs/` y `reports/` finales. En working tree `reports/` está vacío (5 reportes antiguos/T01 figuran `D`); `HEAD 097579a` aún versiona esas 5 rutas: `FINAL-T03` debe stagear sus borrados, añadir los reportes finales (este reporte incluido) y no indexar `.pi/` (`L01`). Sin remoto ni push del Auditor. |

---

## 4. Paquetes y hashes (recálculo independiente)

| Paquete | Tamaño (B) | SHA-256 recalculado | Verificación | Resultado |
|---|---:|---|---|---|
| `dist-releases/doclenz-update-v1.0.0.zip` | **1 052 936** | `0f5900c3aa2830f13f7dcae84df9a7a354897ead28f3ad0a9198dcc6355731b2` | `zipfile.testzip()` OK; 118 entradas = `manifest.json` + 117 archivos; manifiesto `version=1.0.0`, `format_version=1`, `app=doclenz`; 117/117 SHA-256 y tamaños OK; 0 entradas fuera de manifiesto; 0 prohibidos (`tests/`, `reports/`, `data/`, `temporary/`, `.env`, `.git`, `.pi/`, `node_modules`, `*.pyc`, `*.pem`, `*.key`, `*.lnk`); `VERSION=b"1.0.0\n"`; `tools/dist/` con 5 entradas; `backend/app/core/version.py`, `backend/pyproject.toml`, `backend/uv.lock` y `tools/dist/README-INSTALACION.txt` idénticos al árbol y en `1.0.0`; `frontend/dist/` con 5 entradas y JS en `1.0.0` | **OK** |
| `dist-releases/doclenz-installer-v1.0.0.zip` | **1 051 451** | `967257bc74a6f4bcafd360118954de172946c28b51e1bb73a7a76e8aa1773b31` | 4 entradas exactas: `Instalar-DocLenz.bat` (338 B), `README-INSTALACION.txt` (3 701 B), `scripts/install-doclenz.ps1` (17 243 B), `doclenz-update-v1.0.0.zip` (1 052 936 B); payload embebido idéntico byte a byte al update (mismo SHA-256); `README-INSTALACION.txt` idéntico a `tools/dist/README-INSTALACION.txt` (`DocLenz v1.0.0`, sin rutas absolutas de host) | **OK** |

`dist-releases/` contiene exactamente esos 2 ZIP, ambos ignorados por Git y no rastreados; sin residuos de `v1.0.7`.

---

## 5. Seguridad y escaneo de secretos (`HEAD` + historial Git)

- **Cobertura Git explícita:** 202 commits alcanzables, único ref `refs/heads/main`, 0 remotos/etiquetas; escaneo de los **5 121 blobs** alcanzables de todo el historial (todos los commits y refs), además del árbol `HEAD` y los 2 ZIP.
- **Patrones buscados:** claves privadas/certificados (`BEGIN ... PRIVATE KEY`, `BEGIN CERTIFICATE`), claves AWS (`AKIA...`), tokens GitHub (`gh*_`, `github_pat_`), `sk-...`, Google API (`AIza...`), Slack (`xox...`), JWT, claves públicas SSH, cadenas de conexión con credenciales, asignaciones de `AUTH_SECRET`/`API_KEY`/`TOKEN`/`PASSWORD`/`SECRET`.
- **Resultado en `HEAD`:** **0 secretos reales.** Los únicos hits de asignación son fixtures sintéticos de pruebas (p. ej. `api_key="test-key"`, tokens y contraseñas literales etiquetados como sintéticos en `tests/`), `.env.example` con `DOCLENZ_AUTH_SECRET=` vacío y variables de script (`$authSecret`); 2 falsos positivos de `sk-` por coincidencia case-insensitive dentro de slugs `task-based...` en `.agents/skills/ui-ux-pro-max/data/stacks/{winui,wpf}.csv` (no son claves).
- **Resultado en historial:** **0 secretos reales.** Entre todas las rutas históricas, la única con nombre sensible es `.env.example` (valor de secreto siempre vacío); nunca se versionaron `.env`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, `id_rsa`, `id_ed25519`, `*.db`, `*.sqlite*`, `.pi/`, `dist-releases/`, `data/` ni `tests/.tmp/`. Los hits de `DOCLENZ_AUTH_SECRET` en historia son interpolaciones (`$authSecret`, `{_AUTH}`), `'x' * 40` sintético, cadenas vacías o valores de longitud 1 en documentación/pruebas.
- **Paquetes:** 0 hits de secretos en el contenido de texto de ambos ZIP. No se imprimen valores completos de credenciales, tokens ni hashes de credenciales.
- **Controles/diff:** sin cambios de autenticación, RBAC, ingesta, SQL ni integración LLM en `155a6ce..097579a`; dependencias sin vulnerabilidades conocidas (`uv audit` 0, `pnpm audit` 0); 0 `CRITICAL`/`HIGH` que requieran dictamen de explotabilidad.

---

## 6. Estáticos, pruebas focales, higiene y teardown

| Verificación | Resultado |
|---|---|
| `ruff check .` (backend) | `All checks passed!` (exit 0) |
| `mypy --strict` (backend) | `Success: no issues found in 95 source files` (exit 0) |
| `pnpm typecheck` / `pnpm lint` | exit 0 / exit 0 |
| `pnpm build` | exit 0; `tsc --noEmit && vite build`, 2 258 módulos, aviso informativo de chunk >500 kB; `frontend/dist` reconstruido (ignorado por Git) con los mismos assets `index-DdU6HP2D.css` / `index-HVNkSxLD.js` que el payload |
| `uv lock --check` (backend) | `Resolved 76 packages` (exit 0) |
| `uv audit --project backend` | 0 vulnerabilidades conocidas en 75 paquetes (exit 0) |
| `pnpm audit` (frontend) | `No known vulnerabilities found` (exit 0) |
| `export-contracts.py --check` | Contratos sincronizados y hashes válidos (exit 0); 49 `operationId` únicos |
| `test_contract_guard.py` | 4 passed (guardia 4/4) |
| Focales backend propios | `test_imp20_production_mode.py`, `test_imp20_updater.py`, `test_imp23_scripts_and_release.py`: 68 passed (3 warnings preexistentes); `test_imp20_build_release.py`, `test_health_and_config.py`: 16 passed, 2 skipped; total 88 passed, 2 skipped |
| Focales frontend propios | `imp22-t02-footer.test.tsx`, `imp23-t02-footer.test.tsx`: 2 archivos / 19 passed |
| `check-hygiene.py` | `0 findings (P4=0, no secrets or prohibited indexed files)` (exit 0, ejecutado tras escribir este reporte) |
| Teardown / temporales | `temporary/` ausente; `tests/.tmp/` presente por el Tester concurrente (no borrado ni usado por el Auditor); sin directorios `final-auditor-*`/`imp25-auditor-*`; sin `evidence/`; sin archivos sueltos |
| Listeners / procesos / escritura | 0 servidores/listeners iniciados por el Auditor; sin tocar puerto `8000` ni instalación real; sin Docker/LLM reales; único archivo escrito: `reports/audits/FINAL/FINAL-auditor.md`; sin commit/push |

---

## 7. Firma

- Auditor independiente (`FINAL-T02`): OpenCode Harness · `2026-12-20`
- Base: `HEAD 097579a` · Dictamen: **`READY_WITH_CONCERNS`** (`0` `CRITICAL` / `0` `HIGH` / `0` `MEDIUM`; `L01` LOW `REMEDIATE` antes de publicar; `I01`/`I02` INFO `DEFER`; sin `G-10`; alcance Auditor documentado, generación/verificación visual y Gate E2E a cargo del Tester concurrente).

---

## Addendum CI (2026-12-21)

- **Alcance:** seguimiento append-only de `FINAL-T02` sobre la publicación y remediaciones CI posteriores; no se modifica el cuerpo original ni se borran hallazgos. Base de publicación `786d58c` y 4 commits de corrección hasta `20a1837` (diff `786d58c..20a1837`: 49 archivos, +102/−104; solo `.github/workflows/ci.yml`, 2 migraciones Alembic y `tests/`; **0 cambios en `backend/app` ni `frontend/src`**).
- **Commits revisados:**
  - `786d58c` `release: DocLenz v1.0.0 final README, screenshots, verification and close P-05-FINAL`: publicación de `v1.0.0` (16 capturas, reportes finales, `STATE.md`/`tasks.md`), `.gitignore` con `.pi/` (remediación `L01`), tag anotado `v1.0.0` sobre este commit.
  - `f506ce6`: booleanos SQL portables (`TRUE`/`FALSE`) en la migración `c1d2e3f4a5b6` (`document_profiles.is_system_default` y `profile_fields.required`) para PostgreSQL; `ruff` de imports en tests existentes; `next(...)` en `test_imp19_import_folder_stream.py`, `Decimal(2)` equivalente a `Decimal("2")`, micro-ajustes de imports/loop sin cambio funcional; `waitFor` del error de React Query en `tests/frontend/imp10-t02-api.test.tsx` conservando la misma aserción (`ApiError`).
  - `866da94`: en `c1d2e3f4a5b6`, `CAST(:rule_json AS json)` solo cuando el dialecto es PostgreSQL; en CI, `--basetemp "$RUNNER_TEMP/ci-sqlite|ci-postgres"` en lugar de `tests/.tmp`.
  - `051200c`: triggers de `a7ef2dbdf480` elevan con `USING ERRCODE = 'check_violation'` (5 ocurrencias) para `IntegrityError` portable en SQLAlchemy; limpieza de symlink POSIX con `unlink()` y junction con `rmdir()` en `test_folder_path_policy.py`; `auth_signing_key` sintético inyectado en `test_sqlite_url_normalization.py`; el job `sqlite` provisiona el modelo OCR local (`app.adapters.ocr.model_assets`, ignorado por Git) antes de los tests.
  - `20a1837`: `test_persistence_postgres.py` espera `profile_count == 2`, alineado a los 2 perfiles reales de `_PROFILES` (`boleta`, `factura`) en la migración; elimina la expectativa obsoleta `5`, sin retirar aserciones.
- **Causa/remediación y cobertura:** los 4 commits atienden portabilidad PostgreSQL/Linux del CI (booleanos, JSON, `ERRCODE`, symlinks, `basetemp`, provisión OCR y expectativas de catálogo). Revisión de diffs: sin eliminación de asserts/expects ni skips/xfails nuevos; las líneas reemplazadas conservan la misma comprobación (`waitFor`, `next`, `Decimal` equivalente, `profile_count` corregido a los 2 perfiles reales). `ruff check backend tests/unit tests/integration` = `All checks passed!`; `git diff --check 786d58c..20a1837` sin errores.
- **CI verificado:** run **50709620863** sobre `20a1837c6525560d225bb61e50a98d2ff25710a0` consultado con `gh run view --json`: `status=completed`, `conclusion=success`, `event=push`, `headSha=20a1837c...`; 4/4 jobs `success`: `check-hygiene` (Higiene del repositorio), `sqlite` (Backend sobre SQLite local), `pgvector` (PostgreSQL 16 con pgvector) y `frontend`. `origin/main = 20a1837c...`; `refs/tags/v1.0.0` remoto presente (tag anotado sobre `786d58c`).
- **Paquetes finales recalculados de forma independiente** (exactamente 2 en `dist-releases/`, ignorados por Git; 0 hallazgos de secretos en su contenido):
  - `doclenz-update-v1.0.0.zip` — **1 053 029 B**, SHA-256 `fc0defbf7fc6afb8761838835f04cdc6e806d2a3e11df344c8212a565c70db12`; 118 entradas únicas = `manifest.json` + 117 archivos; manifiesto `app=doclenz`, `version=1.0.0`, `format_version=1`; **117/117** SHA-256 y tamaños correctos; **0 prohibidos** (`tests/`, `reports/`, `data/`, `temporary/`, `.pi/`, `.git`, `node_modules`, `*.pyc`, `*.pem`, `*.key`, `*.lnk`, `.env`; `.env.example` permitido); `VERSION=b"1.0.0\n"`; `tools/dist/README-INSTALACION.txt` presente; 117/117 archivos idénticos al árbol; migraciones incluidas (4): `a7ef2dbdf480_core_persistence_schema.py` (con `USING ERRCODE = 'check_violation'` ×5), `b19ac48ce6f2_auth_session_version.py`, `c1d2e3f4a5b6_receipts_and_receipt_catalog.py` (con `TRUE`/`FALSE` y `CAST(:rule_json AS json)` condicionado a PostgreSQL), `d4e5f6a7b8c9_review_status_column.py`.
  - `doclenz-installer-v1.0.0.zip` — **1 051 553 B**, SHA-256 `5bd164aca85f6dcb61c9c2004b562663ea1ffe720edd42d58cec36685853eb28`; 4 entradas exteriores exactas (`Instalar-DocLenz.bat` 338 B, `README-INSTALACION.txt` 3 701 B, `scripts/install-doclenz.ps1` 17 243 B, `doclenz-update-v1.0.0.zip` 1 053 029 B); payload embebido idéntico byte a byte al update (`fc0defbf...70db12`); `README-INSTALACION.txt` idéntico a `tools/dist/README-INSTALACION.txt`.
- **`L01` REMEDIADO:** `.gitignore` contiene `.pi/` (`git check-ignore -v .pi/` coincide con `.gitignore:54:.pi/`); `.pi/` ya no aparece en `git status`; `git ls-files` = **0** rutas prohibidas (`.pi/`, `dist-releases/`, `.env`, `data/`, `temporary/`, `tests/.tmp/`); `reports/` versionado solo con los 3 reportes finales (`FINAL-auditor.md`, `FINAL-tester.md`, `P05-FINAL-architect.md`). Sin hallazgos `CRITICAL`/`HIGH`/`MEDIUM` nuevos.
- **Secretos (4 commits y paquetes):** escaneados los 53 blobs nuevos/modificados en `786d58c..20a1837` con patrones de claves privadas, certificados, AWS, GitHub, OpenAI/Google/Slack, JWT, SSH, cadenas de conexión y asignaciones de secretos: **0 secretos reales**; únicos hits en tests son fixtures sintéticos (`test-key` ×12 en `tests/unit/search/test_llm_adapters.py` y clave de firma sintética en `tests/integration/ingestion/conftest.py`), sin cambios de valor en estos commits. Paquetes: 0 hits.
- **Veredicto actualizado:** **`CA-01` SIGUE CONFORME** (versión `1.0.0` y artefactos de versión sin cambios); **`CA-04` CONFORME** (solo CI/portabilidad/migraciones/tests, sin debilitar cobertura ni introducir secretos); **`CA-05` CONFORME** (publicado en GitHub, `origin/main = 20a1837`, CI run `50709620863` verde en los 4 jobs, `L01` remediado). **Dictamen final:** **`READY_WITH_CONCERNS`** se mantiene solo por `I01`/`I02` INFO `DEFER` (0 `CRITICAL` / 0 `HIGH` / 0 `MEDIUM` / 0 `LOW`; sin `G-10`; ningún `RIESGO ACEPTADO`). Higiene tras el apéndice: `check-hygiene.py = 0 (P4=0)`; `temporary/` ausente; sin directorios propios de scratch; único archivo modificado por el Auditor: este apéndice; sin commit ni push.
