# `P-05-IMP21` — Auditoría independiente `IMP21-T03`

- **Paquete:** `docs/sdd/packages/P-05-IMP21-profile-edit-and-v1-0-1-update.md` (`CA-01`..`CA-03`).
- **Base:** `db64891` · **HEAD auditado:** `4014b69` (`ff1105d` T01 + `4014b69` T02).
- **Fecha:** `2026-12-15` · **Rol:** Auditor independiente.
- **Modo:** solo lectura + reporte/evidencias en `reports/audits/IMP21/`. Sin cambios en producto, tests, `STATE.md`, `docs/sdd/tasks.md`, `temporary/`, `dist-releases/` ni commit/push.
- **Gates:** `G-11` respetado (`temporary/` ausente y `Test-Path = False`, no recreado); `G-12` cerrado (sin remoto ni push); sin Docker ni LLM reales; datos 100 % sintéticos; `P4 = 0`.

---

## 1. Resumen ejecutivo

| Severidad | Cantidad |
|---|---|
| `CRITICAL` | **0** |
| `HIGH` | **0** |
| `MEDIUM` | **0** |
| `LOW` | **1** (`L01`) |
| `INFO` | **2** (`I01`, `I02`) |

**Dictamen final: `READY_WITH_CONCERNS`.** Cero `CRITICAL` / `HIGH` / `MEDIUM`; no se invoca `G-10`. Los tres criterios (`CA-01`, `CA-02`, `CA-03`) quedan **CONFORMES**. El único `LOW` (`L01`) es una dependencia de entorno del nuevo test E2E del Tester (requiere los ZIP ya generados en `dist-releases/`, ignorados por Git), sin impacto en producto ni en el Gate local; los `INFO` son una discrepancia numérica en la narrativa del reporte Designer (`I01`) y el estado del árbol compartido con trabajo concurrente del Tester en curso (`.pi/`, `tests/.tmp/` y E2E sin confirmar; `I02`).

---

## 2. Método y cobertura

1. Lectura de `AGENTS.md`, `STATE.md`, paquete `P-05-IMP21`, reportes `IMP21-T01-developer.md` e `IMP21-T02-designer.md`, `docs/architecture/04-api-and-component-contract.md` §23 y `.agents/roles/auditor.md`.
2. Revisión estática del diff `db64891..4014b69` (49 archivos; commits `ff1105d` y `4014b69`), de `backend/app/modules/auth/{schemas,routes}.py`, `frontend/src/features/settings/components/PersonalTab.tsx`, `AuthProvider.tsx`, `Topbar.tsx`, `dictionaries.ts`, `styles.css`, `endpoints.ts`, `client.ts`, `schema.ts`, `v1-planned-types.ts`, `docs/architecture/04` §23, `README.md`, `VERSION`, `pyproject.toml`, `uv.lock`, `package.json` y pruebas nuevas/regresiones.
3. Revisión íntegra de las **40 pruebas** de `tests/integration/test_imp21_profile_api.py` (aserciones reales sobre respuesta, `GET api/v1/auth/me`, estado en DB, `password_hash`/`session_version`, JWT/login, CSRF, mass assignment, carreras `IntegrityError` y contrato) y de las **16 pruebas** de `tests/frontend/imp21-t02-personal-account.test.tsx` más los mocks ampliados en `t04-settings.test.tsx` e `imp4-t05-fix-visor.test.tsx`.
4. Comprobaciones ejecutadas por el Auditor (salidas normalizadas en `reports/audits/IMP21/evidence/IMP21-audit-*.txt`):
   - Backend focal con `pytest`: **105 passed** (incluye 40 de perfil + 4 de guardia + contratos/versión IMP20); colección perfil + guardia = **44** (40 + 4).
   - `export-contracts.py --check` = sincronizados y hashes válidos; guardia **4/4**; **49/49** `operationId` únicos; `update_me` y `ProfileUpdate` presentes en OpenAPI y `schema.ts`.
   - `ruff` = 0; `mypy --strict` = 0 (99 archivos); `tsc --noEmit` = 0; `eslint src` = 0; `pnpm --dir frontend build` = 0; `pnpm --dir frontend test` = **771/771** (92 archivos); focal frontend = **35/35** (3 archivos).
   - `uv lock --check` = 0; `uv audit` = 0 (75 paquetes); `pnpm audit` = 0.
   - Verificación independiente en memoria de ambos ZIP `v1.0.1` (tamaño, SHA-256, integridad, manifiesto, hashes/tamaños de 113 archivos, prohibidos, instalador de 4 entradas, payload byte a byte, script de instalación).
   - README: 0 referencias `1.0.0`, 6 referencias `1.0.1`, 25 enlaces relativos, 0 rotos, 0 términos retirados; 16 PNG `imp-*` en `docs/images/`.
   - Revisión del diff E2E del Tester presente en el árbol de trabajo durante la auditoría (`tests/e2e/battery.py`, `tests/e2e/test_imp20_production.py`).
5. **Cobertura limitada declarada:** el Auditor no re-ejecutó la suite completa backend (1121 pruebas, ~10 min), el Gate E2E en vivo ni `build-release.py`; se contrastó con las evidencias/reportes de T01/T02, la verificación focal y la inspección independiente de los paquetes. El Tester estaba ejecutando el Gate E2E en paralelo al cierre de esta auditoría (cambios E2E sin confirmar; ver `I02`). La evidencia visual T02 es sintética con respuestas interceptadas (declarado por Designer) y se revisó su JSON de mediciones/capturas.

Evidencias: `reports/audits/IMP21/evidence/IMP21-audit-{backend,frontend,release,hygiene}.txt`.

---

## 3. Hallazgos (7 campos obligatorios)

| ID | Severidad | Evidencia | Archivo:línea | Síntoma | Causa | Impacto | Corrección recomendada | Recomendación |
|---|---|---|---|---|---|---|---|---|
| `L01` | `LOW` | `CORROBORATED` | `tests/e2e/test_imp20_production.py:1510-1526` | El nuevo test E2E `test_imp21_ca03_real_release_update_100_to_101_8000` exige que existan `dist-releases/doclenz-update-v1.0.1.zip` y `doclenz-installer-v1.0.1.zip` y valida sus hashes/tamaños; esa carpeta está ignorada por Git (`.gitignore:33`). | El test verifica el paquete real generado por `build-release.py --version 1.0.1` (por diseño del paquete) y no lo genera como fixture dentro de `tests/.tmp/`, por lo que depende del estado local no versionado. | En un clon limpio o CI sin ejecutar antes el empaquetado, el test fallará en la comprobación de existencia de archivos. No afecta al producto, seguridad ni al Gate en la máquina local (los ZIP existen y coinciden). No debilita el Gate. | Documentar el prerrequisito de empaquetado en el docstring/runbook del test o generar los ZIP en un fixture de sesión dentro de `tests/.tmp/` antes de validar hashes, conservando las aserciones actuales. | `REMEDIATE` (LOW no bloqueante; sin `G-10`) |
| `I01` | `INFO` | `CORROBORATED` | `reports/implementation/IMP21/IMP21-T02-designer.md:57`; `reports/implementation/IMP21/evidence/IMP21-T02-measurements.json:73` | El reporte Designer §4 declara ancho del formulario de cuenta `318 px` a 360×800 en Claro y Oscuro, mientras el JSON de mediciones registra `accountWidth: 286` para ambos casos 360×800. | Actualización posterior de estilos/medición no reflejada en la tabla narrativa del reporte. | Solo inconsistencia documental; en ambos casos el overflow horizontal es 0 y las capturas/mediciones son coherentes con 360 px. Sin impacto funcional. | Alinear la tabla del reporte T02 con el JSON (`286 px`) o regenerar la medición si corresponde. | `DEFER` |
| `I02` | `INFO` | `CORROBORATED` | `tests/e2e/battery.py:12276`; `tests/e2e/test_imp20_production.py:654-1811`; `.pi/`; `tests/.tmp/`; `reports/implementation/IMP21/evidence/IMP21-T03-*` | Al cierre de esta auditoría (HEAD `4014b69`), el árbol compartido contiene cambios sin confirmar del Tester en `tests/e2e/battery.py` (nuevo escenario S107) y `tests/e2e/test_imp20_production.py` (adaptación de versiones + test real de actualización), el directorio `tests/.tmp/` y evidencias `IMP21-T03-tester-*` de su Gate E2E en curso, `.pi/` no versionado preexistente y `IMP21-T03-release-verification.txt` sin confirmar. Además, `check-hygiene.py` devuelve **1 finding global** en `tests/e2e/battery.py:12276`: una variable JS local llamada `password` asignada a `document.querySelector('.settings-password-form')` dentro del JS evaluado de S107, falso positivo del patrón de asignación de secreto. Ningún archivo del Auditor produce findings. | Ejecución concurrente de `IMP21-T03` (Tester/Architect) mientras el Auditor revisaba el HEAD; la asignación de esa variable JS coincide con el patrón de higiene. | Ninguno en producto ni en los paquetes; el diff E2E revisado no elimina ni debilita aserciones (ver §6). Impide `check-hygiene.py = 0` global hasta que el Tester/Architect corrija esa línea; requiere además incluir el E2E revisado, excluir `.pi/` y limpiar `tests/.tmp/` antes del commit final. | Renombrar la variable JS local (p. ej. `passwordForm`) en `tests/e2e/battery.py` (Tester, fuera del alcance de escritura del Auditor) para restaurar `check-hygiene.py = 0`; confirmar el diff E2E revisado, normalizar evidencias, no agregar `.pi/` y eliminar `tests/.tmp/` al cierre. | `DEFER` (corresponde a Tester/Architect) |

---

## 4. Veredictos por criterio de aceptación

### `CA-01` — Seguridad de `PATCH api/v1/auth/me` (backend + contratos): **CONFORME**

- **`ProfileUpdate` (`backend/app/modules/auth/schemas.py:55-77`):** hereda `StrictSchema` (`extra="forbid"`); `role`, `is_active`, `password_hash`, `session_version`, `id` y cualquier extra se rechazan con `422` sin mutación (7 campos masivos probados en `user` y 3 en `admin`, con snapshot de DB intacto).
- **Normalización y validación:** `display_name` 1..120 con recorte y rechazo de `null` explícito/solo espacios; `username` 3..64, recorte, patrón `^[A-Za-z0-9][A-Za-z0-9._-]*$`, sin espacios, rechazo de `null` explícito; `email` vacío/espacios/`null` → `None` (borra correo), formato básico y máximo 254; `{}` → `422 {"error":{"code":"EMPTY_UPDATE"}}`; los 15 casos inválidos devuelven `422` sin 500 ni cambios.
- **Ruta (`backend/app/modules/auth/routes.py:139-199`):** `operation_id="update_me"` único (49/49); usa `current_user` (solo el propio usuario, sin parámetro de destino), `require_cookie_write_origin` (cookie sin `Origin` o con `Origin` ajeno → `403 ORIGIN_NOT_ALLOWED`; orígenes `:5173`/`:8000` → `200`; sin sesión → `401 UNAUTHENTICATED`), sin cambios de rol/estado/contraseña/`session_version`.
- **Unicidad y errores:** pre-check case-insensitive de `username` → `409 USERNAME_TAKEN` y de `email` no nulo → `409 EMAIL_TAKEN`; `IntegrityError` con `rollback` y mapeo estable a `USERNAME_TAKEN`/`EMAIL_TAKEN`/`PROFILE_CONFLICT`; las respuestas no exponen `str(exc)`, rutas ni datos de terceros (verificado en pruebas de duplicado y carrera).
- **Sesión:** el JWT (`sub=user.id`) sigue válido tras cambiar `username`; `session_version` y `password_hash` intactos; login con usuario viejo → `401`, con usuario nuevo → `200`.
- **Pruebas:** los 40 casos revisados tienen aserciones reales y no debilitadas; ejecución focal **44** (40 perfil + 4 guardia) y **105 passed** junto a contratos/versión IMP20.

### `CA-02` — «Datos de la cuenta» en Configuración → Personal: **CONFORME**

- **Formulario (`frontend/src/features/settings/components/PersonalTab.tsx:242-342`):** sección «Datos de la cuenta» / «Account data» con campos Nombre visible, Usuario y Correo electrónico (opcional), botón «Guardar datos» / «Save details», renderizada **encima** de «Cambiar contraseña» (`:344`) y separada de él; estados `accountSaving`/`accountSuccess`/`accountFormError`/`accountFieldErrors` independientes de los de contraseña.
- **Precarga y sincronización (`:114-138`):** valores iniciales desde `useAuth().user`; efecto dependiente solo de `user.id` evita pisar ediciones del mismo usuario; tras guardar toma los valores normalizados del servidor.
- **Validación cliente alineada (`:64-109`):** nombre recortado no vacío ≤120; usuario 3..64 sin espacios con el mismo patrón; correo opcional ≤254 con formato; no se envía `PATCH` si hay errores; correo vacío se envía como `""` (el backend lo normaliza a `None`, residual LOW documentado en handoff, sin impacto).
- **Envío y errores (`:43-62`, `:140-165`):** `request<UserResponse>("PATCH", endpoints.me(), payload)` con cookie (`credentials: "include"`) y solo `display_name`, `username`, `email`; mapeo `USERNAME_TAKEN`, `EMAIL_TAKEN`, `EMPTY_UPDATE`/`422` y genérico a claves ES/EN, sin `str(exc)` ni rutas; el formulario conserva valores para reintentar.
- **Refresco instantáneo (`AuthProvider.tsx:99-105`, `Topbar.tsx:23`):** `updateUser` actualiza `user` y `queryClient.setQueryData(keys.me, next)`; Topbar refleja el nuevo `display_name` sin recargar ni reconsultar `GET api/v1/auth/me`; login/logout/isLoading conservan su flujo (suite 771/771).
- **Accesibilidad y estilo:** `aria-required` en nombre/usuario, `aria-invalid`, `aria-describedby` a errores `role="alert"`, éxito `role="status"`, error de servidor `role="alert"`, foco visible (`focus-visible` global y de campos); `.settings-account-form` 520 px con separador, `.field-error`, borde inválido, tokens Claro/Oscuro y cero gradientes (`styles.css:1874-1904`).
- **Evidencia visual:** 9 mediciones sintéticas con 0 overflow, 0 errores de consola/página y cuenta encima de contraseña; 9 capturas presentes (residual documental `I01`).
- **Pruebas y documentación:** 16 pruebas nuevas `imp21-t02-personal-account` en verde; regresiones `t04-settings` e `imp4-t05-fix-visor` solo ampliaron su mock de `useAuth` (`updateUser: vi.fn()`) sin debilitar aserciones; suite frontend **771/771**; `docs/architecture/04` §23 (`:252`) coherente con el contrato y el comportamiento.

### `CA-03` — Versión `1.0.1` y paquetes reales: **CONFORME**

- **Versiones:** `VERSION` = `1.0.1\n`; `backend/pyproject.toml` = `1.0.1`; `backend/uv.lock` (`doclenz-backend`) = `1.0.1`; `frontend/package.json` = `1.0.1`; `uv lock --check` OK (76 paquetes).
- **`doclenz-update-v1.0.1.zip`:** 1 039 829 bytes y SHA-256 `a53acfec614b01832110036daa199cae66ea279268d4ca9f402379e2c325341e` (recalculados, coinciden); `testzip` OK; 114 entradas únicas sin directorios; `manifest.json` con `format_version=1`, `app="doclenz"`, `version="1.0.1"`, 113 archivos con conjunto exacto, 0 discrepancias de SHA-256/tamaño; `VERSION` empaquetado `1.0.1\n`; 0 archivos prohibidos (`data/`, `.env`, `.backups/`, usuarios/comprobantes, `tests/`, `reports/`, `temporary/`, `.agents/`, `.pi/`, `docs/sdd/`, `IMP/`, `IMP2/`, `*.db`, `*.sqlite*`, `__pycache__`; `.env.example` permitido por lista blanca); sin `Generar-Release.bat` ni `scripts/install-doclenz.ps1`; incluye `backend/app/modules/auth/routes.py` (`update_me`) y `schemas.py` (`ProfileUpdate`), `updater.py` y 5 archivos de `frontend/dist` (coinciden byte a byte con el build actual).
- **`doclenz-installer-v1.0.1.zip`:** 1 037 470 bytes y SHA-256 `8ccd4358ab1044828f1e114c3899e9f7d895a33640e3f6014923a054434e4ead` (recalculados, coinciden); `testzip` OK; 4 entradas exactas (`Instalar-DocLenz.bat`, `README-INSTALACION.txt`, `doclenz-update-v1.0.1.zip`, `scripts/install-doclenz.ps1`); payload idéntico byte a byte; script con bootstrap `app.modules.auth.bootstrap` (hasta 3 intentos) y `uv 0.13.15` fijado con SHA-256 `acd56d3...` verificado antes de `Expand-Archive`.
- **Git:** `dist-releases/` ignorado (`.gitignore:33`), ausente de `git status`; los ZIP `v1.0.0` previos coexisten sin alteración.

---

## 5. Contratos, versiones, calidad y auditorías

| Comprobación | Resultado |
|---|---|
| `export-contracts.py --check` | **0 drift** (sincronizados y hashes válidos) |
| Guardia de integridad | **4/4** |
| `operationId` | **49/49** únicos; `PATCH api/v1/auth/me` → `update_me` |
| `ProfileUpdate` | Presente en `docs/architecture/openapi-v1.json` (`additionalProperties: false`) y en `frontend/src/shared/api/schema.ts` |
| Versión `1.0.1` | `VERSION`, `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json` coherentes; `uv lock --check` OK |
| README | 0 referencias `1.0.0`; 6 `1.0.1`; 25 enlaces relativos, 0 rotos; 0 términos retirados |
| `ruff` / `mypy --strict` | 0 / 0 (**99 archivos**) |
| `tsc` / `eslint` / `build` | 0 / 0 / 0 (warning preexistente de chunk > 500 kB) |
| Backend focal | **105 passed** (40 perfil + 4 guardia + contratos/versión IMP20); colección perfil + guardia 44 |
| Frontend | Focal **35/35**; suite completa **771/771** (92 archivos) |
| `uv audit` / `pnpm audit` | **0** (75 paquetes) / **0** vulnerabilidades |
| `check-hygiene.py` / `temporary/` | **0** en archivos del Auditor; **1 finding global** en `tests/e2e/battery.py:12276` (E2E concurrente del Tester, `I02`) / `temporary/` `Test-Path = False` |
| `docs/images/` | 16 PNG `imp-*` vigentes |

---

## 6. Revisión del Gate E2E del Tester (constancia)

- **En HEAD `4014b69`:** no hay cambios en `tests/e2e/` (`git diff db64891..HEAD -- tests/e2e` vacío). El estado del Gate corresponde a Tester/Architect.
- **En árbol de trabajo durante la auditoría (sin confirmar):** el Tester modificó `tests/e2e/test_imp20_production.py` (+394/−74) y `tests/e2e/battery.py` (apéndice del escenario S107; ~+580 líneas). Revisión del delta:
  - `test_imp20_production.py` actualiza expectativas de versión de producto `1.0.0 → 1.0.1` y usa objetivo sintético `1.0.2` para el flujo del actualizador, conservando todas las aserciones existentes (incluso añade assert de `manifest["version"]`); agrega `test_imp21_ca03_real_release_update_100_to_101_8000` con validación de tamaños/SHA-256 de ambos ZIP, manifiesto, entradas prohibidas, instalador de 4 entradas, script con `uv 0.13.15` + SHA-256 + bootstrap, actualización real 1.0.0 → 1.0.1 en raíz aislada, respaldo preventivo, staging limpio, preservación de usuarios/documentos, 360/EN/Oscuro, 0 `pageerror`/5xx y teardown `0 listeners`.
  - `battery.py` solo agrega el escenario `S107` (perfil admin/user, Topbar inmediato, validaciones ES/EN, `USERNAME_TAKEN`/`EMAIL_TAKEN`, CSRF/RBAC, sesión tras cambio de username, login viejo/nuevo, persistencia tras recarga, 360 sin overflow y restauración final de usuarios).
  - **Conclusión:** no se detectó debilitamiento ni eliminación de aserciones; el único residual es `L01` (dependencia de los ZIP locales ignorados) y la constancia del árbol concurrente `I02`.

---

## 7. Higiene, gates y cierre

- `check-hygiene.py`: **0 findings (P4 = 0)** al inicio de la auditoría y **0 findings en todos los archivos del Auditor** (`IMP21-auditor.md` y `evidence/IMP21-audit-*.txt`). Al cierre, el escaneo global devuelve **1 finding** en `tests/e2e/battery.py:12276` del Tester concurrente (variable JS local `password` asignada a `document.querySelector` dentro de JS evaluado en S107; falso positivo de patrón de secreto), fuera del HEAD `4014b69` y fuera del alcance de escritura del Auditor (`I02`). Tester/Architect deben renombrar esa variable JS para restaurar `check-hygiene.py = 0` antes del commit de cierre (ver `IMP21-audit-hygiene.txt`).
- `temporary/`: ausente (`Test-Path = False`), no recreado; `tests/.tmp/` ausente al inicio, el Auditor retiró el directorio vacío que dejó su propia ejecución focal de tests IMP20 y el Tester concurrente lo recreó con artefactos de su Gate E2E en curso (`I02`; no creado por el Auditor en esa fase).
- Sin remoto (`git remote -v` vacío) ni `git push` (`G-12` cerrado); sin Docker ni LLM reales; 100 % sintético; `dist-releases/` no versionado.
- Archivos del Auditor: `reports/audits/IMP21/IMP21-auditor.md` y `reports/audits/IMP21/evidence/IMP21-audit-*.txt`; sin modificar producto, tests, `STATE.md`, `docs/sdd/tasks.md`, `temporary/` ni `dist-releases/`.

---

## 8. Dictamen final

**`READY_WITH_CONCERNS`** — **0 `CRITICAL`, 0 `HIGH`, 0 `MEDIUM`**, 1 `LOW` (`L01`, dependencia local de `dist-releases/` en el test E2E del Tester, no bloqueante) y 2 `INFO` (`I01` discrepancia numérica documental, `I02` árbol compartido con E2E sin confirmar/`.pi/`/`tests/.tmp/` del Tester en curso y 1 finding de `check-hygiene.py` en `tests/e2e/battery.py:12276`, ajeno a los archivos del Auditor). `CA-01`, `CA-02` y `CA-03` quedan **CONFORMES** sobre HEAD `4014b69`, con paquetes `v1.0.1` íntegros y aptos para la prueba de actualización de Lino. No se invoca `G-10`.

---

## 9. Reauditoría final acotada (2026-12-16)

- **HEAD de producto:** `4014b69` sin cambios (base `db64891`); sin cambios versionados posteriores en `backend/`, `frontend/`, `VERSION`, `tools/`, `docs/`, `.agents/`, `STATE.md` ni `docs/sdd/tasks.md`. Únicas modificaciones del árbol: `tests/e2e/battery.py` y `tests/e2e/test_imp20_production.py` (Tester), más reportes/evidencias `IMP21` sin versionar y `.pi/` preexistente. Sin commit/push; `git remote -v` vacío.
- **Paquetes `v1.0.1` (recalculados, intactos y aptos):** update 1 039 829 B / SHA-256 `a53acfec614b01832110036daa199cae66ea279268d4ca9f402379e2c325341e`; installer 1 037 470 B / SHA-256 `8ccd4358ab1044828f1e114c3899e9f7d895a33640e3f6014923a054434e4ead`; manifiesto `format_version=1`, `app="doclenz"`, `version="1.0.1"`, 114 entradas = `manifest.json` + 113 archivos exactos, 0 discrepancias de SHA-256/tamaño, `VERSION` empaquetado `1.0.1\n`, 0 prohibidos; installer con 4 entradas exactas y payload idéntico byte a byte; `dist-releases/` ignorado (`.gitignore:33`) y ZIP `v1.0.0` coexistentes. Aptos para la prueba de actualización `1.0.0 → 1.0.1` de Lino.
- **`L01` LOW — CERRADO / CONFORME:**
  - `tests/e2e/test_imp20_production.py:350-364`: `_build_release` ejecuta `build-release.py --skip-build --output-dir` (y `--version` cuando se indica).
  - `tests/e2e/test_imp20_production.py:1515-1598`: `_resolve_imp21_release_packages(workdir)` usa los ZIP reales de `dist-releases/` si ambos existen, exige bytes/SHA-256 reales esperados, los copia a `workdir/releases` y registra sus hashes para verificar al final que los originales no cambiaron; si faltan o `DOCLENZ_IMP21_FORCE_NO_DIST_RELEASES=1`, ejecuta `_build_release(workdir/generated-releases, version="1.0.1")` y comprueba que update/installer quedan bajo `workdir` y que su `parent` no es `dist-releases/`; nunca escribe en `dist-releases/` del repo.
  - La prueba conserva todas las aserciones de aplicación real `1.0.0 → 1.0.1`: inspección UI `200`, apply `200` (`previous_version=1.0.0`, `target_version=1.0.1`, `backup_created=true`), `VERSION` final `1.0.1`, UI tras recarga y 360 EN oscuro (overflow 0), preservación de `.env`, centinela, usuarios y documentos, respaldo preventivo válido, `staging` limpio, `403` de `user` en status, 0 `pageerror`/5xx y teardown `0 listeners`; en la rama generada valida además manifiesto `1.0.1`, `VERSION` `1.0.1\n`, hashes/tamaños, 0 prohibidos, 4 entradas exactas del installer y payload idéntico.
  - Evidencias revisadas: `IMP21-T03-loop-L01-production.txt` (**4 passed in 106.17 s**); `IMP21-T03-loop-L01-nodist.txt` (**4 passed in 106.57 s**); `IMP21-T03-loop-L01-real-update.json` (`package_source=dist-releases`, `repo_dist_releases_untouched=true`, `version_after=1.0.1`, 114 entradas/113 archivos, 0 prohibidos, 0 `pageerror`/5xx, preservación y staging limpio); `IMP21-T03-loop-L01-nodist-imp21-ca03-real-update.json` (`package_source=generated-forced-absence`, `forced_absence=true`, `generated_in_workdir=true`, `repo_dist_releases_untouched=true`, `version_after=1.0.1`, 0 prohibidos, 0 `pageerror`/5xx, preservación); `IMP21-T03-loop-L01-summary.txt` coherente. ZIP reales intactos tras ambas ramas.
- **Higiene / global en el árbol de cierre:**
  - `check-hygiene.py` = **0 findings (P4 = 0)**, incluido `tests/e2e/battery.py` corregido (variable JS local renombrada a `passwordForm`) y todas las evidencias/reportes del Tester y del Auditor.
  - `temporary/` ausente (`Test-Path = False`); `tests/.tmp/` ausente (`Test-Path = False`); 16 PNG `imp-*`; `dist-releases/` ignorado; 0 remoto/push.
  - `export-contracts.py --check` 0 drift; guardia **4/4** (focal guardia + contratos IMP20/IMP21: 9 passed); **49/49** `operationId`; `ruff` 0; `mypy --strict` 0 (99 archivos). La calidad previa (tsc/eslint/build/uv audit/pnpm audit) sigue vigente sobre el mismo HEAD sin cambios de producto.
  - Sin cambios de producto posteriores a `4014b69`: `git diff --name-only` solo muestra `tests/e2e/battery.py` y `tests/e2e/test_imp20_production.py`; `backend/`, `frontend/`, `VERSION`, `tools/`, `docs/`, `.agents/`, `STATE.md` y `docs/sdd` sin cambios de árbol respecto a HEAD.
- **Reporte Tester y Gate — coherentes:**
  - `reports/implementation/IMP21/IMP21-T03-tester.md` (§1–§7) revisado: `CA-01`/`CA-02`/`CA-03` `CONFORME / PASSED`; Gate E2E **108/108 escenarios** / **109 passed** (`IMP21-T03-tester-gate-pytest.txt`: `109 passed in 857.22s`; `IMP21-T03-tester-results.json`: total 108, passed 108, failed 0, 16 capturas, 0 `page_errors`, 184 eventos de red con 0 HTTP 5xx; `S107` PASSED; teardown `0 listeners` y workdir eliminado); suites backend 1121+1121 (5 skipped), frontend 771/771, producción/actualización 4/4; actualización real `1.0.0 → 1.0.1` coherente (`IMP21-T03-tester-imp21-ca03-real-update.json`: `package_source=dist-releases`, `version_after=1.0.1`, SHA-256 `a53acfec…341e`); estáticos/contratos/auditorías en verde. No se detectó debilitamiento del Gate en `battery.py` ni en `test_imp20_production.py`.
- **Estado de hallazgos previos:** `L01` **CERRADO (CONFORME)**; `I01` sigue `INFO` sin impacto (discrepancia numérica 318 vs 286 px en el reporte Designer, ambos con overflow 0); `I02` queda `INFO` sin impacto (árbol compartido con E2E del Tester revisado y sin finding de higiene; `.pi/` preexistente fuera de alcance; `tests/.tmp/` ausente al cierre).
- **Dictamen final de reauditoría:** **`READY_WITH_CONCERNS`** — **0 `CRITICAL`, 0 `HIGH`, 0 `MEDIUM`**, `L01` cerrado y solo `I01`/`I02` `INFO` sin impacto; `CA-01`, `CA-02` y `CA-03` conformes sobre HEAD `4014b69`; paquetes `v1.0.1` íntegros y aptos para la prueba de actualización de Lino. Sin `G-10`.
