# IMP4-T05-fix — Tester independiente: verificación de correcciones y dictamen final

**Proyecto:** DocLenz (`<PROJECT_ROOT>`)
**Bloque:** `P-05-IMP4` (post-auditoría `IMP4-T05`) · **Tarea:** `IMP4-T05-fix`
**Rol:** Tester independiente (sesión hija separada; no suplanta ni ejecuta el Architect)
**Fecha:** `2026-11-28` · **HEAD verificado:** `41a542e` (`41a542e`, fixes `FIX-01..07`)
**Base de la tarea:** `e32d16a` · **Commit de auditoría:** `7780741`
**P4 = 0** · 100 % datos sintéticos · sin `push` ni commit de este rol.

---

## 1. Alcance del commit verificado

| Control | Resultado |
|---|---|
| `git rev-parse --short HEAD` | `41a542e` |
| `git show --stat 41a542e` | 27 archivos: **8 frontend + 3 tests + 16 reportes/evidencias** |
| `git diff --name-status 7780741 41a542e -- backend docs/sdd tests/e2e` | **VACÍO** (0 cambios) |
| Archivos frontend | `ImportReviewView.tsx`, `UnreadableReviewView.tsx`, `PersonalTab.tsx`, `TeamView.tsx`, `DocumentView.tsx`, `ReceiptEditor.tsx`, `hooks.ts`, `dictionaries.ts` = **8/8** |
| Archivos de pruebas | `imp4-t05-fix-lote.test.tsx`, `imp4-t05-fix-visor.test.tsx`, `t04-settings.test.tsx` = **3/3** |
| Cambios en `backend/`, contratos u `tests/e2e/` | **0** |

Evidencia: `evidence/IMP4-T05-fix-verify-scope.txt`.
**Veredicto de alcance: CONFORME.**

---

## 2. Re-ejecución adversaria (20 escenarios, navegador real)

- Entorno real: Uvicorn `127.0.0.1:8000` + Vite `127.0.0.1:5173`, SQLite aislada en `tests/.tmp/e2e-<uuid>`, seed `admin`/`user`, `LLM_ENABLED=false`.
- Navegador: Playwright CLI, Chromium **msedge 158.0.4370.45** headless; `1440×900` y `390×844`.
- Cero muletas: sin `page.route`, `context.route`, mocks, overrides ni credenciales demo.
- `continue-on-failure`: 20/20 ejecutados; ninguno omitido.
- Script efímero: `temporary/chaos-qa/chaos_fix_verify.py` (adaptación del arnés de `IMP4-T05`).

### 2.1 Tabla antes / después

| # | Escenario | Antes (`IMP4-T05`) | Después (`41a542e`) | Cambio |
|---|---|---|---|---|
| A1 | Acceso directo sin sesión | DEFECTO (`D06`) | **DEFECTO (`D06` diferido)** | Sin cambio (favicon) |
| A2 | Login vacío/parcial/fallos | OK | **OK** | Sin regresión |
| A3 | Borrar token / navegar | DEFECTO (`D07`/`D09`) | **DEFECTO (`D07`/`D09` diferido)** | Sin cambio (cookie vs bearer) |
| B4 | 3 archivos en DropZone | OK | **OK** | Sin regresión |
| B5 | Archivos inválidos | MEJORA UX (`U05`) | **MEJORA UX (`U05` diferido)** | Sin cambio |
| B6 | Imagen ilegible / primera vista | DEFECTO (`D10`) | **OK** — `FIX-03` | **Resuelto** |
| B7 | Borrador: montos / ítems | DEFECTO (`D03`+`U01`) | **DEFECTO solo `D03` diferido** | **`U01` resuelto** |
| B8 | Eliminar/Cancelar/confirmar | OK | **OK** | Sin regresión |
| C9 | Confirmado solo lectura + descarga | OK | **OK** | Sin regresión |
| C10 | Editar → Cancelar | OK | **OK** | Sin regresión |
| C11 | XSS/caracteres extremos | OK | **OK** | Sin regresión |
| C12 | Documento inexistente | OK | **OK** | Sin regresión |
| D13 | Rutas de importación inválidas | DEFECTO (`D08`) | **DEFECTO (`D08` diferido)** | Sin cambio |
| D14 | Carpeta vacía | OK | **OK** | Sin regresión |
| D15 | Lote mixto: recargar/F5/guardar | DEFECTO (`D01`+`D02`) | **OK** — `FIX-01`/`FIX-04` | **Resuelto** |
| E16 | Búsqueda hostil | OK | **OK** | Sin regresión |
| E17 | Consulta vacía / LLM | MEJORA UX (`U03`) | **MEJORA UX (`U03` diferido)** | Sin cambio |
| E18 | Cuota/contraseña/límites | MEJORA UX (`U04`) | **OK** — `FIX-06` | **Resuelto** |
| E19 | RBAC `user` | DEFECTO (`D04`+`D05`) | **OK** — `FIX-02`/`FIX-05` | **Resuelto** |
| E20 | 390×844 + tema/idioma | OK | **OK** | Sin regresión |

**Totales después:** **14 `OK` · 4 `DEFECTO` (todos diferidos) · 2 `MEJORA UX` (diferidas)**.
**Regresiones:** **0**. **Defectos nuevos:** **0**.

### 2.2 Conteos globales

| Métrica | Antes | Después | Lectura |
|---|---:|---:|---|
| `console.error` | 30 | **22** | Todos son logs de red 4xx del navegador; **0 errores JS de aplicación** |
| `pageerror` | 1 | **0** | El rechazo 403 del borrado ajeno ya está capturado |
| HTTP `5xx` | 0 | **0** | Navegador + API |

Desglose de los 22 `console.error` actuales: A1 `favicon.ico` 404 (×2, diferido `D06`), A2 401 de login fallido (×3, esperado), B5 415/422 de rechazos (×7), B6 422 de ilegibles (×2), B8 404 de comprobación (×1), C12 404 de inexistente (×2), D13 422/403 de rutas (×4), E18 400 de contraseña actual errónea (×1, prueba deliberada). **Ninguno en D15 ni E19**, que antes aportaban 404 de miniatura/403.

Evidencias: `IMP4-T05-fix-verify-chaos-results.json`, `-console.txt`, `-pageerrors.txt` (vacío), `-network.txt`.

---

## 3. Dictamen por corrección (`FIX-01..07`)

| FIX | Hallazgo | Veredicto | Evidencia verificable (efecto real) |
|---|---|---|---|
| `FIX-01` | `D01` — recarga falsa en lote | **PASSED** | 1 `POST documents`; fila `imagen-borrosa.png` sustituida por `boleta-sunat.png` con `B002-00000077`, emisor, fecha, total, miniatura y «Ver completo»; documento **draft** en BD; 0 filas del ilegible; contadores 4/2/0 alertas/2 fallidos; «Guardar lote» lo confirma |
| `FIX-02` | `D05` — Eliminar ajeno + 403 | **PASSED** | `user` en comprobante de `admin`: **0 botones Eliminar**, 0 diálogo; DELETE forzado por API → **403**, documento intacto, **0 `pageerror`**; `admin` conserva 1 Eliminar |
| `FIX-03` | `D10` — imagen rota en primera vista | **PASSED** | `naturalWidth=900`, `renderedWidth=420`; **0 `ERR_FILE_NOT_FOUND`** de blob; alerta y «Volver a cargar» siguen operativos |
| `FIX-04` | `D02` — F5 resucita eliminados | **PASSED** | Eliminar → F5: 4 filas vigentes, **0 filas resucitadas**, **0 preview 404**, contadores 4/2/0/2 coherentes |
| `FIX-05` | `D04` — `user` en `/team` | **PASSED** | Aviso «Solo el administrador puede gestionar el equipo.», enlace Inicio, **0 `GET /users` fallido**, sin error genérico |
| `FIX-06` | `U04` — mínimo de contraseña | **PASSED** | `minlength=12`; 8 y 11 bloqueados con «al menos 12», **0 PATCH**; copy EN «at least 12»; 12+ emite 1 PATCH (400 controlado por contraseña actual errónea) |
| `FIX-07` | `U01` — montos sin validación por campo | **PASSED** | `abc`/`-5`: **0 PATCH**, alertas bajo Subtotal y Total, `aria-invalid=true`, sin aviso genérico; corregir solo Subtotal sigue bloqueando; válidos → 1 PATCH |

**Resumen:** **7/7 `PASSED`** con efecto real en UI, API y BD.

---

## 4. Gate E2E Human-Like

| Control | Resultado |
|---|---|
| `uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short` | **44 passed / 0 failed** en 172.53 s |
| Nodos | 42 escenarios + `S30` (capturas) + `test_e2e_screenshots` = **44/44** |
| Muletas | 0 (`page.route`, mocks ni overrides) |
| Capturas CA-07 | 2/2 renovadas y restauradas a su contenido versionado tras la corrida |

Evidencia: `IMP4-T05-fix-verify-e2e.txt`.

---

## 5. DoD completo

| Control | Comando | Resultado |
|---|---|---|
| Backend canónico | `pytest ../tests/unit ../tests/integration ../tests/evals -q` | **556 passed, 3 skipped, 0 failed** |
| Backend invertido | `pytest ../tests/evals ../tests/integration ../tests/unit -q` | **556 passed, 3 skipped, 0 failed** |
| Frontend | `pnpm test -- --run` | **32 archivos, 238/238 passed, 0 failed** |
| Typecheck | `pnpm run typecheck` | exit 0 |
| Lint | `pnpm run lint` | exit 0 |
| Build | `pnpm run build` | exit 0 · 2243 módulos · `dist` generado |
| Ruff | `uv run ruff check .` | All checks passed |
| Mypy | `uv run mypy --strict` | 0 issues en 82 archivos |
| Contratos | `export-contracts.py --check` | 0 drift; hashes válidos |
| Guardia SHA-256 | `test_contract_guard.py -q` | **4/4** |
| `uv audit` | `--project backend` | **0 vulnerabilidades** en 72 paquetes |
| `pnpm audit` | `frontend/` | **0 vulnerabilidades** |
| Higiene | `check-hygiene.py` | **0 findings (P4 = 0)** |
| Teardown | puertos/procesos/temp | **0** (ver §6) |

Evidencias: `IMP4-T05-fix-verify-{backend-canonical,backend-inverted,frontend,typecheck,lint,build,quality}.txt`.

---

## 6. Teardown y control de activos

- **8000 = 0 listeners**, **5173 = 0 listeners**; **0 procesos** `uvicorn`/`vite` propios.
- **0 artefactos propios en `%TEMP%`** (TEMP/TMP/PYTEST_DEBUG_TEMPROOT redirigidos a `temporary/chaos-qa/pytest-tmp`).
- Workdirs `tests/.tmp/e2e-<uuid>` de esta sesión: **eliminados** (exists=False).
- `temporary/` **intacto** (33 entradas; G-11 no ejecutado).
- **`IMP/` e `IMP2/` restaurados**: `git diff --stat` **vacío**; `docs/images` **vacío** (las 2 capturas CA-07 se restauraron desde copia previa).
- Sin cambios de producto en `backend/`, `frontend/`, `tests/`: `git diff` vacío.
- **Sin commit ni push** de este rol; log local hasta `41a542e`.
- Higiene final: **0 findings (P4 = 0)** tras cada escritura de evidencia.

Evidencia: `IMP4-T05-fix-verify-teardown.txt`.

---

## 7. Defectos residuales autorizados (diferidos a `P-05b`)

No hay defectos nuevos. Persisten **solo** los diferidos aprobados en `IMP4-T05-fix-task.md`:

| ID | Sev. | Título | Pasos | Actual | Esperado | Evidencia | Clasificación |
|---|---|---|---|---|---|---|---|
| `D03` | BAJA | Ítems vacíos como «-» | Borrador > Añadir ítem ×2 > Guardar | 2 ítems `description="-"` persisten | Bloquear/descartar líneas vacías | `IMP4-T05-fix-verify-chaos-results.json` (B7) | Diferido autorizado |
| `D06` | BAJA | `favicon.ico` 404 | Cargar rutas sin sesión | 2 `console.error` 404 de favicon | 0 errores de consola | `IMP4-T05-fix-verify-console.txt` (A1) | Diferido autorizado |
| `D07`/`D09` | BAJA | Cookie vs bearer | Borrar `doclenz.session` y navegar/subir | La cookie mantiene la sesión; subida 201 | Fuente de sesión única o revalidación | `IMP4-T05-fix-verify-chaos-results.json` (A3) | Diferido autorizado |
| `D08` | BAJA | Aviso genérico de importación | Rutas inexistente/archivo/protegida/travesía | Un solo «No se pudo importar la carpeta…» | Mensaje por causa | `IMP4-T05-fix-verify-D13-import-generico.png` | Diferido autorizado |
| `U03` | BAJA | Consulta vacía se envía | Preguntar sin pregunta | `POST query` con `question=""` | Bloquear envío | `IMP4-T05-fix-verify-chaos-results.json` (E17) | Diferido autorizado |
| `U05` | BAJA | Mensajes de archivos corruptos | PDF 0 bytes/truncado/falso | Genérico o «solo PDF e imágenes» | Mensaje por causa | `IMP4-T05-fix-verify-B5-rechazo-pdf-falso.png` | Diferido autorizado |

---

## 8. Nota de transparencia del arnés

En la **primera** re-ejecución de esta verificación, el escenario D15 marcó `DEFECTO` por dos aserciones del arnés, no del producto: (1) esperaba 2 miniaturas antes de que terminara su carga asíncrona; (2) esperaba una línea «Omitidos» que la UI no renderiza (agrupa omitidos+fallidos en «Fallidos»). Se corrigieron las aserciones (espera explícita de miniaturas y contadores reales 4/2/0/2) y la corrida final quedó limpia. **No se cambió producto.**

---

## 9. Dictamen final

- **Alcance:** CONFORME (8 frontend + 3 tests; 0 backend/contratos/E2E).
- **Correcciones:** **7/7 `PASSED`** (`FIX-01..07`) con efecto real verificado.
- **Regresiones:** **0** en los 10 escenarios antes `OK`.
- **Defectos nuevos:** **0**.
- **Residuales:** solo los 6 diferidos autorizados (`D03`, `D06`, `D07/D09`, `D08`, `U03`, `U05`).
- **Gate E2E:** **44/44 PASSED**.
- **DoD:** completo en 0 (backend 556+556, frontend 238/238, calidad/contratos/audits/higiene/teardown).
- **Consola:** 22 logs de red esperados + favicon diferido; **0 errores JS**, **0 `pageerror`**, **0 `5xx`**.

### **VEREDICTO: CONFORME / PASSED**

`IMP4-T05-fix` queda **CONFORME**. Los 7 defectos priorizados están resueltos con evidencia real y no hay regresiones. Los 6 residuales son los diferidos expresamente autorizados para `P-05b`; no bloquean la validación de Lino.

**Detención:** el Tester no implementa correcciones ni hace commit/push. Se entrega al Architect/CTO para consolidación y a Lino para validación.
