# P05BP-T01 — Cierre del Architect — Limpieza G-11, endurecimiento, deuda LOW y documentación v1.0.0

- **Bloque:** `P-05b-prep` · **Tarea:** `P05BP-T01` · **Riesgo:** 3
- **Base:** `874d130` · **Commits:** `5829c97` (T01), `ac2c8b0` (Loop 1 bootstrap admin + `uv` verificado) · **Fecha:** `2026-12-15` · **P4 = 0**
- **Dictamen:** **`PASSED`**

## Resultado
- **`CA-01` Limpieza y G-11:** eliminación física de `temporary/` (50 entradas) y `tests/.tmp/`; eliminados los 14 PNG obsoletos `docs/images/01-home-*.png` a `07-settings-*.png`; se conservan los 16 PNG `imp-01..imp-08` claro/oscuro. `Test-Path temporary == False` y `Test-Path tests/.tmp == False` al cierre; 0 referencias rotas a las imágenes retiradas. Todo compila y pasa el 100 % de pruebas sin `temporary/`.
- **`CA-02` Instalador y release:**
  - `tools/dist/install-doclenz.ps1`: `uv` fijado a **0.13.15** con URL `https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-pc-windows-msvc.zip` y SHA-256 oficial `acd56d3aa1f34368c52f7f5d3230abdf3e17f43247c396c0096821f5219b5c6c` (verificado contra GitHub API y descarga real: 16 060 919 B); comprueba el hash antes de extraer, sin `/latest/` ni `Get-Command uv`; borra/recrea `tools/uv` y extrae siempre del ZIP verificado (sin reutilización ciega de ejecutables locales). Tras las migraciones ejecuta el **bootstrap interactivo del administrador inicial** (usuario, nombre visible, email opcional, contraseña de 12+ caracteres dos veces; hasta 3 intentos, sin guardar credenciales) antes de crear `Iniciar-DocLenz.bat` y los accesos directos.
  - `tools/dist/Generar-Release.bat`: pide versión (por defecto `VERSION`), ejecuta `build-release.py --version` y abre `dist-releases/`; excluido de ambos ZIP (verificado por tests y por inspección de paquetes).
  - `frontend/package.json` sincronizado a `"version": "1.0.0"`.
- **`CA-03` Deuda LOW y dependencias:**
  - `IMP19-L01`: `requestNdjsonStream`/`useImportFolder` ya no reenvían a `import-folder` tras un 2xx; un 200 no-NDJSON con resumen JSON se consume sin fallback, un 2xx inválido lanza `ApiError(502, "IMPORT_STREAM_INVALID")`, el fallback a legado queda solo para 404/405 y un error de red no dispara un segundo POST.
  - `IMP19-L02`: pruebas backend del stream para 401 (sin sesión), 403 (cookie con Origin ajeno/CSRF) y 503 (storage no disponible) con JSON de error y sin NDJSON.
  - `IMP19-L03`: comentarios de `EvalsView.tsx` actualizados a `DD-MM-AAAA HH:MM`.
  - `IMP19-L04`: parada temprana conserva el avance parcial y muestra copy ES/EN de lote detenido; el cierre normal mantiene 100 %.
  - `playwright>=1.60,<2` declarado en el grupo `dev` de `backend/pyproject.toml` y bloqueado en `uv.lock`; `uv sync --no-dev` no lo instala.
  - `pnpm audit`: **0 vulnerabilidades** tras elevar `minimatch` de 11.0.9 a **11.0.13** (lockfile coherente); `uv audit`: **0**.
- **`CA-04` Documentación:** `LICENSE` MIT (`Copyright (c) 2026 Lino Chamorro`); `README.md` reescrito en español con funcionalidades actuales (sin «Consulta» en UI, «Proveedor LLM» ni Perfiles), arquitectura, requisitos, desarrollo local, modo producción en `http://127.0.0.1:8000`, instalador Windows con bootstrap del administrador, actualización ZIP, `Generar-Release.bat`/`build-release.py`, comandos vigentes, las 16 imágenes `imp-*` y licencia; 0 enlaces relativos/anclas rotos y 0 rutas del host.

## TDD, loops y verificación
- **Base (`5829c97`):** RED→GREEN en CA-02, L01 y L04; L02 con 3 pruebas nuevas; L03 sin cambio de comportamiento. Backend **1080+1080** (+5 skipped), frontend **755/755** (91 archivos), Gate **107/107** (108 nodos), dedicadas producción/update **3/3**.
- **Loop 1 (`ac2c8b0`, hueco de instalación limpia detectado por Architect):** el instalador no creaba administrador; se añadió el bootstrap interactivo y se reforzó `uv` para no reutilizar `uv.exe` local sin rehash. RED `2 failed, 10 passed, 2 skipped` → GREEN `21 passed, 2 skipped` con parser PowerShell OK; delta sin cambios en `backend/app` ni `frontend/src`.
- **Estáticos:** `ruff` 0; `mypy --strict` 0; `tsc` 0; `eslint` 0; `build` OK; contratos 0 drift / guardia **4/4** / 48 `operationId`; `uv audit` 0; `pnpm audit` 0; higiene 0 (P4 = 0).

## Residuales (sin `G-10`, no bloqueantes para la instalación limpia)
- `L01` LOW (Auditor): si se agota el presupuesto de tiempo de 600 s antes de procesar el siguiente archivo, el último `progress` puede traer `currentName` no vacío y `settledBatchProgress` forzaría el 100 % de forma transitoria; el resumen de `/import-review` es correcto. Diferido a endurecimiento posterior.
- `L03` LOW (Auditor, nuevo en Loop 1): `Remove-Item -Recurse` sobre un `tools/uv` preexistente que fuera junction/symlink en una carpeta destino manipulada podría seguir el reparse point; solo aplica a instalaciones en carpetas con enlaces preexistentes (la instalación limpia en carpeta nueva vacía no se ve afectada). Diferido con recomendación de guarda de reparse.
- INFO: si el bootstrap falla 3 veces, la instalación queda parcialmente copiada y sin accesos directos (recuperable borrando la carpeta destino y reintentando).

- Architect: `architect` (OpenCode Harness) · `2026-12-15`
