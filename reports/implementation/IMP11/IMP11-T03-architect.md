# IMP11-T03 — Cierre del Architect — Importar carpeta solo con «Seleccionar carpeta»

- **Bloque:** `P-05-IMP11` (ajuste posterior a la validación de Lino) · **Tarea:** `IMP11-T03` · **Riesgo:** 2
- **HEAD final:** `9f06ab3` (producto `a2ed6c7`) · **Base:** `54f0834` · **Fecha:** `2026-12-05` · **P4 = 0**
- **Dictamen:** **`PASSED`** (CA-01..CA-04, Gate 72/72, DoD)

## Requisito
Lino pidió retirar «Seleccionar archivos» del diálogo **«Importar carpeta»**: los archivos sueltos ya tienen su propia carga individual.

## Resultado
- **Diálogo de origen único:** solo «Seleccionar carpeta» (`webkitdirectory`, `multiple`), nota de confirmación local, checkbox de subcarpetas (profundidad 5), ruta manual, progreso y estados. Se retiraron botón, `<input data-testid="import-files-input">`, hint `import-files-hint`, nota «Evita la confirmación del navegador», lógica `source: "files"` y 7 claves i18n sin uso. La DropZone/carga individual no se tocó.
- **Simplificación:** `summarizeFolderSelection` absorbe la antigua `summarizeBatchSelection` folder-only; CSS de una columna; contrato de UI §13.
- **TDD:** RED `10 failed / 52 passed` → GREEN 62/62; frontend **497/497**; tests IMP6/7/8/9 reescritos con aserciones positivas de carpeta y ausencia real de la opción retirada.
- **E2E:** `S56` reescrito para origen único (ausencia + selección/envío real 3/2/1/0, cancelación sin peticiones); `S67` corregido para aceptar el tope real `92` de Re-extraer.
- **Calidad:** backend **726+726** (+3 skipped); `ruff`/`mypy --strict`/`tsc`/`eslint`/`build` 0; contratos 0 drift/guardia 4/4; `uv audit` 0; higiene 0; teardown 0; 0 push.

## Auditoría
- `reports/audits/IMP11/IMP11-T03-auditor.md`: `READY_WITH_CONCERNS`, **0 CRITICAL/HIGH/MEDIUM**.
- `A01` LOW documental: §11 histórico aún describía dos orígenes → nota de superación añadida y §12 actualizado a hora local (corregido por el Architect).
- `S67-D02` LOW: `pnpm audit` detecta `minimatch` (cadena dev de ESLint, parche ≥11.0.10). **Pendiente explícito de `P-05b`**, no riesgo aceptado; sin autorización de dependencias para parchear aquí.

## Verificación independiente
- Tester: CA-01..CA-04 **PASSED** en vivo (`/library` e Inicio, carpeta real, cancelación, DropZone individual, a11y/i18n/temas).
- **D-01** (Tester): `S67` fallaba de forma intermitente al alcanzar el cap 92 por una aserción inválida del arnés (`(92−10)%7=5`). Corregido en `9f06ab3` aceptando `92` como último intermedio y conservando todas las garantías; **dos Gates consecutivos 72/72** y re-verificación independiente **72/72**.
- Gate final: **72/72**, 0 `pageerror`, 0 HTTP 5xx.
- Dictamen final del Tester: **`CONFORME / PASSED`**.

## Residuales (`P-05b`)
- `pnpm audit` LOW `minimatch` (dev) → actualizar dependencia o formalizar decisión con el CTO.
- `A02`/`A03` LOW y `A04`–`A08` INFO heredados de `IMP11-T02`; flake de contención SQLite; verificaciones PostgreSQL en CI.

- Architect: `architect` (OpenCode Harness) · `2026-12-05`
