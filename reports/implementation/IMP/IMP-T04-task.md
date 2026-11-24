# IMP-T04 — Gate E2E Human-Like intenso + capturas + README + DoD

- **Bloque:** `P-05-IMP` · **Depende de:** `IMP-T03` · **Rol:** Tester + Developer · **Riesgo:** 3
- **Criterios:** `CA-09` (≥25 escenarios), `CA-10`, `CA-11`, `CA-12`, `CA-13`, `CA-14` · **Estado:** `PENDIENTE` · **Fecha:** `2026-11-23`

## 1. Objetivo
1. **Gate E2E Human-Like intenso** (`tests/e2e/`, `continue-on-failure`, **0 muletas**: sin `page.route`, mocks, overrides ni credenciales demo). Arrancar literalmente con los comandos del README, probando además `bootstrap` **desde `backend/`** con `sqlite:///data/doclenz.db` para verificar en vivo el fix `F05-T04-B01`. **≥25 escenarios reales** cubriendo los diez bloques del paquete §3 IMP-T04 (login/footer/sin sidebar, menú de usuario y logout/401, factura PDF y boleta PNG sintéticas, errores 415/422/magic bytes/>50 MB, lote mixto, edición de cabecera e ítems + F5 y descarga, búsqueda/consulta/citas, RBAC de `user`, Evals en vivo y responsive 1440×900 + 390×844).
2. **Capturas reales actualizadas** en `docs/images/` (Claro/Oscuro) reflejando la nueva UI: Login con footer ES/EN, Inicio/Resumen, Biblioteca de comprobantes, Visor con ficha e ítems, Búsqueda/Citas, Evals, Configuración/Equipo. **Retirar capturas obsoletas de Perfiles.**
3. **README.md** en voz natural de Lino (0 lenguaje de gates internos), reflejando comprobantes Boletas/Facturas SUNAT, formatos PDF/imágenes y las nuevas capturas.
4. **DoD completo:** backend orden canónico e invertido, frontend, E2E, ruff, mypy --strict, tsc, eslint, pnpm build, export-contracts --check, guardia SHA-256, uv/pnpm audit, `check-hygiene.py = 0` tras cada escritura y teardown 0 (0 listeners en 8000/5173, 0 procesos propios, 0 archivos en `%TEMP%`).

## 2. Prohibiciones de cierre
**NO** ejecutar `F05-T05`, **NO** borrar `temporary/` (G-11), **NO** git push/remoto (G-12).

## 3. Entrega
`reports/verification/P05-IMP-architect.md` con resultados, guía actualizada de arranque para la **Ronda 2** de Lino y detención formal. Actualizar `docs/sdd/tasks.md` y `STATE.md`; commit local sin push bajo «sin reportes, no hay commit».
