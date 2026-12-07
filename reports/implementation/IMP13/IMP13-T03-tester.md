# IMP13-T03 — Verificación independiente del Tester

- **Bloque:** `P-05-IMP13` · **Tarea:** `IMP13-T03` · **Rol:** `tester` (sesión hija independiente)
- **Base del paquete:** `f780c9c` · **HEAD comprometido al cierre de esta verificación:** `6630dd2` (`fix(IMP13-T01): harden restore against destructive sweep and zip errors`)
- **Producto verificado:** `backend/app/modules/settings/backup.py` con SHA-256 `8B22DF98429222AA0CE5AF0CD6C0ED64340765B9219301C0037F9B86665879BA`, idéntico en el árbol de trabajo y en `6630dd2`
- **Auditoría final:** `READY_WITH_CONCERNS` sobre `6630dd2` — **0 `CRITICAL` / 0 `HIGH` / 2 `MEDIUM` (`R-M01`, `R-M03`) / `LOW`/`INFO`** (§7 de `IMP13-T03-auditor.md`). Historial: `b571cab` fue `NOT_READY` (1 `HIGH`: `H01`)
- **Fecha:** `2026-12-06` · **P4 = 0** · 100 % datos sintéticos · 0 Docker · 0 LLM reales · 0 `git push`
- **Skill `impeccable`:** `engine-probe` → `engine 0.1.5 no disponible`; se aplicó el procedimiento manual (`audit` + `craft-floor`) sobre capturas reales y cálculo WCAG propio. No se instaló nada.

> **Dictamen final del bloque:** **`CONFORME / PASSED`** sobre `6630dd2`: CA-01..CA-07 PASSED, Gate **83/83**, backend **805+805** (3 skipped), frontend **577/577**, estáticos/contratos/auditorías/higiene en verde. La reauditoría de `CA-03` (§7 del Auditor) es `READY_WITH_CONCERNS` con **0 `CRITICAL`/0 `HIGH`** y `H01` **RESUELTO** con regresión y corroboración en vivo. Deuda explícita a `P-05b`: `R-M01` y `R-M03` (`MEDIUM`), `N01` (`LOW`) y `L01`/`L03`/`L05` heredados, sin `G-10`. Se mantiene visible la incidencia `G-11` del Tester sobre `temporary/` (§7 y §9). Historial: `b571cab` fue **`NO-PASSED`** por `H01`, reproducido y luego cerrado en `6630dd2`; ver §8.1.

---

## 1. Independencia, método y concurrencia

- **Independencia:** no se reutilizaron escenarios ni aserciones del implementador para el veredicto. Se escribió un script propio de verificación en vivo (`temporary/imp13-t03-tester/live_verify.py`) que solo reutiliza la infraestructura de arranque y fixtures sintéticos del arnés (`start_environment`/`stop_environment`, cuentas sintéticas y `ApiClient`). El Gate se ejecutó con el comando contractual, sin cambios en `tests/e2e/`.
- **Entorno real:** Uvicorn + Vite reales, navegador `msedge` headless, SQLite aislada en `tests/.tmp/e2e-<uuid>`, 0 mocks, 0 `page.route`, 0 clics forzados, 0 overrides de rate-limit.
- **Concurrencia declarada:** el Architect aplicó y commiteó el fix de `H01` (`6630dd2`, 21:51) mientras esta sesión ejecutaba las suites. Se congeló el producto por SHA-256 (`8B22…`) antes y después de las corridas; el archivo es idéntico en el árbol y en el commit. Las suites se ejecutaron sobre ese producto; `pytest --collect-only` sobre `6630dd2` confirma **808 tests = 805 passed + 3 skipped**, exactamente el resultado obtenido. El commit incorporó además copias de evidencias del Tester generadas hasta ese momento; el presente reporte es la fuente de verdad final.
- **Material efímero:** solo `temporary/imp13-t03-tester/` (scratch). Sin `%TEMP%`. Ver incidencia de `temporary/` en §7.

---

## 2. Resultado por criterio (`CA-01` .. `CA-07`)

| CA | `b571cab` (auditado) | `6630dd2` (fix, HEAD) | Evidencia principal |
|---|---|---|---|
| **CA-01** Cards del Visor | **PASSED** | **PASSED** | `IMP13-T03-tester-live.txt` T-01; `IMP13-T03-tester-cards-*` (8 capturas); Gate `S76` |
| **CA-02** Sin Proveedor LLM | **PASSED** | **PASSED** | `T-02`; Gate `S77` |
| **CA-03** Respaldo v2 + Recuperación | **NO CONFORME** (`H01`) | **PASSED** (reauditoría `CONFORME CON RESERVAS`; `R-M01`/`R-M03` a `P-05b`) | `T-06`, `S51`, `S78`, `IMP13-T03-tester-h01-repro.*` vs `-h01-fixed.*`; Auditor §7 |
| **CA-04** Export único en Búsqueda | **PASSED** | **PASSED** | `T-03`; Gate `S79` |
| **CA-05** «← Atrás» + Búsqueda preservada | **PASSED** | **PASSED** | `T-04`; Gate `S80` |
| **CA-06** Picker nativo al frente | **PASSED** (headless; foreground manual) | **PASSED** (headless; foreground manual) | `T-05`; Gate `S81` |
| **CA-07** Carpetas de usuario / path policy | **PASSED** | **PASSED** | `T-05`; Gate `S81`; suites unitarias del fix |

### CA-01 — Cards del Visor

- **5 sub-cards** reales (`receipt-card-header/issuer/customer/amounts/items`), **20 celdas** `.receipt-cell` en lectura (`label` + `.readonly-value`) y edición (`label` + `input|select|textarea`), con **borde 1 px sólido** y fondo tintado distinto del fondo de página (Claro `rgb(241,245,249)` vs `rgb(248,250,252)`; Oscuro `rgb(22,35,58)` vs `rgb(11,18,32)`).
- Valores verificados: RUC `20123456786`, `Inversiones Ñandú S.A.C.`, `Juan Pérez`, direcciones completas, subtotal `1100.00`, IGV `198.00`, total `1298.00`, 2 ítems.
- **0 overflow** en 1440×900 y 360×800, Claro y Oscuro, lectura y edición (8 combinaciones); 8 capturas propias `IMP13-T03-tester-cards-{light,dark}-{1440,360}-{read,edit}.png`.
- Gate `S76`: 5 cards / 20 celdas y 0 overflow en las 4 combinaciones; 8 capturas `IMP13-T03-e2e-cards-*` regeneradas.
- `impeccable` manual: jerarquía y propósito claros, estados completos, foco conservado; contraste WCAG recalculado por el Auditor en 6.92:1 / 7.63:1 (etiquetas), 16.30:1 / 14.35:1 (valores). Sin hallazgo material nuevo.

### CA-02 — Retirar «Proveedor LLM»

- UI admin sin `#settings-llm-heading` y sin «Proveedor LLM»/«LLM provider»; `Respaldo` y `Recuperación` presentes. Usuario sin pestaña Sistema ni sección de Recuperación.
- API admin `GET /api/v1/settings/system` → `llm_enabled: false`, `llm_provider: disabled`; usuario → `403`.
- Gate `S77` confirma ambos perfiles. 0 llamadas a proveedores reales (`G-5` intacto).

### CA-03 — Respaldo v2, descarga, recuperación y seguridad

**Camino normal (verificado en vivo por el Tester, 21 documentos sintéticos):**

- `POST /api/v1/settings/backup` → `200`; `.zip` con **25 entradas**: `metadata.json`, `manifest.json`, `database/doclenz.db` y **21 objetos** `files/*`; `manifest.objects` = 21 = `files/*`; SHA-256 y tamaños de todos los objetos y del snapshot coinciden; `metadata` con 21 documentos / 21 receipts / 42 ítems; `documents` del snapshot = 21; `receipt_items` = 42; `format_version: 2`; sin `password_hash` en `metadata.json`.
- `GET /api/v1/settings/backups` → lista con `filename`, `created_at`, `size_bytes`; sin rutas del host. `GET .../{filename}/download` → `application/zip`, `nosniff`, `attachment`, bytes idénticos a la UI.
- **Restauración por selección local** y **por `.zip` subido**, ambas con diálogo de confirmación y respaldo preventivo visible: `restored_documents=21`, `restored_receipts=21`; documento eliminado antes de restaurar vuelve; hash de todos los archivos restaurados = estado previo; `pre_restore_backup` aparece en la lista y en el éxito.
- **RBAC:** `user` → `403` en listar, descargar y restaurar.
- **ZIP corrupto** → `422 RESTORE_INVALID_ZIP`; **zip-slip** (`files/../evil.pdf`) → `422 RESTORE_ZIP_SLIP`; estado (ids, counts, hashes de archivos) idéntico antes/después; 0 `.restore-*` residuales.
- Gate `S78`: 26 objetos, `restored_documents=26`, `restored_receipts=26`, 403 y 422; `S51` valida 23 objetos + 45 ítems.

**`H01` en `b571cab` (NO CONFORME, reproducido):** con `DOCLENZ_STORAGE_PATH` igual al directorio de la BD, restaurar devuelve **500**, deja la BD como archivo SQLite **sin tablas** y **elimina un archivo ajeno** de la raíz de almacenamiento. Evidencia: `IMP13-T03-tester-h01-repro.json/.txt`. Causa: el barrido de «sobrantes» movía todo archivo no-objeto (incluida la BD) a un staging que se borra al final.

**Fix `6630dd2` (PASSED funcional):** el barrido se limita a las claves registradas en la BD y excluye la BD/sidecars; misma reproducción → **200**, BD con todas sus tablas, `GET /documents` 200, archivo ajeno **preservado**. Evidencia: `IMP13-T03-tester-h01-fixed.*`; regresión dedicada en `test_restore_preserves_database_and_foreign_files_when_storage_is_the_db_directory`. Persisten `M01` (MEDIUM, reconciliación de `storage_path` al restaurar un respaldo antiguo) y `M03` (lock implementado; sin prueba de escritura concurrente real), ya reportados por el Auditor; ninguno es `CRITICAL/HIGH`.

### CA-04 — Export único en Búsqueda

- Exactamente **1** `[data-testid="search-export"]`; con 0 seleccionados: `disabled`, `title` y aviso visible «Selecciona al menos un comprobante para exportar»; `search-selection-export` **0**.
- Con 1 seleccionado: habilitado; XLSX descargado con **exactamente 1 fila** y el comprobante seleccionado (`E001-1472`); al deseleccionar vuelve a `disabled` + aviso.
- Gate `S79`: 2 seleccionados → XLSX con 2 filas (`B010-00092001`, `B010-00092002`); sin duplicado en la barra.

### CA-05 — «← Atrás» universal y restauración de Búsqueda

- Búsqueda `COMPROBANTE` + `date_from=2020-01-01` + modo `lexical`, página 2 (`21-21 de 21`, 1 tarjeta): clic en cita → visor → `viewer-back` → **`/search` con query, filtro, modo, página y tarjetas idénticas**.
- Sidebar → Biblioteca → Búsqueda: **no resucita** la búsqueda (vista inicial y campo vacío).
- Fallbacks directos sin historial: `/search → /library`, `/settings → /library`, `/library → /` (corrige `H-02`), `/evals → /library`.
- Regreso al lote: `viewer-back` dispara «Cambios sin guardar», «Salir sin guardar» devuelve a `/import-review` con el lote intacto.
- Gate `S80`: página `21-23 de 23`, 3 tarjetas restauradas; `sidebar_no_restore: true`; `batch_back_kept: true`; fallbacks `/search → /library`, `/settings → /library`.

### CA-06 — Picker nativo al frente (headless)

- `POST /api/v1/system/pick-folder` con `DOCLENZ_DISABLE_NATIVE_PICKER=1` → **200** `{supported:false, cancelled:false, folder_path:null}` (sin 500); UI cae a `data-picker-source="input"` y no muestra rutas absolutas.
- Código verificado: `withdraw` → `-topmost` → `lift` → `focus_force` → `update` → `SetForegroundWindow` con guardas; `destroy()` en `finally`; fallback sin filtrar detalles.
- **Foreground real del diálogo del SO:** cobertura `LIMITED`; queda para validación manual con escritorio real (declarado, no se maquilla).

### CA-07 — Carpetas de usuario y política de rutas

- Carpeta sintética permitida: `preview` 200 (`supported=1`, `ignored=1`, solo nombres) e **importación real** +1 documento; respuesta sin rutas absolutas.
- `SystemRoot` y raíz de disco → **403 `PROTECTED_PATH`** en preview e import (sin alterar counts). UNC `\\server\share` → **422 `UNSUPPORTED_PATH_FORM`**.
- Suite unitaria/integración del fix: registro acotado de raíces elegidas, `Desktop`/`Documents`/`Downloads`/`OneDrive`, rechazo de protegidas/raíz/UNC/symlink; Gate `S81` confirma 403 y ausencia de rutas en el DOM.

---

## 3. Gate E2E Human-Like (independiente)

Comando exacto (raíz del proyecto, SQLite aislada, Uvicorn + Vite reales, `msedge` headless):

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP13/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP13-T03-tester-e2e
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

**Resultado: `83 passed in 560.51s` (83/83, 0 failed, 0 skipped).** 82 escenarios + `S30` + `test_e2e_screenshots`.

- `S51`, `S76`..`S81` PASSED; `S76` 5 cards/20 celdas y 0 overflow; `S78` 26 documentos/receipts y 51 ítems, restauración y 403/422; `S79` 2 filas exactas; `S80` `21-23 de 23` con 3 tarjetas y fallbacks; `S81` 403 `PROTECTED_PATH`.
- **0 `pageerror`**, **0 HTTP 5xx**; 112 eventos de red, todos 4xx esperados (401 de sondeos/sesión, 404 de documentos eliminados, 422 de rechazos, 415 de `.txt`).
- Teardown: **0 listeners** en 8000/5173, workdir eliminado, `docs/images/` restaurado a `HEAD`.
- Evidencias: `IMP13-T03-tester-e2e-results.json/.txt`, `-console.json/.txt`, `-green.txt`, `-pytest.txt`. Las 8 capturas `IMP13-T03-e2e-cards-*` que regenera el Gate se restauraron a la versión de `HEAD` para no reescribir evidencia ajena.

---

## 4. Suites y estáticos

| Comprobación | `b571cab` | `6630dd2` (fix, HEAD) |
|---|---|---|
| Backend canónico | **791 passed, 3 skipped** (720.27 s) | **805 passed, 3 skipped** (873.40 s) |
| Backend invertido | **791 passed, 3 skipped** (883.95 s) | **805 passed, 3 skipped** (638.12 s) |
| Focalizado IMP13 (backup + picker + contratos) | — | **32 passed** (24.01 s; recolecta 808 = 805 + 3) |
| Frontend Vitest | — | **73/73 archivos, 577/577 pruebas** (132.51 s) |
| `pnpm typecheck` / `lint` / `build` | — | **0 / 0 / 0** (aviso preexistente de chunk 547.19 kB) |
| `ruff check backend` | — | **0** |
| `ruff` con config sobre las 3 suites nuevas | — | **0** (`L06` corregido) |
| `mypy --strict` | — | **0, 91 archivos** |
| Contratos | — | **0 drift**, guardia **20 passed (4/4)**, **42/42** `operationId` únicos |
| `uv audit` | — | **0** (74 paquetes) |
| `pnpm audit` | — | **1 LOW** (`minimatch`, dev, 33 rutas; heredado de IMP12, diferido a `P-05b`) |
| `check-hygiene.py` | — | **0 findings (P4 = 0)** |

Evidencias: `IMP13-T03-tester-backend-{canonical,inverted}-{b571cab,fixed}.txt`, `-frontend.txt`, `-static.txt`, `-audits.txt`, `-hygiene.txt`, `-scope.txt`.

---

## 5. Auditoría y reauditoría final

- **Auditoría original (`b571cab`):** `NOT_READY` — 0 `CRITICAL` / 1 `HIGH` (`H01`) / 4 `MEDIUM` / 7 `LOW` / 8 `INFO` (`IMP13-T03-auditor.md` §1–§6).
- **Reauditoría focalizada de `CA-03` (`6630dd2`, 2026-12-06):** `IMP13-T03-auditor.md` **§7** → **`READY_WITH_CONCERNS`**, **0 `CRITICAL` / 0 `HIGH`**. `H01` **RESUELTO** por mecanismo, regresión dedicada y corroboración en vivo con las evidencias `IMP13-T03-tester-h01-repro.*` / `-h01-fixed.*`. `M02`, `M04`, `L02`, `L04` y `L06` cerrados.
- **Residuales declarados:** `R-M01` (`MEDIUM`: reconciliación de `system_settings.storage_path` al restaurar respaldos antiguos) y `R-M03` (`MEDIUM`: el lock serializa restauraciones, pero no coordina escrituras ya despachadas al threadpool); `N01` (`LOW`: `409 RESTORE_BUSY` se presenta como fallo de integridad) y `L01`/`L03`/`L05` heredados. Todos se difieren a **`P-05b`** sin `G-10`; no hay `RIESGO ACEPTADO`.
- **Consecuencia:** el criterio de salida «Auditor sin `CRITICAL`/`HIGH`» **queda cumplido** con la reauditoría. No hay fallo funcional ni `CRITICAL/HIGH` abierto; el bloque puede cerrarse con la deuda `MEDIUM`/`LOW` explícita.

---

## 6. Alcance

- `f780c9c..b571cab`: 139 archivos (producto en `backend/` + `frontend/`, pruebas en `tests/`, contratos en `docs/architecture/`, paquete y reportes). `f780c9c..6630dd2` añade el fix de `backup.py`, 3 suites y el addendum Loop 1 del Developer.
- **0 cambios** en `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `pyproject.toml`, `uv.lock`, `package.json` o `pnpm-lock.yaml`.
- Sin dependencias nuevas, sin Docker, sin LLM reales, sin datos reales.
- `git remote -v` vacío; **0 `git push`**; árbol limpio salvo `.pi/` local no versionado, `reports/audits/IMP13/` (del Auditor) y las evidencias del Gate de este Tester. `temporary/` ver §7.

---

## 7. Higiene, teardown e incidencia

- `check-hygiene.py = 0 (P4 = 0)` tras escribir todas las evidencias; 0 rutas absolutas del host ni secretos en archivos indexados.
- Teardown: **0 listeners** en 8000/5173/8113; 0 procesos propios; workdirs `tests/.tmp/e2e-*` y `h01-*` eliminados.
- `docs/images/` y `reports/implementation/IMP12/evidence/IMP12-T03-e2e-ui-dark-1440.png` restaurados a `HEAD` tras las capturas del Gate. `IMP/` e `IMP2/` sin cambios en Git.
- **Incidencia del propio Tester (G-11):** al preparar el scratch se ejecutó por error `Remove-Item -Recurse -Force temporary` desde la raíz; se eliminó el contenido previo **no versionado** de `temporary/` (scratch de verificaciones anteriores; los reportes previos referencian, entre otros, `imp9-t02-tester`, `imp11-t02/03-tester`, `chaos-qa` e `IMP4-T06-backup`). No afectó producto, pruebas, contratos, `reports/` ni Git; no es recuperable desde Git. La carpeta quedó recreada y solo contiene `temporary/imp13-t03-tester/`. Se declara como incumplimiento de `G-11` del arnés de verificación, no del producto; el CTO/Lino deciden si requiere restauración desde otra copia.

---

## 8. Dictamen final del bloque

**`CONFORME / PASSED`** para `P-05-IMP13` sobre **`6630dd2`** (fix `H01`):

1. **CA-01..CA-07 PASSED** por verificación independiente en vivo: CA-03 supera la reauditoría del Auditor (`CONFORME CON RESERVAS`; `H01` resuelto) y el resto ya era conforme.
2. **Gate E2E 83/83**, 0 `pageerror`, 0 HTTP 5xx; backend **805+805** en órdenes canónico e invertido (3 skipped preexistentes); frontend **577/577**; `ruff`/`mypy --strict`/`tsc`/`eslint`/`build`/contratos (`0 drift`, guardia 4/4, 42/42) en **0**; `uv audit` **0**; higiene **0 (P4 = 0)**.
3. **Auditor:** `READY_WITH_CONCERNS` con **0 `CRITICAL`/0 `HIGH`**; se cumple el criterio de salida del paquete.
4. **Sin fallos funcionales ni `CRITICAL`/`HIGH` abiertos.** La deuda `MEDIUM`/`LOW` (`R-M01`, `R-M03`, `N01`, `L01`/`L03`/`L05`) y el `pnpm audit` LOW `minimatch` (dev) quedan **explícitamente diferidos a `P-05b`**, sin `G-10`.
5. **Validación manual pendiente (no bloqueante):** primer plano real del picker nativo en un escritorio real; el resto del comportamiento headless está verificado.

### 8.1 Historial (declarado, no oculto)

- Sobre `b571cab` el Tester reprodujo **`H01`**: con `DOCLENZ_STORAGE_PATH` igual al directorio de la BD, restaurar devolvía **500**, dejaba la BD sin tablas y eliminaba un archivo ajeno. Por eso el dictamen previo de ese estado fue **`NO-PASSED`** (`IMP13-T03-tester-h01-repro.*`).
- El fix `6630dd2` cambia el barrido a las claves registradas en la BD, protege la BD/sidecars y añade regresiones; la misma reproducción devuelve **200**, BD íntegra y archivo ajeno preservado (`IMP13-T03-tester-h01-fixed.*`). La reauditoría §7 confirma el cierre y el dictamen final lo supersede.
- La incidencia **`G-11` del Tester** sobre `temporary/` (§7) es una no conformidad de proceso del arnés de verificación, no del producto; se mantiene visible en §9 y no se usa para justificar el `PASSED` funcional.

---

## 9. Cierre

- **Reauditoría de referencia:** `reports/audits/IMP13/IMP13-T03-auditor.md` **§7** (2026-12-06, sobre `6630dd2`): `READY_WITH_CONCERNS`, **0 `CRITICAL`/0 `HIGH`**; `H01` **RESUELTO** con regresión y corroboración en vivo; `M02`/`M04`/`L02`/`L04`/`L06` cerrados.
- **Deuda explícita a `P-05b` (sin `G-10`):** `R-M01` y `R-M03` (`MEDIUM`), `N01` (`LOW`) y `L01`/`L03`/`L05` heredados; más el `pnpm audit` LOW `minimatch` (dev) ya conocido y el foreground real del picker para validación manual.
- **Incidencia `temporary/` (`G-11`) — visible:** al preparar el scratch se ejecutó por error `Remove-Item -Recurse -Force temporary` desde la raíz; se eliminó el contenido previo **no versionado** (scratch de testers anteriores) y **no es recuperable desde Git**. No hubo impacto en producto, pruebas, contratos, `reports/`, `docs/images` ni historial Git; la carpeta quedó recreada y solo contiene `temporary/imp13-t03-tester/`. Queda como no conformidad de proceso del Tester para decisión de CTO/Lino.
- **Dictamen final del bloque:** **`CONFORME / PASSED`** sobre `6630dd2`, con la deuda `MEDIUM`/`LOW` diferida a `P-05b` y la incidencia de proceso declarada.
- **Evidencias de cierre:** `IMP13-T03-tester.md`, `IMP13-T03-tester-live.*`, `IMP13-T03-tester-h01-{repro,fixed}.*`, `IMP13-T03-tester-e2e-*`, `IMP13-T03-tester-backend-*`, `IMP13-T03-tester-frontend.txt`, `-static.txt`, `-audits.txt`, `-hygiene.txt`, `-scope.txt` y las 8 capturas `IMP13-T03-tester-cards-*`.
