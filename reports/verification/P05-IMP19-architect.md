# P-05-IMP19 — Cierre del bloque (Architect) y guía de validación para Lino

**Bloque:** `P-05-IMP19` — Login sin «SUNAT», progreso real al importar carpeta, fechas `DD-MM-AAAA`, orden de Biblioteca por emisión y fecha/hora en el selector de respaldo.
**Paquete:** `docs/sdd/packages/P-05-IMP19-login-copy-progress-dates-sort-backups.md` · **Tareas:** `IMP19-T01`..`IMP19-T03`.
**Harness:** OpenCode · **Fecha:** `2026-12-12` · **HEAD:** `5bddbeb` (producto `a612f86`) · **P4 = 0**.
**Dictamen:** **`CONFORME / PASSED`** (`CA-01`..`CA-05`).

---

## 1. Resultado por criterio

| CA | Criterio | Veredicto |
|---|---|---|
| `CA-01` | Login sin «SUNAT», una pantalla | **PASSED** |
| `CA-02` | Progreso real archivo por archivo al importar carpeta | **PASSED** |
| `CA-03` | Fechas visibles/editables `DD-MM-AAAA` (ISO en API) | **PASSED** |
| `CA-04` | Biblioteca ordenada por fecha de emisión | **PASSED** |
| `CA-05` | Selector de respaldo con fecha y hora | **PASSED** |

**Gate E2E:** **106/106 escenarios** (107 nodos pytest), 0 `pageerror`, 0 HTTP 5xx, 0 muletas.
**Auditor:** **0 CRITICAL/HIGH/MEDIUM** (`READY_WITH_CONCERNS`; `L01`–`L04` LOW a `P-05b`).
**Tester independiente:** `CONFORME` sobre `a612f86`.

---

## 2. Cambios entregados

1. **Login:** el subtítulo ya no dice «SUNAT»; ahora «COMPROBANTES · BOLETAS Y FACTURAS» (ES) y «RECEIPTS · INVOICES & SALES RECEIPTS» (EN). Sigue cabiendo en una pantalla.
2. **Importar carpeta:** la barra avanza archivo por archivo (`Importando archivo X de N`) y llega al 100 % antes de abrir Revisión de lote; el modal no necesita scroll en escritorio. Funciona con «Seleccionar carpeta» y con la ruta manual.
3. **Fechas:** todo se ve `DD-MM-AAAA` y fecha+hora `DD-MM-AAAA HH:MM`; en el visor puedes editar `Fecha de emisión` y `Vencimiento` en ese formato. Una fecha imposible (p. ej. `30-02-2026`) se rechaza con un mensaje claro. La API y la base siguen guardando ISO internamente y el Excel exportado muestra el formato nuevo.
4. **Biblioteca:** los comprobantes se ordenan por fecha de emisión, del más reciente al más antiguo; los que no tienen fecha quedan al final. Si editas la fecha de emisión, la fila cambia de posición.
5. **Recuperación:** el selector de «Respaldo local» muestra nombre · fecha y hora · tamaño, también para respaldos antiguos con UUID.

---

## 3. Calidad y DoD

- Backend **988+988** (+3 skipped); frontend **709/709** (87 archivos); Gate **106/106**.
- `ruff`, `mypy --strict` (92), `tsc`, `eslint`, `build`, `uv audit`: **0**; contratos **0 drift / guardia 4/4 / 44 `operationId`**.
- `pnpm audit`: **1 LOW** (`minimatch`, dev) → `P-05b`.
- Higiene **0 (P4 = 0)**; teardown 0 listeners; `temporary/` **intacto** (50); `IMP/`, `IMP2/` y `docs/images/` intactos; **0 push**.

---

## 4. Guía corta de validación

1. **Login:** entra a `/login` en ES y EN; no debe aparecer «SUNAT» y todo debe caber sin scroll en 1366×768 y 1440×900 (y sin desborde a 360 px).
2. **Importar carpeta:** elige una carpeta con 3–5 comprobantes; la barra debe avanzar `1/N`, `2/N`… y marcar 100 % antes de pasar a Revisión de lote. Comprueba que el modal no hace scroll en escritorio.
3. **Fechas:** abre un comprobante y pulsa «Editar»; `Fecha de emisión` y `Vencimiento` deben mostrarse y aceptar `DD-MM-AAAA`. Prueba `30-02-2026` (debe avisar y no guardar) y luego `22-05-2026` (debe guardar). Revisa Biblioteca, Búsqueda, Revisión de lote, Evals, respaldos y el Excel exportado.
4. **Orden:** en Biblioteca comprueba que la fecha de emisión va de más reciente a más antigua y que los sin fecha quedan al final. Edita una fecha y verifica que la fila se mueve.
5. **Respaldo:** en Configuración → Recuperación abre «Respaldo local»; cada opción debe mostrar `archivo · DD-MM-AAAA HH:MM · tamaño`, incluido un respaldo antiguo con UUID.

---

## 5. Pendientes no bloqueantes para `P-05b`

- `L01` LOW: el fallback a `import-folder` podría reimportar si un proxy convierte un `200` ya procesado en no-NDJSON; documentado en §21.
- `L02` LOW: faltan pruebas dedicadas del stream para 401/403/503, revocación de sesión y paradas por cuota/disco/tiempo (sonda y E2E cubren parte).
- `L03` LOW: comentarios obsoletos en `EvalsView.tsx`; `L04` LOW: copy momentáneo en paradas tempranas.
- INFO: enumeración previa en árboles enormes, `storage.metrics()` doble, prefijos antiguos en evidencias, `battery.py` fuera de `ruff`, limpieza de `.backups` en `S105` (storage aislado).
- `pnpm audit` LOW dev y residuales heredados de IMP7–IMP18 + `F05-T05/T06` (`G-11`/`G-12`).

---

## 6. Firma

- Architect: `architect` (OpenCode Harness) · `2026-12-12`
- Datos sintéticos · Sin Docker · Sin LLM reales · `temporary/` intacto · Sin `git push`
