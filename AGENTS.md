# DocLenz — Reglas locales del proyecto

Vigente: 2026-11-21 · Proyecto de portafolio (`T2` — Webapp fullstack). Idioma: español, tratamiento «tú».

## 1. Propósito y decisiones aprobadas (`G-1` — 2026-11-21 · actualizado `P-05-IMP` — 2026-11-23)

**DocLenz** es una aplicación local especializada en **comprobantes de pago y compra (Boletas de Venta y Facturas — estándar Perú / SUNAT)** para un equipo pequeño (1 `admin` + hasta 3 `users`) que permite recepcionar comprobantes en PDF o imagen (individualmente o por lote desde carpeta local), clasificar automáticamente boleta/factura rechazando no-comprobantes o archivos ilegibles, extraer y guardar en base de datos toda su información estructurada (cabecera, emisor, cliente, montos e ítems), editarla en el visor, buscar con recuperación híbrida y citas verificables, consultar localmente (o con LLM opcional apagado) y evaluar precisión en *Evals*:

- **Local primero y sin Docker (`ADR-001`):** persistencia dual *Ports & Adapters* — `SQLite + FTS5 + índice vectorial local` por defecto en local sin Docker ni GPU, y adaptador `PostgreSQL + pgvector` verificado automáticamente en GitHub Actions Linux CI.
- **Recepción exclusiva de comprobantes y OCR local (`ADR-002`):** solo `.pdf` (digital/escaneado) e imágenes hasta **50 MB** (validados por *magic bytes*; `.txt` y `.md` rechazados), con `PyMuPDF` + `RapidOCR` (`PP-OCRv6_rec_small.onnx` CPU ES/EN) y embeddings locales `fastembed`, corriendo en Python **3.12** aislado con `uv` (`backend/`) y React + TypeScript + Vite + Tailwind (`frontend/`).
- **Clasificación automática, extracción estructurada y permisos claros:** detección automática `boleta`/`factura`, rechazo diferenciado (`NOT_A_RECEIPT` / `UNREADABLE_RECEIPT`), persistencia estructurada en `receipts` + `receipt_items` siempre editable por el equipo; sin menú libre de `Perfiles`; comprobantes compartidos donde `user` solo elimina los propios.
- **Búsqueda híbrida con citas y *Evals*:** filtros por tipo (`Boleta`/`Factura`), fecha exacta, rango y texto/RUC/emisor/frases mostrando todas las coincidencias pertinentes con citas `[comprobante, página, fragmento]` y suite de *Evals* de comprobantes.
- **LLM opcional y privacidad (`ADR-003`):** adaptadores `Gemini`, `OpenAI` y `DeepSeek` detrás de `LlmProviderPort`, desactivados por defecto (`LLM_ENABLED=false`), enviando solo fragmentos recuperados con consentimiento explícito y toggle inmediato a modo local (`G-5`).
- **UX sobria, Login dedicado y navegación clara:** Dirección A · Mesa de trabajo Navy **sin gradientes**, temas Claro/Oscuro WCAG AA, página `/login` sin sidebar al entrar sin sesión, header con `[👤 Login]` / `[👤 Nombre del usuario]` + menú/logout, selector `Español / English` en el **footer global**, ruta de almacenamiento y cuota configurables (mín. 512 MB, reserva 2 GB, alerta 85 %, bloqueo 100 %).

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
| **G-2 Apertura de fases** | `BLOQUE DE REMEDIACIÓN P-05-IMP5 AUTORIZADO EN OPENCODE (2026-11-28)` | `IMP5-T01`..`IMP5-T04` autorizadas (7 ALTA + 13 MEDIA + 8 BAJA + 7 diferidos de `IMP4-T07`: embeddings en ingesta `A06` Opción A, Cookie `HttpOnly` única `D07/D09` Opción B, auto-carga/multipágina/citas en Visor, lote `as_draft`, cuota real sin 403, móvil 0 overflow); detener al cerrar `IMP5-T04` para validación de Lino antes de `P-05b` |
| **G-3 `.env` y secretos** | `AUTORIZADO LOCAL` | Solo `.env.example` versionable; `.env` local con defaults locales sin claves externas |
| **G-4 Base de datos** | `AUTORIZADO LOCAL` | SQLite local (`data/`, ignorado por Git) + migraciones Alembic + `seed` idempotente; adaptador Postgres/`pgvector` en CI |
| **G-5 Servicios externos / APIs LLM** | `PENDIENTE / NO AUTORIZADO` | Adaptadores opcionales detrás de `LlmProviderPort`; 0 llamadas pagas reales |
| **G-6 Git / GitHub** | `AUTORIZADO LOCAL (SIN PUSH)` | Commits locales en `main` tras «sin reportes, no hay commit» y `check-hygiene = 0`; sin remoto ni `git push` hasta `G-12` |
| **G-6b Archivos de agentes/IA en GitHub** | `ABIERTO (preconfirmado por Lino)` | Publicar archivos de agentes/SDD/reportes con `P4 = 0`; `README.md` redactado con tono humano natural en voz de Lino |
| **G-7 Docker / herramientas pesadas** | `NO AUTORIZADO` | Descartado por diseño local (`ADR-001`); no instalar ni usar Docker |
| **G-8 Instalación de dependencias** | `AUTORIZADO ACOTADO PARA F05 (Playwright)` | Autorizado `playwright`/`@playwright/test` solo si falta para `F05-T02` (reutilizando navegador local cuando sea posible, auditado con `uv audit`/`pnpm audit`) |
| **G-9..G-12** | `PENDIENTES` | Excepciones, aceptación de riesgo, borrado `temporary/` y publicación remota |
