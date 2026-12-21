# Paquete `P-05-FINAL` — Sello `v1.0.0`, `README.md` definitivo, 16 capturas reales con Playwright y publicación en GitHub (`G-12`)

**Proyecto:** DocLenz (`projects/portfolio/doclenz/`)  
**Fecha:** `2026-12-20` · **Base:** `HEAD 155a6ce` (`P-05-IMP25` aprobado por CTO)  
**Autorizaciones explícitas de Lino (`2026-12-20`):**
- **Versión final de lanzamiento:** **`1.0.0`** (sellar todo el repositorio y los paquetes finales en `1.0.0`).
- **`README.md`:** aprobado con tono humano/personal de portafolio («para emprendedores», «mostrar el uso y manejo práctico de…», sin LLM, sin «IA» / «AI Evals», sin menciones a Docker).
- **Capturas:** regenerar con Playwright CLI real las 16 capturas (`docs/images/imp-01-*`..`imp-08-*`, Tema claro y Tema oscuro a `1440×900`, 100 % datos sintéticos) sobre la `v1.0.0` final.
- **Gate `G-12` AUTORIZADO:** publicar en **`https://github.com/linochamorro/doclenz`** (rama `main`), en modalidad **`G-6b` Opción A** (abierta: incluye `AGENTS.md`, `STATE.md`, `.agents/`, `docs/sdd/` y reportes finales limpios en `reports/`, con `check-hygiene.py = 0 (P4 = 0)`).

**Harness ejecutor:** OpenCode Harness (`architect` orquestando `developer`, `auditor` y `tester` independientes).

---

## 1. Criterios de aceptación (`CA-01`..`CA-05`)

| CA | Alcance | Resultado verificable |
|---|---|---|
| `CA-01` | Sello definitivo `v1.0.0` | `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` (`uv lock --check` = 0), `frontend/package.json`, fallback del `Footer`, `tools/dist/README-INSTALACION.txt` y `README.md` sincronizados en **`1.0.0`**. Contratos `0` drift / guardia `4/4`. |
| `CA-02` | `README.md` definitivo aprobado por Lino | Reescrito fielmente con el texto aprobado por Lino: para emprendedores, presentación de portafolio («mostrar el uso y manejo práctico de Python (FastAPI), React + TypeScript y PostgreSQL (`pgvector` + Full-Text Search) / SQLite (FTS5)…»), **0 menciones a LLM**, **0 menciones a «ingeniería de IA» / «AI Evals»**, **0 menciones a Docker**, sección de Búsqueda actualizada («Buscar en:», «Búsqueda exacta (distingue tildes)», rango de montos y «Limpiar filtros»), versión `1.0.0`, y 0 enlaces rotos. |
| `CA-03` | 16 capturas reales renovadas con Playwright CLI (`v1.0.0`) | Regenerar las 16 imágenes `docs/images/imp-01-login-{light,dark}.png` .. `imp-08-settings-team-{light,dark}.png` a `1440×900` sobre `v1.0.0` real (100 % datos sintéticos, sin datos personales de Lino) reflejando la UI final: Login en 2 columnas sin «SUNAT», Inicio, Biblioteca con contador/orden por emisión/fechas `DD-MM-AAAA`, Importar carpeta 2 columnas, Visor con cards/zoom/fechas `DD-MM-AAAA`, Búsqueda simplificada con «Buscar en:»/«Búsqueda exacta»/«Limpiar filtros», Evals explicativo con `AAAAMMDD-XX`, Configuración sin Proveedor LLM + Respaldos/Recuperación/Actualización `.zip`, y Footer `DocLenz v1.0.0`. |
| `CA-04` | Verificación integral + paquetes definitivos `v1.0.0` | Backend canónico+invertido, frontend, Gate E2E Human-Like 100 % `PASSED`, `ruff`, `mypy --strict`, `tsc`, `eslint`, `build`, `uv lock --check`, `uv audit`, `pnpm audit`, contratos `0` drift / guardia `4/4`, Auditor final (`0` CRITICAL/HIGH/MEDIUM, `0` secretos en HEAD e historial), `check-hygiene.py = 0 (P4 = 0)`, `Test-Path temporary == False`, `Test-Path tests/.tmp == False`. En `dist-releases/` (no versionado, limpiando `v1.0.7`) dejar únicamente `doclenz-installer-v1.0.0.zip` y `doclenz-update-v1.0.0.zip`. |
| `CA-05` | Publicación en GitHub (`G-12`, modalidad `G-6b` Opción A) | Configurar remoto `origin` apuntando a `https://github.com/linochamorro/doclenz.git`, confirmar que `.pi/`, `dist-releases/`, `.env` y `data/` NO están rastreados por Git, hacer `git push -u origin main` (y tag opcional `v1.0.0` si corresponde), verificar el commit remoto y comprobar que GitHub Actions CI (`check-hygiene`, `sqlite`, `pgvector`, `frontend`) pase en verde (`success`). |

---

## 2. Reglas de contenido exactas para `README.md` (`CA-02`)

- **Badges:** Licencia MIT, Versión `1.0.0`, Python 3.12, React + TypeScript, SQLite + `pgvector` (sin badge de Docker).
- **Apertura:**
  > DocLenz es una aplicación local que construí para emprendedores que necesitan organizar sus comprobantes de pago y compra —especialmente boletas de venta y facturas— sin subir información sensible a la nube ni pagar servicios externos.
- **Sección «Por qué construí este proyecto»:**
  > El diseño de DocLenz como parte de mi portafolio busca mostrar el uso y manejo práctico de **Python (FastAPI)**, **React + TypeScript** y **PostgreSQL (`pgvector` + Full-Text Search)** / **SQLite (FTS5)**, así como mi forma de trabajar en arquitectura, pruebas y entrega de un producto completo:
  - Recuperación híbrida real (vectorial + léxica RRF con embeddings locales `FastEmbed` sobre ONNX y citas clicables verificables).
  - OCR y extracción determinista a coste $0 (`RapidOCR` ONNX en CPU + `PyMuPDF`, sin GPU ni APIs externas).
  - Evaluación cuantitativa (*Evals*) en TDD sobre un corpus sintético reproducible.
  - Arquitectura portable (puertos y adaptadores SQLite local / PostgreSQL `pgvector` en CI) + instalador silencioso en Windows y actualización segura por `.zip` con SHA-256 y rollback.
- **Prohibiciones explícitas en `README.md`:**
  - Cero menciones a **LLM** (ni «adaptadores LLM», ni «sin LLM»).
  - Cero menciones a **«ingeniería de IA»**, **«wrappers de chat»** ni **«AI Evals»** (usar «Panel de evaluaciones (*Evals*)»).
  - Cero menciones a **Docker** (ni en badges, ni en tabla de requisitos, ni en texto).
  - Cero menciones a «fecha exacta», «Frase exacta» o «Modo Híbrido/Léxico/Semántico» en UI.

---

## 3. Plan de tareas (`FINAL-T01`..`FINAL-T03`)

1. **`FINAL-T01` (Developer — Sello `1.0.0` + `README.md` definitivo):**
   - Actualizar versión a `1.0.0` en `VERSION`, `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json`, `tools/dist/README-INSTALACION.txt` y fallback del `Footer`.
   - Actualizar `README.md` siguiendo exactamente `CA-02`.
2. **`FINAL-T02` (Tester + Auditor independientes — 16 capturas reales + verificación final + paquetes `v1.0.0`):**
   - Regenerar las 16 capturas `docs/images/imp-01-*`..`imp-08-*` (Claro y Oscuro, `1440×900`, 100 % datos sintéticos) con Playwright CLI real sobre `v1.0.0`.
   - Ejecutar suites completas (`backend`, `frontend`, Gate E2E Human-Like, estáticos, contratos, `uv audit`, `pnpm audit`) y auditoría final en `reports/audits/FINAL/FINAL-auditor.md` (`0` CRITICAL/HIGH/MEDIUM, `0` secretos en HEAD e historial, `check-hygiene.py = 0 (P4 = 0)`).
   - Limpiar `dist-releases/` de `v1.0.7` y generar los paquetes finales `doclenz-installer-v1.0.0.zip` y `doclenz-update-v1.0.0.zip` (no versionados).
   - Guardar cierre en `reports/verification/P05-FINAL-architect.md`, actualizar `STATE.md` y `docs/sdd/tasks.md` y hacer commit local limpio (manteniendo `reports/` limpio, solo reportes finales sin `evidence/`).
3. **`FINAL-T03` (Publicación `G-12` en GitHub + verificación CI):**
   - Verificar `git status` (sin `.pi/`, `dist-releases/`, `.env`, `data/`, `temporary/`, `tests/.tmp/` rastreados) y `check-hygiene.py = 0 (P4 = 0)`.
   - Configurar `origin = https://github.com/linochamorro/doclenz.git` y ejecutar `git push -u origin main` (y `git tag -a v1.0.0 -m "DocLenz v1.0.0" && git push origin v1.0.0`).
   - Verificar el run de GitHub Actions CI (`gh run list` / `gh run watch` si `gh` está autenticado; si requiere intervención de autenticación de Lino, reportar el estado exacto sin inventar).

---

## 4. Restricciones y gates

- **`G-11` cumplido:** `temporary/` y `tests/.tmp/` ausentes.
- **`G-12` AUTORIZADO por Lino (`2026-12-20`)** para `https://github.com/linochamorro/doclenz` en modalidad **`G-6b` Opción A**.
- **NO tocar `<CLEAN_INSTALL_ROOT>` real de Lino.**
- **Sin APIs LLM reales (`G-5`), 100 % datos sintéticos, `check-hygiene.py = 0 (P4 = 0)`, `0` listeners propios al cierre.**
