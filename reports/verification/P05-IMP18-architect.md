# P-05-IMP18 — Cierre del bloque (Architect) y guía de validación para Lino

**Bloque:** `P-05-IMP18` — Pestañas del visor en zoom, modal de carpeta sin scroll, nombres de respaldo diarios, contador en Biblioteca y limpieza del preventivo.
**Paquete:** `docs/sdd/packages/P-05-IMP18-tabs-modal-backup-naming-count.md` · **Tareas:** `IMP18-T01`..`IMP18-T03`.
**Harness:** OpenCode · **Fecha:** `2026-12-11` · **HEAD:** `c25fbf8` (producto `a3a41f0`) · **P4 = 0**.
**Dictamen:** **`CONFORME / PASSED`** (`CA-01`..`CA-05`).

---

## 1. Resultado por criterio

| CA | Criterio | Veredicto |
|---|---|---|
| `CA-01` | Pestañas «Imagen»/«Texto OCR» intactas al hacer zoom | **PASSED** |
| `CA-02` | Modal «Importar carpeta» sin scroll en escritorio | **PASSED** |
| `CA-03` | Respaldo `doclenz-backup-AAAAMMDD-XX.zip` | **PASSED** |
| `CA-04` | Contador de comprobantes en Biblioteca | **PASSED** |
| `CA-05` | Sin respaldo preventivo fantasma tras restore | **PASSED** |

**Gate E2E:** **102/102 PASSED**, 0 `pageerror`, 0 HTTP 5xx.
**Auditor:** **0 CRITICAL/HIGH/MEDIUM**; `M01`/`L01`/`L03`/`L04` cerrados; `L02` LOW a `P-05b`.
**Tester independiente:** CA-01..CA-05 PASSED sobre `c25fbf8`.

---

## 2. Cambios entregados

1. **Pestañas del visor:** «Imagen» y «Texto OCR» y la barra de zoom ya no se aplastan al ampliar; a 100–300 % se mantienen visibles y el scroll queda dentro de la imagen, conservando el arrastre.
2. **Modal de carpeta:** más ancho (760 px) y en dos columnas; durante la importación se ven la barra de progreso y los botones sin scroll en 1366×768 y 1440×900; en móvil sigue en una columna.
3. **Nombres de respaldo:** los respaldos se llaman `doclenz-backup-AAAAMMDD-01.zip`, `-02`, etc.; la confirmación muestra ese nombre. Los respaldos antiguos con UUID se siguen viendo, descargando y restaurando.
4. **Contador en Biblioteca:** junto a «Filtrar por tipo» ves «Mostrando N comprobantes» o «Mostrando X de Y», actualizado al filtrar, cambiar el tamaño de vista o borrar; si borras la última fila de una página, vuelve a la página válida.
5. **Recuperación limpia:** al restaurar se crea un respaldo preventivo interno que no aparece en la lista y se elimina al terminar bien; solo se conserva (oculto, con aviso) si algo falla.

---

## 3. Calidad y DoD

- Backend **973+973** (+3 skipped); frontend **684/684**; Gate **102/102**.
- `ruff`, `mypy --strict` (92), `tsc`, `eslint`, `build`, `uv audit`: **0**; contratos 0 drift/guardia 4/4 (43 `operationId`).
- `pnpm audit`: **1 LOW** (`minimatch`, dev) → `P-05b`.
- Higiene **0 (P4 = 0)**; teardown 0 listeners; `temporary/` **intacto**; `IMP/`, `IMP2/` y `docs/images/` intactos; **0 push**.

---

## 4. Guía corta de validación

1. **Visor:** abre un comprobante y pulsa `+` hasta 300 %; las pestañas «Imagen»/«Texto OCR» y la barra de zoom deben seguir completas y el scroll quedar dentro de la imagen. Prueba 360 px y Oscuro.
2. **Modal carpeta:** abre «Importar carpeta» y selecciona una carpeta; durante la importación deben verse «Importando…», la barra y los botones sin scroll en 1366×768 y 1440×900.
3. **Respaldos:** crea dos respaldos el mismo día; deben llamarse `doclenz-backup-AAAAMMDD-01.zip` y `-02`. Descarga uno y comprueba que los antiguos con UUID siguen listados/restaurables.
4. **Contador:** en Biblioteca cambia entre «Todos», «Boletas» y «Facturas» y entre 10/25/50/Todos; el contador debe coincidir con las filas. Entra a la página 2 con 11 comprobantes, borra la única fila y verifica que vuelve a la página 1 con 10.
5. **Recuperación:** con un solo respaldo, borra un comprobante, restaura y comprueba que solo queda ese respaldo visible (sin uno extra) y que el comprobante vuelve.

---

## 5. Pendientes no bloqueantes para `P-05b`

- `L02` LOW: pruebas deterministas de «UUID + respaldo nuevo → -01», `OSError` al limpiar el preventivo y rama `cleaned`.
- INFO: preventivos conservados sin TTL/barrido; lock en proceso; `pnpm audit` LOW dev.
- Residuales heredados de IMP7–IMP17 y `F05-T05/T06` (`G-11`/`G-12`).

---

## 6. Firma

- Architect: `architect` (OpenCode Harness) · `2026-12-11`
- Datos sintéticos · Sin Docker · Sin LLM reales · `temporary/` intacto · Sin `git push`
