IMP-T04 — Revisión documental del README.md (CA-11)
Fecha: 2026-11-23 · Rol: Designer · Alcance: README.md

1) TONO Y FRASES PROHIBIDAS
Búsqueda sobre README.md con delimitadores de palabra (\b) y sin distinguir
mayúsculas. Patrones evaluados y coincidencias reales:
  "pendiente de autorización de humano" ........... 0
  "autorización de humano" ........................ 0
  "Gate G-" / "Gate" ............................... 0
  "dictamen" ...................................... 0
  "BORRADOR" / "estado BORRADOR" .................. 0
  "sin G-10" ..................................... 0
  "P-05-IMP" / "P-05" ............................. 0
  "CA-" seguido de dígito ......................... 0
  palabras sueltas: Tester, Architect, Auditor .... 0
  "aprobado por", "G-11", "G-12" .................. 0
Resultado: 0 coincidencias en todos los patrones.
Voz: narración en primera persona, directa y profesional, en español; sin
vocabulario de gobierno interno. La mención al desarrollo asistido con IA es
natural y está en el segundo párrafo del resumen ("SDD y TDD, orquestando
varios agentes que revisan, implementan y verifican cada pieza").

2) ESTRUCTURA CANÓNICA (10 bloques, en orden)
  L1 portada <picture> (light/dark) ................. OK (confirmado en línea 1)
  badges (5) ....................................... OK
  resumen: título + 2 párrafos ..................... OK
  Funcionalidades (8 viñetas) ...................... OK
  Tecnología y estructura + tabla de rutas ......... OK
  Inicio local sin Docker + comandos exactos ....... OK
  Comandos del proyecto (tabla, 12 filas) .......... OK
  Imágenes (2 <details>: claro/oscuro) ............. OK
  Hardware + tabla de benchmark .................... OK
  Documentación/ADRs + Licencia MIT ................ OK
Nota de método: los "#" de los comentarios del bloque ```bash no son
encabezados Markdown; el recuento de encabezados se hizo excluyendo el bloque.

3) ENLACES A docs/images/ — CONTRATO DE NOMBRES
Referencias totales: 18 (2 de portada + 16 de galería).
Nombres únicos: 16/16. Coincidencia exacta con el contrato: 16/16.
Faltantes: 0. Sobrentes: 0. Duplicados no previstos: 0.
  imp-01-login-{light,dark}.png
  imp-02-home-summary-{light,dark}.png
  imp-03-library-receipts-{light,dark}.png
  imp-04-import-folder-{light,dark}.png
  imp-05-viewer-receipt-items-{light,dark}.png
  imp-06-search-citations-{light,dark}.png
  imp-07-evals-{light,dark}.png
  imp-08-settings-team-{light,dark}.png
Capturas obsoletas (01-home, 02-library, 03-import-folder, 04-viewer-citations,
05-search, 06-evals, 07-settings) y cualquier enlace a Perfiles: 0 referencias.
Los 16 archivos físicos los genera el Developer en paralelo en docs/images/;
aquí se valida el contrato de nombres y sufijos, no su presencia en disco.

4) ENLACES A DOCUMENTACIÓN (relativos, existen en el repositorio)
  docs/architecture/00-overview.md ........................ OK
  docs/architecture/04-api-and-component-contract.md ...... OK
  docs/decisions/index.md ................................. OK
  docs/decisions/ADR-002-local-ocr-and-hybrid-search.md ... OK
  docs/runbooks/development-workflow.md ................... OK
  docs/sdd/spec.md ........................................ OK

5) COMANDOS Y FIDELIDAD AL CÓDIGO
19/19 comprobaciones contra fuentes reales:
  cp .env.example .env ............................ .env.example
  DOCLENZ_DB_URL=sqlite:///data/doclenz.db ......... .env.example:4 / config.py:19
  uv sync (backend/) ............................... runbook §4 / backend/pyproject.toml
  pnpm install (frontend/) ......................... frontend/package.json
  uv run python -m app.modules.auth.bootstrap ...... bootstrap.py::main + spec.md:63
  uv run uvicorn app.main:app --host 127.0.0.1 --port 8000  runbook §4 / E2E runtime.py
  pnpm dev --host 127.0.0.1 --port 5173 ........... package.json scripts.dev / E2E runtime.py
  uv run mypy --strict ............................. backend/pyproject.toml [tool.mypy]
  uv run ruff check . .............................. backend/pyproject.toml [tool.ruff]
  uv run pytest .................................... backend/pyproject.toml [tool.pytest]
  pytest ../tests/unit ../tests/integration ../tests/evals -q  runbook §6.2
  pnpm run typecheck / lint / test / build ......... frontend/package.json scripts
  uv audit --project backend / pnpm audit .......... runbook §5.1 / §2
  export-contracts.py --check ...................... runbook §6.1
  check-hygiene.py ................................. runbook §4
Arranque documentado con bootstrap ejecutado desde backend/ y URL relativa
sqlite:///data/doclenz.db resuelta contra la raíz del proyecto
(app/adapters/db/sqlite_url.py), coherente con el fix registrado en spec.md:63.
Sin credenciales de demostración: el README indica que la contraseña la elige
quien arranca en el bootstrap (mínimo 12 caracteres) y que DOCLENZ_AUTH_SECRET
se rellena localmente (mínimo 32 caracteres).

6) CONTENIDO DE ESPECIALIZACIÓN
Flujo descrito con naturalidad: subida/importación de carpeta → clasificación
boleta/factura → extracción de emisor/RUC, cliente, subtotal, IGV, total e
ítems → corrección manual en el visor → búsqueda por RUC, razón social, serie
o producto con citas al visor. Formatos: solo PDF e imágenes; .txt/.md y
no-comprobantes rechazados con mensaje claro y sin guardarse. Perfiles fijos
retirados del texto; sin referencias a la vieja descripción multipropósito.
La tabla de hardware y las cifras de benchmark se conservan como mediciones
reales existentes (no se han inventado ni recalculado valores).

7) HIGIENE
uv run --project backend python tools/scripts/check-hygiene.py →
  "check-hygiene: 0 findings (P4=0, no secrets or prohibited indexed files)".
Sin rutas absolutas del host, sin %TEMP%, sin secretos en este registro.

LÍMITES
Esta revisión no emite veredicto de verificación: la comprobación independiente
compete a otro rol. La existencia física y la legibilidad de las 16 capturas,
así como la ejecución real de los comandos y del Gate E2E, se comprueban en su
propia evidencia tras la corrida del Developer y del Tester. Las cifras de
benchmark se reproducen del estado anterior sin nueva medición en esta tarea.
