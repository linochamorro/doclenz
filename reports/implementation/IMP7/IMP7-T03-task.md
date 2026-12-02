# IMP7-T03 — Encargo de tarea (Auditoría, Gate E2E Human-Like y cierre)

- **Bloque:** `P-05-IMP7` · **Tarea:** `IMP7-T03` · **Riesgo:** 2
- **Base Git:** cierre de `IMP7-T02` · **Fecha:** `2026-12-02`
- **Cobertura:** `CA-01`..`CA-04` en vivo + regresión + DoD del bloque.
- **P4 = 0** · Sin `git push` (`G-12`) · Sin borrar `temporary/` (`G-11`) · Sin Docker · Sin LLM reales.

## 1. Secuencia obligatoria

1. **Developer (arnés E2E):** extender `tests/e2e/battery.py` con cuatro escenarios nuevos `S56`..`S59` (sin capturas nuevas) y ejecutar el Gate completo. No se permiten muletas (`page.route`, mocks, `force`, `nth()` posicional, aserciones de ausencia como `PASSED`). Debe registrar la corrida focalizada y la completa.
2. **Auditor independiente:** revisión estática de los cambios de `IMP7-T01`/`IMP7-T02` con foco en:
   - RBAC de `replace_pairs` en `confirm-batch` (403 sin efectos colaterales, atomicidad).
   - Consistencia `draft`/`confirmed` y borrado seguro (cascada + archivo físico ausente).
   - Detección de duplicados (normalización, intra-lote, `can_replace`).
   - CSRF/`Origin` y cookie `HttpOnly` en `check-duplicates` y flujos de lote.
   - Contratos (0 drift, `operationId` únicos, guardia 4/4) y tipos TS.
   - a11y/i18n del progreso (`aria-valuenow`, `aria-live`), diálogo Opción A y acciones de duplicados; ES/EN y Claro/Oscuro.
3. **Tester independiente:** Playwright CLI real (Uvicorn+Vite, SQLite aislada, `tests/.tmp`, 0 mocks), verificación en vivo de `CA-01`..`CA-04`, regresión E2E completa, suites y DoD.

## 2. Escenarios E2E mínimos (`S56`..`S59`)

- **`S56` (CA-01):** modal con `Seleccionar archivos` (input `multiple` con `accept`) y `Seleccionar carpeta` (input `webkitdirectory` + nota); selección múltiple de archivos muestra origen, soportados/ignorados y límites; sin error «no es carpeta»; ruta manual sigue disponible.
- **`S57` (CA-02):** selección de ≥3 archivos reales (2 válidos + 1 ilegible/no comprobante) sube de uno en uno con `<progress value max>` y texto `Procesando X de N (P %)`; el fallo intermedio no aborta; al 100 % abre `/import-review` con el resumen agregado.
- **`S58` (CA-03):** un comprobante confirmado con tupla `tipo+serie+correlativo` y un borrador del mismo comprobante → badge `Posible duplicado`, tres acciones; `Reemplazar anterior` deshabilitado para `user` sin permiso; `Guardar lote` bloqueado hasta decidir; `Reemplazar anterior` borra el anterior y confirma el nuevo; `Cargar nuevamente` conserva ambos; `Eliminar del lote` borra solo el borrador.
- **`S59` (CA-04):** `Ver completo` abre `/documents/:id?from=import-review`; cabecera y pie dicen `Volver a Revisión de lote`; editar y `Guardar` mantiene `review_status=draft` y vuelve al lote; datos reconciliados; `Eliminar` vuelve al lote sin el borrador; volver con cambios sin guardar abre el diálogo.

## 2.1 Impacto previsto en escenarios existentes (inspección del Architect)

- `S39` y `S42` reimportan fixtures ya confirmados por escenarios previos (`F001-00012345` de S08, `B002-00000077` de S09). Con `CA-03` esas filas mostrarán «Posible duplicado» y `Guardar lote` quedará bloqueado: el arnés debe elegir explícitamente **`Cargar nuevamente`** en cada fila duplicada (helper que recorra `[data-testid="import-duplicate-badge"]`) justo antes de guardar, después de volver del visor (las decisiones no se persisten entre navegaciones).
- `S39` usa `button:has-text('Eliminar')` con `count() == 1`; la nueva acción `Eliminar del lote` también contiene «Eliminar». Cambiar a nombre accesible exacto: `get_by_role("button", name="Eliminar", exact=True)` (y análogo para `Volver a cargar`/`Ver completo` si hiciera falta).
- Mantener los conteos de resumen (`Archivos encontrados`, `Importados`, `Fallidos`, `Omitidos`) y los `data-testid` vigentes; no relajar aserciones ni usar `force`/`nth()` posicional.
- `check-duplicates` es un `POST` a `documents/check-duplicates`; la traza de S39 que filtra `POST /api/v1/documents` no debe contarlo.

## 3. Criterios de salida

- `CA-01`..`CA-04` **PASSED** con evidencia real; Gate E2E **100 %** (escenarios existentes + `S56`..`S59` + capturas sin cambios).
- Backend canónico e invertido, frontend completo, `ruff`, `mypy --strict`, `tsc`, `eslint`, `pnpm build`, contratos `--check = 0`/guardia 4/4, `uv audit`/`pnpm audit` 0.
- `check-hygiene.py = 0 (P4 = 0)`; teardown 0 listeners 8000/5173; `temporary/` intacto; `IMP/`+`IMP2/` intactos; 0 push.
- Auditor sin `CRITICAL`/`HIGH`; residuales LOW documentados y diferidos a `P-05b` con justificación (sin `RIESGO ACEPTADO` sin `G-10`).

## 4. Entregables

- `reports/implementation/IMP7/IMP7-T03-developer.md` (arnés E2E), `IMP7-T03-tester.md`, `IMP7-T03-architect.md`.
- `reports/audits/IMP7/IMP7-T03-auditor.md`.
- Evidencias `IMP7-T03-*` en `reports/implementation/IMP7/evidence/` (P4 = 0).
- `reports/verification/P05-IMP7-architect.md` con guía corta de validación manual para Lino.
- Actualización de `docs/sdd/tasks.md` y `STATE.md`; commits locales ordenados, sin push.

- Architect: `architect` (OpenCode Harness) · `2026-12-02`
