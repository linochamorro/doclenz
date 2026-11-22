# F03-T01 — Tester independiente: verificación de CA-01, CA-02 y CA-03

- **Dictamen final:** `PASSED`
- **Fase / tarea:** `F03` / `F03-T01` · **Rol:** Tester independiente (dictamen único) · **Fecha:** `2026-11-22`
- **Criterios verificados:** `CA-01`, `CA-02`, `CA-03` y checks transversales (guardia de contrato, suite completa, higiene, teardown).
- **P4 = 0:** la ruta exacta del proyecto se mantuvo en memoria; no se ha escrito en archivos ni reportes. Todas las salidas con rutas de host se normalizaron a `<PROJECT_ROOT>` o rutas relativas. `check-hygiene.py = 0` tras cada escritura de evidencia y tras este reporte.
- **Modo append-only:** este es el único reporte escrito por este rol; no se editaron código, pruebas ni reportes ajenos.

---

## 1. Entrada e independencia

Leídos íntegramente `.agents/roles/tester.md`, `docs/sdd/packages/P-03-search-evals-llm.md`, `reports/implementation/F03/F03-T01-task.md`, `F03-T01-developer.md`, las cinco evidencias `F03-T01-{red,green,refactor,full-suite,model}.txt` y, en solo lectura, `frontend/src/shared/api/v1-planned-types.ts` y `backend/app/modules/search/app_factory.py`. Ruta exacta recibida en memoria. No se modificó `STATE.md` ni `docs/sdd/tasks.md`; no se hicieron commits ni operaciones Git de escritura.

## 2. Desglose aritmético verificado por criterio

| Criterio | Verificación independiente | Aritmética | Umbral | Resultado |
|---|---|---:|---:|---|
| `CA-01` | Paso 0 documental (5 roles, 6 skills, 3 subagentes con ruta exacta en memoria) + `git log -n 4` = `4799b79`, `e56f10a`, `99de5fd`, `01fe9a9` (F02 antes que F04, en `main`, sin remoto/`push`) + v3 retirados y v6 presentes en `data/models/ocr/` + `git diff --exit-code` = 0 en los 4 contratos congelados + `check-hygiene` = 0 | 2 commits ordenados · 4 contratos intactos · 2 archivos v3 retirados | 2 / 0 / 0 | **OK** |
| `CA-02` | Recolección: `test_rrf.py` 8 + `test_filters_and_pagination.py` 8 + `test_embeddings.py` 3 = **19**; ejecución: **19 passed, 0 failed** | 8 + 8 + 3 = **19** | ≥ 10 | **OK** |
| `CA-03` | Recolección y ejecución de `test_search_api.py`: **17 passed, 0 failed**; guardia de contrato `test_contract_guard.py`: **4/4 passed** | **17** (más 4 de guardia) | ≥ 10 | **OK** |
| Transversal | Suite completa F00+F01+F02+F03: **251 passed, 3 skipped, 0 failed**; `ruff` 0; `mypy --strict` 0 (54 archivos); `uv audit` 0 CRITICAL/0 HIGH; `check-hygiene` 0 findings; teardown sin residuos F03 | 19 + 17 = 36 pruebas F03; 251 totales | 0 fallos | **OK** |

**Aritmética declarada vs. verificada:** el Developer declaró 19 = 8+8+3 (CA-02) y 17 (CA-03). Se contaron los node IDs reales con `--collect-only -q` y se repitieron las ejecuciones: 19 y 17 ejecutadas, sin omisiones ni skips en esos grupos. Coincidencia exacta.

## 3. Sustancia verificada (no solo ausencias)

- **RRF puro:** aserciones reales de `1/(60+rank)` (`1/61`, `1/62`), aditividad entre canales, desempate estable, deduplicación y `match_type` híbrido; `k=0` rechazado.
- **FastEmbed:** el módulo no importa `fastembed` hasta `_ensure_model` (lazy load real), `is_loaded` cambia con `embed`/`close`, `MODEL_DIMENSIONS = 384`, caché `data/models/embeddings/` ignorada por Git; `NullEmbeddingAdapter` y factory con degradación limpia verificados.
- **API:** `POST /api/v1/search` responde con claves exactas de `v1-planned-types.ts` (`items/total/page/page_size`; `document_id/title/page/snippet/score/citation`); frase exacta `"Suiza Labs"`, filtros combinados, modos, paginación exhaustiva sin tope de 3, 401/422 y caso con embeddings reales de extremo a extremo.
- **Aislamiento:** `create_f03_app()` compone F02 + router de búsqueda sin tocar `backend/app/main.py` (diff 0), con guardia de contrato en verde.

## 4. Hallazgos y observaciones (append-only, 7 campos)

No hay hallazgos bloqueantes de `F03-T01`. Se registran dos observaciones, ambas ajenas al código de `F03`, con los 7 campos obligatorios:

### OBS-01 — Invocación desde la raíz sin `-c` (no bloqueante)

| Campo | Contenido |
|---|---|
| Comportamiento / reproducción | `uv run --project backend ruff check .` desde la raíz → 58 errores; `uv run --project backend mypy --strict` → `Missing target module` (EXIT=2); `uv run --project backend pytest` → 23 items / 14 errores `ModuleNotFoundError: No module named 'app'` (EXIT=2). |
| Causa | Sin `-c backend/pyproject.toml`, pytest no aplica `pythonpath` y ruff analiza árboles fuera del backend (`.agents/skills/**`, pruebas de ingesta); mypy no encuentra objetivo. Condición preexistente documentada en F01/F02 y en `F03-T01-developer.md` §4 y §6. |
| Impacto | Ninguno sobre el código de `F03`: los 58 errores están en `.agents/skills/ui-ux-pro-max/scripts/**` y `tests/{unit,integration}/ingestion/**`; los 14 errores de recolección afectan por igual a F01, F02 y F03. |
| Corrección | Usar la invocación canónica del proyecto: `ruff`/`mypy` desde `backend/` y `python -m pytest -c backend/pyproject.toml ...` desde la raíz (o `--config backend/pyproject.toml` para ruff sobre `tests/`). |
| Verificación | Equivalentes canónicos reejecutados: ruff 0, mypy 0 (54 archivos), suite 251 passed / 3 skipped / 0 failed (EXIT=0), ruff F03 tests 0. |
| Superficie | Tooling/invocación global del repositorio; no archivos de `F03`. |
| Incertidumbre pendiente | Si se desea que los comandos literales desde la raíz funcionen, requeriría un cambio de configuración global fuera del ámbito de `F03-T01` (decisión de arquitectura, no de este Tester). |

### OBS-02 — `HYGIENE` capturado en `F03-T01-refactor.txt` (no bloqueante)

| Campo | Contenido |
|---|---|
| Comportamiento / reproducción | `F03-T01-refactor.txt` líneas 35-39 registran `FAIL: .../F03-T01-refactor.txt: host path` y `check-hygiene: 1 findings` (EXIT=1) en un instante intermedio de la escritura de la evidencia. |
| Causa | El propio archivo de evidencia contenía una ruta de host antes de normalizarse; el check se ejecutó sobre el archivo en ese estado. |
| Impacto | Ninguno sobre el estado final: todas las evidencias y reportes vigentes están normalizados. |
| Corrección | Normalización P4 de la ruta a `<PROJECT_ROOT>` en el archivo de evidencia. |
| Verificación | `check-hygiene.py` reejecutado tras cada una de las 4 escrituras de evidencia de este Tester y tras el reporte: **0 findings** (EXIT=0) en todas. |
| Superficie | `reports/implementation/F03/evidence/` (evidencia histórica del Developer). |
| Incertidumbre pendiente | Ninguna conocida. |

## 5. Dictamen

`PASSED` — `CA-01`, `CA-02` y `CA-03` satisfechos con aritmética verificada (19 = 8+8+3; 17; 2 commits; 4 contratos intactos), 0 fallos en las ejecuciones independientes, suite completa 251 passed / 3 skipped / 0 failed, guardia 4/4, `ruff`/`mypy --strict`/`uv audit`/`check-hygiene` en 0, P4 = 0 y teardown sin residuos de `F03`. Las dos observaciones registradas son ajenas al código de `F03-T01` y no bloquean la tarea.

Evidencia de este Tester: `reports/implementation/F03/evidence/F03-T01-tester-ca01.txt`, `F03-T01-tester-ca02.txt`, `F03-T01-tester-ca03.txt` y `F03-T01-tester-hygiene.txt`.
