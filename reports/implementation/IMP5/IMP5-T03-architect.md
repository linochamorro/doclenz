# IMP5-T03 — Cierre del Architect — Lote, Biblioteca, Equipo, Settings, móvil y diferidos

- **Bloque:** `P-05-IMP5` · **Tarea:** `IMP5-T03` · **Riesgo:** 2
- **Rol:** Architect (coordinación y cierre; sin implementar producto ni sustituir al Tester)
- **HEAD:** `2a5ba02` (fases `0f921cd` + `f6d8328` + `e737e98` + `2a5ba02`) · **Fecha:** `2026-11-28` · **P4 = 0**
- **Dictamen:** **`PASSED`** (`CA-06`, `CA-07`)

---

## 1. Resultado

| CA | Criterio | Veredicto |
|---|---|---|
| `CA-06` | Lote `as_draft`, recarga, errores, Omitidos, progreso y miniaturas; Biblioteca servidor; Equipo; Settings; Evals/i18n (≥ 12 pruebas) | **PASSED** (29 pruebas + 26 checks en vivo) |
| `CA-07` | Móvil 0 overflow, Perfiles/diferidos, suite/tsc/eslint/build 0 (≥ 8 pruebas) | **PASSED** (10 pruebas + 10 checks; Loop 1 resolvió `TST-IMP5-T03-01`) |

- Frontend: **294/294** en 37 archivos; `typecheck`/`lint`/`build` en 0.
- Re-colecta T03: **16 (lote) + 19 (UI) + 4 (paginación/respaldo) = 39 pruebas**.
- En vivo (Playwright real, 0 mocks): **36 checks**; lote oculto hasta «Guardar lote», recarga real con `POST` antes de `DELETE`, rollback/errores reales, filtros servidor, Equipo activo/inactivo, respaldo `backup_id`, Evals/i18n, Perfiles eliminado, favicon 200, D03/U03/U05/D08.
- **M05 Loop 1:** 320/360/390 px → **0 overflow en 7/7 vistas** (21/21 mediciones), menú/logout accesibles y login sin hamburguesa.
- Contratos 0 drift, guardia 4/4; `check-hygiene = 0`; teardown 0 listeners, `temporary/` intacto, 0 push.

---

## 2. Implementación

1. **Lote:** `as_draft: true`; «Volver a cargar» sube y reemplaza (borra el anterior solo tras éxito); errores con rollback y aviso; Omitidos separado de Fallidos; progreso indeterminado honesto; `ObjectURL` de miniaturas revocados.
2. **Biblioteca:** `profile_id` al servidor, reset a página 1, estado vacío correcto, `aria-label` de paginación.
3. **Equipo/Settings/Evals:** conteo de activos y límite, contraseña 12, `thead` corregido; respaldo real (`backup_id`/integridad) sin `undefined`; LLM traducido; Evals con error vs sin métricas y feedback.
4. **Móvil/legacy:** topbar responsive 320/360/390; Perfiles eliminado y selector «Perfil» retirado; favicon; `LoginRoute` con `isLoading`; D03/U03/U05/D08.
5. **Tipos:** `DocumentDetail.chunks` y `BackupResponse` alineados al OpenAPI.

---

## 3. Observaciones para `IMP5-T04` / `P-05b`

- `tests/e2e/battery.py` aún espera `Fallidos: 3`; ahora es `Fallidos: 2 · Omitidos: 1` → **debe actualizarse en T04** antes del Gate.
- El fallback `"-"` de `toPatchPayload` queda inalcanzable por la validación D03; limpiar en `P-05b`.
- `backup_id` se muestra como UUID (correcto); sin acción.
- `LoginRoute` ya considera `isLoading`; parpadeo resuelto.

---

## 4. Handoff

`IMP5-T04` parte de `2a5ba02`: parametrizar evidencias (`OBS-IMP4-02`), actualizar el contador del lote en `battery.py`, quitar el clic artificial en «Imagen», verificar en E2E los fixes críticos, renovar capturas y ejecutar el DoD completo antes de la parada para Lino.

- Architect: `architect` (OpenCode Harness) · `2026-11-28`
- Datos 100 % sintéticos · Sin Docker · Sin LLM reales · Sin dependencias nuevas · `temporary/` intacto
