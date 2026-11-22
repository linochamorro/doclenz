# F04-T04 — Evals, Configuración, QA y auditoría de seguridad

- **Fase:** `F04` · **Depende de:** `F04-T03` · **Rol:** Designer + Auditor · **Riesgo:** 2
- **Criterios:** `CA-08`, `CA-09`, `CA-10` · **Estado:** `PENDIENTE`
- **Fecha:** `2026-11-21` · **P4 = 0`

## 1. Objetivo

1. **Panel de *Evals***: `GET/POST /api/v1/evals/runs` y `GET /api/v1/evals/runs/{id}`. Cuatro grupos de métricas visibles: OCR (CER/WER), extracción (precisión/recall), recuperación (`Recall@K`, `MRR`) y exactitud de citas. Historial de corridas con estado y detalle. Botón «Ejecutar corrida» **solo `admin`**; para `user` solo lectura.
2. **Configuración dividida**: pestañas *Preferencias personales* (idioma ES/EN, tema claro/oscuro, cambio de contraseña vía `PATCH /api/v1/auth/me/preferences`) y *Administración del sistema* (solo `admin`): ruta/cuota (`GET/PATCH /api/v1/settings/system`, mínimo 512 MB, marca 85 %, bloqueo 100 %, reserva 2 GB), proveedor LLM (estado, **sin activar G-5**) y respaldo (`POST /api/v1/settings/backup`).
3. **QA accesibilidad/visual**: teclado y foco visible, ARIA, contraste AA verificado, temas y ES/EN en todas las vistas, responsive 375/768/1024/1440, estados normal/vacío/carga/error, consola limpia. Usar skills `browser-qa` e `impeccable`. Reducir motion.
4. **Auditoría (riesgo 2)**: Auditor independiente con skill `security-audit`, reporte en `reports/audits/F04/F04-T04-auditor.md` (CA-09): XSS en Markdown/citas/fragmentos, cookies/Origin/CSRF, cero gradientes, accesibilidad básica y `pnpm audit` sin `CRITICAL`/`HIGH` sin dictamen. Sin `RIESGO ACEPTADO` sin `G-10`.

## 2. TDD y evidencia

`>= 6 pruebas` en `tests/frontend/` con RED→GREEN→REFACTOR y salidas en `reports/implementation/F04/evidence/F04-T04-*.txt`. Cubrir: 4 grupos de métricas, permisos de ejecución, pestañas Personal vs Sistema, resaltado seguro y navegación por teclado.

## 3. Cierre de fase (DoD)

- `pnpm typecheck`, `pnpm lint`, `pnpm test`, `pnpm build`, `pnpm audit` y `check-hygiene.py = 0` ejecutados desde la raíz del proyecto con rutas relativas.
- Teardown: 0 procesos/puertos propios, 0 archivos en `%TEMP%`.
- Verificación explícita de que no se tocó `backend/`, `schema.ts`, `STATE.md`, `tasks.md` ni `.git/` (sin commits).
- Informe final `reports/verification/F04-architect.md` para retorno al CTO.
