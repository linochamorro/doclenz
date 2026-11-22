F05-T02 — Revisión documental del README.md (CA-08)
Fecha: 2026-11-22 · Rol: Designer · Alcance: README.md

1) TONO Y FRASES PROHIBIDAS
Búsqueda exacta por palabras completas y frases sobre README.md (sin distinción de
mayúsculas), patrones evaluados:
  - "pendiente de autorización" / "autorización de humano"
  - "Gate G-" (cualquier Gate G-xx)
  - "dictamen de"
  - "estado BORRADOR" / "BORRADOR"
  - "sin G-10"
  - "P-05a"
  - "CA-" seguido de dígito
  - palabras sueltas: Tester, Architect, Auditor, aprobado por
Resultado: 0 coincidencias.
Nota de método: una búsqueda inicial sin delimitadores de palabra devolvió 6 falsos
positivos por substrings legítimos ("archiTECTure" y "AUDITo-ría"). Se repitió con
delimitadores \b y el resultado fue 0 coincidencias reales.
Mención al desarrollo asistido con IA: presente de forma natural en el resumen
("SDD y TDD, orquestando varios agentes que revisan, implementan y verifican cada
pieza"). Sin vocabulario de gobierno interno.

2) ENLACES A docs/images/
Referencias encontradas en README.md: 16 (portada light/dark + 14 en la galería).
Nombres únicos: 14. Coincidencia exacta con la lista prevista: 14/14.
  light: 01-home, 02-library, 03-import-folder, 04-viewer-citations, 05-search,
         06-evals, 07-settings
  dark:  01-home, 02-library, 03-import-folder, 04-viewer-citations, 05-search,
         06-evals, 07-settings
Faltantes: 0. Sobrentes: 0.
Los 14 archivos aún no están en disco: los genera el Developer durante la corrida
E2E (CA-10). Se verifica que los nombres y sufijos sean los exactos y estables.

3) ENLACES A DOCUMENTACIÓN (todos relativos, existen en el repositorio)
  docs/architecture/00-overview.md ........................ OK
  docs/architecture/04-api-and-component-contract.md ...... OK
  docs/decisions/index.md ................................. OK
  docs/runbooks/development-workflow.md ................... OK
  docs/sdd/spec.md ........................................ OK

4) COMANDOS Y FIDELIDAD AL CÓDIGO
Comandos presentes en README.md y cotejados con las fuentes reales:
  cp .env.example .env .................................... .env.example presente
  uv sync (en backend/) ................................... runbook §4
  uv run python -m app.modules.auth.bootstrap ............. bootstrap.py (main)
  uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 . paquete P-05a / runbook §4
  pnpm dev --host 127.0.0.1 --port 5173 ................... paquete P-05a / E2E
  uv run mypy --strict .................................... backend/pyproject.toml
  uv run ruff check . ..................................... backend/pyproject.toml
  uv run pytest ........................................... backend/pyproject.toml
  pnpm run typecheck / lint / test / build ................ frontend/package.json scripts
  uv audit --project backend .............................. runbook §5.1
  pnpm audit .............................................. runbook §2 / CI
  export-contracts.py --check ............................. tools/scripts/export-contracts.py
  python tools/scripts/check-hygiene.py ................... tools/scripts/check-hygiene.py
Resultado: 13/13 comprobaciones OK. Sin credenciales de demostración: el README
explica que la contraseña la elige quien arranca (mínimo 12 caracteres) y que
DOCLENZ_AUTH_SECRET se rellena localmente (mínimo 32 bytes, según dependencies.py).

5) ESTRUCTURA Y TABLA DE HARDWARE
Tabla de estructura cotejada con el árbol real: backend/, frontend/, tests/,
tools/scripts/, docs/ y data/ (ignorado por Git, coherente con check-hygiene.py).
Hardware: mínimo 2 núcleos / 4 GB / 2 GB libres; recomendado 4+ núcleos /
8–16 GB / 10 GB SSD. Valores tomados de la spec y 00-overview.md, sin medidas
inventadas; el README no afirma benchmarks ejecutados.

6) HIGIENE
python tools/scripts/check-hygiene.py → "check-hygiene: 0 findings (P4=0, no secrets
or prohibited indexed files)".
Sin rutas absolutas del host, sin %TEMP%, sin secretos en este registro.

LÍMITES
Esta revisión no clasifica el resultado: la verificación independiente compete
a otro rol. La existencia física de las 14 capturas y su legibilidad se
comprueban en CA-10, después de la corrida E2E del Developer.
