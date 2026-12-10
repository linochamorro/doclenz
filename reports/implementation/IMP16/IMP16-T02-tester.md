# IMP16-T02 — Verificación independiente del Tester (P-05-IMP16)

- **Bloque:** `P-05-IMP16` · **Tarea:** `IMP16-T02` · **Riesgo:** 2
- **Rol:** `Tester` independiente en sesión hija separada (sin suplantación).
- **Base verificada:** `HEAD 9d17982` (`test(IMP16-T02)`), producto `72cd552` (`feat(IMP16-T01)`), base `2955c04` (`P-05-IMP15`). 2 commits locales, sin remoto ni `push`. **Re-verificado en `HEAD c85a414` (producto `049a763` con `c472abe`) — ver §14.**
- **Paquete:** `docs/sdd/packages/P-05-IMP16-login-split-single-dupes-storage-picker-bulk-fix.md` · **Criterios:** `CA-01`..`CA-04`.
- **Fecha:** `2026-12-09` · **Datos:** 100 % sintéticos · **P4 = 0** · sin Docker, sin LLM reales.
- **G-11 ESTRICTO:** `temporary/` no fue leído, modificado ni eliminado; no se ejecutó ningún `Remove-Item`. Material efímero solo en `tests/.tmp/tester-imp16/`.
- **Dictamen final:** **`CONFORME / PASSED`** (re-verificación §14, `HEAD c85a414`): `CA-01`..`CA-04` `PASSED`; `M01` y `L01` cerrados en vivo; Gate E2E **93/93**; backend **914+914** (3 skipped); frontend **634/634**.
- **Dictamen inicial (histórico, superado por §14):** `NO-PASSED` sobre `HEAD 9d17982` por la re-evaluación de la tupla editada (`M01`).

> La conformidad se emite contra el paquete aprobado y la evidencia reproducida en vivo, no contra la interpretación del implementador. No se editó producto, pruebas permanentes, contratos, `STATE.md`, `docs/sdd/` ni `docs/images/`.

---

## 1. Entorno y método

| Elemento | Verificación |
|---|---|
| Servidores | `Uvicorn` (`127.0.0.1:8000`) + `Vite` (`127.0.0.1:5173`) reales, arrancados con el runtime del arnés (`tests/e2e/support/runtime.py`). |
| Persistencia | SQLite aislada por corrida en `tests/.tmp/e2e-<uuid>/` (fuera de `data/` y de `temporary/`). |
| Navegador | `msedge` real, headless, `1440x900` escritorio y `360x800` móvil, locale `es-ES`. |
| Sin muletas | `0` respuestas simuladas de API, `0` overrides de rate-limit, `0` clics `force`; único bloqueo de asset permitido por `CA-01` (`/login-hero.png`) para probar el fallback sin imagen rota. |
| Script propio | `tests/.tmp/tester-imp16/live_check.py` — verificación independiente (solo lectura de producto; 0 ediciones). |
| Gate oficial | `tests/e2e/test_e2e_battery.py` con el comando literal del DoD y evidencia `IMP16-T02-tester-e2e-*`. |

---

## 2. Resultado por criterio

| Criterio | Resultado | Evidencia principal |
|---|---|---|
| **`CA-01`** — Login en 2 columnas equilibradas con hero real + fallback SVG, copy ES/EN y tarjeta funcional; 360×800 en 1 columna, Claro/Oscuro, 0 overflow | **`PASSED`** | `evidence/IMP16-T02-tester-live.json` (`CA-01`), `IMP16-T02-tester-login-{light,dark}-{1440,360}.png`, `IMP16-T02-tester-login-fallback-1440.png`, Gate `S88` |
| **`CA-02`** — Duplicados en carga individual: alerta con solo `Conservar ambos`/`Reemplazar anterior`, `Guardar` bloqueado sin decisión, conservar/reemplazar/RBAC/eliminar, **y re-evaluación al editar tipo/serie/correlativo** | **`NO-PASSED`** (flujos principales `PASSED`; re-evaluación de la tupla editada `FAILED`) | `evidence/IMP16-T02-tester-live.json` (`CA-02` y `CA-02-REVAL`), `IMP16-T02-tester-duplicates-*.png`, Gate `S89` |
| **`CA-03`** — Ruta `readOnly`, botón `Cambiar`, aviso headless `supported:false` sin escritura ni `PATCH`, validación de ruta en backend y flujo nativo documentado para validación manual | **`PASSED`** | `evidence/IMP16-T02-tester-live.json` (`CA-03`), `IMP16-T02-tester-storage-headless.png`, Gate `S90` |
| **`CA-04`** — Bulk-edit con 2 seleccionados: un POST con ids reales sin `[]`, `Aplicar` deshabilitado tras éxito, nunca error+éxito simultáneos, cierre limpio y búsqueda refrescada | **`PASSED`** | `evidence/IMP16-T02-tester-live.json` (`CA-04`), `IMP16-T02-tester-bulk-edit.png`, Gate `S91` |

---

## 3. `CA-01` — Login en 2 columnas (en vivo) — `PASSED`

| Medición | 1440×900 Claro | 1440×900 Oscuro | 360×800 Claro | 360×800 Oscuro |
|---|---|---|---|---|
| Columnas CSS | **492 px / 492 px** | 492 px / 492 px | **1 columna (328 px)** | 1 columna (328 px) |
| Gap | 56 px | 56 px | — | — |
| Hero | `data-hero-state="image"` · `1152×864` · `naturalWidth>0` | imagen | imagen | imagen |
| SVG de respaldo montado | Sí | Sí | Sí | Sí |
| Puntos clave | 3 | 3 | 3 | 3 |
| Overflow horizontal | **0** | **0** | **0** | **0** |
| Imágenes rotas | **0** | **0** | **0** | **0** |

- **Copy ES:** titular «Tus comprobantes SUNAT, claros y buscables en segundos.» + 3 puntos; tarjeta «Iniciar sesión».
- **Copy EN:** tras el selector del footer, `documentElement.lang="en"`, titular «Your SUNAT receipts, structured and searchable in seconds.», 3 puntos y tarjeta «Sign in».
- **Tarjeta funcional:** login real con `admin` → redirección a `/` y topbar visible.
- **Fallback controlado:** bloqueando solo `/login-hero.png`, React retira el `<img>` (`data-hero-state="fallback"`, 0 nodos de imagen) y conserva el SVG, el titular y la tarjeta; **0 imágenes rotas**.

Capturas: `IMP16-T02-tester-login-light-1440.png`, `IMP16-T02-tester-login-dark-1440.png`, `IMP16-T02-tester-login-light-360.png`, `IMP16-T02-tester-login-dark-360.png`, `IMP16-T02-tester-login-fallback-1440.png`.

---

## 4. `CA-02` — Duplicados en carga individual (en vivo) — `NO-PASSED`

### 4.1 Flujos verificados y `PASSED`

- **Alerta sin decisión:** un borrador subido individualmente con la misma tupla que un confirmado muestra `[data-testid="viewer-duplicate"]` con badge **«Posible duplicado»**, número `F016-00091001`, emisor, fecha y total `118.00`; el grupo contiene **exactamente 2 botones**: `Conservar ambos` y `Reemplazar anterior`. `Guardar` está **deshabilitado**, con `aria-describedby` y el aviso «Elige Conservar ambos o Reemplazar anterior para poder guardar.».
- **`Conservar ambos`:** `aria-pressed="true"`, se habilita `Guardar`, el nuevo queda `confirmed` y el existente sigue **200 / confirmed** con su número intacto.
- **`Reemplazar anterior` (admin):** se captura **1 `PATCH /api/v1/documents/{id}/receipt` con `keep_draft=true`** y **1 `POST /api/v1/documents/confirm-batch`** con `document_ids=[nuevo]` y `replace_pairs=[{document_id, replace_document_id}]`; el anterior responde **404**, el nuevo queda `confirmed` y aparece «Comprobante guardado y anterior reemplazado.».
- **RBAC `user`:** con un confirmado ajeno, `Reemplazar anterior` está **deshabilitado** con «Sin permiso para reemplazar un comprobante de otro usuario.», `Conservar ambos` habilitado, `Guardar` bloqueado y la API `check-duplicates` devuelve `can_replace=false`; el existente sigue confirmado.
- **`Eliminar`:** descarta el borrador (`GET` → **404**) y el confirmado anterior permanece **200 / confirmed**.

### 4.2 Re-evaluación al editar `tipo/serie/correlativo` — **`FAILED`**

Reproducción mínima en vivo (sin mocks), con `CA-02-REVAL`:

1. Confirmado existente: `(factura, F016, 00091005)`.
2. Borrador individual nuevo: `(factura, F016, 00091006)` → sin coincidencias, **sin alerta** (correcto) y `Guardar` habilitado.
3. Se edita `#receipt-correlative` a `00091005` **sin guardar**. El frontend **sí reenvía** `POST /api/v1/documents/check-duplicates` (2 peticiones con el mismo cuerpo `{document_ids:[borrador]}`), pero el backend recalcula la tupla desde la **fila persistida** (`00091006`) y responde sin coincidencias.
4. Resultado medido: `alert_after_edit=false`, `save_enabled_after_edit=true`, `Guardar` **no bloqueado**.
5. Al guardar, el `PATCH` persiste la tupla editada y **confirma** el documento: quedan **dos confirmados** con `(factura, F016, 00091005)` y `duplicate_confirmed_without_alert=true`.

Evidencia: `IMP16-T02-tester-live.json → CA-02-REVAL` (`initial_tuple`, `edited_tuple`, `check_requests=2`, `check_bodies`, `alert_after_edit=false`, `save_enabled_after_edit=true`, `confirmed_tuples` duplicadas).

**Causa raíz:** `DuplicateCheckRequest` solo acepta `document_ids` (`backend/app/modules/ingestion/schemas.py:152-155`) y `check_duplicates` relee la tupla persistida (`backend/app/modules/ingestion/routes.py:1186-1197`); el `PATCH …/receipt` confirma sin guardia de duplicados (`routes.py:915`). La prueba `tests/frontend/imp16-t01-single-duplicates.test.tsx:269-282` solo comprueba un segundo envío con el **mismo** cuerpo, por lo que no cubre el requisito.

**Impacto:** el mecanismo anti-duplicados se elude con una edición legítima de la tupla: se confirma un duplicado sin alerta ni decisión explícita. No hay pérdida de archivos, escalada de privilegios ni exposición de datos; el reemplazo atómico y su RBAC permanecen correctos. Coincide con el hallazgo `M01` (MEDIUM) del Auditor (`reports/audits/IMP16/IMP16-T02-auditor.md`), que recomienda remediar sin `G-10`.

**Remediación sugerida (no aplicada por el Tester):** enviar la tupla candidata normalizada en `DuplicateCheckRequest` (o persistir el borrador con `keep_draft=true` y re-consultar justo antes de confirmar) y añadir una prueba RED que edite la tupla y exija la alerta real, no un segundo envío idéntico.

---

## 5. `CA-03` — Ruta de almacenamiento (en vivo) — `PASSED`

- `#settings-storage-path`: `readOnly=true`, `aria-readonly="true"`, clase `input-readonly`; escribir con teclado **no** altera el valor.
- Botón `[data-testid="settings-storage-change"]` = **`Cambiar`**, habilitado.
- Con `DOCLENZ_DISABLE_NATIVE_PICKER=1`: al pulsar aparece `[data-testid="settings-storage-unsupported"]` («El selector nativo de carpetas requiere un entorno gráfico local. En modo headless la ruta no puede cambiarse desde aquí.»), **no** se abre diálogo, la ruta y la cuota no cambian, el campo sigue `readOnly`, **0 `PATCH`** y **1** `POST /api/v1/system/pick-folder`. Verificación API directa: `{"supported": false, "cancelled": false, "folder_path": null}`.
- **Validación PATCH real (backend):** `storage_path=".."` → **422 `INVALID_STORAGE_PATH`**; raíz del volumen (derivada del workdir, sin ruta del host en evidencia) → **422 `INVALID_STORAGE_PATH`**; `storage_path=null` → **422 `INVALID_STORAGE_PATH`**; cambio a carpeta distinta con documentos existentes → **409 `STORAGE_PATH_CHANGE_REQUIRES_COPY`**. La configuración no cambia tras las pruebas.
- **Límite documentado:** el flujo nativo con selección de carpeta y diálogo «Confirmar cambio» requiere escritorio local; queda para **validación manual de Lino**. Su cobertura sustituta automatizada está en `tests/frontend/imp16-t01-storage-path.test.tsx` (diálogo, misma carpeta, PATCH con cuota, error y paridad EN).

Captura: `IMP16-T02-tester-storage-headless.png`.

---

## 6. `CA-04` — «Editar en lote» (en vivo) — `PASSED`

- Búsqueda real con token sintético, selección de 2 comprobantes y apertura del modal.
- **1 solo** `POST /api/v1/receipts/bulk-update` con `document_ids` igual a los **2 ids reales** seleccionados (sin `[]`); resultado «2 comprobantes actualizados.» y **0** `bulk-error` simultáneo.
- Tras el éxito, `Aplicar` queda **deshabilitado**; un clic forzado por DOM **no** envía un segundo POST ni una lista vacía.
- Modificar un campo vuelve a habilitar `Aplicar`; `Cerrar` desmonta el diálogo y limpia resultado/error (reabrir no muestra residuos).
- La consulta conserva el token y los resultados se refrescan con el nuevo emisor; verificación API de ambos comprobantes.

Captura: `IMP16-T02-tester-bulk-edit.png`.

---

## 7. Consola y red (script propio)

| Métrica | Resultado |
|---|---|
| `pageerror` | **0** |
| HTTP 5xx | **0** |
| `console.error` | 12: 10 × `401` de `auth/me` previo al login (esperado), 1 × `404` del borrador eliminado (esperado) y 1 × `net::ERR_FAILED` del asset bloqueado a propósito para el fallback |
| Documentos tras limpieza | **0** (teardown completo en la SQLite efímera) |

---

## 8. Gate E2E Human-Like (oficial)

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP16/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP16-T02-tester-e2e
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

| Métrica | Resultado |
|---|---|
| Nodos | **93/93 `PASSED`** (91 escenarios + `S30` + `test_e2e_screenshots`; `counts.total=92`, `failed=0`) |
| Duración | `904.13 s` (0:15:04) |
| `S88` / `S89` / `S90` / `S91` | `PASSED` (8.161 s / 11.810 s / 3.224 s / 5.231 s) |
| `pageerror` | **0** |
| HTTP 5xx | **0** |
| Teardown | `port 8000: 0 listeners` · `port 5173: 0 listeners` · `workdir removed: yes` |

Evidencias: `IMP16-T02-tester-e2e-{green.txt,results.json,results.txt,console.json,console.txt,pytest.txt}`.
El gate **no cubre** la edición de la tupla SUNAT sin guardar; por eso `CA-02` puede ser `NO-PASSED` con `S89` en verde.

---

## 9. Suites permanentes, estáticos, contratos y auditorías

| Suite / check | Resultado |
|---|---|
| Backend canónico | **905 passed, 3 skipped** (499.61 s) |
| Backend invertido | **905 passed, 3 skipped** (472.79 s) |
| Frontend `pnpm test` | **79 archivos / 632 pruebas PASSED** (80.40 s) — ver incidencia `I01` |
| `pnpm typecheck` | 0 errores |
| `pnpm lint` | 0 errores |
| `pnpm build` | OK (aviso preexistente de chunk > 500 kB) |
| `ruff check backend` | `All checks passed!` |
| `mypy --strict backend/app tools/scripts` | **0 issues en 96 archivos** |
| `export-contracts.py --check` | Contratos sincronizados y hashes válidos (**0 drift**) |
| `tests/unit/test_contract_guard.py` | **4/4 PASSED** |
| `openapi-v1.json` | **42 operaciones / 42 `operationId` únicos** |
| `uv audit --project backend` | **0 vulnerabilidades** (74 paquetes) |
| `pnpm audit` | **1 LOW** `minimatch` (dev, vía `eslint`) — deuda preexistente de `P-05b`; **no se parcheó**, sin `G-10` |

Detalle en `IMP16-T02-tester-suites.txt` y `IMP16-T02-tester-static.txt`.

---

## 10. Alcance, higiene y teardown

- **Rango `2955c04..9d17982` (49 archivos):** producto `frontend/src/features/auth/LoginView.tsx`, `frontend/src/features/viewer/{DocumentView,ReceiptEditor}.tsx`, `frontend/src/features/settings/components/SystemTab.tsx`, `frontend/src/features/search/{SearchView.tsx,components/BulkEditDialog.tsx}`, `frontend/src/shared/i18n/dictionaries.ts`, `frontend/src/styles.css`, hero `frontend/public/login-hero.png`; pruebas `tests/frontend/imp16-t01-*` + stubs en 8 suites existentes, `tests/e2e/battery.py`; docs `docs/architecture/04-api-and-component-contract.md` y el paquete; reportes/evidencias `IMP16`.
- **Fuera de alcance (sin cambios):** `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `temporary/`, dependencias (`backend/pyproject.toml`, `uv.lock`, `frontend/package.json`, `pnpm-lock.yaml`), `backend/` de producto, contratos generados, Docker y LLM. `IMP/` e `IMP2/` intactos.
- **Higiene:** `check-hygiene.py` → **0 findings (P4 = 0)** antes de escribir evidencias y tras el cierre; salidas normalizadas a `<PROJECT_ROOT>`, sin rutas del host ni secretos.
- **Teardown:** `port 8000: 0 listeners` · `port 5173: 0 listeners` · workdir efímero eliminado; 0 procesos propios activos.
- **Side effects del Gate revertidos:** `docs/images/imp-05-viewer-receipt-items-{light,dark}.png`, evidencias ajenas `IMP13-T03-e2e-*` y `IMP16-T02-e2e-login-light-1440.png` restaurados con `git checkout`; sin diff residual.
- **G-11:** `temporary/` intacto; 0 accesos y 0 `Remove-Item`.
- **Git:** 0 `commit` y 0 `push`; árbol solo con `.pi/` local, `reports/audits/IMP16/` (Auditor), `IMP16-T02-task.md` y mis evidencias `IMP16-T02-tester-*`.

---

## 11. Incidencias (append-only, 7 campos)

| ID | Fecha | Severidad | Contexto | Causa | Solución | Verificación | Límites |
|---|---|---|---|---|---|---|---|
| `IMP16-T02-T01-I01` | 2026-12-09 | Baja | 1.ª corrida completa de Vitest registró 1 fallo en `imp-t02-auth-ux.test.tsx` («14. selector del Footer cambia ES/EN») al buscar el heading «Sign in» | La corrida se lanzó en paralelo con la suite backend (8 min de CPU); la espera de `findByRole` (1 s por defecto) expiró durante el montaje | Se repitió el archivo aislado y la suite completa en solitario, sin tocar pruebas | Archivo aislado **20/20**; suite completa **632/632** | Solo temporización del arnés; no reproducible en solitario |
| `IMP16-T02-T01-I02` | 2026-12-09 | Media (bloquea `CA-02`) | El borrador no alerta al editar `tipo/serie/correlativo` hacia una tupla ya confirmada; se guarda y queda duplicado confirmado sin decisión | `check-duplicates` solo recibe ids y recalcula la tupla desde la fila persistida; el `PATCH` confirma sin guardia | **No aplicada** (Tester no edita producto); remediación sugerida en §4.2 | Reproducido en vivo: 2 checks con el mismo cuerpo, `alert_after_edit=false`, dos confirmados con la misma tupla | Sin pérdida de datos ni escalada; coincide con `M01` del Auditor |

---

## 12. Dictamen (histórico, superado por §14)

> Este dictamen correspondía a `HEAD 9d17982` y quedó **superado** por la re-verificación de §14 sobre `HEAD c85a414`: `M01` y `L01` están cerrados y el bloque es `CONFORME / PASSED`.

**`NO-PASSED`** para `P-05-IMP16` en `HEAD 9d17982`.

- `CA-01`, `CA-03` y `CA-04`: **`PASSED`** con evidencia en vivo y Gate.
- `CA-02`: **`NO-PASSED`** — el flujo principal (alerta, dos decisiones, bloqueo, conservar, reemplazar con RBAC y eliminar) funciona, pero el requisito explícito de **re-evaluar al editar `tipo/serie/correlativo`** no se cumple: la detección sigue mirando la tupla persistida y permite confirmar un duplicado sin alerta.
- Gate **93/93**, backend **905+3**, frontend **632/632**, `typecheck`/`lint`/`build`/`ruff`/`mypy` 0, contratos 0 drift/guardia 4/4 (42 `operationId`), `uv audit` 0, `pnpm audit` 1 LOW dev, higiene 0, teardown 0, `temporary/` intacto y 0 push.
- **Siguiente paso:** loop de corrección de `CA-02` (payload con tupla candidata o persistencia previa con re-consulta + prueba RED real) y re-verificación independiente. Sin `G-10`, no se acepta el riesgo.

---

## 13. Evidencias (`reports/implementation/IMP16/evidence/`)

- `IMP16-T02-tester-live.json` / `.txt` — script independiente: `CA-01`, `CA-02`, `CA-02-REVAL`, `CA-03`, `CA-04`, consola, red y teardown.
- `IMP16-T02-tester-login-light-1440.png`, `IMP16-T02-tester-login-dark-1440.png`, `IMP16-T02-tester-login-light-360.png`, `IMP16-T02-tester-login-dark-360.png`, `IMP16-T02-tester-login-fallback-1440.png`.
- `IMP16-T02-tester-duplicates-alert.png`, `IMP16-T02-tester-duplicates-rbac.png`, `IMP16-T02-tester-storage-headless.png`, `IMP16-T02-tester-bulk-edit.png`.
- `IMP16-T02-tester-e2e-results.json` / `.txt` — 92 escenarios + `S30` con detalle de `S88`..`S91`.
- `IMP16-T02-tester-e2e-console.json` / `.txt` — consola, `pageerror`, red y teardown.
- `IMP16-T02-tester-e2e-green.txt`, `IMP16-T02-tester-e2e-pytest.txt` — resumen GREEN y salida del Gate.
- `IMP16-T02-tester-suites.txt`, `IMP16-T02-tester-static.txt` - suites, estáticos, contratos, auditorías e higiene.

---

## 14. Re-verificación final tras el loop `M01`/`L01` — `CONFORME / PASSED`

- **Base re-verificada:** `HEAD c85a414` (`test(IMP16-T02): verify duplicate recheck with edited tuple`), producto `049a763` (`fix(IMP16-T01): include duplicate check i18n and styles`) con `c472abe` (`fix(IMP16-T01): detect duplicates with edited receipt tuple`), base `2955c04`. 3 commits locales desde el dictamen inicial, sin remoto ni `push`.
- **Cambios verificados:** `check-duplicates` acepta `candidates` (tupla local editada) y el visor los envía al cargar, al editar y al re-extraer; aviso `L01` con `Reintentar` y `Guardar` bloqueado si el estado es desconocido; `R01` (i18n/estilos) ya versionado en `049a763`; `S89` ampliado en `c85a414`.

### 14.1 `M01` — tupla editada (en vivo, independiente) — **CERRADO**

Reproducción con un confirmado `(factura, F016, 00092001)` y un borrador `(factura, F016, 00092002)`:

| Paso | Resultado medido |
|---|---|
| Borrador inicial | Sin alerta (tupla distinta), `Guardar` habilitado |
| Editar `#receipt-correlative` → `00092001` **sin guardar** | **Alerta «Posible duplicado»** visible; `Guardar` **deshabilitado** con aviso y `aria-describedby`; **0 `PATCH`**; `POST check-duplicates` con `document_ids=[borrador]` y **`candidates=[{receipt_type:"factura", series:"F016", correlative:"00092001"}]`** |
| Editar a `00092003` | La alerta **desaparece** y `Guardar` se habilita (re-evaluación real en ambos sentidos) |
| Editar de nuevo a `00092001` | La alerta **vuelve** y `Guardar` se bloquea |
| `Conservar ambos` + `Guardar` | Nuevo `confirmed` con la tupla editada; existente **200 / confirmed**; exactamente **1 `PATCH`** en todo el flujo; `duplicate_confirmed_without_alert=false` |

Evidencia: `IMP16-T02-tester-final-live.json → CA-02-REVAL` (`candidates_sent`, `alert_after_edit=true`, `save_enabled_after_edit=false`, `patches_after_edit=0`, `alert_cleared_after_edit=true`, `alert_returned=true`, `patches_total=1`). La causa raíz del dictamen anterior ya no se reproduce: el backend normaliza la tupla del candidato (`DuplicateCandidate` en `schemas.py`) y el visor envía los valores locales (`duplicateCandidateRef`).

### 14.2 `L01` — fallo de la consulta (en vivo) — **CERRADO**

Fault injection **solo de transporte** sobre `check-duplicates` (sin fabricar respuestas ni tocar el backend):

- Al abortar la petición, aparece `[data-testid="viewer-duplicate-check-error"]` con `role="alert"`, el texto «No se pudo comprobar si el comprobante está duplicado…» y el botón **`Reintentar`**; `[data-testid="viewer-duplicate-unknown"]` muestra «No se puede guardar mientras no se confirme…» y `Guardar` está **deshabilitado**.
- Un clic forzado por DOM **no** confirma: el documento sigue `draft`.
- Al retirar el fallo y pulsar `Reintentar`, se ejecuta la petición real, el aviso desaparece, no hay alerta de duplicado y `Guardar` se habilita.

Evidencia: `IMP16-T02-tester-final-live.json → CA-02-L01` (`error_alert`, `retry_button="Reintentar"`, `save_blocked_unknown=true`, `forced_click_kept_draft=true`, `retry_recovered=true`). Residual declarado por el Auditor `R02` (LOW): `Guardar` sigue habilitado durante los ~200 ms del debounce + vuelo; preexistente y **diferido a `P-05b`** sin `G-10`.

### 14.3 Gate E2E final

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP16/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP16-T02-tester-final
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

| Métrica | Resultado |
|---|---|
| Nodos | **93/93 `PASSED`** (91 escenarios + `S30` + `test_e2e_screenshots`; `counts.total=92`, `failed=0`) |
| Duración | `582.55 s` (0:09:42) |
| `S88` / `S89` / `S90` / `S91` | `PASSED`; `S89` ampliado con tupla editada (`candidate_sent`, `alert_shown`, `save_blocked_before_decision`, `nothing_confirmed_before_decision`, `persisted_series=F016`, `persisted_correlative=00090005`) |
| `pageerror` | **0** |
| HTTP 5xx | **0** |
| Teardown | `port 8000: 0 listeners` · `port 5173: 0 listeners` · `workdir removed: yes` |

Evidencias: `IMP16-T02-tester-final-{green.txt,results.json,results.txt,console.json,console.txt,e2e-pytest.txt}`. Side effects del arnés (`docs/images`, capturas ajenas `IMP12`/`IMP13` y `IMP16-T02-e2e-login-light-*`) revertidos con `git checkout`, sin diff residual.

### 14.4 Suites, estáticos, contratos, auditorías e higiene

| Check | Resultado |
|---|---|
| Backend canónico | **914 passed, 3 skipped** (407.72 s) |
| Backend invertido | **914 passed, 3 skipped** (418.03 s) |
| Frontend `pnpm test` | **79 archivos / 634 pruebas PASSED** (75.50 s) |
| `pnpm typecheck` / `lint` / `build` | 0 / 0 / OK (aviso preexistente de chunk) |
| `ruff check backend` | `All checks passed!` |
| `mypy --strict backend/app tools/scripts` | **0 issues en 96 archivos** |
| Contratos | 0 drift · guardia **4/4** · **42 `operationId` únicos** |
| `uv audit` | **0 vulnerabilidades** |
| `pnpm audit` | **1 LOW** `minimatch` (dev) — deuda preexistente de `P-05b`, sin parchear, sin `G-10` |
| `check-hygiene.py` | **0 findings (P4 = 0)** antes y después de las evidencias finales |

Detalle: `IMP16-T02-tester-final-suites.txt`, `IMP16-T02-tester-final-static.txt`.

### 14.5 `CA-01`, `CA-03` y `CA-04` (re-verificados en la corrida final)

Mismos resultados que §3, §5 y §6 sobre `c85a414`: Login 492/492 px con hero real/fallback en Claro/Oscuro y 360×800 sin overflow; ruta `readOnly` + `Cambiar` headless sin `PATCH` y validación backend 422/409; bulk-edit con 1 POST de 2 ids reales sin `[]`, `Aplicar` deshabilitado, sin error+éxito y búsqueda refrescada. Evidencias `IMP16-T02-tester-final-*` (capturas Claro/Oscuro, alerta/RBAC de duplicados, storage y bulk-edit).

### 14.6 `R01` / `R03` / `R04` y alcance

- **`R01` cerrado:** `049a763` versiona `frontend/src/shared/i18n/dictionaries.ts` (+12) y `frontend/src/styles.css` (+21) con las claves `viewer.duplicates.checkError`, `retry` y `saveBlockedUnknown` en ES/EN y el estilo `.viewer-duplicate-check-error`; `HEAD` aislado compila (`tsc`) y las pruebas pasan.
- **`R03` cerrado:** `c85a414` versiona la ampliación de `S89` que cubre `M01` en vivo; el Gate final la ejecuta `PASSED`.
- **`R04` cerrado:** evidencia del Gate normalizada con el stem `IMP16-T02-tester-final`.
- **Fuera de alcance (sin cambios):** `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `temporary/`, dependencias, Docker y LLM. `IMP/` e `IMP2/` intactos.
- **Teardown:** 0 listeners en 8000/5173, 0 procesos propios; workdir efímero eliminado. **`temporary/` intacto** (0 accesos, 0 `Remove-Item`). **0 commit y 0 push** por parte del Tester.

### 14.7 Dictamen final del bloque

**`CONFORME / PASSED`** para `P-05-IMP16` en `HEAD c85a414`.

- `CA-01`, `CA-02`, `CA-03` y `CA-04`: **`PASSED`**, incluido el requisito de re-evaluación con la tupla editada (`M01`) y el aviso/reintento ante fallo de la consulta (`L01`).
- Gate **93/93**; backend **914+914** (3 skipped); frontend **634/634**; `typecheck`/`lint`/`build`/`ruff`/`mypy` 0; contratos 0 drift/guardia 4/4 (42 `operationId`); `uv audit` 0; `pnpm audit` 1 LOW dev; higiene 0; teardown 0; `temporary/` intacto; 0 push.
- **Residuales no bloqueantes:** `R02` (LOW, ventana en vuelo) e `INFO` del Auditor, diferidos a `P-05b`/validación manual de Lino sin `G-10`. La validación manual del picker nativo real sigue pendiente por diseño.

### 14.8 Evidencias finales (`reports/implementation/IMP16/evidence/`)

- `IMP16-T02-tester-final-live.json` / `.txt` — `CA-01`, `CA-02`, **`CA-02-REVAL` (M01)**, **`CA-02-L01`**, `CA-03`, `CA-04`, consola, red y teardown.
- `IMP16-T02-tester-final-login-{light,dark}-{1440,360}.png`, `IMP16-T02-tester-final-login-fallback-1440.png`.
- `IMP16-T02-tester-final-duplicates-{alert,rbac}.png`, `IMP16-T02-tester-final-storage-headless.png`, `IMP16-T02-tester-final-bulk-edit.png`.
- `IMP16-T02-tester-final-results.json` / `.txt`, `IMP16-T02-tester-final-console.json` / `.txt`, `IMP16-T02-tester-final-green.txt`, `IMP16-T02-tester-final-e2e-pytest.txt`.
- `IMP16-T02-tester-final-suites.txt`, `IMP16-T02-tester-final-static.txt`.
