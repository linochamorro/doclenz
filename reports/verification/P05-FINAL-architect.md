# P-05-FINAL — Cierre de lanzamiento `v1.0.0` (Architect), publicación GitHub (`G-12`)

**Bloque:** `P-05-FINAL` — Sello final `v1.0.0`, `README.md` definitivo de portafolio, 16 capturas reales con Playwright, verificación integral y publicación en GitHub (`G-12` / `G-6b` Opción A).
**Paquete:** `docs/sdd/packages/P-05-FINAL-v1-0-0-readme-screenshots-github-release.md` · **Tareas:** `FINAL-T01` (Developer), `FINAL-T02` (Auditor + Tester + paquetes), `FINAL-T03` (Architect + publicación).
**Harness:** OpenCode · **Fecha:** `2026-12-20` · **Base:** `155a6ce` · **Producto:** `097579a` + remediación CI `f506ce6`..`20a1837` + commit de cierre · **P4 = 0**.
**Dictamen:** **`CONFORME / PASSED`** (`CA-01`..`CA-05`), **0 CRITICAL / 0 HIGH / 0 MEDIUM** del Auditor independiente y **CONFORME / PASSED** del Tester independiente.

---

## 1. Resultado por criterio

| CA | Criterio | Veredicto | Evidencia clave |
|---|---|---|---|
| `CA-01` | Sello definitivo `v1.0.0` | **PASSED** | Versión `1.0.0` sincronizada en `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` (`doclenz-backend`; `uv lock --check` = 0, 76 paquetes), `frontend/package.json`, fallback `backend/app/core/version.py`, `tools/dist/README-INSTALACION.txt` (instalador limpio `DocLenz v1.0.0`, con referencias históricas coherentes) y `README.md`; `Footer` lee `package.json` y `api/v1/health` sin hardcodes. Contratos validados: `export-contracts.py --check` = 0 drift, guardia `4/4`, **49 `operationId`** únicos y 41 paths; OpenAPI/TS sin cambios funcionales. Prueba real Windows `managed=True` adaptada a target `1.0.0` con previa sintética `0.9.9` (centinela, `$job`, `MainWindowHandle=0` y datos intactos conservados). |
| `CA-02` | `README.md` definitivo aprobado por Lino | **PASSED** | `README.md` reescrito en español con tono humano de portafolio: **0** coincidencias de `LLM`, `Docker`, «ingeniería de IA», «AI Evals», «wrappers de chat», «fecha exacta», «Frase exacta», «Modo Híbrido», «Léxico» ni «Semántico» (con/sin tildes); 5 badges correctos (Licencia MIT, Versión `1.0.0`, Python 3.12, React + TypeScript, SQLite + `pgvector`, sin badge Docker); apertura aprobada y sección «Por qué construí este proyecto» con párrafo y 4 viñetas exactas; «Panel de evaluaciones (*Evals*)»; Búsqueda actualizada con «Buscar en:» (7 opciones), «Búsqueda exacta (distingue tildes)», filtros de Tipo de comprobante, rango de fechas, rango de montos y «Limpiar filtros»; actualización ZIP con barra `15/40/45-90/100 %`, recarga automática y banner; versión `1.0.0`; 16 referencias de imagen coincidentes; 25 destinos relativos únicos y **0 enlaces rotos**. |
| `CA-03` | 16 capturas reales renovadas con Playwright CLI (`v1.0.0`) | **PASSED** | `tests/e2e/test_final_screenshots.py` regenera y verifica exactamente los 16 PNG `docs/images/imp-01-login-{light,dark}.png` .. `imp-08-settings-team-{light,dark}.png` con Playwright real (backend Uvicorn + `frontend/dist` reales, puerto efímero, datos 100 % sintéticos, 0 mocks de API). Todos `1440×900`, PNG legibles, contenido no uniforme, footer `DocLenz v1.0.0`: Login 2 columnas sin «SUNAT»; Inicio con resumen real; Biblioteca con contador, orden por emisión y fechas `DD-MM-AAAA`; Importar carpeta en 2 columnas; Visor con cards, zoom y fechas `DD-MM-AAAA`; Búsqueda limpia con «Buscar en:»/«Búsqueda exacta»/«Limpiar filtros» y cita; Evals explicativo con IDs diarios `20261221-02`/`20261221-01`; Configuración con Respaldo, Recuperación y Actualización `.zip` (`Versión actual: v1.0.0`) sin «Proveedor LLM». `docs/images/` contiene exactamente esos 16 `imp-*.png` finales. |
| `CA-04` | Verificación integral + paquetes definitivos `v1.0.0` | **PASSED** | Gate E2E Human-Like **110/110 escenarios (111/111 nodos)** en `880.88 s`, 0 `pageerror`, 0 HTTP 5xx, 0 mocks de API; suites backend canónica e invertida **1283+1283** (5 skipped); frontend **104 archivos / 860 pruebas**; reales Windows **3/3**; focalizados T01 backend 72 y frontend 19; `ruff` 0, `mypy --strict` 95 archivos 0, `tsc` 0, `eslint` 0, `build` 0, `uv lock --check` 0, `uv audit` 0, `pnpm audit` 0, contratos 0 drift/guardia 4/4/49 `operationId`; dedicadas E2E adaptadas verdes; Auditor independiente **0 CRITICAL / 0 HIGH / 0 MEDIUM**, **0 secretos reales en HEAD e historial Git** (202 commits, 5 121 blobs), `check-hygiene.py = 0 (P4=0)`, `temporary/` y `tests/.tmp/` ausentes, 0 listeners propios. Paquetes finales en `dist-releases/` (tabla §2). |
| `CA-05` | Publicación en GitHub (`G-12`, `G-6b` Opción A) | **PASSED** | Remoto `origin = https://github.com/linochamorro/doclenz.git`; publicación de `main` y tag anotado `v1.0.0`; `G-6b` Opción A: `AGENTS.md`, `STATE.md`, `.agents/`, `docs/sdd/`, `docs/images/` y reportes finales limpios en `reports/`; fuera de Git `.pi/`, `dist-releases/`, `.env` y `data/`; CI de GitHub Actions en verde (**run `50710534996`, 4/4 jobs `success` sobre `7775258`**; detalle en §4). |

---

## 2. Paquetes finales en `dist-releases/` (no versionados)

| # | Archivo | Tamaño | SHA-256 |
|---|---|---:|---|
| 1 | `doclenz-update-v1.0.0.zip` | **1 053 029 B** | `fc0defbf7fc6afb8761838835f04cdc6e806d2a3e11df344c8212a565c70db12` |
| 2 | `doclenz-installer-v1.0.0.zip` | **1 051 553 B** | `5bd164aca85f6dcb61c9c2004b562663ea1ffe720edd42d58cec36685853eb28` |

- **`doclenz-update-v1.0.0.zip`:** manifiesto `format_version=1`, `app="doclenz"`, `version="1.0.0"`; `VERSION=1.0.0`; **118 entradas = manifiesto + 117 archivos**; **117/117** SHA-256/tamaños OK; **0 prohibidos**; 0 excluidos; 0 entradas fuera de manifiesto; `tools/dist/README-INSTALACION.txt` presente e idéntico al repo; bundle `frontend/dist` reconstruido (`index-HVNkSxLD.js`, `index-DdU6HP2D.css`, `favicon.svg`, `index.html`, `login-hero.png`) y en `1.0.0`.
- **`doclenz-installer-v1.0.0.zip`:** **4 entradas exactas** (`Instalar-DocLenz.bat`, `README-INSTALACION.txt`, `scripts/install-doclenz.ps1`, `doclenz-update-v1.0.0.zip`); payload embebido **1 053 029 B**, SHA-256 `fc0defbf...c70db12`, **idéntico byte a byte** al update; 118/117 entradas y 117/117 hashes; 0 prohibidos; sin `Generar-Release.bat`/`Instalar-DocLenz.bat`/`install-doclenz.ps1` dentro del update.
- `dist-releases/` contiene exactamente los 2 ZIP, ignorados por Git (0 archivos versionados); `v1.0.7` eliminado.

---

## 3. Verificación independiente, secretos e higiene

- **Auditor:** `reports/audits/FINAL/FINAL-auditor.md` — **`READY_WITH_CONCERNS`, 0 CRITICAL / 0 HIGH / 0 MEDIUM**; `CA-01`..`CA-05` conformes; **1 LOW** y **2 INFO**, sin `G-10`:
  - `L01` (`LOW`, `REMEDIATE`): `.pi/` no estaba rastreado pero tampoco ignorado por `.gitignore`; **remediado en el cierre** añadiendo `.pi/` a `.gitignore` (verificado `git check-ignore .pi`, `git ls-files .pi` vacío y ausencia de `.pi/`, `dist-releases/`, `.env` y `data/` en el índice).
  - `I01` (`INFO`, `DEFER`): menciones históricas `1.0.2`–`1.0.7` solo en documentación/README-INSTALACION y fixtures sintéticos; 0 residuos `1.0.7` en artefactos de versión vigentes.
  - `I02` (`INFO`, `DEFER`): redacción de una frase del `README.md` sobre fallback de embeddings; informativo, no incumple textos aprobados ni prohibiciones.
  - **Secretos:** escaneo explícito de `HEAD` y de los 5 121 blobs de los 202 commits alcanzables: **0 secretos reales**; únicas coincidencias son fixtures sintéticos de `tests/` y `.env.example` con secreto vacío; nunca se versionaron `.env`, certificados/claves, bases de datos, `.pi/`, `dist-releases/`, `data/` ni `tests/.tmp/`; 0 hallazgos en ambos ZIP.
  - Paquetes recalculados de forma independiente (tamaños, SHA-256, 118/117, 117/117 hashes, 0 prohibidos, payload idéntico, paridad con el árbol y `frontend/dist` reconstruido); pruebas focales propias: backend **88 passed, 2 skipped**, frontend **2 archivos / 19 passed**; estáticos `ruff` 0, `mypy --strict` 0, `tsc` 0, `eslint` 0, `build` 0, `uv lock --check` OK, `uv audit` 0, `pnpm audit` 0, contratos 0 drift, guardia 4/4.
- **Tester:** `reports/implementation/FINAL/FINAL-tester.md` — **`CONFORME / PASSED`** sobre `097579a`:
  - **CA-03:** generador `tests/e2e/test_final_screenshots.py` en verde (`16/16` PNG exactos, `1440×900`, footer `DocLenz v1.0.0`, 0 controles retirados, 0 «SUNAT», 0 «Proveedor LLM»); ejecutado tras el Gate para dejar las 16 capturas finales.
  - **Gate E2E:** **111 passed = 110/110 escenarios + test de capturas**, `880.88 s`, 0 `pageerror`, 0 HTTP 5xx, 0 mocks de API, 16/16 capturas, teardown 0 listeners en puertos propios (`18071`/`18072`), workdir eliminado.
  - **Dedicadas adaptadas:** `test_imp20_production.py` **6 passed** + rama forzada sin `dist-releases/` **1 passed**; `test_imp23_clean_copy.py` **3 passed**; `test_imp23b_clean_install_update.py` **1 passed**; `test_imp24_progress_exact_search.py` + `test_imp24b_search_field.py` **3 passed**; `test_imp25_search_cleanup_autoreload.py` **2 passed**; `test_final_screenshots.py` **1 passed**.
  - **Suites/estáticos:** backend canónica e invertida **1283 passed, 5 skipped**; frontend **104 archivos / 860 pruebas passed**; reales Windows **3/3**; focalizados backend T01 + legacy/scripts **72 passed**; focalizados frontend T01 **19 passed**; `ruff` 0; `mypy --strict` 95 archivos 0; `tsc` 0; `eslint` 0; `build` 0; `uv lock --check` 0; `uv audit` 0; `pnpm audit` 0; contratos 0 drift/guardia 4/4/49 `operationId`; 0 secretos en árbol/historial.
- **Higiene/teardown:** `check-hygiene.py = 0 (P4=0)`; `temporary/` y `tests/.tmp/` ausentes; `reports/` contiene únicamente `reports/implementation/FINAL/FINAL-tester.md`, `reports/audits/FINAL/FINAL-auditor.md` y `reports/verification/P05-FINAL-architect.md` (sin `evidence/` ni reportes previos); 0 listeners propios; puerto `8000` preexistente de la instalación real de Lino no tocado; `<CLEAN_INSTALL_ROOT>` no tocado.

---

## 4. Publicación GitHub (`G-12`) y CI

- **Repositorio:** `https://github.com/linochamorro/doclenz.git` (público, creado con `gh` autenticado como `linochamorro`; rama `main`).
- **Rama publicada:** `main` con el commit de lanzamiento `786d58c`, la remediación CI `f506ce6`, `866da94`, `051200c`, `20a1837`, el cierre documental `ecbfa16`, el ajuste de espera del test de retorno de sesión `7775258` y el commit documental final (que contiene este informe).
- **Tag:** `v1.0.0` (anotado, `DocLenz v1.0.0`), re-apuntado y publicado sobre el commit documental final que incluye la remediación y el ajuste de test.
- **Contenido publicado (`G-6b` Opción A):** código `backend/` y `frontend/`, `tests/`, `tools/`, `.github/workflows/ci.yml`, `docs/` (incluidas las 16 capturas finales), `AGENTS.md`, `STATE.md`, `.agents/`, `docs/sdd/` y los 3 reportes finales en `reports/`. **No publicados:** `.pi/` (ahora ignorado en `.gitignore`), `dist-releases/`, `.env`, `data/`.
- **Remediación CI (transparente):** el primer run `50707784376` sobre `786d58c` falló por causas detectadas solo al ejecutar el CI en Linux/PostgreSQL: literales booleanos/JSON no portables en migraciones Alembic, `ERRCODE` de triggers PostgreSQL no mapeado a `IntegrityError`, lint de imports en tests existentes, test de bootstrap dependiente de `.env`, limpieza de symlink POSIX en test, espera asíncrona en test frontend, `--basetemp` sin directorio padre y modelo OCR local ausente en CI. Se corrigieron en `f506ce6`, `866da94`, `051200c` y `20a1837` (booleanos `TRUE`/`FALSE`, `CAST(:rule_json AS json)` solo PostgreSQL, `USING ERRCODE = 'check_violation'`, `waitFor` del estado de error, limpieza `unlink` de symlink, test de bootstrap con clave sintética inyectada, expectativa de catálogo de 2 perfiles, imports ordenados y workflow con `$RUNNER_TEMP` y provisión del modelo OCR local ignorado). Se regeneraron los paquetes finales desde el árbol corregido (hashes en §2/§5) y Auditor/Tester independientes añadieron sus apéndices de verificación final.
- **CI GitHub Actions:** **run `50709620863` sobre `20a1837` — `success`** (4/4 jobs), y tras el commit documental `ecbfa16` el **run `50710207653` falló solo en `frontend`**: `tests/frontend/imp9-t01-session-return.test.tsx` comprobaba de forma síncrona `getByText("lote-sintetico.pdf")` inmediatamente después de la cabecera y la ruta, mientras la hidratación del lote desde `sessionStorage` ocurre en un efecto posterior al montaje (carrera de tiempos visible en CI). Se corrigió en `7775258` esperando explícitamente con `await screen.findByText("lote-sintetico.pdf")` (misma aserción, sin debilitar cobertura) y el **run `50710534996` sobre `7775258` quedó `success` en 4/4 jobs**: `check-hygiene` (`P4 = 0`), `sqlite` (lint, tipos, contratos, provisión OCR local y pruebas SQLite), `pgvector` (migraciones + test PostgreSQL/`pgvector`) y `frontend` (typecheck, lint, pruebas y build). El cambio es solo en `tests/`, no entra en los paquetes (`dist-releases/` conserva los mismos hashes de §2). El commit documental final dispara el mismo workflow.

---

## 5. Instalación y actualización final `v1.0.0`

- **Instalación limpia:** `dist-releases/doclenz-installer-v1.0.0.zip` (1 051 553 B; SHA-256 `5bd164ac...853eb28`) — descomprimir, ejecutar `Instalar-DocLenz.bat` y seguir el asistente; crea el administrador inicial (usuario, nombre visible, email opcional, contraseña de 12+ caracteres dos veces).
- **Actualización desde una instalación anterior compatible:** `dist-releases/doclenz-update-v1.0.0.zip` (1 053 029 B; SHA-256 `fc0defbf...c70db12`) desde **Configuración → Sistema → Actualización del sistema**; verifica SHA-256, crea respaldo preventivo, aplica con rollback si falla y al completar el `100 %` recarga el navegador automáticamente mostrando el banner de versión.

---

## 6. Pendientes no bloqueantes y cierre

- **INFO:** `I01` (menciones históricas de versiones y fixtures sintéticos) e `I02` (redacción informativa del fallback de embeddings), `DEFER`, sin `G-10`.
- **Deuda previa diferida:** `IMP25` (`I01`, `I02`), `IMP24b` (`L01`, `I01`), `IMP24` (`L02`, `I01`, `I02`), `IMP23b` (`L01`/`L02`, `I01`–`I03`), `H-10`–`H-12` y `P-05b-prep` (`L01`, `L03`).
- **Gates:** `G-12` ejecutado y verificado (CI en verde); `G-5` (APIs LLM reales) y `G-7` (Docker) permanecen no autorizados; `G-10` no invocado. Proyecto publicado como `v1.0.0`; siguiente paso: validación de Lino sobre el repositorio publicado y, si procede, creación de GitHub Release `v1.0.0` adjuntando los dos paquetes.

---

## 7. Firma

- Architect: `architect` (OpenCode Harness) · `2026-12-20`
- Datos de prueba 100 % sintéticos · Sin Docker · Sin LLM reales · `temporary/` y `tests/.tmp/` ausentes · `reports/` únicamente con los 3 reportes finales · `<CLEAN_INSTALL_ROOT>` no tocado.

---

## 8. Addendum — README actualizado por Lino y revisión de documentos de prueba (2026-12-20)

- **Cambio de Lino:** se conservaron sus ajustes de `README.md` (presentación, alcance Perú, rechazo de archivos no válidos y mención al equipo de agentes IA en «Por qué construí este proyecto»).
- **Limpieza editorial:** se eliminó de `README.md` la mención a «los comprobantes de ejemplo son sintéticos» y la palabra «sintético» en las dos descripciones del corpus de Evals; no quedan referencias a comprobantes/documentos de ejemplo o de prueba cargados por la aplicación. Los 26 enlaces locales resuelven (0 rotos) y se mantienen las 16 imágenes.
- **Verificación de archivos de prueba:** `git ls-files` no contiene ningún PDF, JPG/JPEG, DOCX, XLSX, base SQLite ni ZIP de comprobantes (solo las 16 capturas `docs/images/imp-*.png` y `frontend/public/login-hero.png` como recursos de UI/README); `tests/` contiene únicamente código de prueba (0 fixtures binarios versionados) y genera sus comprobantes sintéticos en memoria o bajo `tests/.tmp/`, que se elimina al terminar. El arranque de la aplicación y el instalador no cargan comprobantes de ejemplo; `seed_database` solo crea ajustes, admin/usuario y catálogo de perfiles (se usa en pruebas/scripts E2E, no en runtime ni instalador).
- **Paquetes finales:** `dist-releases/doclenz-update-v1.0.0.zip` (118 entradas) y `dist-releases/doclenz-installer-v1.0.0.zip` (4 entradas) contienen 0 archivos PDF/imagen de comprobantes, fixtures o pruebas; hashes y tamaños no cambian porque `README.md` raíz no entra en los paquetes.
- **Datos locales:** `data/` (ignorado por Git) contiene 30 comprobantes locales (imágenes `IMG_*.jpg` y base SQLite) que no están versionados; no se modificaron ni eliminaron.
- **Comprobaciones:** `check-hygiene.py = 0 (P4=0)`, `git diff --check` limpio, `temporary/` y `tests/.tmp/` ausentes, focalizado `test_imp20_build_release.py -k install_script_creates_initial_admin` 1 passed. El commit de esta actualización se publica en `main`, se re-apunta el tag `v1.0.0` y dispara el workflow de CI habitual (resultado en la respuesta de cierre).
