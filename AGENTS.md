# DocLenz — Reglas locales del proyecto

Vigente: 2026-11-21 · Proyecto de portafolio (`T2` — Webapp fullstack). Idioma: español, tratamiento «tú».

## 1. Propósito y decisiones aprobadas (`G-1` — 2026-11-21)

**DocLenz** es una aplicación local multipropósito para un equipo pequeño (1 `admin` + hasta 3 `users`) que permite almacenar, organizar, leer mediante OCR local real, corregir campos estructurados, buscar con recuperación híbrida y consultar documentos de distintos rubros con citas verificables y panel de *Evals*:

- **Local primero y sin Docker (`ADR-001`):** persistencia dual *Ports & Adapters* — `SQLite + FTS5 + índice vectorial local` por defecto en local sin Docker ni GPU, y adaptador `PostgreSQL + pgvector` verificado automáticamente en GitHub Actions Linux CI.
- **Ingesta multimodal y OCR local (`ADR-002`):** `.pdf` (digital y escaneado), `.txt`, `.md` y amplia gama de imágenes hasta **50 MB** (validados por *magic bytes*), con `PyMuPDF` + `RapidOCR` (ONNX CPU, ES/EN) y embeddings locales `fastembed` (ONNX CPU, fallback solo-léxico), corriendo en Python **3.12** aislado con `uv` (`backend/`) y React + TypeScript + Vite + Tailwind (`frontend/`).
- **Perfiles extensibles y permisos claros:** 5 perfiles base editables + creación ilimitada por `admin`; campos siempre corregibles; validaciones específicas solo en su perfil; documentos compartidos donde `user` solo puede eliminar los documentos que él mismo subió.
- **Búsqueda híbrida con citas y *Evals*:** filtros por perfil, fecha exacta, rango y frases exactas mostrando todas las coincidencias pertinentes con citas `[documento, página, fragmento]` y suite de *Evals* (OCR, extracción, recuperación y grounding de citas).
- **LLM opcional y privacidad (`ADR-003`):** adaptadores `Gemini`, `OpenAI` y `DeepSeek` detrás de `LlmProviderPort`, desactivados por defecto (`LLM_ENABLED=false`), enviando solo fragmentos recuperados con consentimiento explícito y toggle inmediato a modo local (`G-5`).
- **UX sobria y configurable:** interfaz profesional **sin gradientes**, temas Claro/Oscuro, idiomas `ES`/`EN`, ruta de almacenamiento y cuota configurables (mín. 512 MB, reserva obligatoria 2 GB libres en disco, alerta 85 %, bloqueo 100 %).

## 2. Lectura obligatoria al iniciar sesión

Todo agente o harness que trabaje en este proyecto debe leer al inicio:
1. Este archivo (`AGENTS.md`) y [STATE.md](STATE.md) (único estado operativo visible en la raíz).
2. Su contrato de rol en `.agents/roles/{architect,developer,designer,tester,auditor}.md`.
3. La documentación consolidada: [docs/sdd/constitution.md](docs/sdd/constitution.md), [docs/sdd/spec.md](docs/sdd/spec.md), [docs/sdd/plan.md](docs/sdd/plan.md), [docs/sdd/tasks.md](docs/sdd/tasks.md), [docs/architecture/00-overview.md](docs/architecture/00-overview.md) y el paquete vigente `docs/sdd/packages/P-xx.md`.

## 3. Equipo local y skills instaladas

- **Roles (`.agents/roles/`):** `architect.md`, `developer.md`, `designer.md`, `tester.md`, `auditor.md`.
- **Skills (`.agents/skills/`):** `security-audit`, `browser-qa`, `ui-ux-pro-max`, `impeccable`, `root-cause-diagnosis`, `performance-review`.
- **Gobierno:** Lino aprueba requisitos, `G-1`..`G-12`, diseño visual y fases; Atenea/CTO coordina arquitectura, paquetes `P-xx` y multi-harness; Architect coordina autónomamente su fase autorizada; Tester y Auditor mantienen independencia total.

## 4. Estructura canónica completa y separación de activos

- **Código definitivo:** exclusivamente `backend/` (Python FastAPI) y `frontend/` (React/TS).
- **Pruebas permanentes:** `tests/` (`unit/`, `integration/`, `evals/`, `frontend/`, `e2e/`).
- **Utilidades mantenidas:** `tools/scripts/` (incluyendo `check-hygiene.py` desde Fase 0).
- **Documentación canónica:** `docs/{sdd,architecture,decisions,runbooks,images}/`.
- **Reportes permanentes (4 categorías cerradas, append-only):**
  - `reports/intake/`
  - `reports/implementation/<phase-id>/<phase-id>-<task-id>-{task,developer,designer,tester,architect}.md` + `evidence/`
  - `reports/audits/<phase-id>/<phase-id>-<task-id>-auditor.md`
  - `reports/verification/<phase-id>-architect.md`
- **Material efímero:** exclusivamente `temporary/` (eliminado físicamente bajo `G-11` en `F05`). **Prohibido escribir scratch o evidencias en `%TEMP%`.**

## 5. Reglas operativas vigentes (`2026-11-20`)

- **SDD + TDD por defecto:** solo Lino autoriza excepciones (`G-9`).
- **Higiene P4 = 0 (`G-6b` abierto):** nunca escribir rutas absolutas del host (`\` o `/`), `/@fs/` ni secretos reales en código, docs, reportes o evidencias. Usar `<PROJECT_ROOT>` o rutas relativas.
- **Supervisión activa, anti-bucle inteligente y «sin reportes, no hay commit»:** Architect recupera subagentes caídos/bloqueados conservando evidencia, aplica permisos tácticos implícitos de higiene/tooling sin frenar al CTO, usa límite de 3 loops sobre un mismo defecto sin progreso real y prohíbe commits sin reportes completos y `check:hygiene = 0`.
- **Calidad real:** Gate E2E Human-Like sin muletas en `F05`, barrido `continue-on-failure` entre etapas independientes, prohibición de aserciones de ausencia como `PASSED`, dictamen de Auditor obligatorio sobre `CRITICAL`/`HIGH` de dependencias y prohibición de `RIESGO ACEPTADO` sin ID `G-10`.

## 6. Estado de gates

| Gate | Estado (`2026-11-21`) | Notas |
|---|---|---|
| **G-1 Alcance y SDD** | `APROBADO POR LINO` | SDD, arquitectura y `ADR-001`..`ADR-003` aprobados el `2026-11-21` |
| **G-2 Apertura de fases** | `FASE 3 (P-03) AUTORIZADA EN OPENCODE` | `F00`, `F01`, `F02` y `F04` cerradas conformes; `F03` despachada en `OpenCode` (incluye commits ordenados de `F02`+`F04`). Nuevo requisito `RF-02b` (ingesta por lote desde carpeta) programado en `F05-T00` |
| **G-3 `.env` y secretos** | `AUTORIZADO LOCAL` | Solo `.env.example` versionable; `.env` local con defaults locales sin claves externas |
| **G-4 Base de datos** | `AUTORIZADO LOCAL` | SQLite local (`data/`, ignorado por Git) + migraciones Alembic + `seed` idempotente; adaptador Postgres/`pgvector` en CI |
| **G-5 Servicios externos / APIs LLM** | `PENDIENTE / NO AUTORIZADO` | Adaptadores opcionales detrás de `LlmProviderPort`; en `F03` se prueban contratos con `httpx.MockTransport` sin llamadas pagas reales |
| **G-6 Git / GitHub** | `AUTORIZADO LOCAL (SIN PUSH)` | Reanudado: consolidar commits locales de `F02` y `F04` en `main` al inicio de `F03` + commits locales de `F03` tras «sin reportes, no hay commit» y `check-hygiene = 0` |
| **G-6b Archivos de agentes/IA en GitHub** | `ABIERTO (preconfirmado por Lino)` | Publicar archivos de agentes/SDD/reportes con `P4 = 0` y mención a asistencia IA |
| **G-7 Docker / herramientas pesadas** | `NO AUTORIZADO` | Descartado por diseño local (`ADR-001`); no instalar ni usar Docker |
| **G-8 Instalación de dependencias** | `AUTORIZADO PARA F03 (fastembed)` | Autorizado `fastembed` (ONNX CPU) + modelo multilingüe ligero en `data/models/embeddings/` (ignorado por Git), auditado con `uv audit` |
| **G-9..G-12** | `PENDIENTES` | Excepciones, aceptación de riesgo, borrado `temporary/` y publicación remota |
