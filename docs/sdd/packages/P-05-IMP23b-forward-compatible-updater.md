# Paquete `P-05-IMP23b` — Blindaje definitivo del actualizador (1 solo paso a futuro, sin puentes) + paquetes limpios `v1.0.3` (instalador) y `v1.0.4` (actualización)

**Proyecto:** DocLenz (`projects/portfolio/doclenz/`)  
**Fecha:** `2026-12-17` · **Base:** `HEAD 0913c59` (`P-05-IMP23` + hotfix)  
**Objetivo:** Garantizar que cualquier actualización futura de DocLenz (`v1.0.3 → v1.0.4`, `v1.1.0`, `v2.0.0`, …) se aplique siempre en **un único paso**, sin necesitar jamás paquetes puente, aunque incorpore scripts/recursos nuevos en `tools/dist/` o lógica nueva en `apply-update.ps1`.  
**Harness ejecutor:** OpenCode Harness (`architect` orquestando `developer`, `auditor` y `tester` independientes).

---

## 1. Criterios de aceptación (`CA-01`..`CA-03`)

| CA | Requisito | Resultado verificable |
|---|---|---|
| `CA-01` | Whitelist por prefijo `tools/dist/` (nunca por nombre exacto de cada script) | En `backend/app/modules/settings/updater.py`, `tools/dist/apply-update.ps1` y `tools/dist/install-doclenz.ps1`, se acepta el prefijo `tools/dist/` (igual que `backend/app/`, `backend/alembic/` y `frontend/dist/`), excluyendo explícitamente `tools/dist/Generar-Release.bat` (solo uso local en desarrollo) y manteniendo intactos todos los bloqueos de seguridad (`data/`, `.env`, `.backups/`, `*.db`, `*.sqlite*`, `..`, symlinks/reparse points, rutas absolutas). Un paquete futuro con un archivo nuevo bajo `tools/dist/` (ej. `tools/dist/release-notes.txt` o un nuevo script/ícono) se acepta sin `422` y sin puentes. |
| `CA-02` | Ejecutar el `apply-update.ps1` **nuevo** del payload verificado | Tras verificar `manifest.json` y el SHA-256 de **todos** los archivos en `.update-staging/<job>` (subcarpeta `payload`), `launch_managed_update()` en `updater.py` ejecuta `tools/dist/apply-update.ps1` dentro de `<job_dir>` (subcarpeta `payload`) (si existe en el payload verificado y no es reparse point; fallback al `apply-update.ps1` instalado). Así cualquier lógica nueva de actualización (migraciones, modelos, accesos directos) se ejecuta automáticamente en el mismo paso. |
| `CA-03` | Verificación real 1-paso + paquetes limpios para prueba final de Lino | Prueba automatizada real en copia limpia aislada: instala `v1.0.3`, sube una boleta sintética `.png`/`.jpg` (`201`), ejecuta Evals (`201`), aplica `doclenz-update-v1.0.4.zip` en **1 solo paso** (verificando que se ejecuta el `apply-update.ps1` del payload y que se copia un archivo nuevo bajo `tools/dist/` sin `422`), reinicia silenciosamente sin consola y confirma `DocLenz v1.0.4` en `GET /api/v1/health` y en el Footer con BD/comprobantes/usuarios/`.env` intactos. En `dist-releases/` (no versionado) se dejan limpios y listos los 2 paquetes exactos para Lino: `doclenz-installer-v1.0.3.zip` (instalación limpia) y `doclenz-update-v1.0.4.zip` (actualización en 1 paso). |

---

## 2. Especificación técnica

### `CA-01` — Prefijo `tools/dist/` con exclusión de `Generar-Release.bat`
- **`backend/app/modules/settings/updater.py`:**
  - Mover `tools/dist/` a `UPDATE_WHITELIST_PREFIXES = ("backend/app/", "backend/alembic/", "frontend/dist/", "tools/dist/")`.
  - Mantener `UPDATE_WHITELIST_EXACT = frozenset({"VERSION", "backend/alembic.ini", "backend/pyproject.toml", "backend/uv.lock", ".env.example"})`.
  - Bloquear explícitamente `tools/dist/Generar-Release.bat` (case-insensitive) dentro de `_is_whitelisted_path` / `_is_protected_path` para que nunca pueda distribuirse ni aplicarse en instalaciones finales.
- **`tools/dist/apply-update.ps1` y `tools/dist/install-doclenz.ps1`:**
  - Aplicar exactamente la misma regla: prefijo `tools/dist/` permitido y `tools/dist/Generar-Release.bat` rechazado (case-insensitive), manteniendo todos los demás bloqueos.
- **`tools/scripts/build-release.py`:**
  - Empaquetar todos los archivos permitidos de `tools/dist/` (excluyendo `Generar-Release.bat`, `Instalar-DocLenz.bat` e `install-doclenz.ps1`, que solo van en el instalador exterior, no en el payload de actualización).
  - Asegurar que la generación de paquetes de prueba (`--version 1.0.4 --skip-build`) funciona limpio sin contaminar `VERSION` del repo (o documentando exactamente cómo se generó `v1.0.4` para la prueba de Lino).

### `CA-02` — Ejecución del `apply-update.ps1` del payload verificado
- **`backend/app/modules/settings/updater.py` (`launch_managed_update`):**
  - Resolver `staged_script = job_dir / "payload" / "tools" / "dist" / "apply-update.ps1"`.
  - Si `staged_script.is_file() and not _is_reparse_point(staged_script)` (y confinado dentro de `job_dir`), ejecutar `staged_script`; de lo contrario usar el `app_root / "tools" / "dist" / "apply-update.ps1"` existente.
  - **Cuidado crítico en Windows al limpiar `$job` al final de `apply-update.ps1`:** como PowerShell estará ejecutando `apply-update.ps1` desde dentro de `$job\payload\tools\dist\apply-update.ps1`, al final del script PowerShell ya cargó el archivo en memoria (PowerShell lee el `.ps1` completo antes de ejecutarlo), pero comprobar en la prueba real Windows que `Remove-Item -LiteralPath $job -Recurse -Force` (con `try/catch` o reintento breve) borra `$job` sin fallar ni bloquear el relanzamiento de `Iniciar-DocLenz.vbs`!

### `CA-03` — Paquetes finales limpios para la prueba de Lino en el disco `C:` (carpeta `DocLenz`)
- Limpiar `dist-releases/` de artefactos viejos (`v1.0.0`, `v1.0.1`, `v1.0.2`, `bridge`) y generar exactamente los **2 paquetes de prueba** (no versionados):
  1. **`dist-releases/doclenz-installer-v1.0.3.zip`** — Instalador limpio candidato final (`v1.0.3`, con whitelist `tools/dist/`, ejecución del worker nuevo del payload, provisión automática OCR + FastEmbed, lanzador silencioso `.vbs` sin consola y «Detener DocLenz»).
  2. **`dist-releases/doclenz-update-v1.0.4.zip`** — Paquete de actualización real (`v1.0.4`) para probar en 1 solo paso `v1.0.3 → v1.0.4` sobre la instalación limpia de DocLenz en el disco `C:` (sin puentes).
- Confirmar que el código versionado del repositorio queda en `1.0.3` limpio (`VERSION`, `pyproject.toml`, `uv.lock`, `frontend/package.json`), sin residuos de `v1.0.4` en el árbol Git.

---

## 3. Plan de tareas (`IMP23B-T01`..`IMP23B-T02`)

1. **`IMP23B-T01` (Developer — Whitelist `tools/dist/` + worker del payload + TDD):**
   - Implementar `CA-01` y `CA-02` en `updater.py`, `apply-update.ps1`, `install-doclenz.ps1` y `build-release.py`.
   - TDD (RED → GREEN):
     - Un ZIP con un archivo nuevo bajo `tools/dist/` es aceptado por `inspect` y `apply` (sin `422`), mientras `tools/dist/Generar-Release.bat` y rutas protegidas siguen rechazados.
     - `launch_managed_update()` selecciona `job_dir/payload/tools/dist/apply-update.ps1` (verificado por SHA-256) antes que el instalado.
     - Prueba real Windows `managed=True` ejecutando el worker desde `job_dir/payload/tools/dist/apply-update.ps1`, limpiando `$job` sin error y relanzando silenciosamente (`1.0.3 → 1.0.4`, comprobantes/`.env`/usuarios intactos).
2. **`IMP23B-T02` (Auditor + Tester independientes + Paquetes limpios `v1.0.3` / `v1.0.4` + Cierre):**
   - Auditoría independiente (`reports/audits/IMP23b/IMP23b-auditor.md`): 0 CRITICAL/HIGH/MEDIUM (seguridad de whitelist `tools/dist/`, exclusión de `Generar-Release.bat`, ejecución confinada del worker del payload ya verificado por SHA-256).
   - Tester independiente: prueba real del ciclo completo (`v1.0.3` limpio → boleta 201 + Evals 201 → actualización `1.0.4` en 1 paso → verificación `DocLenz v1.0.4` en Footer/Sistema y datos intactos) + suites completas (backend canónico+invertido, frontend, Gate E2E Human-Like 100 % `PASSED`, `ruff`, `mypy --strict`, `tsc`, `eslint`, `build`, `uv audit`, `pnpm audit`, contratos `0` drift / guardia `4/4`).
   - Dejar en `dist-releases/` (no versionado) únicamente `doclenz-installer-v1.0.3.zip` y `doclenz-update-v1.0.4.zip` con tamaños y SHA-256 en `reports/verification/P05-IMP23b-architect.md` + guía directa para Lino.
   - `check-hygiene.py = 0 (P4 = 0)`, `0` listeners, `temporary/` y `tests/.tmp/` ausentes, `0` `git push`.

---

## 4. Restricciones y gates obligatorios

- **NO tocar la instalación real de DocLenz de Lino en el disco `C:`.**
- **`temporary/` y `tests/.tmp/` ausentes al cierre.**
- **`G-12` CERRADO:** prohibido configurar remoto o ejecutar `git push`.
- **Sin Docker (`G-7`), sin APIs LLM reales (`G-5`), 100 % datos sintéticos.**
- **`check-hygiene.py = 0 (P4 = 0)`**, `0` listeners al cierre, `dist-releases/` no versionado.
