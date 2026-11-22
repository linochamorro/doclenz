# Runbook — Flujo de desarrollo local, gates y QA

**Vigente:** 2026-11-21  
**Estado:** Comandos base verificados localmente en F00 (2026-11-21); ampliar por fase sin cambiar los gates.

## 1. Requisitos previos locales (sin Docker)

- `uv` (gestionará Python 3.12 aislado en `backend/.venv`, sin alterar el Python global).
- Node.js + `pnpm` (para `frontend/`).
- Git (inicialización autorizada en Fase 0 con nombre de repositorio `doclenz`).
- **Docker (`G-7`):** **NO requerido y NO autorizado** para desarrollo ni uso local.

### Equipos soportados y línea base

- **Mínimo objetivo:** Windows/macOS/Linux x64, CPU de 2 núcleos, 4 GB RAM, 2 GB libres para la instalación y al menos el espacio de cuota documental que configure el usuario. No requiere GPU ni Docker. El sistema debe comprobar la reserva de disco definida por producto antes de aceptar una cuota.
- **Recomendado:** CPU de 4 o más núcleos, 8–16 GB RAM y SSD con 10 GB libres más la cuota de documentos configurada. Sin GPU requerida.
- **Equipo de desarrollo/prueba observado:** Windows 11 Pro, AMD Ryzen 5 3500U (4 núcleos/8 hilos), 9.9 GB RAM, Python aislado 3.12.13, Node 26.13.0, pnpm 12.15.0 y uv 0.11.22; sin GPU dedicada ni Docker para este flujo. La verificación se limita a este entorno y no sustituye la matriz de hardware de F05.
- El usuario selecciona ruta y cuota de documentos en la aplicación. En F00, los defaults locales son `data/documents` y 2048 MB; las reglas de mínimo, reserva, alerta y bloqueo se implementan en fases posteriores.

## 2. Ciclo SDD + TDD por tarea

1. Architect abre `reports/implementation/<phase-id>/<phase-id>-<task-id>-task.md`.
2. Developer / Designer ejecuta el ciclo real en `tests/` permanentes: **`RED → GREEN → REFACTOR`**.
3. Ejecución de `typecheck`, `lint` y pruebas focalizadas + regresión proporcional; actualización de `docs/architecture/` si aplica.
4. Tester ejecuta verificación independiente (`PASSED` / `NO-PASSED` / `NEEDS_CONTEXT`) y comprueba `check:hygiene = 0` y teardown de procesos/puertos propios.
5. En riesgo 2 o 3, Auditor emite dictamen en `reports/audits/`.
6. **Regla «Sin reportes, no hay commit»:** aun con `G-6` autorizado, ningún commit se realiza sin los reportes oficiales en disco y `check:hygiene = 0`.

## 3. Gate E2E Human-Like (Cero Muletas) y `continue-on-failure`

Antes de entregar a Lino para pruebas exploratorias manuales en Fase Final (`F05-T02`):
1. Arrancar la aplicación literalmente con los comandos documentados en `README.md` y `.env` local (sin entrypoints alternos).
2. Probar con cuentas reales del `seed` (`admin` + `user`).
3. Mantener defaults reales sin overrides de rate-limit ni interceptaciones (`page.route`/`context.route`) que sustituyan APIs.
4. Usar archivos realistas (PDF digital, PDF/imagen escaneada, `.txt`, `.md` y archivo de prueba > 50 MB para caso negativo).
5. Aislar etapas independientes con `continue-on-failure` para descubrir todos los defectos en la primera pasada.
6. Verificar teardown completo (cero servidores, procesos o puertos propios activos al finalizar).

## 4. Comandos verificados para F00

Ejecutar desde la raíz del proyecto salvo cuando se indica entrar a `backend/` o `frontend/`. No imprimir el contenido de `.env`.

### Preparar entornos (solo con G-8)

```powershell
uv sync --project backend --python 3.12
Set-Location backend
uv run python --version
Set-Location ..
Set-Location frontend
pnpm install --frozen-lockfile
Set-Location ..
```

La línea base probada reportó Python 3.12.13 dentro de `backend/.venv`. La instalación se hace una vez por checkout; en CI se usa lockfile congelado.

### Backend: pruebas, formato, tipos y health HTTP

En PowerShell, desde la raíz:

```powershell
Set-Location backend
uv run pytest
uv run ruff check app
uv run mypy
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Con Uvicorn activo, en otra terminal desde la raíz:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health
```

Respuesta esperada en los defaults locales: `status=ok`, `db_backend=sqlite`, `llm_enabled=false` (HTTP 200). Al terminar, detener Uvicorn con `Ctrl+C`.

### Aprovisionar la primera cuenta admin

Configura `DOCLENZ_AUTH_SECRET` únicamente en el `.env` local con un valor aleatorio de al menos 32 bytes. No lo copies a reportes ni terminales compartidas. El endpoint de autenticación permanece cerrado si falta o es débil.

Desde la raíz del proyecto, entra a `backend/`, ejecuta el bootstrap interactivo y vuelve a la raíz:

```powershell
Set-Location backend
uv run python -m app.modules.auth.bootstrap
Set-Location ..
```

El comando prepara las migraciones, solicita usuario/nombre y pide la contraseña sin mostrarla. Solo crea la primera cuenta admin; si ya existe un admin, termina sin cambiar cuentas ni contraseñas. No se incluyen credenciales de demostración. Para los users adicionales, inicia sesión como admin y usa la gestión de cuentas.

### Frontend: pruebas, lint, typecheck, build y smoke HTTP

Desde la raíz:

```powershell
Set-Location frontend
pnpm test
pnpm run typecheck
pnpm run lint
pnpm run build
pnpm dev -- --host 127.0.0.1 --port 5173
```

Con Vite activo, en otra terminal:

```powershell
Invoke-WebRequest http://127.0.0.1:5173/ -UseBasicParsing
```

Esperar HTTP 200 y HTML que incluya el título `DocLenz`; detener Vite con `Ctrl+C`.

### Higiene y cierre

Desde la raíz:

```powershell
python tools/scripts/check-hygiene.py
git status --short --branch
```

El cierre requiere `check-hygiene.py` con 0 findings, reportes de tarea completos, ningún proceso/puerto propio activo y no crear archivos en `%TEMP%`. No hacer commit antes de esos requisitos; no hacer push en F00.

### Evidencia F00-T04

Los comandos, resultados HTTP, pruebas/build y teardown de esta tarea están normalizados en `reports/implementation/F00/evidence/F00-T04-*` y el handoff independiente de Tester. Las rutas del equipo se sustituyen por `<PROJECT_ROOT>` en cualquier salida persistida.

## 5. Búsqueda híbrida y embeddings locales (`F03-T01`)

### 5.1 Provisionamiento del modelo (una vez por checkout, `G-8`)

```powershell
uv add --project backend fastembed
uv run --project backend python -c "from fastembed import TextEmbedding; TextEmbedding(model_name='sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2', cache_dir='data/models/embeddings')"
uv audit --project backend
```

El modelo queda en `data/models/embeddings/` (ignorado por Git). `FastEmbedAdapter` lo carga de forma perezosa en el primer `embed()` y `NullEmbeddingAdapter` toma el relevo si `semantic_enabled=false` o si el modelo no está disponible. Nombre, licencia (`apache-2.0`), dimensiones (384) y tamaño están registrados en `docs/decisions/ADR-002-local-ocr-and-hybrid-search.md`.

### 5.2 Comandos desde la raíz del proyecto

```powershell
uv run --project backend python -m pytest -c backend/pyproject.toml tests/unit/search tests/integration/search -q --basetemp tests/.tmp/pytest-f03-t01
uv run --project backend python -m pytest -c backend/pyproject.toml tests/unit tests/integration -q --basetemp tests/.tmp/pytest-f03-t01-full
```

Para `ruff` y `mypy`, entrar en `backend/` para que se aplique `backend/pyproject.toml` (ejecutarlos desde la raíz sin `-c` analiza árboles fuera del alcance del backend):

```powershell
Set-Location backend
uv run ruff check .
uv run mypy --strict
Set-Location ..
python tools/scripts/check-hygiene.py
```

### 5.3 Reglas de higiene continua aplicadas en `F03`

- `check-hygiene.py` se ejecuta tras **cada** escritura de evidencia o reporte y debe dar `0 findings`.
- Cualquier volcado o traceback se normaliza a `<PROJECT_ROOT>` antes de persistirse, incluidas rutas dentro de avisos de dependencias.
- Los temporales de pytest y las BD SQLite de prueba viven exclusivamente bajo `tests/.tmp/` y se retiran al finalizar; nunca se usa `%TEMP%`.
- Los desgloses de pruebas por criterio se verifican aritméticamente antes de marcar un criterio como atendido.

## 6. Integración global y contratos unificados (`F05-T01`)

### 6.1 Contratos generados (una sola fuente de verdad)

Desde la raíz del proyecto, tras cualquier cambio en routers o esquemas:

```powershell
uv run --project backend python tools/scripts/export-contracts.py
uv run --project backend python tools/scripts/export-contracts.py --check
Set-Location backend
uv run python -m pytest ../tests/unit/test_contract_guard.py -q
Set-Location ..
python tools/scripts/check-hygiene.py
```

`export-contracts.py` reescribe `docs/architecture/openapi-v1.json`, `frontend/src/shared/api/schema.ts` y `docs/architecture/contracts-manifest.json`. No editar estos tres archivos a mano: el manifiesto fija sus hashes SHA-256 y la guardia falla con cualquier desviación.

### 6.2 Regresión de integración (orden canónico e invertido)

```powershell
Set-Location backend
uv run python -m pytest ../tests/unit ../tests/integration ../tests/evals -q
uv run python -m pytest ../tests/evals ../tests/integration ../tests/unit -q
Set-Location ..
python tools/scripts/check-hygiene.py
```

El orden invertido detecta dependencias ocultas del estado global (en particular el motor OCR de F02). `backend/app/main.py` compone la app completa reutilizando los factories de F02 y F03 y la expone de forma diferida para evitar ciclos de importación.

### 6.3 Validación de la sintaxis del CI

`js-yaml` no siempre está resoluble desde el entorno local; cuando falte, usar un parser YAML ya instalado (p. ej. `PyYAML`, presente en el venv de `backend/`) sin instalar dependencias nuevas:

```powershell
uv run --project backend python -c "import yaml,pathlib; d=yaml.safe_load(pathlib.Path('.github/workflows/ci.yml').read_text(encoding='utf-8')); assert set(d['jobs']) >= {'check-hygiene','sqlite','pgvector','frontend'}; print('YAML OK')"
```

El job `pgvector` debe usar la imagen `pgvector/pgvector:pg16`; los jobs `check-hygiene`, `sqlite` y `frontend` son obligatorios.
