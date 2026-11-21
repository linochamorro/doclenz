# F00-T03 — Contrato de tarea

**Estado:** `IN_PROGRESS`  
**Fecha:** `2026-11-21`  
**Propietario:** `Developer`  
**Riesgo:** `2`  
**Criterios:** `CA-05`, `CA-06`, `CA-07` del paquete P-00.

## Alcance

1. Implementar `tools/scripts/check-hygiene.py` bajo TDD permanente en `tests/unit/test_check_hygiene.py`, con al menos cinco pruebas independientes para detectar rutas absolutas de host (Windows y POSIX), `/@fs/`, patrones de secretos y archivos prohibidos en Git; distinguir solo los ejemplos sintéticos documentados bajo `.agents/skills/ui-ux-pro-max/data/`.
2. La ejecución contra el repositorio real debe salir `0`; fixtures deben vivir dentro del proyecto (ejecutar pytest con `--basetemp` local), nunca `%TEMP%`.
3. Crear `.github/workflows/ci.yml` con higiene, Ruff/mypy, typecheck/lint/build, pruebas SQLite y job de PostgreSQL + servicio `pgvector/pgvector:pg16`. No ejecutar Docker localmente ni el workflow remoto.
4. Validar sintaxis YAML y GitHub Actions con validador disponible/autorizado, guardar salida normalizada.
5. Mantener P4=0 en todos los nuevos artefactos; `.env` nunca se lee ni se divulga.

## Seguridad y dependencias

- Declarar límites de cobertura de cada escaneo. `pnpm audit` usa la metadata de dependencias; para `pip-audit` usarlo solo si está disponible o cabe dentro de la autorización G-8 sin instalar herramientas fuera del proyecto. No ampliar dependencias de producto para auditoría. Cualquier HIGH/CRITICAL requiere dictamen contextual de Auditor, nunca “informativo”.
- CI solo configura servicios remotos de GitHub Actions; queda prohibido ejecutar Docker local.
- No realizar commits/push mientras los reportes de tarea/fase estén incompletos o higiene no esté en 0.

## Secuencia

Developer debe capturar RED/GREEN/REFACTOR y reportar resultados en `F00-T03-developer.md` con evidencias. Después Architect enviará la entrega a Auditor (dictamen requerido `F00-T03-auditor.md`) y Tester independiente (CA-05/CA-06); no cerrar ni avanzar sin ambos.

---

## Addendum Architect — herramientas ya disponibles (2026-11-21)

- `js-yaml@4.3.2` ya forma parte de `frontend/node_modules/.pnpm`; se usó sin instalación adicional para parsear `.github/workflows/ci.yml` y comprobar jobs `quality-sqlite`/`postgres-pgvector-service` y el servicio `pgvector/pgvector:pg16`. Evidencia: `evidence/F00-T03-workflow-yaml-parser.txt`.
- `uv` ya expone `uv audit`; se ejecutó `uv audit --project backend --locked --output-format text` sin instalar herramienta adicional. Reportó dos IDs duplicados para la vulnerabilidad de `pytest 8.4.2`, con versión de corrección `9.0.3`; el advisory describe un único CVE, pendiente de clasificación/remediación por Auditor. Evidencia: `evidence/F00-T03-python-audit.txt`.
- `pnpm audit` reportó 0 advisories. Auditor debe revisar ambos ecosistemas y la política de dependencia.
- T03 vuelve a `IN_PROGRESS`; CA-06 puede revisarse con el parser existente. CA-07 sigue pendiente hasta dictamen contextual de Auditor y cobertura Python completa.

## Addendum Architect — cierre T03

**Estado final:** `PASSED` (CA-05 y CA-06 Tester; CA-07 Auditor `READY`) el 2026-11-21. Los hallazgos de pytest/P4 fueron corregidos y revalidados. Ver `F00-T03-architect.md`; el registro inicial y dictámenes intermedios se conservan como historial.
