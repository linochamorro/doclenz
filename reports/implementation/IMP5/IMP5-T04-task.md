# IMP5-T04 — Gate E2E final sin clics artificiales + OBS-IMP4-02 + capturas + DoD

- **Bloque:** `P-05-IMP5` · **Tarea:** `IMP5-T04` · **Riesgo:** 2
- **Roles:** `Developer` (batería/evidencias/capturas) → `Tester` independiente (verificación final).
- **Base:** HEAD `52a477b` · **Fecha:** `2026-11-28` · **P4 = 0**.

---

## 1. Paso 0

Declarado en `IMP5-T01-task.md §1` y `STATE.md`; vigente.

---

## 2. Alcance

### 2.1 `OBS-IMP4-02` — evidencias fuera de `IMP2/`
- Parametrizar `tests/e2e/run_battery.py` para escribir en `reports/implementation/IMP5/evidence/` por defecto (o `--evidence-dir`/`DOCLENZ_E2E_EVIDENCE_DIR`), y que `tests/e2e/test_e2e_battery.py` lea el mismo directorio. **Nunca** escribir en `IMP2/evidence/` ni `IMP/evidence/`.

### 2.2 Gate E2E sin clics artificiales (`CA-08`)
- Quitar los clics en `button:has-text('Imagen')` de `battery.py` (S19, S36/S40, cita, etc.): la imagen debe cargarse sola al llegar. Verificar `naturalWidth > 0` sin clic.
- Añadir/ajustar verificaciones reales:
  - `A01`: imagen/PDF auto-cargada en la primera pintura.
  - `A02`: PDF multipágina `?page=2` devuelve imagen distinta.
  - `A03`: lote `as_draft` oculto en Inicio/Biblioteca hasta «Guardar lote».
  - `A04`: «Volver a cargar» en fila `ok` sube y reemplaza (POST antes de DELETE del anterior).
  - `A05`: cita `?page&chunk` abre página/fragmento; `chunk_index` del DTO.
  - `A06`: búsqueda híbrida/semántica real con embeddings generados en ingesta.
  - `A07`: cuota real > 0 MB tras subir y `user` sin 403.
  - `D07/D09`: sesión por cookie `HttpOnly` única, sin `access_token` en `localStorage`.
  - `M01` pestañas separadas; `M02` Cancelar revierte; `M03` respaldo sin `undefined`; `M04` equipo activo/inactivo; `M05` móvil `390×844` sin overflow.
  - `D06` favicon 0 404; 0 `console.error` de aplicación, 0 `pageerror`, 0 HTTP 5xx.
- Actualizar el contador del lote: ahora `Fallidos: 2 · Omitidos: 1` (no `Fallidos: 3`).

### 2.3 Capturas (`CA-09`)
- Renovar las 2 capturas del Visor (`docs/images/imp-05-viewer-receipt-items-{light,dark}.png`) con la imagen auto-cargada y la UI limpia, 1440×900.
- No reescribir las otras 14.

### 2.4 DoD (`CA-10`)
- Backend canónico e invertido `0 failed`; frontend `0 failed`; Gate E2E **100 % PASSED**; `ruff`, `mypy --strict`, `tsc`, `eslint`, `pnpm build`, `export-contracts.py --check = 0`, guardia 4/4, `uv audit`, `pnpm audit`, `check-hygiene = 0`, teardown 0, `temporary/` intacto, `IMP/`/`IMP2/` sin tocar, 0 push.

---

## 3. Entregables

- `reports/implementation/IMP5/IMP5-T04-developer.md` + evidencias `IMP5-T04-dev-*` (P4 = 0).
- `reports/implementation/IMP5/IMP5-T04-tester.md` + evidencias `IMP5-T04-tester-*`.
- `reports/verification/P05-IMP5-architect.md` (Architect) con guía de Lino §5.
- `docs/sdd/tasks.md` y `STATE.md` actualizados; commit local sin push; **detenerse** para Lino.

---

## 4. Límites

Prohibido: datos reales; `tests/` editados por Tester; tocar `backend/app`/`frontend/src` (salvo ajustes tácticos de test si el Gate lo exige y se documentan); `git push` (G-12); dependencias (G-8); Docker (G-7); LLM reales (G-5); `%TEMP%`; borrar `temporary/` (G-11); sobreescribir `IMP/`/`IMP2/`.
