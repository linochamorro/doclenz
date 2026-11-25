# IMP2-T03 — Gate E2E Human-Like real + capturas del Visor + DoD

- **Bloque:** `P-05-IMP2` · **Depende de:** `IMP2-T02` · **Rol:** Tester + Developer · **Riesgo:** 2
- **Criterios:** `CA-06` (≥36 escenarios totales o previos + ≥6 nuevos), `CA-07`, `CA-08`, `CA-09` · **Estado:** `PENDIENTE` · **Fecha:** `2026-11-24`

## 1. Objetivo
1. **Gate E2E Human-Like real** (`tests/e2e/`, `continue-on-failure`, 0 muletas, 0 `page.route`, 0 mocks) arrancando con los comandos del README y cuentas del seed, con fixtures **100 % sintéticos**:
   - Subir en navegador real los 4 layouts SUNAT sintéticos (ticket térmico PNG con ruido/layout vertical; Boleta PDF OSE; Boleta PDF retail serie `BH37-12345`; Factura PDF A4 SUNAT SOL con 2 RUCs + `E001-1472` + crédito): verificar en pantalla **todos los campos e ítems auto-rellenados** (emisor, RUC sin falsa alerta, dirección, cliente, subtotal, IGV, total e ítems) y **ausencia** de la tarjeta vacía «Campos extraídos».
   - Subir constancia de pago de pasarela sintética: rechazo `422 NOT_A_RECEIPT` en UI sin guardar fila ni archivo.
   - Probar «Re-extraer datos» en vivo tras editar manualmente un campo: restaura valores extraídos y persiste tras F5.
   - Umbral: **≥36 escenarios totales** o todos los previos (31) **+ ≥6 nuevos**, 100 % `PASSED`.
2. **Capturas renovadas**: `docs/images/imp-05-viewer-receipt-items-light.png` y `-dark.png` mostrando el visor limpio lado a lado con datos e ítems sintéticos auto-completados.
3. **DoD completo**: backend en orden canónico e invertido, frontend, E2E, ruff, mypy --strict, tsc, eslint, pnpm build, export-contracts --check, guardia SHA-256, uv/pnpm audit, `check-hygiene.py = 0` tras cada escritura, teardown 0 (0 listeners en 8000/5173, 0 `%TEMP%`), `temporary/` intacto, 0 push.

## 2. Prohibiciones y parada
**NO** ejecutar `F05-T05`, **NO** borrar `temporary/` (G-11), **NO** git push/remoto (G-12), **NO** datos reales, **NO** aceptar constancias de pasarela. Entregar `reports/verification/P05-IMP2-architect.md`, actualizar `tasks.md`/`STATE.md`, commit local sin push y **detenerse** para que Lino valide sus comprobantes reales antes de P-05b.
