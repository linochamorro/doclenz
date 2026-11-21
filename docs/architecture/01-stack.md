# DocLenz — Stack técnico, runtimes y dependencias (`01-stack`)

**Estado:** `APROBADO POR LINO (G-1 — 2026-11-21)`

## 1. Backend (`backend/`)

| Capa | Tecnología | Justificación |
|---|---|---|
| **Lenguaje y entorno** | Python **3.12** gestionado por `uv` (`.venv` local aislado) | Wheels estables para ONNX/OCR/embeddings en Windows sin alterar el Python global del equipo |
| **Framework API** | FastAPI + Pydantic v2 + Uvicorn | Tipado estricto, OpenAPI automático para congelar contratos y alto rendimiento async/sync |
| **ORM y migraciones** | SQLAlchemy 2.0 + Alembic | Modelo unificado compatible con SQLite local y PostgreSQL + `pgvector` en servidor/CI |
| **BD local por defecto** | SQLite 3 + `FTS5` + búsqueda vectorial local (`sqlite-vec` o índice coseno NumPy persistido) | Cero Docker, cero demonios, consumo mínimo de RAM y portabilidad inmediata (`ADR-001`) |
| **BD servidor / CI** | PostgreSQL 16 + `pgvector` (`psycopg` v3 + `pgvector`) | Adaptador oficial validado automáticamente en GitHub Actions Linux |
| **OCR y extracción** | `rapidocr-onnxruntime` + `PyMuPDF` (`fitz`) + `Pillow` (+ `pillow-heif` condicional) | OCR local rápido en CPU para ES/EN sin requerir Tesseract del sistema (`ADR-002`) |
| **Embeddings locales** | `fastembed` (ONNX CPU, modelo multilingüe ligero) | Búsqueda semántica 100 % offline sin PyTorch pesado ni GPU (`ADR-002`) |
| **Seguridad** | `pwdlib[argon2]` (o `bcrypt`), `PyJWT`, detección por *magic bytes* | Hashing moderno, sesiones seguras y validación de binarios hasta 50 MB |
| **Clientes LLM opcionales** | `httpx` contra APIs oficiales (Gemini, OpenAI, DeepSeek) | Cero SDKs pesados obligatorios, timeouts y aislamiento tras `LlmProviderPort` (`ADR-003`) |
| **Calidad backend** | `pytest`, `pytest-cov`, `ruff`, `mypy` (o `pyright`) | TDD, linting y typecheck estrictos desde Fase 0 |

## 2. Frontend (`frontend/`)

| Capa | Tecnología | Justificación |
|---|---|---|
| **Runtime / gestor** | Node LTS/26 + `pnpm` | Instalaciones rápidas y deterministas con lockfile |
| **UI Framework** | React 19 + TypeScript + Vite | Ecosistema estándar de portafolio, HMR rápido y tipado fuerte |
| **Estilos** | Tailwind CSS + tokens semánticos CSS (Claro/Oscuro, **sin gradientes**) | Diseño profesional sobrio y consistente en ambos temas |
| **Estado y datos** | TanStack Query + tipos generados desde OpenAPI (`F01`) | Caché coherente y sincronía garantizada con el contrato backend |
| **i18n** | `i18next` / diccionarios tipados `es` y `en` | Cambio instantáneo de idioma persistido por usuario |
| **Calidad frontend** | `vitest`, Testing Library, `eslint`, `tsc --noEmit`, Playwright CLI (E2E) | Pruebas de componentes y Gate E2E Human-Like sin muletas |

## 3. Dependencias sujetas a `Gate G-8`

Ninguna dependencia está instalada todavía. Su instalación se ejecutará únicamente tras la aprobación de `G-1`, `G-2` (Fase 0) y `G-8`, manteniendo auditoría de vulnerabilidades (`pip-audit` / `pnpm audit`) sin hallazgos `CRITICAL`/`HIGH` sin dictamen de Auditor.
