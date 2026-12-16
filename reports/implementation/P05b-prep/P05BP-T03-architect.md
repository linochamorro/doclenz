# P05BP-T03 — Cierre del Architect — Paquete real v1.0.0 y cierre documental

- **Bloque:** `P-05b-prep` · **Tarea:** `P05BP-T03` · **Riesgo:** 3
- **HEAD:** `ac2c8b0` · **Base:** `874d130` · **Fecha:** `2026-12-15` · **P4 = 0**
- **Dictamen:** **`PASSED`**

## Generación real (`CA-06`)
- Comando ejecutado: `uv run --project backend python tools/scripts/build-release.py --version 1.0.0` (compila frontend real con Vite y valida tipos; sin `--skip-build`).
- Resultado en `dist-releases/` (ignorado por Git, no versionado):
  | Paquete | Tamaño | SHA-256 |
  |---|---|---|
  | `doclenz-update-v1.0.0.zip` | **1 037 324 bytes** | `778addcb7bd5bd5d14a14013112db43e479cf48ab6c88cb9efea89383fa5bb77` |
  | `doclenz-installer-v1.0.0.zip` | **1 034 937 bytes** | `e53ebc666da7a8508dbd909605a773ff958d0938d85384a89516a99f12cb1260` |
- `dist-releases/` ausente de `git status` (ignorado por `.gitignore`).

## Verificación de integridad (evidencia `evidence/P05BP-T03-release-verification.txt`)
- **Update ZIP:** **114 entradas** = `manifest.json` + **113 archivos**; manifiesto `format_version=1`, `app="doclenz"`, `version="1.0.0"`; conjunto de `files` exactamente igual a las entradas del ZIP; SHA-256 y tamaño reales verificados archivo por archivo; `VERSION` empaquetado = `1.0.0\n`; **0** entradas prohibidas (`data/`, `.env`, `.backups/`, usuarios/comprobantes, `tests/`, `reports/`, `temporary/`, `.agents/`, `.pi/`, `docs/sdd/`, `IMP/`, `IMP2/`, `*.db`, `*.sqlite*`), 0 `__pycache__`/`.pyc`; `Generar-Release.bat` y `scripts/install-doclenz.ps1` ausentes.
- **Lista limpia agrupada:** raíz 3 (`VERSION`, `.env.example`, `manifest.json`); `backend/app` 94; `backend/alembic` 7 + `backend/alembic.ini` 1; `backend/pyproject.toml` 1; `backend/uv.lock` 1; `frontend/dist` 5 (`index.html`, `favicon.svg`, `login-hero.png`, `assets/index-CVmCDmhK.css`, `assets/index-DDRCc7y3.js`); `tools/dist` 2 (`Iniciar-DocLenz.bat`, `apply-update.ps1`). Lista completa de las 114 entradas en la evidencia de verificación.
- **Installer ZIP:** exactamente **4 entradas**: `Instalar-DocLenz.bat`, `scripts/install-doclenz.ps1`, `README-INSTALACION.txt` y `doclenz-update-v1.0.0.zip`; payload idéntico byte a byte (mismo SHA-256); **0** prohibidos.
- **Instalador empaquetado:** contiene `-m app.modules.auth.bootstrap` tras `alembic upgrade head` y antes de `$launcherPath`/accesos directos; fija `uv` `0.13.15` con SHA-256 oficial `acd56d3a…b5c6c`, sin `/latest/` ni `Get-Command uv`; verificación SHA-256 antes de `Expand-Archive` y `finally` de limpieza.
- **Verificación independiente:** Auditor y Tester confirmaron manifiesto, SHA-256, tamaños, 0 prohibidos, correspondencia con HEAD `ac2c8b0` y aptitud para la instalación limpia de Lino (`reports/audits/P05b-prep/P05b-prep-auditor.md` §6; `reports/implementation/P05b-prep/P05BP-T02-tester.md` §8).

## Cierre y limpieza
- `check-hygiene.py` = **0 findings (P4 = 0)**; `Test-Path temporary == False`; `Test-Path tests/.tmp == False`; 0 listeners en 8000/5173; `docs/images/` con 16 PNG `imp-*`; **0 push**; remoto vacío.
- Reportes de cierre y guía de instalación limpia en `reports/verification/P05b-prep-architect.md`; `STATE.md` y `docs/sdd/tasks.md` actualizados.

- Architect: `architect` (OpenCode Harness) · `2026-12-15`
