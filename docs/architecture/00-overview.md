# DocLenz — Visión general de arquitectura (`00-overview`)

**Estado:** `APROBADO POR LINO (G-1 — 2026-11-21)`  
**Estructura elegida (`PROJECT_STRUCTURE.md §2.2`):** Canónica completa con código separado en `backend/` + `frontend/`.

## 1. Mapa efectivo del árbol de proyecto

```text
<PROJECT_ROOT>/
  AGENTS.md                     # Reglas locales y contratos de operación
  STATE.md                      # Único estado operativo visible y neutral al harness
  README.md                     # Presentación oficial de portafolio (se genera en fases de implementación/cierre)
  .env.example                  # Plantilla versionable de entorno (nunca secretos reales)
  .agents/
    roles/                      # 5 roles: architect, developer, designer, tester, auditor
    skills/                     # Skills seleccionadas del catálogo Bluemind
  .github/
    workflows/                  # CI: lint, typecheck, hygiene, SQLite tests + PostgreSQL/pgvector tests
  backend/                      # Código definitivo Python + FastAPI (entorno uv Python 3.12)
    app/
      domain/                   # Entidades, validadores por perfil, RBAC, cuotas, RRF puro
      ports/                    # Interfaces/Protocols: Repo, Search, OCR, Embeddings, Storage, LLM
      adapters/                 # SQLite+FTS5+vec, Postgres+pgvector, RapidOCR, PyMuPDF, fastembed, FS, LLM
      modules/                  # Casos de uso y routers API v1: auth, documents, profiles, search, evals, settings
      core/                     # Config, seguridad, logging estructurado, manejo de errores
    alembic/                    # Migraciones de esquema compatibles SQLite y PostgreSQL
  frontend/                     # Código definitivo React + TypeScript + Vite + Tailwind
    src/
      app/                      # Router, providers (Auth, Theme, I18n)
      features/                 # auth, documents, profiles, search, evals, settings
      shared/                   # Componentes UI sobrios sin gradientes, cliente API tipado, i18n ES/EN
  tests/                        # Pruebas permanentes (nunca en temporary/)
    unit/                       # Dominio puro, reglas, RBAC, RRF, parsers
    integration/                # API FastAPI + SQLite + tests parametrizados para PostgreSQL/pgvector
    evals/                      # Corpus sintético multipropósito y harness de métricas
    frontend/                   # Pruebas de componentes y lógica UI
    e2e/                        # Escenarios E2E Human-Like sin muletas
  tools/
    scripts/                    # check-hygiene.py, utilidades de contrato/openapi, seed/benchmark
  docs/
    sdd/                        # constitution, spec, plan, tasks y packages/P-xx.md
    architecture/               # 00-overview .. 04-api-and-component-contract
    decisions/                  # index.md + ADR-001..ADR-003
    runbooks/                   # documentation, development, portfolio-publication
    images/                     # Capturas reales Claro/Oscuro generadas en F05
  reports/                      # 4 categorías cerradas permanentes (intake, implementation, audits, verification)
  temporary/                    # Exclusivamente efímero; se borra físicamente bajo G-11 en F05
```

## 2. Arquitectura lógica (Ports & Adapters)

```text
[React/TS Frontend (ES/EN, Claro/Oscuro)]
                 |  HTTP REST /api/v1 (JSON + multipart <= 50 MB)
                 v
[FastAPI Modules: auth | documents | profiles | search | evals | settings]
                 |
                 v
[Domain Core: RBAC | Profile Rules | Quota Policy | RRF Fusion | Evals Metrics]
        |             |              |               |              |
        v             v              v               v              v
  [StoragePort]  [OcrPort]   [EmbeddingPort]   [Repo/SearchPort] [LlmProviderPort]
        |             |              |               |              |
   Local FS      RapidOCR +     fastembed     SQLite+FTS5+vec    disabled (default)
 (quota safe)     PyMuPDF      (ONNX CPU)    (local default)     Gemini / OpenAI
                                             Postgres+pgvector   / DeepSeek (G-5)
                                             (server / CI)
```

## 3. Matriz de equipos y operación soportada

| Perfil | CPU | RAM | Almacenamiento libre | GPU / Docker |
|---|---|---|---|---|
| **Mínimo soportado** | 2 núcleos x64 | 4 GB | 2 GB (más cuota configurada) | Ninguno requerido |
| **Recomendado** | 4+ núcleos x64 | 8–16 GB | 10+ GB SSD | Ninguno requerido |
| **Equipo de desarrollo/prueba** | Ryzen 5 3500U (4C/8T) | 9.9 GB | > 800 GB en volumen de datos | Sin CUDA, sin Docker (`G-7` cerrado) |

## 4. Integración global de la API v1 (`F05-T01`)

- `backend/app/main.py` expone una sola app real con **toda** la API v1: `health`, `auth`, `users`, `documents` + `import-folder` (`RF-02b`), `profiles`, `settings`, `search`, `query` y `evals`. La composición reutiliza `create_f02_app()` y `create_f03_app()` sin duplicar la lógica de los routers.
- La app se construye bajo demanda mediante `__getattr__` (PEP 562) y se cachea en el módulo. Esto rompe el ciclo de importación entre `app.main` y los factories (que importan `create_app`), y garantiza una única instancia para Uvicorn, la exportación de contratos y las pruebas.
- Los artefactos `docs/architecture/openapi-v1.json`, `frontend/src/shared/api/schema.ts` y `docs/architecture/contracts-manifest.json` se generan **exclusivamente** con `tools/scripts/export-contracts.py`; nunca se editan a mano. Su integridad se comprueba con `export-contracts.py --check` y `test_contract_guard.py` (hashes SHA-256 del manifiesto).
- `.github/workflows/ci.yml` ejecuta cuatro jobs independientes: `check-hygiene`, `sqlite`, `pgvector` (servicio `pgvector/pgvector:pg16`) y `frontend`.
