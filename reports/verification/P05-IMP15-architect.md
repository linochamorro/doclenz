# P-05-IMP15 — Cierre del bloque (Architect) y guía de validación para Lino

**Bloque:** `P-05-IMP15` — Duplicados sin botones redundantes, fechas sin icono y OCR/parser SUNAT multi-formato.
**Paquete:** `docs/sdd/packages/P-05-IMP15-ocr-sunat-formats-date-dupes-ux.md` · **Tareas:** `IMP15-T01`..`IMP15-T03`.
**Harness:** OpenCode · **Fecha:** `2026-12-07` · **HEAD:** `d9429ba` (producto `627decf`) · **P4 = 0**.
**Dictamen:** **`CONFORME / PASSED`** (`CA-01`..`CA-03`).

---

## 1. Resultado por criterio

| CA | Criterio | Veredicto |
|---|---|---|
| `CA-01` | Duplicados sin `Cargar nuevamente`/`Eliminar del lote` | **PASSED** |
| `CA-02` | Fechas de emisión/vencimiento sin icono, fecha completa y validada | **PASSED** |
| `CA-03` | OCR EXIF/filas + parser SUNAT (A4, PSE/OSE, tickets) | **PASSED** (LOW a `P-05b`) |

**Gate E2E:** **89/89 PASSED**, 0 `pageerror`, 0 HTTP 5xx.
**Auditor:** `READY_WITH_CONCERNS`, **0 CRITICAL/HIGH/MEDIUM**; 4 LOW + 7 INFO.
**Tester independiente:** CA-01..CA-03 PASSED sobre `d9429ba`, incluidos los 6 arquetipos y la imagen EXIF.

---

## 2. Cambios entregados

1. **Duplicados claros:** la alerta «Posible duplicado» solo ofrece **`Conservar ambos`** y **`Reemplazar anterior`** (con RBAC). La fila mantiene **`Volver a cargar`** y **`Eliminar`**, y el lote sigue bloqueado hasta resolver o eliminar cada duplicado.
2. **Fechas legibles:** `Fecha de emisión` y `Vencimiento` son campos de texto `AAAA-MM-DD`, sin icono de calendario; el año se ve completo. Una fecha imposible se rechaza con error claro y no se envía; vacío se guarda como `null`.
3. **OCR/parser SUNAT:** fotos rotadas se enderezan por EXIF; las columnas A4 se reconstruyen por fila; el parser reconoce variantes de fecha/vencimiento (barras, puntos, español), montos plurales, IGV, moneda y formas de pago peruanas, y tablas de ítems de 6 columnas con Nubefact/Efact/Facturalo/Mifact/SUNAT SOL, manteniendo los formatos previos.

---

## 3. Calidad y DoD

- Backend **905+905** (+3 skipped); frontend **600/600**; Gate **89/89**.
- `ruff`, `mypy --strict` (96), `tsc`, `eslint`, `build`, `uv audit`: **0**; contratos 0 drift/guardia 4/4 (42 `operationId`).
- `pnpm audit`: **1 LOW** (`minimatch`, dev) → `P-05b`.
- Higiene **0 (P4 = 0)**; teardown 0 listeners; `temporary/` **intacto**; `IMP/`, `IMP2/` y `docs/images/` intactos; **0 push**.

---

## 4. Guía corta de validación

1. **Duplicados:** importa una carpeta con un comprobante que ya exista. En Revisión de lote, la alerta debe mostrar solo `Conservar ambos` y `Reemplazar anterior`; la fila conserva `Revisar`, `Volver a cargar` y `Eliminar`. `Aceptar y guardar todo el lote` debe seguir bloqueado hasta decidir o eliminar el duplicado.
2. **Fechas:** abre un comprobante en edición. `Fecha de emisión` y `Vencimiento` deben verse como texto `AAAA-MM-DD` sin icono de calendario y mostrar el año completo. Prueba `2026-02-30` (debe avisar y no guardar) y una fecha válida (debe guardar y persistir).
3. **OCR/parser:** sube comprobantes sintéticos de los formatos que usas (ticket 80 mm, A4 de 2 columnas, Nubefact/Efact/SUNAT SOL, factura al crédito) y una foto rotada; revisa fecha de emisión/vencimiento, moneda, pago, emisor, cliente, subtotal, IGV, total e ítems.

---

## 5. Pendientes no bloqueantes para `P-05b`

- `L01` LOW: la tolerancia de fila puede fusionar dos filas si un valor es muy alto.
- `L02` LOW: fechas impresas después de la tabla de ítems no se buscan (cabecera acotada).
- `L04` LOW: posible doble conteo al anidar `OTROS CARGOS` con `ICBPER`/`ISC`.
- `pnpm audit` LOW `minimatch` (dev); residuales heredados de IMP7–IMP14 y `F05-T05/T06` (`G-11`/`G-12`).

---

## 6. Firma

- Architect: `architect` (OpenCode Harness) · `2026-12-07`
- Datos sintéticos · Sin Docker · Sin LLM reales · `temporary/` intacto · Sin `git push`
