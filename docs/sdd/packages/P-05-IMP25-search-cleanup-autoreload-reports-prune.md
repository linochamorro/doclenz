# Paquete `P-05-IMP25` — Simplificación de `/search`, botón «Limpiar filtros», recarga automática tras actualizar y depuración de `reports/` (`v1.0.7`)

**Proyecto:** DocLenz (`projects/portfolio/doclenz/`)  
**Fecha:** `2026-12-20` · **Base:** `HEAD b7f55a7` (`P-05-IMP24b` aprobado por CTO)  
**Aprobación de Lino (`2026-12-20`):**
- Retirar «Frase exacta» y «Modo» (`Híbrido / Léxico / Semántico`) de la UI de `/search`, dejando «Buscar en:» + «Búsqueda exacta» + filtros de Tipo, Fechas y Montos.
- Añadir botón «Limpiar filtros» en `/search` para resetear los filtros y volver al estado sin filtros.
- Recarga automática del navegador tras actualizar + `Cache-Control: no-cache` en `index.html`.
- **Opción A en `reports/`:** eliminar todos los reportes y carpetas `evidence/` de iteraciones pasadas (`F00..F05`, `IMP..IMP24b`, `P05b-prep`), conservando en `reports/` únicamente el reporte de verificación y auditoría final de la versión vigente (`IMP25`), manteniendo `tools/` intacto y `tests/` intacto (retirando solo tests obsoletos del puente `v1.0.2` si aplica).

**Harness ejecutor:** OpenCode Harness (`architect` orquestando `developer`, `designer`, `auditor` y `tester` independientes).

---

## 1. Criterios de aceptación (`CA-01`..`CA-05`)

| CA | Requisito | Resultado verificable |
|---|---|---|
| `CA-01` | Simplificar UI de `/search` | En `SearchView.tsx` y `SearchFilters.tsx`, retirar el input «Frase exacta» (`phrase`) y el selector técnico «Modo» (`Híbrido / Léxico / Semántico`) de la UI visible (conservando compatibilidad retrocompatible en el contrato backend con `mode="hybrid"` por defecto). El usuario solo ve: Texto de búsqueda, «Buscar en:» (7 opciones), «Búsqueda exacta (distingue tildes)», y en Filtros: Tipo de comprobante, Fecha desde / hasta y Monto mínimo / máximo. |
| `CA-02` | Botón «Limpiar filtros» en `/search` | Añadir botón accesible **«Limpiar filtros»** / **«Clear filters»** en `/search` (junto a «Buscar» o en la barra de resultados/filtros, visible cuando hay filtros/búsqueda aplicados o deshabilitado si todo está limpio). Al pulsarlo, limpia los filtros seleccionados (tipo, fechas, montos, campo, exacta y texto o según corresponda), borra el estado guardado en `searchState.ts`, limpia selección y vuelve al estado limpio sin filtros (o muestra la lista sin filtros si el usuario busca de nuevo). |
| `CA-03` | Recarga automática tras actualizar + `no-cache` en `index.html` | En `backend/app/main.py` (`_file_response`), servir `index.html` con `Cache-Control: no-cache, no-store, must-revalidate` (manteniendo cache normal para `/assets/*` con hash). En `SystemTab.tsx`, tras confirmar el `100 %` de la actualización del servidor, guardar el aviso de versión aplicada en `sessionStorage` y ejecutar recarga automática (`window.location.reload()`, inyectable/mockeable en tests unitarios) para que el navegador cargue inmediatamente el bundle JS nuevo y muestre el aviso de éxito sin necesidad de `Ctrl + F5` ni reiniciar el equipo. |
| `CA-04` | Depuración de `reports/` (Opción A) | Eliminar todas las subcarpetas de reportes y `evidence/` de iteraciones pasadas (`F00..F05`, `IMP..IMP24b`, `P05b-prep` bajo `reports/implementation/`, `reports/audits/` y `reports/verification/`), dejando en `reports/` únicamente el expediente vigente de cierre y auditoría de `IMP25` (y `reports/intake/` si alguna prueba lo requiere; si ninguna prueba lo exige, conservar solo el cierre/auditoría vigente). Verificar que ninguna prueba ni script (`check-hygiene.py`, `contract_integrity.py`) falla tras la limpieza. Conservar `tools/` y `tests/` completos (retirando únicamente el test del puente temporal `v1.0.2` si ya no aplica). |
| `CA-05` | Bump `1.0.7` y paquetes en `dist-releases/` | Versión sincronizada a `1.0.7` en `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` (`uv lock --check` = 0), `frontend/package.json`, fallback del `Footer` y `README.md`. En `dist-releases/` (no versionado, limpiando `v1.0.6`) dejar únicamente `doclenz-update-v1.0.7.zip` y `doclenz-installer-v1.0.7.zip` con `manifest.json`, SHA-256 y `0` prohibidos. |

---

## 2. Plan de tareas (`IMP25-T01`..`IMP25-T03`)

1. **`IMP25-T01` (Developer + Designer — `/search` limpio + «Limpiar filtros» + `no-cache` + auto-reload + Bump `1.0.7`):**
   - `CA-01` y `CA-02` en `SearchFilters.tsx`, `SearchView.tsx`, `searchState.ts` y `dictionaries.ts` (ES/EN, Claro/Oscuro, 360 px sin overflow). Actualizar pruebas unitarias y E2E que tocaban «Frase exacta» o «Modo» en la UI para reflejar la UI simplificada sin debilitar la cobertura del backend.
   - `CA-03` en `backend/app/main.py` (`Cache-Control: no-cache, no-store, must-revalidate` en `index.html`) y `SystemTab.tsx` (persistencia de aviso en `sessionStorage` + recarga automática al completar actualización).
   - `CA-05`: sincronizar `1.0.7` y validar contratos (`0` drift, guardia `4/4`).
2. **`IMP25-T02` (Developer — Depuración de `reports/` Opción A):**
   - Eliminar reportes y `evidence/` de iteraciones pasadas (`F00..F05`, `IMP..IMP24b`, `P05b-prep`) dejando `reports/` limpio para recibir únicamente los reportes finales de `IMP25`.
   - Comprobar que `check-hygiene.py`, `contract_integrity.py`, suites backend, frontend y Gate E2E pasan al 100 % tras la limpieza.
3. **`IMP25-T03` (Auditor + Tester independientes + Gate E2E + Paquetes `v1.0.7` + Cierre):**
   - Auditoría independiente (`reports/audits/IMP25/IMP25-auditor.md`, 0 CRITICAL/HIGH/MEDIUM).
   - Tester independiente con Playwright CLI real (verificando `/search` sin «Frase exacta» ni «Modo», botón «Limpiar filtros», `Cache-Control: no-cache` en `index.html`, recarga automática tras actualización `v1.0.6 → v1.0.7` en copia aislada) + Gate E2E Human-Like 100 % `PASSED` + suites completas (`backend`, `frontend`, `ruff`, `mypy --strict`, `tsc`, `eslint`, `build`, `uv lock --check`, `uv audit`, `pnpm audit`, contratos `0` drift / guardia `4/4`).
   - Generar en `dist-releases/` únicamente `doclenz-update-v1.0.7.zip` y `doclenz-installer-v1.0.7.zip` (no versionados), `check-hygiene.py = 0 (P4 = 0)`, `0` listeners propios, `temporary/` y `tests/.tmp/` ausentes, `0` `git push`.
   - Cierre en `reports/verification/P05-IMP25-architect.md` (sin recrear carpetas `evidence/` voluminosas innecesarias), actualizar `STATE.md` y `docs/sdd/tasks.md`, commit local limpio.

---

## 3. Restricciones y gates obligatorios

- **NO tocar `<CLEAN_INSTALL_ROOT>` real de Lino.**
- **`temporary/` y `tests/.tmp/` ausentes al cierre.**
- **`G-12` CERRADO:** prohibido configurar remoto o ejecutar `git push`.
- **Sin Docker (`G-7`), sin APIs LLM reales (`G-5`), 100 % datos sintéticos.**
- **`check-hygiene.py = 0 (P4 = 0)`**, `0` listeners propios al cierre, `dist-releases/` no versionado.
