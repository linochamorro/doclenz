# F05-T01 — Cierre del Architect

- **Fase:** `P-05a` / `F05-T01` · **Riesgo:** 3 · **Estado:** `PASSED` · **Fecha:** `2026-11-22`
- **Criterios:** `CA-05`, `CA-06`, `CA-07` `PASSED` · **Tester:** `reports/implementation/F05/F05-T01-tester.md`

## 1. Revisión y decisiones
- Dos subagentes con ámbitos disjuntos: **Developer** (`main.py`, contratos unificados, CI) y **Designer** (frontend real, `INFO-01`, a11y, `04-api-and-component-contract.md` §5). Sin colisiones: el único archivo frontend tocado por Developer fue `schema.ts`, regenerado.
- Montaje unificado en `main.py` mediante construcción diferida (`__getattr__`, PEP 562) para romper el ciclo de importación con los factories existentes, sin modificarlos. Decisión técnica táctica registrada; no altera contratos.
- Regeneración única de contratos con `export-contracts.py`: `--check` sin drift y guardia SHA-256 4/4. Hashes finales verificado por Tester contra el manifiesto.
- CI con 4 jobs (`check-hygiene`, `sqlite`, `pgvector/pgvector:pg16`, `frontend`), validado con PyYAML 6.0.4 ya instalado en lugar de `js-yaml` (no resoluble; **sin instalar nada**).

## 2. Verificación del Tester
`CA-05`: 20 rutas v1 en `app.openapi()`, guardia 4/4, 3 hashes coincidentes, 0 mocks en producto y descarga autenticada verificada **en vivo 9/9** (401 sin credencial, bytes idénticos, `Content-Disposition`). `CA-06`: **5 ≥ 4** pruebas de a11y, 5 diálogos con trap, sidebar inerte solo en móvil cerrado, YAML válido. `CA-07`: backend **367/3 skipped/0** en orden canónico e invertido, frontend **92/92**, ruff 0, mypy --strict 0 (74 archivos), tsc 0, eslint 0, build 0, uv audit 0 y pnpm audit 0. Teardown 0, higiene 0.

## 3. Commit
Commit local de T01 con reportes y evidencias, `check-hygiene = 0` previo, sin push. **Siguiente:** `F05-T02` — README en voz de Lino, Gate E2E Human-Like intenso (≥20 escenarios, sin muletas) y capturas reales Claro/Oscuro.
