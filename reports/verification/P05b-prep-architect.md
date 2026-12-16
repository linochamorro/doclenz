# P-05b-prep — Cierre del bloque (Architect) y guía paso a paso para la instalación limpia de Lino

**Bloque:** `P-05b-prep` — Saneamiento integral (`G-11`), endurecimiento del instalador, deuda LOW prioritaria y candidata `v1.0.0` con paquete de instalación listo para prueba real.
**Paquete:** `docs/sdd/packages/P-05b-prep-cleanup-hardening-v1-rc.md` · **Tareas:** `P05BP-T01`..`P05BP-T03`.
**Harness:** OpenCode · **Fecha:** `2026-12-15` · **HEAD:** `ac2c8b0` · **P4 = 0**.
**Dictamen:** **`CONFORME / PASSED`** (`CA-01`..`CA-06`), con **0 CRITICAL / 0 HIGH / 0 MEDIUM** del Auditor.

---

## 1. Resultado por criterio

| CA | Criterio | Veredicto |
|---|---|---|
| `CA-01` | Limpieza integral y `G-11` (`temporary/`, `tests/.tmp/`, 14 PNG obsoletos) | **PASSED** |
| `CA-02` | `uv` fijado con SHA-256, `Generar-Release.bat`, frontend `1.0.0` | **PASSED** |
| `CA-03` | Deuda `L01`–`L04` de IMP19, `playwright` a dev, `pnpm audit` 0 | **PASSED** |
| `CA-04` | `LICENSE` MIT y `README.md` v1.0.0 limpio y exacto | **PASSED** |
| `CA-05` | Auditoría F05-T05 pre-release y verificación sin `temporary/` | **PASSED** |
| `CA-06` | Paquetes reales `doclenz-installer-v1.0.0.zip` y `doclenz-update-v1.0.0.zip` | **PASSED** |

---

## 2. Qué se entregó

1. **Limpieza:** `temporary/` (50 entradas) y `tests/.tmp/` eliminados físicamente (`Test-Path` = `False`). Retirados los 14 PNG obsoletos; se conservan las 16 capturas vigentes `imp-01..imp-08` claro/oscuro. Todo compila y el Gate E2E pasa al 100 % sin `temporary/`.
2. **Instalador endurecido:** `tools/dist/install-doclenz.ps1` fija `uv` **0.13.15**, descarga el ZIP oficial fijado, verifica su SHA-256 (`acd56d3a…b5c6c`) antes de extraer, recrea `tools/uv` desde lo verificado y, tras las migraciones, ejecuta el **bootstrap interactivo del primer administrador** (usuario, nombre visible, email opcional y contraseña de 12+ caracteres dos veces; hasta 3 intentos, sin guardar credenciales) antes de crear `Iniciar-DocLenz.bat` y los accesos directos. `tools/dist/Generar-Release.bat` permite generar paquetes con doble clic (por defecto la versión de `VERSION`), y queda excluido de ambos ZIP. `frontend/package.json` sincronizado a `1.0.0`.
3. **Deuda LOW y dependencias:** el fallback de importación ya no reenvía a `import-folder` tras una respuesta 2xx (solo 404/405); pruebas backend del stream para 401/403/503; comentarios de `EvalsView` actualizados; parada temprana con avance parcial traducido; `playwright` declarado en `dev` (excluido por `uv sync --no-dev`); **`pnpm audit` 0** (minimatch 11.0.13) y `uv audit` 0.
4. **Documentación:** `LICENSE` MIT y `README.md` reescrito (funcionalidades actuales, modo producción en `http://127.0.0.1:8000`, instalación con `Instalar-DocLenz.bat`, actualización ZIP desde Configuración, comandos, imágenes y licencia), con 0 enlaces rotos y 0 referencias a funciones retiradas.

---

## 3. Calidad y verificación independiente

- **Runtime verificado en `5829c97`** (idéntico en `backend/app` y `frontend/src` a `ac2c8b0`):
  - Backend canónico **1080 passed, 5 skipped** e invertido **1080 passed, 5 skipped** (3 skips preexistentes + 2 de symlinks locales; junctions reales sí probadas).
  - Frontend **755/755** (91 archivos).
  - **Gate E2E Human-Like: 107/107 escenarios PASSED (108 nodos pytest)**, 0 `pageerror`, 0 HTTP 5xx, teardown 0 listeners; ejecutado **sin `temporary/`**.
  - **Producción `:8000` + actualización ZIP: 3/3 PASSED** (`frontend/dist` real, CORS/CSRF/traversal, release builder/instalador y actualización aislada `1.0.0 → 1.0.1` con datos preservados).
  - `ruff`, `mypy --strict`, `tsc`, `eslint`, `build` en 0; contratos 0 drift / guardia 4/4 / 48 `operationId`; `uv audit` 0; `pnpm audit` 0.
- **Recheck final en `ac2c8b0`** (delta solo instalador/README/tests): focal + contratos + guardia **21 passed, 2 skipped**, parser PowerShell `PARSE_OK`, dedicada producción/update **3/3 PASSED**, paquetes finales verificados por Tester y Auditor, higiene 0, `temporary/` y `tests/.tmp/` ausentes.
- **Auditor:** `reports/audits/P05b-prep/P05b-prep-auditor.md` — **READY_WITH_CONCERNS, 0 CRITICAL / 0 HIGH / 0 MEDIUM**; `pnpm audit` 0 y `uv audit` 0 dictaminados; `L02` cerrado en `ac2c8b0`.
- **Tester:** `CONFORME` sobre `5829c97` y confirmación final `CONFORME` sobre `ac2c8b0`.
- **Higiene/teardown:** `check-hygiene.py = 0 (P4 = 0)`; 0 listeners en 8000/5173; `Test-Path temporary == False`; `Test-Path tests/.tmp == False`; `docs/images/` con 16 PNG `imp-*`; `dist-releases/` no versionado; **0 push**.

---

## 4. Paquetes listos en `dist-releases/` (no versionados)

| Archivo | Tamaño | SHA-256 |
|---|---|---|
| `doclenz-installer-v1.0.0.zip` | **1 034 937 bytes** | `e53ebc666da7a8508dbd909605a773ff958d0938d85384a89516a99f12cb1260` |
| `doclenz-update-v1.0.0.zip` | **1 037 324 bytes** | `778addcb7bd5bd5d14a14013112db43e479cf48ab6c88cb9efea89383fa5bb77` |

- **Update:** `manifest.json` + 113 archivos (114 entradas), `format_version=1`, `app="doclenz"`, `version="1.0.0"`, `VERSION` empaquetado `1.0.0`; **0** archivos prohibidos (`data/`, `.env`, `.backups/`, usuarios/comprobantes, pruebas, reportes, `temporary/`, `*.db`, `*.sqlite*`, `__pycache__`).
- **Installer:** 4 entradas exactas (`Instalar-DocLenz.bat`, `scripts/install-doclenz.ps1`, `README-INSTALACION.txt` y el update ZIP embebido idéntico byte a byte).
- Copia los ZIP desde `dist-releases/` para la prueba; no los añadas a Git (ya están ignorados).

---

## 5. Guía paso a paso — Instalación limpia en disco `C:` y actualización

> **Requisitos:** Windows 10/11 de 64 bits con PowerShell 5.1+, conexión a internet en la primera instalación (descarga `uv 0.13.15` verificado, Python 3.12 y dependencias). No requiere permisos de administrador ni Node.js. No uses la carpeta del repositorio de desarrollo.

1. **Prepara el instalador:** copia `dist-releases/doclenz-installer-v1.0.0.zip` a una carpeta temporal (por ejemplo, una carpeta nueva en el Escritorio o dentro de `%LOCALAPPDATA%`) y descomprímelo allí. Debe contener `Instalar-DocLenz.bat`, `scripts/install-doclenz.ps1`, `README-INSTALACION.txt` y `doclenz-update-v1.0.0.zip`.
2. **Ejecuta `Instalar-DocLenz.bat`** con doble clic. Si Windows/SmartScreen pide confirmación de un script local, elige permitir.
3. **Elige la carpeta destino en disco `C:`:** en el diálogo, selecciona la unidad `C:` y crea (botón «Nueva carpeta») o elige una carpeta llamada `DocLenz` en la raíz del disco. El asistente rechaza la raíz de la unidad, carpetas del sistema y carpetas de desarrollo, y no sobrescribe una instalación existente. Si Windows no te permitiera crear una carpeta en la raíz del disco por política del equipo, elige una carpeta `DocLenz` dentro de tu perfil de usuario (por ejemplo, `%LOCALAPPDATA%\DocLenz`).
4. **Espera la instalación:** el asistente verifica el manifiesto y los SHA-256 del payload, descarga y verifica `uv 0.13.15` (SHA-256 oficial antes de extraer), instala Python 3.12 aislado y dependencias con `uv sync --no-dev`, crea `data/documents`, escribe `.env` con un secreto aleatorio y aplica las migraciones Alembic. Puede tardar varios minutos la primera vez.
5. **Crea el administrador inicial:** el asistente te pedirá en la consola:
   - `Admin username:` (por ejemplo `admin` o tu usuario preferido),
   - `Admin display name:` (por ejemplo `Lino`),
   - `Admin email (optional):` (puedes pulsar Enter),
   - `Admin password (12+ characters):` y `Confirm admin password:` (mínimo 12 caracteres; no se muestran al escribir).
   Si hay un error, permite hasta 3 intentos. La contraseña no se guarda en scripts ni logs.
6. **Finaliza:** al terminar se crean `Iniciar-DocLenz.bat` y los accesos directos **DocLenz** en el Escritorio y el Menú Inicio. En la carpeta destino puedes comprobar que existen `VERSION` (`1.0.0`), `.env`, `data/documents`, `backend/.venv`, `tools/uv/uv.exe` y este README de instalación.
7. **Inicia DocLenz:** abre el acceso directo **DocLenz** o ejecuta `Iniciar-DocLenz.bat`. Se comprueba `http://127.0.0.1:8000/api/v1/health`, se inicia el servicio si hace falta y se abre `http://127.0.0.1:8000` en el navegador.
8. **Verifica la aplicación:** inicia sesión con el administrador del paso 5. En **Configuración → Sistema → Actualización del sistema** debe verse «Versión actual: v1.0.0». Prueba crear/importar un comprobante sintético, crear un respaldo, descargarlo y eliminarlo; verifica que los datos quedan guardados tras reiniciar con el acceso directo.
9. **Prueba la actualización ZIP:** ten a mano `doclenz-update-v1.0.0.zip` (o un ZIP de versión posterior si existe). En **Configuración → Sistema → Actualización del sistema** pulsa «Seleccionar archivo .zip», elige el ZIP y revisa la tarjeta de verificación (versión actual → versión nueva, número de archivos y «Integridad SHA-256 verificada»; si aplicas el mismo `1.0.0`, avisará de que es la misma versión, lo cual es esperado en esta prueba). Pulsa «Aplicar actualización», lee la confirmación (se creará un respaldo preventivo y se conservan comprobantes, usuarios y configuración) y confirma. Si el servicio se reinicia, la pantalla esperará a que vuelva y confirme la versión. Comprueba después que `.env` y tus datos siguen iguales y que apareció un respaldo preventivo en `data/documents/.backups/`.
10. **Rechazos que puedes probar (opcional):** intenta subir un `.zip` con `data/` o `.env` o un archivo dañado; la inspección debe rechazarlo con un mensaje claro sin modificar `VERSION`, `.env` ni tus datos.
11. **Si algo falla:** captura el mensaje de la consola (sin compartir contraseñas ni datos de comprobantes reales); si el fallo deja la carpeta destino a medio instalar y sin accesos directos, bórrala y repite la instalación en una carpeta nueva.

---

## 6. Residuales no bloqueantes (sin `G-10`)

- `L01` LOW: si un lote agota el presupuesto de tiempo de 600 s justo antes de procesar el siguiente archivo, la UI podría mostrar el 100 % de forma transitoria; el resumen final de Revisión de lote es correcto. Diferido a endurecimiento posterior.
- `L03` LOW: `Remove-Item -Recurse` sobre un `tools/uv` preexistente que fuese junction/symlink en una carpeta destino manipulada podría seguir el enlace; no afecta a una instalación limpia en carpeta nueva vacía. Recomendado guardar reparse points antes de borrar.
- INFO: si el bootstrap falla 3 veces, la instalación queda parcialmente copiada y sin accesos directos (recuperable borrando la carpeta destino y reintentando).
- Deuda heredada y futura publicación GitHub (`G-12` sigue **CERRADO**; no se configuró remoto ni se hizo push) quedan para la revisión posterior de Lino/CTO.

---

## 7. Firma

- Architect: `architect` (OpenCode Harness) · `2026-12-15`
- Datos sintéticos · Sin Docker · Sin LLM reales · `temporary/` eliminado (`G-11`) · Sin `git push` (`G-12`)
