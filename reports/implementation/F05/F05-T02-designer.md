# F05-T02 — README.md (CA-08) · Reporte del Designer

- **Fase:** `P-05a` · **Tarea:** `F05-T02` · **Rol:** Designer · **Fecha:** `2026-11-22`
- **Estado:** Entregable completado; revisión documental registrada. Sin clasificación de resultado: la verificación independiente compete a otro rol.

## 1. Entregable

`README.md`, creado en español con tono natural, directo y profesional en voz de Lino. Sigue el orden canónico de la plantilla global `readme-github.md` y los requisitos de `CA-08`:

1. Portada en línea 1 con `docs/images/01-home-light.png` y alternancia por `prefers-color-scheme` a `01-home-dark.png` mediante `<picture>`.
2. Cinco badges: MIT, Python 3.12, React + TypeScript, sin Docker y pruebas.
3. Título y resumen: qué es DocLenz y para quién (equipo pequeño, local, sin Docker ni GPU), con nota de alcance de portafolio y mención natural del desarrollo asistido con IA (SDD + TDD y agentes que revisan, implementan y verifican).
4. **Funcionalidades:** OCR local real, perfiles y campos corregibles, búsqueda híbrida con citas, consulta local con LLM opcional, *Evals*, RBAC, ES/EN y Claro/Oscuro, e importación por carpeta.
5. **Tecnología y estructura:** tabla fiel al árbol real (`backend/`, `frontend/`, `tests/`, `tools/scripts/`, `docs/`, `data/` ignorado).
6. **Inicio local sin Docker:** copiar `.env.example` a `.env` (con nota PowerShell), rellenar `DOCLENZ_AUTH_SECRET`, `uv sync` en `backend/`, bootstrap interactivo del primer administrador y arranque con los comandos literales del harness E2E (`uv run uvicorn app.main:app --host 127.0.0.1 --port 8000` y `pnpm dev --host 127.0.0.1 --port 5173`). Explica cómo crear los usuarios desde la UI y que no hay credenciales demo: la contraseña la elige quien arranca.
7. **Comandos del proyecto:** tabla con typecheck, lint, test, build, auditorías de dependencias, `export-contracts.py --check` y `check-hygiene.py`, más la referencia al CI cuádruple.
8. **Imágenes:** dos bloques `<details>` agrupados por tema claro y oscuro con los 14 enlaces exactos (`01-home`, `02-library`, `03-import-folder`, `04-viewer-citations`, `05-search`, `06-evals`, `07-settings` × `-light.png`/`-dark.png`).
9. **Hardware:** matriz mínima (2 núcleos / 4 GB / 2 GB libres) y recomendada (4+ núcleos / 8–16 GB / 10 GB SSD) según spec, sin medidas inventadas.
10. **Documentación** con cinco enlaces relativos y cierre con **Licencia MIT**.

## 2. Verificación

Registro completo en `reports/implementation/F05/evidence/F05-T02-readme-review.txt`.

- **Tono:** 0 coincidencias de las frases y del vocabulario prohibidos, con búsqueda por palabras completas y sin distinción de mayúsculas. Una pasada inicial sin delimitadores dio 6 falsos positivos por substrings (`architecture`, `Auditoría`); repetida con `\b`, dio 0 reales. Sin «Gate G-xx», «P-05a», «CA-xx», «Tester», «Architect», «Auditor» ni «autorización de humano».
- **Enlaces a imágenes:** 14/14 nombres únicos exactos, 0 faltantes y 0 sobrantes (16 referencias en total por repetirse la portada).
- **Enlaces de documentación:** 5/5 relativos y existentes en el repositorio.
- **Comandos:** 13/13 cotejados con `backend/pyproject.toml`, `frontend/package.json`, `.env.example`, `bootstrap.py` y `docs/runbooks/development-workflow.md`.
- **Higiene:** `tools/scripts/check-hygiene.py` → 0 findings. Sin rutas de host, `%TEMP%` ni secretos.

## 3. Límites y decisiones

- `docs/images/` no existe todavía: las capturas las genera el Developer durante la corrida E2E (`CA-10`). Se ha validado el contrato de nombres, no su presencia física ni legibilidad.
- No existe archivo `LICENSE` en el repositorio y no entra en el ámbito de escritura de este rol; la sección final enuncia la licencia MIT en prosa, sin enlace roto. Si se añade el archivo, el enlace puede incorporarse entonces.
- No se ha tocado `frontend/`, `backend/`, contratos, `STATE.md`, `tasks.md`, ni se ha usado Git o Docker. P4 = 0.
- Este reporte solo documenta la entrega y su revisión documental; no sustituye la verificación independiente.
