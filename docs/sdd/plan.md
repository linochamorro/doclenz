# DocLenz — Plan técnico y estrategia de ejecución

**Estado:** `APROBADO POR LINO (G-1 — 2026-11-21)`  
**Fecha de consolidación:** 2026-11-21

## 1. Enfoque arquitectónico

DocLenz aplica una arquitectura **Ports & Adapters (Hexagonal)** separada en `backend/` (Python 3.12 + FastAPI) y `frontend/` (React + TypeScript + Vite + Tailwind), con pruebas permanentes en `tests/`.

- **Núcleo de dominio puro (`backend/app/domain/`):** reglas de validación por perfil, lógica RBAC (máx. 4 cuentas, borrado de propios para `user`), cálculo de cuota segura (mín. 512 MB, reserva 2 GB), fusión híbrida RRF y evaluación de métricas *evals*. Sin acoplamiento a frameworks ni motores externos.
- **Puertos y adaptadores (`backend/app/ports/` y `backend/app/adapters/`):**
  - Persistencia y búsqueda: `SQLite + FTS5 + índice vectorial local` por defecto (sin Docker) y `PostgreSQL + pgvector` para servidor y CI Linux (`ADR-001`).
  - Ingesta y OCR: `PyMuPDF` + `RapidOCR` (`rapidocr-onnxruntime` CPU) + decodificación de imágenes con validación de *magic bytes* hasta 50 MB (`ADR-002`).
  - Embeddings locales: `fastembed` (ONNX CPU) con fallback limpio a solo-léxico (`ADR-002`).
  - Almacenamiento de archivos: sistema de archivos local confinado a la ruta configurada con control anti-path-traversal y cuota verificada.
  - LLM opcionales: `gemini`, `openai`, `deepseek` y `disabled` detrás de `LlmProviderPort` (`ADR-003`).

## 2. Estrategia de fases (roadmap optimizado para hasta 2 harnesses en paralelo)

El roadmap sigue la secuencia obligatoria de Bluemind y se organiza para permitir **hasta 2 harnesses en paralelo** únicamente en tramos con ámbitos de archivos y lockfiles 100 % excluyentes (evitando conflictos de dependencias o duplicación de código):

```text
F00 (1 harness): Entorno, Git (doclenz), .env.example, Python 3.12 (uv), Node/pnpm, typecheck/lint/check:hygiene
         |
F01 (1 harness): Fundamentos críticos, dominio puro TDD, persistencia dual, auth/RBAC y contratos OpenAPI/DTOs congelados
         |
   +-----+-------------------------------+
   |                                     |
  F02 (Harness 1 — Backend)             F04 (Harness 2 — Frontend)
Ingesta 50 MB, OCR local,              UI React/TS sobria ES/EN,
perfiles extensibles y cuotas          Claro/Oscuro y flujos completos
(uv.lock / backend/)                   (pnpm-lock.yaml / frontend/)
   |                                     |
   v                                     |
  F03 (Harness 1 — Backend)              |
Búsqueda híbrida RRF, citas,             |
Evals y adaptadores LLM opcionales       |
(uv.lock / backend/, tras cierre F02)    |
   |                                     |
   +-----+-------------------------------+
         |
F05 (1 harness — Final): Integración total, CI dual SQLite+pgvector, Gate E2E Human-Like sin muletas,
                         benchmark de hardware, Auditoría final, borrado temporary/ (G-11) y entrega (G-12)
```

### Reglas de paralelización (máximo 2 harnesses simultáneos)
- **Precondición obligatoria:** `F01` cerrada en `PASSED`, contratos OpenAPI/DTOs congelados con guardia de hash verificado, y migraciones base estables.
- **Separación estricta sin conflicto de lockfiles ni código duplicado:**
  - **Ola paralela (`F02` || `F04`):** `Harness 1 (F02)` escribe solo en `backend/` (`modules/{ingestion,profiles}/`, `adapters/{ocr,storage}/`) y `tests/{unit,integration}/ingestion/`; `Harness 2 (F04)` escribe solo en `frontend/` y `tests/frontend/` consumiendo los tipos OpenAPI congelados de `F01`. Lockfiles separados (`backend/uv.lock` vs `frontend/pnpm-lock.yaml`).
  - **Secuencia backend (`F03` tras `F02`):** `F03` (`modules/{search,evals}/`, `adapters/{embeddings,llm}/`, `tests/{unit,integration,evals}/`) se ejecuta después de cerrar `F02` para evitar cualquier conflicto en `backend/pyproject.toml`, `uv.lock` o utilidades compartidas de `backend/`, pudiendo seguir en paralelo mientras `Harness 2` completa `F04`.
- **Confirmación obligatoria de agentes y skills al cambiar/abrir harness:** antes de iniciar la primera tarea en cualquier harness, Architect debe confirmar explícitamente que tiene acceso operativo real a los contratos en `.agents/roles/`, a la invocación de subagentes y a las skills asignadas en `.agents/skills/`.
- **Prohibición de deuda cruzada:** ninguna fase paralela cierra `PASSED` dejando roto el `typecheck`, `lint` o `check:hygiene` global.

## 3. Gestión de riesgos y participación de Auditor

| Fase | Nivel de riesgo | Participación de Auditor |
|---|:---:|---|
| **F00** — Entorno, Git, hygiene | 2 | Revisión de higiene (`.gitignore`, `.env.example`, P4 = 0, permisos y dependencias base) |
| **F01** — Auth/RBAC, contratos y BD dual | **3** | Obligatorio (revisión previa de modelo de amenazas/auth y posterior a verificación funcional) |
| **F02** — Ingesta 50 MB, OCR y storage | **3** | Obligatorio (magic bytes, path traversal, cuotas de disco, DoS por zip/PDF bomb) |
| **F03** — Búsqueda híbrida, citas, evals y LLM | 2 | Revisión de aislamiento de privacidad LLM (`G-5`), prompt injection en fragmentos y grounded citations |
| **F04** — Frontend UI, ES/EN, Claro/Oscuro | 2 | Revisión de XSS en renderizado Markdown/citas, manejo de sesión/CSRF y accesibilidad |
| **F05** — Integración, E2E Human-Like y cierre | **3** | Auditoría final obligatoria: seguridad, dependencias `HIGH`/`CRITICAL`, `G-6b`, `P4 = 0`, historial Git y ausencia de `temporary/` |

## 4. Estrategia de verificación y calidad

1. **SDD + TDD estricto** en `tests/` (`unit/`, `integration/`, `evals/`, `e2e/`).
2. **Guardia de contratos congelados:** script/prueba que compara el esquema OpenAPI / tipos generados contra el hash aprobado en `F01`.
3. **Suite de *Evals* automatizada:** corpus sintético reproducible con umbrales documentados (sin datos privados reales).
4. **Gate E2E Human-Like sin muletas:** arranque literal con los comandos del `README.md`, cuentas del `seed`, archivos realistas (PDF digital, imagen escaneada, `.txt`, `.md`, prueba límite > 50 MB), barrido `continue-on-failure` entre etapas independientes, antes de entregar a Lino para pruebas exploratorias.
5. **CI en GitHub Actions:** matriz automatizada que valida `lint`, `typecheck`, `check:hygiene`, `pytest` sobre `SQLite` y `pytest` de integración sobre servicio `pgvector/pgvector:pg16`, además de `frontend` build/tests.
