# P-05-IMP21 — Cierre del bloque (Architect) y guía para la actualización `v1.0.0 → v1.0.1` de Lino

**Bloque:** `P-05-IMP21` — Edición de datos de cuenta (nombre visible, usuario y correo) en Configuración → Personal + release `v1.0.1` con paquete real de actualización.
**Paquete:** `docs/sdd/packages/P-05-IMP21-profile-edit-and-v1-0-1-update.md` · **Tareas:** `IMP21-T01`..`IMP21-T03`.
**Harness:** OpenCode · **Fecha:** `2026-12-16` · **HEAD:** `4014b69` (producto) + commit de cierre E2E · **P4 = 0**.
**Dictamen:** **`CONFORME / PASSED`** (`CA-01`..`CA-03`), con **0 CRITICAL / 0 HIGH / 0 MEDIUM** del Auditor.

---

## 1. Resultado por criterio

| CA | Criterio | Veredicto |
|---|---|---|
| `CA-01` | `PATCH api/v1/auth/me` seguro (nombre, usuario, correo; sin escalada; CSRF; `409 USERNAME_TAKEN`) | **PASSED** |
| `CA-02` | Formulario «Datos de la cuenta» en Configuración → Personal + refresco inmediato del Topbar | **PASSED** |
| `CA-03` | Versión `1.0.1` y paquetes reales `doclenz-update-v1.0.1.zip` / `doclenz-installer-v1.0.1.zip` | **PASSED** |

---

## 2. Qué se entregó

1. **Backend y contratos:** `PATCH api/v1/auth/me` con `ProfileUpdate` (`extra="forbid"`): permite cambiar `display_name`, `username` y `email` (correo vacío se borra), valida longitudes/formatos, rechaza payload vacío con `422 EMPTY_UPDATE`, bloquea `role`/`is_active`/`password_hash`/`session_version`/`id` con 422 sin mutar, comprueba duplicados de usuario/correo sin distinguir mayúsculas (`409 USERNAME_TAKEN` / `409 EMAIL_TAKEN`) sin filtrar datos de terceros, exige CSRF con cookie y **no invalida la sesión activa** al cambiar el nombre de usuario. OpenAPI y `schema.ts` regenerados (**0 drift**, guardia 4/4, **49 `operationId`**).
2. **Frontend:** en **Configuración → Personal** aparece **«Datos de la cuenta»** encima de «Cambiar contraseña», con campos **Nombre visible**, **Usuario** y **Correo electrónico** (opcional), precargados, con validación ES/EN, botón «Guardar datos», estados independientes y mensajes específicos para usuario/correo en uso. Al guardar, `AuthProvider` actualiza el usuario y la caché de sesión: el **Topbar muestra el nuevo nombre al instante sin recargar la página**. Funciona para `admin` y `user`, en Claro/Oscuro y 360 px sin overflow.
3. **Versión `1.0.1`:** `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` y `frontend/package.json` sincronizados; `README.md` con referencias actuales de versión y enlaces válidos.

---

## 3. Calidad y verificación independiente

- **Gate E2E Human-Like: 108/108 escenarios PASSED — 109 nodos pytest**, 0 `pageerror`, 0 HTTP 5xx, 0 muletas, teardown 0 listeners; `S107` cubre «Datos de la cuenta» en vivo para admin y user (validaciones, PATCH real, Topbar instantáneo, persistencia, borrado de correo, `USERNAME_TAKEN`/`EMAIL_TAKEN`, 422 de escalada, 401/403 CSRF, sesión viva tras cambiar username).
- **Producción `:8000` + actualización real `1.0.0 → 1.0.1`: 4/4 PASSED** con los ZIP reales, y **4/4 PASSED** en la rama forzada sin `dist-releases/` (generados en workdir aislado). Aplicación real aislada: `VERSION=1.0.1`, UI «Versión actual: v1.0.1» tras recarga, `.env`, centinela, usuarios y documentos intactos, respaldo preventivo y staging limpio.
- Backend **1121+1121** (+5 skipped); frontend **771/771** (92 archivos); `ruff`, `mypy --strict` (99), `tsc`, `eslint`, `build` en 0; `uv lock --check` OK; contratos 0 drift/guardia 4/4/49 `operationId`; `uv audit` 0; `pnpm audit` 0.
- **Auditor:** `reports/audits/IMP21/IMP21-auditor.md` — **READY_WITH_CONCERNS, 0 CRITICAL / 0 HIGH / 0 MEDIUM**, `CA-01`/`CA-02`/`CA-03` conformes; `L01` (test dependiente de `dist-releases/`) **cerrado** con la rama temporal; solo INFO (`I01` narrativa de píxeles con overflow 0, `I02` árbol compartido) sin impacto.
- **Tester:** `CONFORME` sobre `4014b69` (reporte `IMP21-T03-tester.md` §1–§7).
- **Higiene/teardown:** `check-hygiene.py = 0 (P4 = 0)`; 0 listeners en 8000/5173; `Test-Path temporary == False`; `Test-Path tests/.tmp == False`; `docs/images/` 16 PNG `imp-*`; `dist-releases/` no versionado; **0 push** (`G-12` cerrado).

---

## 4. Paquete listo para la prueba de Lino (`dist-releases/`, no versionado)

| Archivo | Tamaño | SHA-256 |
|---|---|---|
| `doclenz-update-v1.0.1.zip` | **1 039 829 bytes** | `a53acfec614b01832110036daa199cae66ea279268d4ca9f402379e2c325341e` |
| `doclenz-installer-v1.0.1.zip` | **1 037 470 bytes** | `8ccd4358ab1044828f1e114c3899e9f7d895a33640e3f6014923a054434e4ead` |

- **Update:** `manifest.json` + 113 archivos (114 entradas), `format_version=1`, `app="doclenz"`, `version="1.0.1"`, `VERSION` empaquetado `1.0.1`, SHA-256/tamaños reales, **0** archivos prohibidos (`data/`, `.env`, `.backups/`, usuarios/comprobantes, `tests/`, `reports/`, `temporary/`, `*.db`, `*.sqlite*`, `__pycache__`), sin `Generar-Release.bat`.
- **Installer:** 4 entradas exactas (`Instalar-DocLenz.bat`, `scripts/install-doclenz.ps1`, `README-INSTALACION.txt`, `doclenz-update-v1.0.1.zip`), payload idéntico byte a byte, bootstrap de administrador y `uv 0.13.15` fijado con SHA-256. Los ZIP `v1.0.0` siguen coexistiendo en `dist-releases/` por si se necesitan.
- Copia `dist-releases/doclenz-update-v1.0.1.zip` a una ubicación accesible para el navegador (por ejemplo, una carpeta de Descargas o el Escritorio) antes de seleccionarlo en la aplicación. No lo añadas a Git.

---

## 5. Guía paso a paso — Actualizar tu instalación `v1.0.0` a `v1.0.1` (disco `C:`, carpeta `DocLenz`)

1. **(Opcional) Confirma el paquete:** en Windows PowerShell, sobre el archivo copiado, ejecuta `Get-FileHash -Algorithm SHA256` y comprueba que coincide con `a53acfec614b01832110036daa199cae66ea279268d4ca9f402379e2c325341e` y que pesa `1 039 829` bytes.
2. **Arranca tu DocLenz `v1.0.0`:** abre el acceso directo **DocLenz** del Escritorio/Menú Inicio (o ejecuta `Iniciar-DocLenz.bat` en la carpeta `DocLenz` del disco `C:`). Se abrirá `http://127.0.0.1:8000`.
3. **Entra como administrador** con el usuario y contraseña que creaste en la instalación.
4. **Comprueba la versión actual:** ve a **Configuración → Sistema → Actualización del sistema**; debe mostrar «Versión actual: v1.0.0».
5. **Selecciona la actualización:** pulsa «Seleccionar archivo .zip» y elige `doclenz-update-v1.0.1.zip`. DocLenz inspecciona el archivo y muestra la tarjeta de verificación: `v1.0.0 → v1.0.1`, número de archivos (113), tamaño y «Integridad SHA-256 verificada». Si el archivo está dañado o manipulado, debe rechazarlo sin cambiar nada.
6. **Aplica la actualización:** pulsa «Aplicar actualización». Lee el diálogo de confirmación (se creará un respaldo preventivo automático y se conservarán tus comprobantes, usuarios y configuraciones locales) y confirma.
7. **Espera el reinicio gestionado:** al estar instalado con `DOCLENZ_MANAGED_RESTART=1`, la aplicación mostrará «Aplicando actualización y reiniciando DocLenz…» y sondeará `/api/v1/health` hasta que el servicio vuelva y confirme la versión nueva. No cierres la consola/servicio manualmente; el actualizador espera al cierre, aplica los archivos, ejecuta migraciones si hicieran falta, limpia el staging y relanza `Iniciar-DocLenz.bat`. Si el navegador pierde la conexión un momento, vuelve a abrir `http://127.0.0.1:8000` tras unos segundos.
8. **Verifica el resultado:**
   - En **Configuración → Sistema → Actualización del sistema** debe verse **«Versión actual: v1.0.1»**.
   - Tus comprobantes, usuarios y configuración siguen iguales; `.env` y `data/` no se han tocado.
   - En la carpeta `data/documents/.backups/` aparece un respaldo preventivo nuevo (`doclenz-backup-AAAAMMDD-XX.zip`).
   - La carpeta `.update-staging/` de la instalación debe estar vacía/eliminada.
9. **Prueba la edición de datos de cuenta:** ve a **Configuración → Personal**. Verás **«Datos de la cuenta»** encima de «Cambiar contraseña» con **Nombre visible**, **Usuario** y **Correo electrónico** (opcional). Cambia tu nombre visible y pulsa «Guardar datos»; el **nombre del Topbar debe cambiar al instante sin recargar**. Recarga la página y comprueba que persiste. Prueba también a borrar el correo (déjalo vacío) y a poner un usuario ya existente (debe avisar «Ese nombre de usuario ya está en uso.»). Si creas o usas un usuario `user`, debe ver y usar el mismo formulario.
10. **Si algo falla:** captura el mensaje visible y el contenido de `update-error.log` si apareciera en la carpeta de staging (sin compartir contraseñas ni datos de comprobantes reales). No borres `data/` ni `.env`; el respaldo preventivo permite recuperar el estado anterior desde **Configuración → Sistema → Recuperación**.

---

## 6. Pendientes no bloqueantes

- INFO `I01`: diferencia narrativa de 318 vs 286 px en una captura del reporte Designer (ambas con overflow 0); sin impacto funcional.
- INFO `I02`: árbol de trabajo compartido con `.pi/` preexistente; sin hallazgos de higiene; `tests/.tmp/` y `temporary/` ausentes al cierre.
- Deuda heredada de `P-05b-prep` (`L01` timeout de lote y `L03` reparse en `tools/uv` preexistente) sigue diferida para después de la validación de Lino; `G-12` continúa **cerrado** (sin remoto ni push).

---

## 7. Firma

- Architect: `architect` (OpenCode Harness) · `2026-12-16`
- Datos sintéticos · Sin Docker · Sin LLM reales · `temporary/` ausente · Sin `git push` (`G-12` cerrado)
