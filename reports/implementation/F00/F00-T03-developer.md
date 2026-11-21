# F00-T03 — Entrega parcial de Developer

**Estado:** `NEEDS_CONTEXT` — detenido por herramienta de validación no disponible y autorización G-8 insuficiente  
**Fecha:** `2026-11-21`  
**Riesgo:** `2`  
**Criterios:** `CA-05`, `CA-06`, `CA-07`

## 1. Alcance realizado

- Implementado `tools/scripts/check-hygiene.py` y ocho pruebas permanentes en `tests/unit/test_check_hygiene.py`.
- Creado `.github/workflows/ci.yml` con job de calidad/SQLite y job que declara el servicio remoto `pgvector/pgvector:pg16`.
- No se ejecutó Docker local ni el workflow remoto.
- No se modificaron dependencias de producto para añadir herramientas de auditoría.

## 2. Verificaciones existentes

- Suite específica de higiene: `8 passed, 0 failed` (`evidence/F00-T03-red-green.txt`).
- Suite unitaria acumulada: `11 passed, 0 failed` (`evidence/F00-T03-pytest-final.txt`).
- `check-hygiene.py` sobre el repositorio: `0 findings` (`evidence/F00-T03-hygiene-initial.txt`).
- Ruff: `All checks passed` (`evidence/F00-T03-ruff.txt`).
- Mypy: `Success: no issues found in 5 source files` (`evidence/F00-T03-mypy.txt`).
- `pnpm audit --json`: cero advisories reportados (0 high y 0 critical) en `evidence/F00-T03-pnpm-audit.json`. Este resultado cubre la metadata accesible al comando y no es dictamen de Auditor.
- Developer informó durante la implementación una primera ejecución RED con 6 fallos de detección y 2 controles pasando; se corrigieron problemas en patrones/expectativas hasta llegar a 8/8. El archivo de evidencia disponible `F00-T03-red-green.txt` registra la corrida final verde; la salida RED detallada no está preservada en un archivo separado en este handoff, por lo que la cronología RED no queda auditada documentalmente todavía.

## 3. CA-05, CA-06 y CA-07

- **CA-05:** implementación presente y pruebas/scan/lint/typecheck del Developer pasan. Dictámenes independientes de Tester y Auditor aún no realizados; CA-05 no se declara cerrado.
- **CA-06:** el workflow está escrito e incluye las secciones requeridas, pero falta validación sintáctica YAML/GitHub Actions. Se comprobó que no están disponibles en el entorno `actionlint`, `action-validator`, `ruby`, `yq`, PyYAML ni módulos Node `yaml`/`js-yaml`. No se instaló un validador extra porque G-8 autoriza las dependencias base del proyecto, no esta herramienta adicional. Requiere decisión/autorización de CTO/Lino para una herramienta de validación acotada o un mecanismo autorizado equivalente.
- **CA-07:** pendiente. `pip-audit` no está disponible y no se instaló; `pnpm audit` informó cero vulnerabilidades, pero Auditor aún debe revisar dependencias, configuración, P4 y el resultado del escáner.

## 4. Límites y siguiente paso

- No se leyó `.env`, no se usó `%TEMP%`, no se hicieron llamadas LLM, no se configuró remoto ni se hizo commit/push.
- La evidencia debe permanecer en P4=0; rutas de ejecución se normalizan a `<PROJECT_ROOT>` o rutas relativas.
- Estado de fase: **T03 no está PASSED**. Esperar resolución CTO/Lino sobre cómo autorizar/obtener el validador YAML/Actions; después completar CA-06 y retomar revisiones independientes de Tester y Auditor. No avanzar a T04 hasta satisfacer CA-05..CA-07 y cerrar T03.

---

## Addendum Developer — remediación y verificaciones finales disponibles (2026-11-21)

**Estado de implementación:** `DONE_WITH_CONCERNS` — este addendum supersede el NEEDS_CONTEXT anterior, que se registró antes de encontrar herramientas ya disponibles. T03 aún no está cerrado: requiere re-dictámenes independientes de Tester y Auditor.

### Resolución de herramientas sin ampliar G-8

- CA-06 se verificó con `js-yaml@4.3.2`, ya presente como dependencia transitiva de frontend. Parseo YAML: OK; comprobados jobs `quality-sqlite`, `postgres-pgvector-service` e imagen `pgvector/pgvector:pg16`. No se instaló actionlint ni otro validador.
- CA-07 Python se revisó con `uv audit --project backend --locked`, integrado en el uv ya instalado; no se instaló `pip-audit`. Tras remediar pytest, `uv audit` reportó cero vulnerabilidades conocidas y cero estados adversos. `pnpm audit --json` reportó 0 vulnerabilidades (0 high/critical).

### Cambios de remediación

- Actualizado pytest desde `8.4.2` a `9.2.0`, con rango `pytest>=9.0.3,<10.0`; regenerado `backend/uv.lock`. El advisory previo estaba corregido desde `9.0.3` y sus dos identificadores referían a un único CVE.
- Añadido `.tmp/` al `.gitignore` y `.tmp` a las rutas prohibidas del índice. Los directorios `.tmp` siguen excluidos del escaneo de contenido; ya no pueden llegar al índice Git, que es el límite de seguridad definido para esos caches.
- Ampliada la detección de raíces POSIX host estándar, preservando los falsos positivos de rutas API y URL, y cambiando el límite inicial para no tratar `../../etc` como absoluto.
- Añadidas excepciones **exactas por archivo/snippet** para ejemplos sintéticos upstream de rutas API, redirecciones, shebangs y shell error redirection to the null device; sin exclusiones de directorios o archivos completos. El patrón POSIX se construye con `chr(47)` para que el scanner no se detecte a sí mismo.
- Corregidos los 5 Ruff E501 del primer dictamen y un E501 adicional en la nueva prueba de regresión.
- Normalizadas a `<PROJECT_ROOT>` las rutas reales que aparecieron en evidencia de ejecución; las rutas sintéticas de prueba permanecen documentadas y exceptuadas por coincidencia exacta.

### Ciclos TDD y salidas

- Se preserva `evidence/F00-T03-remediation-red.txt` (3 fallos / 7 controles pasados) y `...remediation-green.txt` (10/10) para las correcciones de `.tmp`, detección POSIX y gitignore.
- Se preserva `...remediation-round2-red.txt` (2 fallos / 10 pasados) para los casos de ejemplos sintéticos y ruta relativa `../../etc`; `...remediation-round2-green.txt` registra 12/12.
- Suite final `tests/unit`: 15 pasadas, 0 fallos. Ruff y mypy: 0 errores. `check-hygiene.py`: 0 findings. Auditorías uv/pnpm: 0 vulnerabilidades conocidas. YAML parse y estructura requerida: OK.
- La salida RED de la **primera implementación original de T03** no fue conservada en archivo. Las pruebas RED/GREEN anteriores documentan los ciclos de remediación, pero no reconstruyen esa cronología histórica; esta limitación sigue abierta para el dictamen del Tester.

### Evidencia y límites

- Evidencias finales nuevas: `evidence/F00-T03-remediation-final-*`, más los dos pares RED/GREEN anteriores.
- No hubo instalaciones adicionales de herramientas, Docker, llamadas LLM, remoto, commit/push, lectura de `.env` ni uso de `%TEMP%`.
- Las salidas registradas se normalizaron; `check-hygiene` final dio cero hallazgos antes de crear este addendum. Debe repetirse después de este reporte antes de cerrar T03.

### Verificación posterior al reporte

- Tras el addendum y la excepción exacta para el ejemplo sintético shell error redirection to the null device documentado aquí, se reejecutó `check-hygiene.py`: `0 findings`, P4=0. Evidencia: `evidence/F00-T03-remediation-final-hygiene-post-report.txt`.

## Addendum Developer — cierre de hallazgos P4 (2026-11-21)

**Estado:** corrección implementada; reauditoría independiente aún requerida.

- El detector POSIX ya no enumera nombres de raíz. La prueba `test_detects_posix_absolute_path_under_custom_mount_root` arma por piezas una ruta bajo una raíz sintética personalizada. RED contra el detector anterior: `evidence/F00-T03-custom-root-red.txt`; GREEN: 13 pruebas enfocadas, `evidence/F00-T03-custom-root-green.txt`.
- Se preservan URLs, rutas API y rutas relativas `../../etc`. Los snippets allowlisted son exactos, por archivo, y corresponden a ejemplos upstream confirmados. Quité todas las entradas de allowlist de reportes/evidencias propios; `F00-T03-remediation-red.txt` contiene `<SYNTHETIC_POSIX_PATH>` y el informe no incluye la forma literal de la redirección al dispositivo nulo.
- Se conservan `.tmp/` ignorado y prohibido en el índice y pytest 9.2.0. Verificación de esta corrección: `tests/unit` 16 pasadas; Ruff 0; mypy 0; `check-hygiene.py` 0 hallazgos; `uv audit --locked` sin vulnerabilidades conocidas; `pnpm audit` sin advisories en evidencia final.
- Los dos logs nuevos de pytest tienen sus raíces host normalizadas a `<PROJECT_ROOT>`. No usé Docker, servicios externos, instalaciones, `.env`, `%TEMP%`, remoto ni commit.

**Archivos cambiados:** `tools/scripts/check-hygiene.py`, `tests/unit/test_check_hygiene.py`, este informe y `reports/implementation/F00/evidence/` (logs RED/GREEN y auditoría frontend). No edité informes de Auditor/Tester, `STATE.md` ni `docs/sdd/tasks.md`.
