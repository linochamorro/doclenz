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

## 5. Benchmark medido en local (`F05-T03` / `CA-11`)

Mediciones reales, sin estimaciones ni extrapolaciones. Cada operación se repite N veces tras un warmup y se registran mediana y rango; el tiempo se toma con `time.perf_counter` y el pico de heap de Python con `tracemalloc` (no es RSS del proceso). Evidencia completa: `reports/implementation/F05/evidence/F05-T03-benchmark.txt` y `F05-T03-benchmark.json`.

**Entorno medido:** Windows 11 (`10.0.26300`), AMD Ryzen 5 3500U (4 núcleos físicos / 8 hilos lógicos), 10.153,8 MiB de RAM total, Python `3.12.13`, Node `v26.13.0`, pnpm `12.15.0`, uv `0.11.22`. Versiones: `rapidocr-onnxruntime 1.4.4`, `onnxruntime 1.32.0`, `fastembed 0.9.1`, `pymupdf 1.28.2`, `numpy 2.5.5`, `pillow 13.0.0`, `sqlalchemy 2.0.58`. Modelos: `PP-OCRv6_rec_small.onnx` (RapidOCR v3.10.0, SHA-256 `6f327246...`, detector y clasificador del wheel local) y `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (fuente ONNX `Qdrant/paraphrase-multilingual-MiniLM-L12-v2-onnx-Q`, 384 dimensiones). Sin Docker, sin GPU y sin llamadas a LLM externas.

| Operación | Entorno / corpus | N | Mediana | Rango |
|---|---|---:|---:|---:|
| OCR de PDF digital | 1 página, texto incrustado, ES | 7 | 4,7 ms | 4,6–5,1 ms |
| OCR de imagen PNG | 1200×360 px, ES con tilde y eñe | 7 | 1.195 ms | 1.127–1.217 ms |
| OCR de PDF escaneado | 1 página, solo imagen, ES | 5 | 1.209 ms | 1.187–1.318 ms |
| OCR de PDF escaneado | 3 páginas, solo imagen, ES | 3 | 3.542 ms | 3.518–3.584 ms |
| OCR de PDF escaneado | 100 páginas, solo imagen | 2 | 128–159 s | 128,179 s (Tester) y 158,6 s (Developer) |
| Búsqueda frase exacta | «Suiza Labs», modo léxico, 8 documentos / 12 chunks | 7 | 0,54 ms | 0,53–0,61 ms |
| Búsqueda filtros combinados | frase + perfil `invoice` + rango de fechas, modo híbrido | 7 | 8,9 ms | 8,9–9,0 ms |
| Búsqueda semántica pura | consulta ES, embeddings fastembed reales, sin rama léxica | 7 | 7,3 ms | 7,2–7,5 ms |
| Búsqueda con respaldo léxico | modo semántico con adaptador no disponible → cae a FTS5 | 7 | 0,53 ms | 0,51–0,60 ms |
| Importación por lote | carpeta mixta: 2 válidos ES/EN, 1 PDF falso, 1 extensión no soportada, 1 vacío, 1 anidado; `recursive=false` | 3 | 210 ms | 156–255 ms |
| Importación por lote | misma carpeta, `recursive=true` | 3 | 329 ms | 318–359 ms |
| *Evals* | corrida completa de 18 casos (OCR 4, extracción 7, recuperación 5, citas 2) | 3 | 4,81 s | 4,69–6,09 s |

**Picos de heap Python (`tracemalloc`):** imagen PNG 89,51 MiB; PDF escaneado de 3 páginas 103,51 MiB; filtros combinados 0,09 MiB; importación por lote 1,08 MiB en ambos modos; corrida de *Evals* 106,74 MiB. La primera inferencia OCR carga el modelo y tarda unos 3,06 s frente a 1,21 s de las siguientes; por eso las medias se toman con el motor ya inicializado.

**Resúmenes reales de importación:** con `recursive=false`, `total_found=5`, `imported=2`, `skipped=1` (`UNSUPPORTED_EXTENSION`), `failed=2` (`UNSUPPORTED_MEDIA_TYPE`, `INVALID_UPLOAD`). Con `recursive=true`, `total_found=6`, `imported=3`, `skipped=1`, `failed=2`. El caso de 100 páginas es una referencia medida en la batería E2E de `F05-T02` (registro `S22`), no un cálculo a partir del caso de 3 páginas. Límites: una sola máquina y un solo tamaño de corpus; no se extrapolan estas cifras a otros equipos, a PostgreSQL/`pgvector` ni a documentos de usuarios reales.
