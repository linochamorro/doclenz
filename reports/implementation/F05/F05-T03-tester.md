# F05-T03 — Tester independiente: benchmark medido y DoD final

- **Fase:** `P-05a` / `F05-T03` · **Riesgo:** 2 · **Criterios:** `CA-11`, `CA-12`
- **Fecha:** `2026-11-22` · **Rol:** Tester independiente (único emisor de dictamen)
- **Evidencias propias:** `reports/implementation/F05/evidence/F05-T03-tester-reruns.txt`, `F05-T03-tester-arithmetic.txt`, `F05-T03-tester-teardown.txt`
- **Independencia:** sin edición de código, pruebas, snapshots ni reportes ajenos; sin Git de escritura, sin `%TEMP%`, sin rutas de host en disco (P4 = 0); workdirs `backend/` y `frontend/`.

---

## 1. Dictamen

# `PASSED` (CA-11 y CA-12)

No hay fallos bloqueantes, regresiones, aserciones de ausencia, métricas no demostradas ni aritmética sin verificar. Todas las cifras documentadas se reconstruyen desde las muestras guardadas y todas las reejecuciones reproducen los conteos declarados. Los puntos de cierre que son competencia del Architect (`STATE.md`, `docs/sdd/tasks.md`, commit y `reports/verification/F05a-architect.md`) quedan **expresamente pendientes de su cierre**, tal como admite `CA-12`.

---

## 2. CA-11 — Benchmark medido (verificación y desglose aritmético)

| Comprobación | Desglose | Resultado |
|---|---|---|
| Entorno real | Windows 11 `10.0.26300`, AMD Ryzen 5 3500U **4C/8T** (verificado con `Win32_Processor`), RAM 10.153,8 MiB (~9,9 GB reales), Python `3.12.13`, Node `v26.13.0`, modelos PP-OCRv6 rec small y paraphrase-multilingual-MiniLM-L12-v2 (384 dim) | Conforme |
| Mediciones y repeticiones | **11 mediciones · 59 repeticiones** = OCR 22 (7+7+5+3) + búsqueda 28 (4×7) + lote 6 (3+3) + *Evals* 3 | Concuerda |
| Mediana y rango | **11/11** recalculados desde `all_ms`; **0 fallos** | Verificado |
| Resúmenes de lote | `2+1+2=5=total_found(5)` y `3+1+2=6=total_found(6)` | 2/2 OK |
| Cifras documentadas cotejadas | **8/8** grupos coinciden entre `F05-T03-benchmark.txt|json`, `00-overview.md` §5 y README §Hardware | Conforme |
| Extrapolación | **0**. Método declara «sin extrapolacion»; caso de 100 páginas marcado como referencia real previa (S22 = 128,179 s verificado en `F05-T02-benchmark-input.json`), no re-ejecutado | Conforme |
| README | **14/14** enlaces de imagen distintos (7 claro + 7 oscuro) y **0 frases robóticas** de gobierno/gates | Conforme |

Cotejo numérico (mediana de la evidencia → documento): OCR digital 4,741 ms → 4,7 ms (N=7); imagen ES 1.195,355 ms → 1,20 s (N=7); escaneado 3 páginas 3.541,8 ms → 3,54 s (N=3); 100 páginas 128,179/158,6 s → 128–159 s (N=2, referencia E2E real); búsqueda 0,544/8,935/7,251/0,532 ms → 0,54/8,9/7,3/0,53 ms (N=7); lote 209,75/329,458 ms → 210/329 ms (N=3); *Evals* 4.812,945 ms → 4,81 s (N=3), pico 106,74 MiB. Picos de heap `tracemalloc` declarados correctamente como heap de Python, no RSS.

**OBS-01 (no bloqueante):** la evidencia cruda registra 8 hilos lógicos pero no el nombre del modelo de CPU; este Tester lo verificó de forma independiente y coincide con la documentación. No altera ninguna medición.

---

## 3. CA-12 — DoD final (verificación y desglose aritmético)

| Check (reejecutado) | Resultado | Exit |
|---|---|---:|
| `check-hygiene.py` (tras **cada** escritura de evidencia de este Tester: 4/4) | 0 findings, P4 = 0 | 0 |
| `ruff check .` | All checks passed | 0 |
| `mypy --strict` | 74 archivos, 0 issues | 0 |
| pytest backend **canónico** | **368 passed / 3 skipped / 0 failed** (4 warnings documentados) | 0 |
| pytest backend **invertido** | **368 passed / 3 skipped / 0 failed** (4 warnings documentados) | 0 |
| `test_contract_guard.py` | **4 passed** (guardia 4/4) | 0 |
| `pnpm test` | **21 archivos / 95 pruebas**, 0 fallos | 0 |
| `pnpm run typecheck` / `lint` / `build` | 0 / 0 / 2236 módulos | 0 |
| `export-contracts.py --check` | Contratos sincronizados y hashes válidos | 0 |
| `uv audit --project backend` | 72 paquetes, 0 vulnerabilidades | 0 |
| `pnpm audit` | No known vulnerabilities found | 0 |

**Teardown:** listeners en 8000 = **0** y en 5173 = **0**; procesos propios = **0**; archivos propios en `%TEMP%` = **0**; workdirs `bench-*` = **0**; scripts driver = **0**. Los 4 warnings de pytest son los ya documentados (Starlette, Operation ID duplicado `delete_document` — `INC-04` `INFO/DEFER` preexistente, y deprecaciones de cookies); ninguno es fallo ni regresión.

**Git:** rama `main`, último commit `cd1a780`, **sin remoto** (`git remote -v` vacío) y **0 push**. Los cambios de cierre de T03 (documentación y evidencias) quedan pendientes del commit del Architect.

**Pendientes de cierre del Architect (indicados, no bloqueantes para este dictamen):** `docs/sdd/tasks.md` mantiene `F05-T03 = PENDIENTE`; `STATE.md` no registra aún el cierre; `reports/verification/F05a-architect.md` (guía de pruebas exploratorias `F05-T04`) aún no existe. El propio reporte del Developer delega estos puntos al Architect/Tester.

**Prohibiciones de cierre:** `F05-T05` **no ejecutado** (0 artefactos); `temporary/` **no borrado** (`Test-Path = True`, G-11 intacto); **sin push ni remoto** (G-12 intacto). Ninguna de las tres prohibiciones se ha vulnerado.

---

## 4. Incidencias de este Tester

Ninguna incidencia nueva. No se requiere segundo loop. Los puntos `INC-01` a `INC-05` del Developer se revisan como antecedentes: `INC-04` (Operation ID duplicado) y `INC-05` (`tracemalloc` ≠ RSS) son `INFO/DEFER` y `LIMITACIÓN DOCUMENTADA` sin `G-10` ni `RIESGO ACEPTADO`, y no bloquean `CA-11`/`CA-12`.

## 5. Alcance y handoff

Dictamen `PASSED` emitido en exclusiva por este rol para `F05-T03`. Estado exacto de puertos al emitirlo: **8000 = 0 listeners, 5173 = 0 listeners**. El cierre formal (commit, `STATE.md`, `tasks.md` y `reports/verification/F05a-architect.md`) corresponde al Architect, que debe detenerse antes de `F05-T04` y no iniciar `F05-T05`/`G-11`/`G-12`.
