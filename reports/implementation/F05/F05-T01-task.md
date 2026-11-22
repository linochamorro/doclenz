# F05-T01 — Integración global backend + frontend y contratos unificados

- **Fase:** `P-05a` · **Depende de:** `F05-T00` · **Rol:** Developer + Designer + Tester · **Riesgo:** 3
- **Criterios:** `CA-05`, `CA-06`, `CA-07` · **Estado:** `PENDIENTE` · **Fecha:** `2026-11-22`

## 1. Objetivo
1. `backend/app/main.py` monta **toda** la API v1: `health`, `auth`, `users`, `documents` + `import-folder`, `profiles`, `settings`, `search`, `query`, `evals`. Usar los factories existentes (`create_f02_app`, `create_f03_app`) como base sin duplicar lógica.
2. Regeneración **única** de `docs/architecture/openapi-v1.json`, `frontend/src/shared/api/schema.ts` y `docs/architecture/contracts-manifest.json` vía `tools/scripts/export-contracts.py`; `export-contracts.py --check` y `test_contract_guard.py` (4/4) en verde, guardia SHA-256 intacta.
3. Cliente frontend conectado a la API real (sin mocks en producto). Verificar en vivo la descarga autenticada del documento original (`INFO-01`).
4. Accesibilidad diferida de F04: *focus trap* en diálogos `aria-modal` y sidebar móvil `inert`/no enfocable cuando está cerrada; **≥4 pruebas frontend, 0 fallos**.
5. `.github/workflows/ci.yml` actualizado y parseado (YAML válido, p. ej. con `js-yaml` ya presente) con jobs para `SQLite`, `pgvector/pgvector:pg16`, `frontend` y `check-hygiene.py`.

## 2. Verificación (CA-07)
Backend en **orden canónico e invertido** sin fallos (incluida la regresión de estado OCR de F02), suite frontend completa, `ruff`, `mypy --strict`, `tsc`, `eslint`, `pnpm build`, `uv audit`, `pnpm audit`, todos en 0. Desglose aritmético por criterio; P4 en stack traces; higiene 0 tras cada evidencia; teardown 0.

## 3. Límites
Sin Docker (G-7), LLM reales (G-5), push (G-12), borrado de `temporary/` (G-11), muletas E2E, `%TEMP%` ni rutas de host. Sin iniciar T02 ni T03. Reportes `F05-T01-*` y commit local solo tras reportes e higiene 0.
