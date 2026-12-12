# IMP18-T03 — Verificación independiente del Tester (P-05-IMP18)

- **Bloque:** `P-05-IMP18` · **Tarea:** `IMP18-T03` · **Riesgo:** 3
- **Rol:** `Tester` independiente en sesión hija separada (sin suplantación).
- **Base verificada:** `HEAD 9c77cc4` (`test(IMP18-T03)`) · producto `4262ad0` (frontend) + `63e5b44` (backend) · base `c0f21e0` (`P-05-IMP17` cerrado). Sin remoto configurado y **0 `git push`**.
- **Paquete:** `docs/sdd/packages/P-05-IMP18-tabs-modal-backup-naming-count.md` · **Criterios:** `CA-01`..`CA-05`.
- **Fecha:** `2026-12-11` · **Datos:** 100 % sintéticos · `P4 = 0` · sin Docker · sin LLM reales · sin dependencias nuevas.
- **G-11 ESTRICTO:** `temporary/` no fue leído, modificado ni eliminado; no se ejecutó `Remove-Item`. Material efímero solo en `tests/.tmp/tester-imp18/`.
- **Dictamen:** **`NO-PASSED`** — `CA-01`, `CA-02`, `CA-03` y `CA-05` `PASSED`; `CA-04` `NO-PASSED (parcial)` por `M01` (contador incorrecto al borrar la última fila de una página), reproducido en vivo.
- **Re-verificación final (`HEAD c25fbf8`, §15):** **`CONFORME / PASSED`** — `M01`, `L01` y `L03` cerrados y verificados en vivo; Gate **102/102**; backend **973+973**; frontend **684/684**; estáticos, contratos y audits en verde.

> La conformidad se emite contra el paquete aprobado y la evidencia reproducida en vivo, no contra la interpretación del implementador. No se editó producto, pruebas permanentes, contratos, `STATE.md`, `docs/sdd/`, `docs/images/` ni `temporary/`.

---

## 1. Entorno y método

| Elemento | Verificación |
|---|---|
| Servidores | `Uvicorn` (`127.0.0.1:8000`) + `Vite` (`127.0.0.1:5173`) reales, arrancados con el runtime del arnés (`tests/e2e/support/runtime.py`). |
| Persistencia | SQLite aislada por corrida en `tests/.tmp/e2e-<uuid>/`; 0 uso de `data/` y de `temporary/`. |
| Navegador | `msedge` real, headless, `1440x900`, `1366x768` y `360x800`, locale `es-ES`, Claro/Oscuro. |
| Sin muletas | `0` respuestas simuladas de API, `0` `page.route`/`context.route`, `0` overrides; todo pasa por los procesos reales. |
| Sonda propia | `tests/.tmp/tester-imp18/tester_probe.py` — mediciones independientes por criterio; solo lectura de producto. |
| Gate oficial | `tests/e2e/test_e2e_battery.py` con el comando literal del DoD y evidencia `IMP18-T03-tester-e2e-*`. |
| Fallo controlado `CA-05` | Inyección real de error: `chmod` de solo lectura sobre el SQLite aislado → `os.replace` falla con `PermissionError` dentro de `_restore_database_and_files`; sin mocks ni parches de producto. |

### Línea base y árbol

| Comprobación | Resultado |
|---|---|
| `git log` | `9c77cc4` → `4262ad0` → `63e5b44` → `c0f21e0`; 3 commits locales, 0 push. |
| `git status` | Solo `.pi/`, `reports/audits/IMP18/` y evidencias nuevas; **0 archivos versionados modificados**. |
| Alcance `c0f21e0..9c77cc4` | 19 archivos no-reporte: backend `settings/backup.py` + `schemas.py`; frontend `LibraryView`, `ImportFolderDialog`, `SystemTab`, `dictionaries`, `styles.css`, `schema.ts` generado; contratos; `tests/e2e/battery.py`; tests frontend/unit/integration; paquete. |
| Prohibidos | Sin cambios en `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `temporary/`, dependencias (`pyproject`, `package.json`, lockfiles) ni Docker. |

---

## 2. Resultado por criterio

| Criterio | Resultado | Evidencia principal |
|---|---|---|
| **`CA-01`** — Pestañas «Imagen»/«Texto OCR» y barra de zoom visibles y completas a 100/125/200/300 %, scroll interno solo en la imagen, zoom/pan, 1440 y 360, Claro/Oscuro | **`PASSED`** | `IMP18-T03-tester-probe.json` (`CA-01`), `IMP18-T03-tester-viewer-zoom300-*.png` (4), Gate `S98` |
| **`CA-02`** — Modal «Importar carpeta» ~760 px, 2 columnas, sin scroll vertical en normal/seleccionado/**importando** en 1366/1440; 360 en 1 columna | **`PASSED`** | `IMP18-T03-tester-probe.json` (`CA-02`), `IMP18-T03-tester-modal-*.png` (6), Gate `S93` |
| **`CA-03`** — Dos respaldos el mismo día → `-01`/`-02`, confirmación legible, listado/descarga y UUID histórico | **`PASSED`** | `IMP18-T03-tester-probe.json` (`CA-03-CA-05`), `IMP18-T03-tester-backup-first-created-1440-light.png`, Gate `S51`/`S78`/`S84` |
| **`CA-04`** — Contador «Mostrando N comprobantes» / «Mostrando X de Y» junto a «Filtrar por tipo», actualizado al filtrar, cambiar tamaño, borrar, singular y EN/360 | **`NO-PASSED (parcial)`** — los estados principales pasan; al borrar la única fila de la página 2 el contador afirma «Mostrando 10 comprobantes» con **0 filas** (`M01`) | `IMP18-T03-tester-probe.json` (`CA-04` y `CA-04-edge`), `IMP18-T03-tester-counter-*.png` (4), Gate `S99` |
| **`CA-05`** — Tras restore exitoso exactamente 1 respaldo visible (sin `.pre-restore`), documentos recuperados y `pre_restore_backup=null`; un fallo conserva el preventivo oculto | **`PASSED`** | `IMP18-T03-tester-probe.json` (`CA-03-CA-05` y `CA-05-failure`), `IMP18-T03-tester-restore-success-1440-light.png`, Gate `S100` |

---

## 3. `CA-01` — Pestañas y zoom del visor — `PASSED`

Recorrido real 100 → 125 → 200 → 300 % con clics en `viewer-zoom-in` y `Restablecer`; medición del DOM en cada nivel, 1440×900 y 360×800, Claro y Oscuro.

| Medición (300 % salvo indicación) | 1440×900 Claro | 1440×900 Oscuro | 360×800 Claro | 360×800 Oscuro |
|---|---|---|---|---|
| Alto de `.viewer-tabs` | **42 px** | 42 px | **42 px** | 42 px |
| Alto de la barra de zoom | **40 px** | 40 px | **40 px** | 40 px |
| Texto de pestañas | `Imagen Texto OCR` | idéntico | idéntico | idéntico |
| Botones de pestaña sin recorte (`scroll* <= client*`) | 2/2 | 2/2 | 2/2 | 2/2 |
| Nivel leído en el indicador | `300 %` | `300 %` | `300 %` | `300 %` |
| `overflowY` del stage de imagen | `auto` | `auto` | `auto` | `auto` |
| Stage a 100 % (`scrollHeight/clientHeight`) | 664 / 664 | 664 / 664 | 451 / 451 | 451 / 451 |
| Stage a 125 % | 954 / 638 | 954 / 638 | 558 / 558 | 558 / 558 |
| Stage a 200 % | 1.513 / 638 | 1.513 / 638 | 879 / 638 | 879 / 638 |
| Stage a 300 % | **2.257 / 638** | 2.257 / 638 | 1.306 / 638 | 1.306 / 638 |
| Alto de página (`document`) a 100/125/200/300 | **1.952 constante** | 1.952 | 3.242→3.429 | 3.242→3.429 |
| Overflow horizontal global | **0** | 0 | **0** | 0 |
| Pan real a 200 % (arrastre del puntero) | `scrollLeft` y `scrollTop` +≥20 px | idéntico | idéntico | idéntico |

- **Pestañas y zoom completos:** en los 16 escenarios (4 niveles × 2 viewports × 2 temas) las pestañas miden 42 px, sus dos botones caben sin recorte y la barra de zoom (40 px, `− / nivel / + / Restablecer`) no se solapa ni queda tapada; `zoom.top >= tabs.bottom` y `stage.top >= zoom.bottom` se cumplen siempre.
- **Scroll interno solo en la imagen (escritorio):** el `scrollHeight` de la página no cambia al pasar de 100 a 300 % (1.952 px); el crecimiento (664 → 2.257 px) queda contenido en `.image-container`, con `.viewer-pages` en `position: sticky`.
- **Móvil (`O02`, INFO):** a 360×800 el visor no es sticky y la página crece con el zoom (3.242 → 3.429 px); las pestañas, la barra de zoom y el stage quedan visibles y completos, el stage hace scroll interno desde 200 % (`max-height: 640px`) y el overflow horizontal es 0 en ambos temas.
- **Interacción:** tras subir a 300 % se abrió «Texto OCR» y se volvió a «Imagen» sin perder pestañas ni zoom; `Restablecer` devolvió a 100 %.

Capturas: `IMP18-T03-tester-viewer-zoom300-{1440x900,360x800}-{light,dark}.png`.

---

## 4. `CA-02` — Modal «Importar carpeta» — `PASSED`

Selección real de `review_folder` con el input `webkitdirectory` y envío real; medición del diálogo en estado vacío, carpeta seleccionada e **importando** (progreso visible) antes de navegar a `/import-review`.

| Estado / viewport | Ancho | Alto | `scrollHeight = clientHeight` | Columnas | Límites / acciones / barra | Botones |
|---|---|---|---|---|---|---|
| Vacío 1440×900 | **760** | 305,8 | 304 = 304 | **2** | visibles | `Importar`, `Cancelar` dentro del diálogo |
| Seleccionado 1440×900 | **760** | 409,8 | 408 = 408 | **2** | visibles | idem |
| Importando 1440×900 | **760** | 527,3 | 525 = 525 | **2** | visibles + progreso | `Importando…`, `Cancelar` |
| Vacío 1366×768 | **760** | 305,8 | 304 = 304 | **2** | visibles | idem |
| Seleccionado 1366×768 | **760** | 409,8 | 408 = 408 | **2** | visibles | idem |
| Importando 1366×768 | **760** | 527,3 | 525 = 525 | **2** | visibles + progreso | `Importando…`, `Cancelar` |
| Vacío 360×800 | 328 | 457,1 | 455 = 455 | **1** | visibles | idem |
| Seleccionado 360×800 | 328 | 561,1 | 559 = 559 | **1** | visibles | idem |
| Importando 360×800 | 328 | 678,6 | 677 = 677 | **1** | visibles + progreso | `Importando…`, `Cancelar` |

- En los 9 escenarios: `scrollHeight <= clientHeight + 1`, `scrollWidth <= clientWidth + 1`, `horizontalOverflow = 0`, fondo del diálogo dentro del viewport, y todos los `.form-actions button` visibles y clicables (sin `force`).
- En escritorio el ancho es exactamente 760 px con grilla de 2 columnas; a 360 se apila en 1 columna (328 px) sin scroll interno.
- El flujo completo de importación termina en `/import-review` (3 viewports) y los documentos del lote se eliminan al terminar para dejar el estado limpio.

Capturas: `IMP18-T03-tester-modal-{1440x900,1366x768}-{selected,importing}.png` y `IMP18-T03-tester-modal-360x800-{selected,importing}.png`.

---

## 5. `CA-03` — Nombres de respaldo, listado, descarga y UUID histórico — `PASSED`

Creación real desde la UI (`Crear respaldo` → `Confirmar`) en una SQLite aislada recién provisionada:

| Acción | Resultado real |
|---|---|
| Primer respaldo del día | `doclenz-backup-20261211-01.zip` · `backup_id = 20261211-01` |
| Confirmación en UI | «Respaldo 20261211-01 creado. Integridad verificada: Sí. SHA-256: …» |
| Segundo respaldo del mismo día | `doclenz-backup-20261211-02.zip` · `backup_id = 20261211-02` |
| Confirmación en UI | «Respaldo 20261211-02 creado. Integridad verificada: Sí. SHA-256: …» |
| Listado API / UI | 2 filas con los nombres anteriores |
| Descarga desde la UI | `GET /api/v1/settings/backups/doclenz-backup-20261211-01.zip/download` → **200**, `content-type: application/zip`, `content-disposition: attachment; filename="doclenz-backup-20261211-01.zip"`; aviso «Respaldo descargado: …» |
| UUID histórico sembrado | Copia real del ZIP `-02` como `doclenz-backup-<32hex>.zip` (formato antiguo) → aparece en el listado de la API y de la UI tras refrescar |
| Descarga del histórico | **200** con el mismo contrato |
| Restauración del histórico | **200**, `pre_restore_backup = null`, documento recuperado y 3 respaldos visibles (2 diarios + 1 histórico), 0 `.pre-restore` |

- El correlativo es por día y no lo consumen los UUID históricos: tras sembrar el histórico, el listado conserva `-01`/`-02` y no se crea un `-03` hasta pedir un respaldo nuevo (el Gate lo confirma con `S84` → `-03`).
- Ambas confirmaciones son legibles en ES y muestran el mismo identificador que el listado.

Nota: el Gate (`S51`, `S78`, `S84`) replicó el patrón de forma independiente: `-01`, `-02` y `-03` en el mismo día con `pre_restore_backup = None`.

---

## 6. `CA-04` — Contador de Biblioteca — `NO-PASSED (parcial)` (`M01`)

### 6.1 Estados principales — verificados en vivo

Dataset controlado: 3 boletas + 9 facturas (12 comprobantes reales; 11 por clonación directa del SQLite aislado, sin mocks de API).

| Escenario | Texto medido |
|---|---|
| Vista 10 de 12 (por defecto) | **`Mostrando 10 de 12`** |
| `Comprobantes por vista = 25` | **`Mostrando 12 comprobantes`** |
| Filtro `Boletas` | **`Mostrando 3 comprobantes`** |
| Filtro `Facturas` | **`Mostrando 9 comprobantes`** |
| `Todos` + inglés | **`Showing 12 receipts`** |
| Singular real (queda 1 boleta) | **`Mostrando 1 comprobante`** |
| `aria-live` / `aria-atomic` | `polite` / `true` |
| 360×800 Oscuro | contador visible, `overflow = 0` |

- El texto se actualiza en cada cambio de filtro y de tamaño de vista; el singular se validó en vivo (el Gate no podía con su dataset de 17/18, `S99`).
- Capturas: `IMP18-T03-tester-counter-boletas-1440-light.png`, `IMP18-T03-tester-counter-singular-1440-light.png`, `IMP18-T03-tester-counter-360-dark.png`.

### 6.2 Defecto `M01` — borrar la última fila de la página deja un contador falso

Reproducción real con `pageSize = 10`, `total = 11`, página 2 (1 fila):

| Acción | Resultado |
|---|---|
| Página 2 antes de borrar | 1 fila, paginación `2 / 2`, contador `Mostrando 10 de 11` |
| «Seleccionar todos» → «Eliminar seleccionados» → confirmar | `POST /api/v1/documents/bulk-delete` **200** |
| Estado posterior | `rows = 0`, tabla con **«Sin resultados»**, paginación **desaparece**, contador **`Mostrando 10 comprobantes`** |
| Esperado por `CA-04` | Al eliminar debe reflejar el estado real (10 caben → `Mostrando 10 comprobantes` **con 10 filas**, o volver a la página 1), no afirmar 10 con la tabla vacía |

- Evidencia: `IMP18-T03-tester-probe.json` (`CA-04-edge`: `counter`, `rows`, `empty`, `paginationControls`) y captura `IMP18-T03-tester-counter-edge-page2-deleted-1440-light.png`.
- Causa raíz: `allFilteredVisible = total <= pageSize` en `LibraryView.tsx` trata el total como si la página vigente mostrara todas las filas, y `page` no se acota a `totalPages` (`LibraryView.tsx:59,108,156`); el hueco de paginación es previo a IMP18, pero el contador nuevo lo hace visible.
- Coincide con `M01` del Auditor (`reports/audits/IMP18/IMP18-T03-auditor.md`), corroborado aquí de forma independiente en navegador real.

---

## 7. `CA-05` — Restore sin respaldo fantasma y preventivo conservado al fallar — `PASSED`

### 7.1 Restore exitoso

| Paso | Resultado real |
|---|---|
| 1 respaldo `-01` creado y documento eliminado | `GET /api/v1/documents` sin el documento |
| Restore desde la UI (`Restaurar` → `Sí, sobrescribir y restaurar`) | **200**; `restored_documents >= 1` |
| `pre_restore_backup` | **`null`** |
| Copy de éxito | «Recuperación completada: …» **sin** «Respaldo preventivo:» |
| `GET /api/v1/settings/backups` | exactamente los 2 respaldos manuales (nada de `.pre-restore`) |
| UI `Respaldos disponibles` | 2 filas, sin `.pre-restore` |
| Archivos `.pre-restore-*` en `.backups/` | **0** |
| Documento | recuperado (`GET /api/v1/documents/{id}` → 200) |

El Gate `S100` confirma el caso mínimo del paquete: 1 respaldo → borrar documentos → restore → **exactamente 1** respaldo visible, `pre_restore_backup = null` y documento recuperado.

### 7.2 Fallo de restore conserva el preventivo oculto

Fallo real inyectado a nivel de SO (SQLite aislado en solo lectura → `os.replace` lanza `PermissionError`), sin tocar producto:

| Medición | Resultado |
|---|---|
| Estado del restore | **409** `RESTORE_APPLY_FAILED` |
| Archivos `.pre-restore-<hex>.zip` en `.backups/` | **1** (conservado) |
| Listado público (`GET /api/v1/settings/backups`) | sin cambios; **0** entradas `.pre-restore` |
| Documento previo | intacto (`GET /documents/{id}` → 200) tras devolver permisos |
| Limpieza del preventivo de diagnóstico | 0 archivos tras el análisis (workdir aislado) |

---

## 8. Consola, red y teardown (sonda y Gate)

| Comprobación | Sonda propia | Gate E2E |
|---|---|---|
| `pageerror` | **0** | **0** |
| HTTP 5xx | **0** | **0** |
| 4xx esperados | 10 × `401` de `auth/me` antes del login | 152 eventos: `401` (auth/me y login fallido), `415` ×2, `422` ×3, `404` ×4 — todos de escenarios negativos reales |
| `console.error` propios | 10 (solo avisos del navegador por los `401` previos al login) | 153 (ídem, más `net::ERR_FAILED` de una descarga cancelada por el arnés) |
| Puertos 8000/5173 | `0 listeners` | `0 listeners` |
| Workdir | `removed: yes` | `removed: yes` |

---

## 9. Gate E2E Human-Like (regresión completa)

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP18/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP18-T03-tester-e2e
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

| Comprobación | Resultado |
|---|---|
| Nodos | **102** (101 escenarios + `test_e2e_screenshots`) |
| Resultado | **102 passed, 0 failed** en **753,12 s** (0:12:33) |
| `CA-01` | `S98` **PASSED** (13,94 s): 100/125/200/300 %, 1440/360, Claro/Oscuro, pan real a 200 % |
| `CA-02` | `S93` **PASSED** (19,30 s): 760 px, 2 columnas, sin scroll en vacío/seleccionado/importando y 360 en 1 columna |
| `CA-03` | `S51` **PASSED** (3,27 s) → `-01`; `S78` **PASSED** (6,69 s) → `-02` y restore con `pre_restore_backup = None`; `S84` **PASSED** (11,24 s) → `-03` conservando configuraciones |
| `CA-04` | `S99` **PASSED** (7,28 s) con 35 / 17 / 18 comprobantes; `singular = false` (no viable con ese dataset) |
| `CA-05` | `S100` **PASSED** (7,92 s): `-01`, borrar, restore por UI, `pre_restore_backup = null`, exactamente 1 respaldo visible, sin `.pre-restore`, luego `-02` |
| `pageerror` / HTTP 5xx | **0 / 0** |
| Teardown | `port 8000: 0 listeners` · `port 5173: 0 listeners` · `workdir removed: yes` |
| Capturas fijas | El Gate reescribe capturas con nombres fijos de fases previas (`imp-05-*`, `IMP12-T03-*`, `IMP13-T03-*`, `IMP16/IMP17-*`, `IMP18-T03-e2e-zoom300-*`); se restauraron a `HEAD` con `git checkout --` y el árbol quedó sin archivos versionados modificados. |

Evidencias: `IMP18-T03-tester-e2e-results.{json,txt}`, `-console.{json,txt}`, `-pytest.txt`, `-green.txt`.

---

## 10. Suites y estáticos (reejecutados por el Tester)

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Backend canónico (`unit`, `integration`, `evals`) | **973 passed, 3 skipped** (528,25 s) | `IMP18-T03-tester-backend.txt` |
| Backend invertido (`evals`, `integration`, `unit`) | **973 passed, 3 skipped** (521,69 s) | `IMP18-T03-tester-backend.txt` |
| Frontend (`vitest run`) | **682 passed / 682** en **84 suites** (122,40 s) | `IMP18-T03-tester-suite.txt` |
| `tsc --noEmit` / `eslint src` / `pnpm build` | 0 / 0 / 0 (aviso preexistente de chunk > 500 kB) | `IMP18-T03-tester-suite.txt` |
| `ruff check .` (canónico, desde `backend/`) | 0 | `IMP18-T03-tester-static.txt` |
| `mypy --strict` | 0 en **92** archivos | `IMP18-T03-tester-static.txt` |
| Contratos `export-contracts.py --check` | **0 drift** | `IMP18-T03-tester-static.txt` |
| Guardia + consistencia de rutas | **8 passed** (guardia 4/4) | `IMP18-T03-tester-static.txt` |
| `operationId` | **43 / 43** únicos | `IMP18-T03-tester-static.txt` |
| `uv audit` | 0 vulnerabilidades (74 paquetes) | `IMP18-T03-tester-audits.txt` |
| `pnpm audit` | 1 **LOW** dev (`minimatch`, preexistente; no se parcheó) | `IMP18-T03-tester-audits.txt` |
| `check-hygiene.py` | **0 findings (P4 = 0)** | `IMP18-T03-tester-hygiene.txt` |

- **Nota de alcance del lint:** una pasada ampliada `ruff check backend tests tools` marca 107 avisos de estilo en archivos de prueba preexistentes (`tests/e2e/battery.py`, `tests/e2e/support/*`, `tests/unit/**`). El diff de IMP18 no añade imports en `battery.py` y el lint canónico documentado en `README.md` solo cubre `backend/` (`cd backend && uv run ruff check .`), que pasa en **0**. Se deja como `O03` informativo.
- **Desglose backend:** línea base IMP17 945 + 28 pruebas nuevas (21 de patrón + 4 de nombres/concurrencia + 3 de restore/preventivo) = 973; los 3 skipped son preexistentes.

---

## 11. Higiene, teardown y alcance

| Comprobación | Resultado |
|---|---|
| `temporary/` (G-11) | **Intacto**: no se leyó, escribió ni borró; `LastWriteTime = 2026-12-06 20:22:29` y 50 entradas, sin `Remove-Item`. |
| `IMP/`, `IMP2/`, `docs/images/` | Sin cambios versionados (capturas del Gate restauradas a `HEAD`). |
| Puertos 8000/5173 | **0 listeners** tras la sonda y tras el Gate. |
| Procesos/workdir | `workdir removed: yes`; sin procesos propios residuales. |
| `git push` | **0** (sin remoto configurado). |
| Dependencias / Docker / LLM | Sin dependencias nuevas, sin Docker, `LLM_ENABLED=false`. |
| Higiene | **0 findings** en el árbol final; una comprobación intermedia (mientras el Auditor terminaba sus evidencias) marcó temporalmente `reports/audits/IMP18/IMP18-T03-auditor-scope.txt`, ya normalizado a las 21:18. |

---

## 12. Problemas (append-only, 7 campos)

| ID | Severidad | Síntoma | Causa raíz | Corrección propuesta | Regresión / verificación | Evidencia |
|---|---|---|---|---|---|---|
| `M01` | **MEDIUM** | Con `pageSize=10`, `total=11` y página 2 (1 fila), al borrar esa fila el contador muestra **«Mostrando 10 comprobantes»** con `0` filas, «Sin resultados» y sin paginación; incumple «actualizarse… al eliminar comprobantes» de `CA-04`. | `allFilteredVisible = total <= pageSize` asume que la página vigente muestra todas las filas y `page` no se acota a `totalPages` (`LibraryView.tsx:59,108,156`). Hueco de paginación previo que el contador nuevo visibiliza. | Acotar `page` a `totalPages` (efecto defensivo) o `setPage(1)` al confirmar borrado; prueba determinista 11→10 en página 2 que exija 10 filas visibles con «Mostrando 10 comprobantes». | Reproducido en vivo sobre SQLite aislada; el resto de estados de `CA-04` pasa (10/12, 12, 3, 9, EN, 1). Coincide con el `M01` del Auditor. | `IMP18-T03-tester-probe.json` (`CA-04-edge`), `IMP18-T03-tester-counter-edge-page2-deleted-1440-light.png` |
| `L01` | **LOW** | `docs/architecture/04-api-and-component-contract.md:202` sigue documentando `.import-folder-dialog` con `min(680px, 92vw)`/`max-width: 680px`/padding `18px 20px`; la línea 188 afirma que el éxito del restore «muestra los tres datos» con «aviso de respaldo preventivo»; no documenta el contador de Biblioteca ni el `flex-shrink` del visor. | El contrato de arquitectura no se actualizó con `CA-01`, `CA-02`, `CA-04` y `CA-05`. | Alinear §`CA-02`/§`CA-03` del doc con el CSS/la UI vigentes y añadir el contador. | Solo documentación; no afecta runtime, contratos generados ni pruebas. | Lectura del doc; coincide con `L01` del Auditor |
| `O01` | INFO | `reports/implementation/IMP18/evidence/` contiene capturas con nombres fijos de fases previas (`IMP16-T02-*`, `IMP17-T03-*`, `IMP5-T04-dev-bootstrap.*`) que el Gate regenera en el directorio de evidencias elegido. | El arnés usa nombres fijos para las capturas de regresión. | Ninguna para este bloque; si se quiere evitar, parametrizar esos nombres por `STEM` en `P-05b`. | Capturas versionadas restauradas a `HEAD`; árbol sin cambios. | `git status` limpio de modificados |
| `O02` | INFO | En 360×800 la página del visor crece con el zoom (3.242 → 3.429 px) porque la columna no es sticky; el scroll interno del stage aparece desde 200 %. | El requisito `CA-01` de scroll interno aplica al contenedor sticky de escritorio. | Ninguna: pestañas, zoom y stage quedan visibles y completos con 0 overflow horizontal. | Medición real en 4 combinaciones de viewport/tema. | `IMP18-T03-tester-probe.json` (`CA-01.*360*`) |
| `O03` | INFO | `ruff check backend tests tools` (fuera del alcance canónico) reporta 107 avisos de estilo en tests preexistentes. | El lint documentado solo cubre `backend/`; los tests raíz nunca estuvieron en ese alcance. | Ninguna en IMP18; si se desea, normalizar tests por separado en `P-05b`. | `cd backend && uv run ruff check .` → 0; diff sin imports nuevos en `battery.py`. | `IMP18-T03-tester-static.txt` |

Sin riesgos aceptados (`G-10` no aplica).

---

## 13. Dictamen

**`NO-PASSED`** para `P-05-IMP18` sobre `HEAD 9c77cc4`:

- **`CA-01`, `CA-02`, `CA-03` y `CA-05`: `PASSED`** con evidencia real en navegador, Claro/Oscuro y 1440/1366/360, incluido el UUID histórico y el preventivo conservado ante un fallo de restore.
- **`CA-04`: `NO-PASSED (parcial)`** por `M01`: los estados principales (paginado, todos, filtros, tamaño, EN, singular y 360) son correctos, pero al borrar la única fila de una página el contador afirma «Mostrando 10 comprobantes» con la tabla vacía, incumpliendo «actualizarse al eliminar». El Gate (`S99`) no lo detecta porque se mantiene en página 1; la reproducción requiere `total > pageSize` en la última página.
- **Resto del DoD en verde:** Gate E2E **102/102**, backend **973+973** (+3 skipped), frontend **682/682**, `tsc`/`eslint`/`build`/`ruff`/`mypy --strict` (92) en 0, contratos 0 drift con guardia 4/4 (43 `operationId`), `uv audit` 0, `pnpm audit` 1 LOW dev preexistente, higiene 0, teardown 0, `temporary/` intacto y 0 push.
- **Recomendación:** corregir `M01` (cambio aislado en `LibraryView`, ~5 líneas + prueba) y actualizar `L01` (solo documentación) antes del cierre; ambos son de bajo riesgo. No se acepta riesgo sin `G-10`.

---

## 14. Evidencias (`reports/implementation/IMP18/evidence/`)

- `IMP18-T03-tester-probe.json` — mediciones independientes `CA-01`..`CA-05`, `CA-04-edge`, `CA-05-failure`, consola/red y teardown.
- `IMP18-T03-tester-backend.txt` — canónico e invertido (`973 + 3 skipped`).
- `IMP18-T03-tester-suite.txt` — `vitest` 682/682, `tsc` 0, `eslint` 0, `build` 0.
- `IMP18-T03-tester-static.txt` — `ruff`, `mypy --strict` (92), contratos (0 drift), guardia 8 passed (4/4), 43 `operationId` y nota de alcance del lint.
- `IMP18-T03-tester-audits.txt` — `uv audit` 0 (74 paquetes) y `pnpm audit` 1 LOW dev.
- `IMP18-T03-tester-hygiene.txt` — `check-hygiene = 0 (P4 = 0)` y nota de transparencia.
- `IMP18-T03-tester-e2e-results.{json,txt}`, `-console.{json,txt}`, `-pytest.txt`, `-green.txt` — Gate completo (102 nodos).
- Capturas propias Claro/Oscuro: `IMP18-T03-tester-viewer-zoom300-*` (4), `IMP18-T03-tester-modal-*` (6), `IMP18-T03-tester-backup-first-created-1440-light.png`, `IMP18-T03-tester-restore-success-1440-light.png`, `IMP18-T03-tester-counter-{boletas,singular,edge-page2-deleted}-1440-light.png` y `IMP18-T03-tester-counter-360-dark.png`.

Sin rutas absolutas del host, sin secretos y con datos 100 % sintéticos (**P4 = 0**).

---

## 15. Re-verificación final tras el loop `M01`/`L01`/`L03` (2026-12-11)

- **Base verificada:** `HEAD c25fbf8` (`test(IMP18-T03): verify page clamp after deleting last row`) · producto `a3a41f0` (`fix: clamp library page and hide internal pre-restore name`) · base del bloque `c0f21e0`. 2 commits locales nuevos, **0 push**, árbol sin archivos versionados modificados.
- **Alcance del loop:** `frontend/src/features/library/LibraryView.tsx`, `frontend/src/features/settings/components/SystemTab.tsx`, `frontend/src/shared/i18n/dictionaries.ts`, `docs/architecture/04-api-and-component-contract.md`, `tests/e2e/battery.py` (S99 ampliado), `tests/frontend/imp18-t02-designer.test.tsx` (+1 RTL de clamp) y `tests/frontend/imp13-t02-paseb.test.tsx` (+1 RTL del aviso interno), más reportes/evidencias. Sin cambios en `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, dependencias ni `temporary/`.
- **Dictamen de la re-verificación:** **`CONFORME / PASSED`**.

### 15.1 `M01` — CERRADO en vivo

Sonda propia (`IMP18-T03-tester-final-probe.json`), SQLite aislada, 11 comprobantes reales (1 boleta + 10 clones), 1440×900, Claro/Oscuro:

| Paso | Medición real |
|---|---|
| Página 1 inicial | 10 filas · `Mostrando 10 de 11` · paginación `1 / 2` · sin «Sin resultados» |
| Página 2 | 1 fila · `Mostrando 1 de 11` · paginación `2 / 2` |
| Borrar la única fila (selección + «Eliminar seleccionados» + confirmar) | `POST /api/v1/documents/bulk-delete` **200**; total real 10 |
| Estado final | **10 filas** · **`Mostrando 10 comprobantes`** · **sin paginación** · **sin «Sin resultados»** · 0 overflow |
| Consultas posteriores al borrado | `page=2` (transitoria de la invalidación) → **`page=1` (final)**; nunca queda una página fuera de rango |
| Filtro `Boletas` tras el clamp | `Mostrando 10 comprobantes` (sin regresión) |

- Capturas: `IMP18-T03-tester-final-m01-page1-before.png`, `-m01-page2-before.png`, `-m01-page1-after-{light,dark}.png`.
- El Gate `S99` ampliado reproduce el mismo caso de forma determinista (`clamp`: antes 1 fila / `2 / 2` → después 10 filas / `Mostrando 10 comprobantes` / sin paginación).

### 15.2 `L03` — CERRADO en vivo (UI real)

Se retuvo el `.pre-restore-*.zip` con un handle abierto durante la restauración lanzada **desde la UI** (sharing violation real de Windows → `OSError` en el `unlink` del backend), sin mocks ni parches de producto:

| Medición | Resultado |
|---|---|
| `POST /api/v1/settings/restore` | **200** con `pre_restore_backup = ".pre-restore-<hex>.zip"` (el preventivo se conservó) |
| Copy de la UI | **«… El respaldo preventivo interno se conservó para diagnóstico.»** |
| Nombre interno en la UI | **no aparece** (`.pre-restore-*` ausente del texto de éxito y del listado) |
| `GET /api/v1/settings/backups` | no lista el preventivo; descarga por nombre → **422** |
| `pageerror` | **0** |

- Captura: `IMP18-T03-tester-final-l03-internal-notice-1440-light.png`; datos en `IMP18-T03-tester-final-l03-ui-probe.json`.
- La rama de copy queda además cubierta por la prueba determinista `imp13-t02-paseb` (5b), reejecutada en la suite (684/684).

### 15.3 `L01` / `L04` — CERRADOS

- **`L01` (documentación):** `docs/architecture/04-api-and-component-contract.md` ya describe el modal de 760 px con grilla de 2 columnas (§19), el `flex-shrink` del visor, `RestoreResponse.pre_restore_backup` nullable con aviso de preventivo interno (§17) y añade §20 con `CA-01`/`CA-02`/`CA-04`/`CA-03`/`CA-05` de IMP18, incluida la acotación de página del contador.
- **`L04` (evidencia):** `reports/audits/IMP18/IMP18-T03-auditor-scope.txt` quedó normalizado; `check-hygiene.py = 0` en el árbol final, incluidas las evidencias nuevas de esta re-verificación.

### 15.4 Gate E2E final

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP18/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP18-T03-tester-final
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

| Comprobación | Resultado |
|---|---|
| Nodos | **102** (101 escenarios + `test_e2e_screenshots`) |
| Resultado | **102 passed, 0 failed** en **707,89 s** (0:11:47) |
| `CA-01` | `S98` **PASSED** (14,42 s) |
| `CA-02` | `S93` **PASSED** (17,77 s) |
| `CA-03` | `S51` (3,06 s) `-01`, `S78` (6,80 s) `-02` + restore sin preventivo visible, `S84` (7,76 s) settings-safe |
| `CA-04` | `S99` **PASSED** (8,42 s) con 35/17/18 comprobantes y el **clamp** 11→10 en página 2 → página 1 |
| `CA-05` | `S100` **PASSED** (8,30 s): 1 respaldo visible, `pre_restore_backup = null` |
| `pageerror` / HTTP 5xx | **0 / 0** (153 eventos: `401` ×143, `415` ×2, `422` ×3, `404` ×5; todos esperados) |
| Teardown | `port 8000: 0 listeners` · `port 5173: 0 listeners` · `workdir removed: yes` |

Evidencias: `IMP18-T03-tester-final-results.{json,txt}`, `-console.{json,txt}`, `-e2e-pytest.txt`, `-green.txt`. Las capturas fijas de fases previas reescritas por el Gate se restauraron a `HEAD` (`git checkout --`); 0 archivos versionados modificados.

### 15.5 Suites, estáticos, contratos y audits (reejecutados)

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Backend canónico | **973 passed + 3 skipped** (518,72 s) | `IMP18-T03-tester-final-backend.txt` |
| Backend invertido | **973 passed + 3 skipped** (510,81 s) | `IMP18-T03-tester-final-backend.txt` |
| Frontend | **684 passed / 684** en **84 suites** (77,05 s) | `IMP18-T03-tester-final-suite.txt` |
| `tsc` / `eslint` / `pnpm build` | 0 / 0 / 0 (aviso preexistente de chunk > 500 kB) | `IMP18-T03-tester-final-suite.txt` |
| `ruff` (canónico) / `mypy --strict` | 0 / 0 en **92** archivos | `IMP18-T03-tester-final-static.txt` |
| Contratos / guardia | **0 drift** · guardia **4/4** (8 passed) · **43/43** `operationId` | `IMP18-T03-tester-final-static.txt` |
| `uv audit` / `pnpm audit` | 0 (74 paquetes) / 1 **LOW** dev (`minimatch`, no parcheado) | `IMP18-T03-tester-final-audits.txt` |
| `check-hygiene.py` | **0 findings (P4 = 0)** | `IMP18-T03-tester-final-hygiene.txt` |
| Puertos / procesos | **0 listeners** en 8000/5173 | sonda + Gate |
| `temporary/` (G-11) | **Intacto** (mtime 2026-12-06 20:22:29, 50 entradas; sin `Remove-Item`) | `git status` |
| `git push` | **0** (sin remoto) | `git remote -v` |

### 15.6 Dictamen final del bloque

**`CONFORME / PASSED`** para `P-05-IMP18` sobre `HEAD c25fbf8`:

- **`CA-01`..`CA-05` `PASSED`**, incluido `CA-04` con el clamp 11→10 verificado en vivo y dentro del Gate.
- **`M01` cerrado** (página acotada a `totalPages`, 10 filas visibles y contador correcto sin «Sin resultados»).
- **`L03` cerrado** con reproducción real del `OSError`: aviso interno, nunca el nombre `.pre-restore-*` como respaldo.
- **`L01` y `L04` cerrados** (documentación alineada e higiene 0).
- Gate **102/102**, backend **973+973**, frontend **684/684**, estáticos/contratos/audits en verde, higiene 0, teardown 0 y `temporary/` intacto; 0 push.
- Residual no bloqueante: `pnpm audit` 1 LOW dev preexistente (`minimatch`), diferido a `P-05b` sin `G-10`.
