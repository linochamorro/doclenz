# P-05-IMP14 — Cierre del bloque (Architect) y guía de validación para Lino

**Bloque:** `P-05-IMP14` — Sin «Consulta» en Búsqueda, Evals explicativo con ID `AAAAMMDD-XX` y respaldo/recuperación sin configuraciones locales.
**Paquete:** `docs/sdd/packages/P-05-IMP14-evals-query-backup-restore.md` · **Tareas:** `IMP14-T01`..`IMP14-T03`.
**Harness:** OpenCode · **Fecha:** `2026-12-07` · **HEAD:** `37c674b` (producto `9a0af8e`) · **P4 = 0**.
**Dictamen:** **`CONFORME / PASSED`** (`CA-01`..`CA-03`).

---

## 1. Resultado por criterio

| CA | Criterio | Veredicto |
|---|---|---|
| `CA-01` | Retirar «Consulta / Preguntar» de `/search` | **PASSED** |
| `CA-02` | Evals explicativo + ID de corrida `AAAAMMDD-XX` | **PASSED** |
| `CA-03` | Respaldo operativo sin configuraciones + advertencia de sobrescritura | **PASSED** (reservas MEDIUM/LOW a `P-05b`) |

**Gate E2E:** **86/86 PASSED**, 0 `pageerror`, 0 HTTP 5xx.
**Auditor:** `READY_WITH_CONCERNS`, **0 CRITICAL/HIGH**; `M01` MEDIUM + `L01`/`L02` LOW a `P-05b`.
**Tester independiente:** CA-01..CA-03 PASSED sobre `37c674b`.

---

## 2. Cambios entregados

1. **Búsqueda sin Consulta:** el panel «Consulta / Preguntar» desaparece de `/search`; el endpoint interno `POST /query` se conserva para contratos y Evals. Búsqueda, filtros, selección, edición en lote, export único y «← Atrás» siguen igual.
2. **Evals comprensible:** explica que es una prueba automática con comprobantes **sintéticos** que no modifica ni usa los reales; cada tarjeta indica qué mide y si «más bajo» (OCR) o «más alto» (Extracción, Recuperación, Citas) es mejor. El historial muestra el ID `AAAAMMDD-XX` y la fecha `YYYY-MM-DD HH:MM` sin cortarse.
3. **Respaldo y Recuperación:** el respaldo incluye toda la BD operativa (usuarios, perfiles, documentos, comprobantes, ítems, Evals) y los originales, **sin configuraciones locales**. La recuperación avisa de forma destacada que **sobrescribirá la base de datos y los comprobantes actuales**, conserva las configuraciones locales (ruta/cuota) y crea un respaldo preventivo; botones `Cancelar` / `Sí, sobrescribir y restaurar`.

---

## 3. Calidad y DoD

- Backend **815+815** (+3 skipped); frontend **590/590**; Gate **86/86**.
- `ruff`, `mypy --strict` (96), `tsc`, `eslint`, `build`, `uv audit`: **0**; contratos 0 drift/guardia 4/4 (42 `operationId`).
- `pnpm audit`: **1 LOW** (`minimatch`, dev) → `P-05b`.
- Higiene **0 (P4 = 0)**; teardown 0 listeners; `temporary/` **intacto**; `IMP/`, `IMP2/` y `docs/images/` restaurados; **0 push**.

---

## 4. Guía corta de validación

1. **Búsqueda:** entra a `/search`: ya no debe existir el bloque «Consulta/Preguntar». Busca, filtra, marca resultados, exporta y usa «← Atrás» con normalidad.
2. **Evals:** abre `/evals` y ejecuta una corrida. Verás la explicación de que usa comprobantes sintéticos, qué mide cada tarjeta y su dirección; el historial mostrará un ID tipo `20261207-01` y la fecha/hora sin cortarse. Ejecuta otra: debe ser `-02`.
3. **Respaldo:** en Configuración → Respaldo, crea uno y descárgalo. El texto aclara que incluye la BD operativa y los originales, sin configuraciones locales.
4. **Recuperación:** cambia temporalmente la cuota (guarda), elige el respaldo y pulsa restaurar: aparece la advertencia destacada; `Cancelar` no hace nada y `Sí, sobrescribir y restaurar` restaura los datos conservando tu cuota/ruta local. Revisa que se creó el respaldo preventivo.

---

## 5. Pendientes no bloqueantes para `P-05b`

- `M01` MEDIUM: reaplicación de `system_settings` fuera de la ventana de rollback (un fallo ahí daría 500, recuperable con el preventivo).
- `L01` LOW: contraste del título de la advertencia en Claro 4.39:1 (objetivo AA 4.5).
- `L02` LOW: reintento de IDs solo ante `IntegrityError`, no `OperationalError`.
- `pnpm audit` LOW `minimatch` (dev); residuales heredados de IMP7–IMP13 y `F05-T05/T06` (`G-11`/`G-12`).

---

## 6. Firma

- Architect: `architect` (OpenCode Harness) · `2026-12-07`
- Datos sintéticos · Sin Docker · Sin LLM reales · `temporary/` intacto · Sin `git push`
