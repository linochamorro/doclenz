# Paquete `P-05b-prep` — Saneamiento integral, endurecimiento de instalador (`v1.0.0`) y generación del paquete de instalación de prueba (sin `git push`)

**Proyecto:** DocLenz (`projects/portfolio/doclenz/`)  
**Fecha:** `2026-12-15` · **Base:** `HEAD 874d130` (`P-05-IMP20` aprobado por CTO)  
**Autorización de Lino (`2026-12-15`):**
- Limpiar todos los archivos innecesarios y dejar el repositorio listo como candidata **`v1.0.0`** (incluyendo borrado físico de `temporary/` — **`G-11` autorizado**).
- Generar el paquete de instalación `dist-releases/doclenz-installer-v1.0.0.zip` (y `doclenz-update-v1.0.0.zip`) para que Lino realice una **instalación limpia real en disco `C:`** y posteriormente pruebe una actualización ZIP real antes de cerrar definitivamente `v1.0.0` y publicar en GitHub.
- **Gate `G-12` (`git push` / GitHub) PERMANECE CERRADO** en este paquete. Prohibido crear remoto o hacer push.

**Harness ejecutor:** OpenCode Harness (`architect` orquestando `developer`, `designer`, `auditor` y `tester` independientes).

---

## 1. Objetivo y criterios de aceptación (`CA-01`..`CA-06`)

| CA | Alcance | Resultado verificable |
|---|---|---|
| `CA-01` | Limpieza integral y `G-11` (`temporary/`) | `temporary/` eliminado físicamente (`Test-Path temporary == False`); `tests/.tmp/` eliminado; los 14 PNG obsoletos `docs/images/01-home-*.png`..`07-settings-*.png` eliminados (conservando solo las capturas vigentes referenciadas en `README.md`, y verificando que ningún enlace del `README.md` quede roto). Todo compila y pasa 100 % de pruebas sin `temporary/`. |
| `CA-02` | Endurecimiento del instalador (`L02`) + lanzador cómodo `Generar-Release.bat` | `tools/dist/install-doclenz.ps1` fija versión explícita de `uv` (pinning) con verificación SHA-256 oficial (no descarga `latest` sin verificar). Se añade `tools/dist/Generar-Release.bat` (solo uso local en desarrollo, excluido del ZIP de actualización/instalación) para generar releases con doble clic sin comandos largos. `frontend/package.json` sincronizado a `1.0.0`. |
| `CA-03` | Remediación de deuda `LOW` prioritaria + dependencias | Cerrar `L01`–`L04` de `IMP19` (evitar reimportación duplicada en fallback no-NDJSON, pruebas del stream 401/403/503, comentarios en `EvalsView.tsx`), mover `playwright` a dependencia `dev` si estaba en runtime, y remediar/evaluar `pnpm audit` `LOW` (`minimatch` dev) con dictamen de Auditor (`0` CRITICAL/HIGH/MEDIUM). |
| `CA-04` | Documentación de producto `v1.0.0` (`LICENSE` + `README.md`) | Añadir `LICENSE` (MIT) en raíz y actualizar `README.md` limpio y profesional (arquitectura actual, modo producción local en `:8000`, guía de instalación con `Instalar-DocLenz.bat` y actualización vía `.zip` desde Configuración, 0 erratas, 0 referencias a funciones retiradas como «Proveedor LLM» o «Consulta» en UI). |
| `CA-05` | Auditoría global previa a release (`F05-T05` pre-release) + verificación completa | Auditoría independiente (`reports/audits/P05b-prep/P05b-prep-auditor.md`): 0 secretos, 0 rutas del host (`P4 = 0`), 0 CRITICAL/HIGH/MEDIUM, seguridad del instalador y actualizador, verificación de que los ZIP generados no contienen `data/`, `.env`, usuarios ni comprobantes. Gate E2E Human-Like 100 % `PASSED`, backend canónico+invertido, frontend, contratos `0` drift / guardia `4/4`, `ruff`, `mypy --strict`, `tsc`, `eslint`, `build`, `uv audit`. |
| `CA-06` | Generación real del paquete de instalación `v1.0.0` para prueba de Lino | Ejecutar `build-release.py --version 1.0.0` dejando listos en `dist-releases/` (no versionado en Git): `doclenz-installer-v1.0.0.zip` y `doclenz-update-v1.0.0.zip`, con verificación de `manifest.json`, SHA-256, tamaño y lista limpia de archivos en el reporte de cierre para que Lino pueda instalar de inmediato en una carpeta de la unidad C. |

---

## 2. Plan de tareas (`P05BP-T01`..`P05BP-T03`)

1. **`P05BP-T01` (Developer — Limpieza `G-11`, endurecimiento `L02`, deuda `LOW` y `LICENSE`/`README`):**
   - Eliminar físicamente `temporary/` (`G-11` autorizado por Lino), `tests/.tmp/` y los 14 PNG obsoletos `01-home-*.png`..`07-settings-*.png` de `docs/images/` (comprobar primero que `README.md` y tests no los referencian; si alguna prueba los referencia, actualizarla a las capturas vigentes `imp-01-*`..`imp-08-*`).
   - Endurecer `tools/dist/install-doclenz.ps1` fijando versión concreta de `uv` (ej. `0.5.x` / versión estable actual) y validando el hash SHA-256 del `.zip` oficial descargado de GitHub Releases de `astral-sh/uv` antes de extraerlo.
   - Crear `tools/dist/Generar-Release.bat` (pide la versión por defecto desde `VERSION`, llama a `uv run --project backend python tools/scripts/build-release.py --version <VER>` y abre `dist-releases/`). Confirmar que `build-release.py` excluye `Generar-Release.bat` de los paquetes distribuidos.
   - Sincronizar `frontend/package.json` a `"version": "1.0.0"`.
   - Cerrar `L01`–`L04` de `IMP19`, mover `playwright` a `dev` si corresponde, revisar/actualizar `minimatch` (`pnpm audit`) sin romper lint/tests.
   - Añadir `LICENSE` (MIT) y pulir `README.md` para `v1.0.0`.
2. **`P05BP-T02` (Auditor + Tester independientes — `F05-T05` pre-release + Gate E2E sin `temporary/`):**
   - Auditoría independiente (`reports/audits/P05b-prep/P05b-prep-auditor.md`) cubriendo seguridad del repositorio, `install-doclenz.ps1` (pinning + SHA-256), `build-release.py`, `updater.py`, `pnpm audit`/`uv audit`, y limpieza total (`Test-Path temporary == False`, `P4 = 0`, 0 secretos).
   - Tester independiente ejecutando suites completas (backend canónico+invertido, frontend, contratos `0` drift / guardia `4/4`, Gate E2E Human-Like 100 % `PASSED` sin `temporary/` ni `tests/.tmp/`, y verificación real de producción `:8000`).
3. **`P05BP-T03` (Build de paquetes `v1.0.0` + Cierre documental local sin push):**
   - Ejecutar `uv run --project backend python tools/scripts/build-release.py --version 1.0.0`.
   - Verificar que `dist-releases/doclenz-installer-v1.0.0.zip` y `dist-releases/doclenz-update-v1.0.0.zip` existen, tienen `manifest.json` + SHA-256 válidos, 0 archivos prohibidos y **no aparecen en `git status`** (ignorados por `.gitignore`).
   - Ejecutar `python tools/scripts/check-hygiene.py` (`0 findings, P4 = 0`), teardown `0` listeners, `0` `git push`.
   - Entregar cierre con instrucciones exactas para la prueba de instalación limpia de Lino en disco `C:` en `reports/verification/P05b-prep-architect.md`, actualizar `STATE.md` y `docs/sdd/tasks.md`, y hacer commit local limpio.

---

## 3. Restricciones y gates obligatorios

- **`G-11` AUTORIZADO:** eliminar físicamente `temporary/` y comprobar `Test-Path temporary == False`.
- **`G-12` CERRADO:** prohibido configurar remoto o ejecutar `git push`.
- **Sin Docker (`G-7`), sin APIs LLM reales (`G-5`), 100 % datos sintéticos.**
- **Regla «sin reportes, no hay commit»** y **`check-hygiene.py = 0 (P4 = 0)`** antes de cada commit.
