# Paquete `P-05-IMP20` — Eliminar respaldos, modo producción local, instalador Windows independiente y actualización ZIP desde Configuración

**Proyecto:** DocLenz (`projects/portfolio/doclenz/`)  
**Fecha:** `2026-12-14` · **Base:** `HEAD cae28c4` (`P-05-IMP19` aprobado por CTO)  
**Decisiones confirmadas por Lino (`2026-12-14`):**
- `1A`: Instalador Windows con asistente gráfico nativo (`Instalar-DocLenz.bat` + PowerShell GUI con selector de carpeta, sin herramientas externas como Inno Setup, crea acceso directo «DocLenz» en Escritorio y Menú Inicio).
- `2A`: Instalador ligero (~5–15 MB) que descarga `uv` + Python 3.12 aislado dentro de la carpeta elegida la primera vez (sin Node.js en la PC destino; `frontend/dist/` va precompilado). ZIP de actualización ligero (~2–10 MB).
- `3B`: Puerto `8000` (`http://127.0.0.1:8000`) por defecto en modo producción local (FastAPI sirviendo `frontend/dist/` + API en un solo puerto).
- `4a`: Sección **«Actualización del sistema»** en Configuración exclusiva para `admin`, mostrando la versión actual instalada.
- `4b`: Todo integrado en `P-05-IMP20` antes de abrir `P-05b`.

**Harness ejecutor:** OpenCode Harness (`architect` orquestando `developer`, `designer`, `auditor` y `tester` independientes).

---

## 1. Objetivo y criterios de aceptación (`CA-01`..`CA-04`)

| CA | Requisito de Lino | Resultado verificable |
|---|---|---|
| `CA-01` | Botón «Eliminar» en Respaldos disponibles | Cada respaldo en `Configuración → Respaldo` tiene botón «Eliminar» junto a «Descargar» (solo `admin`, con diálogo de confirmación). Llama a `DELETE /api/v1/settings/backups/{filename}` (anti path-traversal + CSRF), borra el `.zip` y refresca lista + selector «Respaldo local». |
| `CA-02` | Modo producción local en un solo puerto (`127.0.0.1:8000`) | FastAPI sirve `frontend/dist/` (assets + fallback SPA sin interceptar `/api/*`) en `http://127.0.0.1:8000`, expone versión canónica (`VERSION`), y acepta el origen `http://127.0.0.1:8000` / `http://localhost:8000` en CORS y `guard_cookie_mutations`. |
| `CA-03` | Generador de paquetes (Instalador + ZIP de actualización) e Instalador Windows independiente | `tools/scripts/build-release.py` genera en `dist-releases/` (no versionado): `doclenz-installer-v<VER>.zip` y `doclenz-update-v<VER>.zip` **excluyendo estrictamente** `data/`, `.env`, `.backups/`, usuarios, comprobantes de prueba, `.git/`, `tests/`, `reports/`, `temporary/`, `.agents/` y `.pi/`. `Instalar-DocLenz.bat` abre selector gráfico de carpeta, instala de forma 100 % independiente (entorno Python/`uv` aislado, `.env` propio con secreto JWT aleatorio, migraciones, `Iniciar-DocLenz.bat` y accesos directos). |
| `CA-04` | Actualización vía `.zip` desde `Configuración → Sistema` (solo `admin`) | Subsección «Actualización del sistema» (solo `admin`) con versión actual, selector de archivo `.zip`, inspección previa (`manifest.json` + SHA-256 + anti zip-slip/zip-bomb + prohibición de `data/`/`.env`), respaldo preventivo automático, aplicación segura con rollback y reconexión automática mostrando la nueva versión. |

**Fuera de alcance (reservado a `P-05b`):** deuda `LOW`/INFO heredada de `IMP7`–`IMP19`, `pnpm audit LOW` (`minimatch` dev), limpieza de `tests/.tmp/` y capturas viejas, `LICENSE` MIT, badge CI, `README.md` final, `playwright` a `dev`, Auditoría global `F05-T05`, `G-11` (`temporary/`) y `G-12` (`git push`).

---

## 2. Especificación técnica detallada

### `CA-01` — Eliminar respaldo disponible
- **Backend (`backend/app/modules/settings/routes.py` + `backup.py`):**
  - Añadir `DELETE /api/v1/settings/backups/{filename}` (con `operation_id` único):
    - Requiere `require_admin` y `require_cookie_write_origin`.
    - Resuelve la ruta mediante `resolve_backup_artifact(...)` (que ya valida patrón seguro `doclenz-backup-*.zip`, rechaza `..`, separadores, symlinks y `.pre-restore-*`).
    - Si no existe → `404` (`BACKUP_NOT_FOUND`); si nombre inválido → `400`/`422` (`INVALID_BACKUP_NAME`).
    - Elimina el archivo con `unlink()` y responde `204 No Content`.
- **Frontend (`frontend/src/features/settings/components/SystemTab.tsx` + `endpoints.ts` + `hooks.ts` + `dictionaries.ts`):**
  - En cada fila de `Respaldos disponibles`, renderizar grupo de acciones con **«Descargar»** y **«Eliminar»** (estilo destructivo coherente con Biblioteca, contraste ≥ 3:1 en Claro/Oscuro y sin overflow en 360 px).
  - Al pulsar «Eliminar», abrir diálogo de confirmación accesible (`useFocusTrap`) mostrando el nombre exacto del respaldo (`filename`).
  - Al confirmar: invocar `DELETE`, refrescar `backups`, limpiar `selectedBackup` si coincidía con el eliminado, y mostrar mensaje de estado (`status` / `alert` en error).

### `CA-02` — Modo producción local en `127.0.0.1:8000` y versión canónica
- **Versión canónica:** crear archivo `VERSION` en la raíz del proyecto (ej. `1.0.0`, sincronizado con `backend/pyproject.toml` y expuesto por `backend/app/core/version.py`).
- **CORS y CSRF (`backend/app/core/config.py`):** asegurar que `cors_allowed_origins` por defecto incluya `http://127.0.0.1:8000` y `http://localhost:8000` además de los orígenes de Vite (`5173`), para que las mutaciones con cookie desde el puerto `8000` pasen `guard_cookie_mutations`.
- **Servir `frontend/dist/` (`backend/app/main.py`):**
  - Si existe `frontend/dist/index.html` (o el directorio configurado vía `DOCLENZ_FRONTEND_DIST`, y nunca rompiendo tests donde no exista `dist/`):
    - Montar archivos estáticos existentes bajo `frontend/dist/` (validando confinamiento con `resolve()` dentro de `dist_dir` — 0 path-traversal).
    - Fallback SPA `GET /{full_path:path}` devuelve `frontend/dist/index.html` solo para rutas no-API (excluyendo `/api/`, `/api`, `/docs`, `/redoc`, `/openapi.json`, que siguen respondiendo sus rutas o `404` JSON normales).

### `CA-03` — Generador de paquetes (`build-release.py`) e Instalador Windows independiente
- **`.gitignore`:** añadir `dist-releases/` para que los `.zip` generados nunca se versionen.
- **Generador (`tools/scripts/build-release.py`):**
  - Uso: `python tools/scripts/build-release.py [--version 1.0.0] [--skip-build]` (por defecto lee `VERSION` y ejecuta `pnpm --dir frontend build` para asegurar `frontend/dist/` fresco).
  - Genera en `dist-releases/`:
    1. **`doclenz-update-v<VER>.zip`**:
       - Incluye **exclusivamente** la lista blanca de producto: `VERSION`, `backend/app/**` (sin `__pycache__` ni `*.pyc`), `backend/alembic/**`, `backend/alembic.ini`, `backend/pyproject.toml`, `backend/uv.lock`, `frontend/dist/**`, `tools/dist/Iniciar-DocLenz.bat`, `tools/dist/apply-update.ps1`, `.env.example`.
       - Incluye `manifest.json` en la raíz del ZIP con: `format_version: 1`, `app: "doclenz"`, `version: "<VER>"`, `built_at: "<ISO UTC>"`, `files: [{ "path": "...", "sha256": "...", "size": N }]`.
       - **Prohibición verificada automáticamente antes de cerrar el ZIP:** aborta si detecta cualquier archivo de `data/`, `.env`, `.backups/`, `.git/`, `.venv/`, `node_modules/`, `tests/`, `reports/`, `temporary/`, `.agents/`, `.pi/`, `docs/sdd/`, `IMP/`, `IMP2/`, `*.db`, `*.sqlite*`.
    2. **`doclenz-installer-v<VER>.zip`**:
       - Contiene `Instalar-DocLenz.bat`, `scripts/install-doclenz.ps1`, `README-INSTALACION.txt` (breve en español) y el payload `doclenz-update-v<VER>.zip` embebido.
- **Instalador Windows (`tools/dist/Instalar-DocLenz.bat` + `tools/dist/install-doclenz.ps1` + `tools/dist/Iniciar-DocLenz.bat`):**
  - `Instalar-DocLenz.bat` lanza `install-doclenz.ps1` (`-ExecutionPolicy Bypass -STA`) con selector gráfico nativo de carpeta (`System.Windows.Forms.FolderBrowserDialog` al frente) proponiendo por defecto `%LOCALAPPDATA%\DocLenz` y permitiendo elegir cualquier otra carpeta (ej. una carpeta `DocLenz-Prod` en otra unidad).
  - Verifica que la carpeta destino no sea una raíz del sistema ni la carpeta de desarrollo actual (avisando si ya existe una instalación previa y recomendando usar «Actualizar» desde Configuración para no sobrescribir datos).
  - Extrae el payload verificado con SHA-256 en la carpeta elegida.
  - Instala `uv` de forma local dentro de `DESTINO/tools/uv/` si no existe en `PATH` (descarga oficial solo si falta, sin permisos de administrador), instala Python 3.12 gestionado por `uv` y ejecuta `uv sync --no-dev` creando `DESTINO/backend/.venv` completamente aislado.
  - Crea `DESTINO/data/documents`, genera `DESTINO/.env` nuevo con `DOCLENZ_JWT_SECRET` aleatorio criptográfico (32+ bytes hex), `DOCLENZ_DB_URL=sqlite+pysqlite:///DESTINO/data/doclenz.db`, `DOCLENZ_STORAGE_PATH=DESTINO/data/documents`, `DOCLENZ_CORS_ALLOWED_ORIGINS=http://127.0.0.1:8000,http://localhost:8000`.
  - Ejecuta `alembic upgrade head` y crea `Iniciar-DocLenz.bat` + acceso directo **«DocLenz»** en Escritorio y Menú Inicio.
  - `Iniciar-DocLenz.bat` arranca `uvicorn app.main:app --host 127.0.0.1 --port 8000` usando el `.venv` local de `<destino>`, espera `/api/v1/health` y abre `http://127.0.0.1:8000` en el navegador predeterminado.

### `CA-04` — Actualización vía `.zip` desde `Configuración → Sistema` (solo `admin`)
- **Backend (`backend/app/modules/settings/updater.py` + `routes.py` + `schemas.py`):**
  - `GET /api/v1/settings/update/status` (`require_admin`): devuelve `{ current_version, update_supported, last_update_status? }`.
  - `POST /api/v1/settings/update/inspect` (`require_admin`, `require_cookie_write_origin`, multipart `file: UploadFile`, límite `150 MB` comprimido / `400 MB` descomprimido):
    - Valida que es un `.zip` válido, anti *zip-slip* (sin rutas absolutas, sin `..`, sin symlinks), anti *zip-bomb* (ratio y tamaño máximo), presencia y esquema de `manifest.json` (`app == "doclenz"`, `format_version == 1`), que **ninguna** entrada toque rutas protegidas (`data/`, `.env`, `.backups/`, `*.db`), y que el **SHA-256 real** de cada archivo del ZIP coincida con `manifest.json`.
    - Devuelve `{ valid: true, current_version, target_version, file_count, total_bytes, sha256_verified: true, is_same_version, is_downgrade }`.
    - Ante cualquier fallo devuelve `422` con código estable (`INVALID_UPDATE_ARCHIVE`, `UPDATE_MANIFEST_INVALID`, `UPDATE_HASH_MISMATCH`, `UPDATE_PROTECTED_PATH`, `UPDATE_TOO_LARGE`) sin exponer rutas internas ni `str(exc)`.
  - `POST /api/v1/settings/update/apply` (`require_admin`, `require_cookie_write_origin`, multipart `file: UploadFile`, `confirm: bool = Form(...)`):
    - Requiere `confirm=True` (si no → `422`).
    - Reejecuta la validación completa de `inspect`.
    - Crea un **respaldo preventivo** de la BD y originales usando `create_local_backup(...)` (con prefijo interno oculto igual que restore, o backup verificable) + copia temporal de `.env`.
    - Extrae los archivos verificados en `<app_root>/.update-staging/<job_id>/` (fuera de `data/`).
    - **Modo ejecución:**
      - El servicio de aplicación (`apply_staged_update`) soporta ejecución en proceso (testeable 100 % en unit/integration sobre un directorio temporal sintético con rollback real ante error de copia o migración, verificando que `data/`, `.env`, usuarios y comprobantes permanecen intactos) y, cuando corre como servidor Windows en producción local (`DOCLENZ_MANAGED_RESTART=1` configurado por `Iniciar-DocLenz.bat`), lanza el worker desacoplado `tools/dist/apply-update.ps1` que espera al cierre limpio del servidor actual, aplica los archivos desde `.update-staging/<job_id>/`, corre `uv sync --no-dev` si cambió `uv.lock`, corre `alembic upgrade head`, limpia staging (o revierte si falla) y relanza `Iniciar-DocLenz.bat`.
    - Responde `200`/`202` con `{ status: "applied" | "restarting", previous_version, target_version, backup_created: true, restart_required: bool }`.
- **Frontend (`frontend/src/features/settings/components/SystemTab.tsx` + `endpoints.ts` + `hooks.ts` + `dictionaries.ts`):**
  - Nueva subsección **«Actualización del sistema»** (solo `admin`, debajo de Recuperación):
    - Muestra la versión actual instalada (ej. `Versión actual: v1.0.0`).
    - Botón **«Seleccionar archivo .zip»** (`<input type="file" accept=".zip">`) — nunca campo de texto de ruta.
    - Al seleccionar un `.zip`, llama a `POST /api/v1/settings/update/inspect` y muestra tarjeta de verificación: nombre saneado del archivo, versión actual → versión nueva, archivos verificados, estado `Integridad SHA-256 verificada`, y aviso si es la misma versión o versión anterior.
    - Botón **«Aplicar actualización»** abre diálogo de confirmación explícito informando que se creará un respaldo preventivo automático y que los comprobantes, usuarios y configuraciones locales se conservan intactos.
    - Al confirmar, ejecuta `POST /api/v1/settings/update/apply`. Si `restart_required: true`, muestra estado «Aplicando actualización y reiniciando DocLenz…» y hace polling controlado a `/api/v1/health` hasta que vuelve a responder, refrescando el estado y confirmando la nueva versión; si `status === "applied"`, muestra confirmación inmediata.
    - Totalmente traducido ES/EN, Claro/Oscuro y 360 px sin overflow.

---

## 3. Plan de tareas (`IMP20-T01`..`IMP20-T03`)

1. **`IMP20-T01` (Developer — Backend + Empaquetador + Instalador + Contratos):**
   - `CA-01`: `DELETE /api/v1/settings/backups/{filename}` + tests TDD.
   - `CA-02`: `VERSION`, `backend/app/core/version.py`, CORS `127.0.0.1:8000`/`localhost:8000`, montaje estático/SPA de `frontend/dist/` en `main.py` + tests TDD.
   - `CA-03`: `tools/scripts/build-release.py`, `tools/dist/Instalar-DocLenz.bat`, `tools/dist/install-doclenz.ps1`, `tools/dist/Iniciar-DocLenz.bat`, `tools/dist/apply-update.ps1`, `.gitignore` (`dist-releases/`) + pruebas automatizadas que construyen el ZIP en un directorio temporal y verifican `manifest.json`, SHA-256 y **0 archivos prohibidos** (`data/`, `.env`, `.backups/`, `tests/`, `reports/`, `temporary/`, `.git/`, `.agents/`).
   - `CA-04`: `backend/app/modules/settings/updater.py` + endpoints `GET api/v1/settings/update/status`, `POST api/v1/settings/update/inspect`, `POST api/v1/settings/update/apply` + tests TDD (zip válido, zip-slip, hash alterado, ruta protegida `data/`/`.env`, rollback, preservación de datos/usuarios/config).
   - Regenerar `contracts/openapi.json` y tipos TS (`0` drift, guardia `4/4`).
2. **`IMP20-T02` (Designer + Developer — Frontend + UX):**
   - `CA-01`: Botón «Eliminar» + diálogo de confirmación en Respaldos disponibles (`SystemTab.tsx`).
   - `CA-04`: Subsección «Actualización del sistema» (solo `admin`, versión actual, selector `.zip`, inspección previa, confirmación, progreso/reconexión, ES/EN).
   - Revisión visual con `.agents/skills/impeccable/` (Claro/Oscuro, 1366×768, 1440×900 y 360 px).
3. **`IMP20-T03` (Auditor + Tester independientes + Gate E2E + Cierre):**
   - Auditoría estática (`reports/audits/IMP20/IMP20-auditor.md`): seguridad crítica de `DELETE /backups/{filename}`, montaje estático SPA (0 path-traversal, 0 secuestro de `/api/*`), `build-release.py` (0 fuga de datos/secretos/usuarios), `updater.py` (anti zip-slip/zip-bomb, verificación SHA-256, rutas protegidas, RBAC `admin`, CSRF, sin inyección de comandos en scripts PowerShell/BAT).
   - Tester independiente con Playwright CLI real (0 muletas) verificando `CA-01`..`CA-04` en vivo (incluyendo prueba real del modo producción local en `:8000` sirviendo `frontend/dist/`, generación real de un `.zip` de prueba en carpeta temporal aislada y prueba real del flujo Inspeccionar + Aplicar actualización sobre un root aislado) + Gate E2E Human-Like `100 % PASSED` (`0` `pageerror`, `0` HTTP 5xx).
   - `check-hygiene.py = 0 (P4 = 0)`, teardown `0` listeners, `temporary/` intacto (`G-11`), `0` `git push` (`G-12`).
   - Cierre documental en `reports/verification/P05-IMP20-architect.md`, `STATE.md` y `docs/sdd/tasks.md`.

---

## 4. Restricciones y gates obligatorios

- **Privacidad:** 100 % datos sintéticos; nunca incluir datos reales de comprobantes de Lino ni `.env`/BD real en los ZIP generados o en pruebas.
- **Sin Docker (`G-7`), sin APIs LLM reales (`G-5`), sin `git push` (`G-12`).**
- **`temporary/` intacto (`G-11`):** prohibido ejecutar `Remove-Item`/`rm` sobre `temporary/` ni sobre sus subcarpetas.
- **No tocar `IMP/`, `IMP2/` ni `docs/images/`.**
- **Regla «sin reportes, no hay commit»** y **`check-hygiene.py = 0 (P4 = 0)`** antes de cada commit.
