# IMP4-T05-fix — Correcciones priorizadas de la auditoría adversaria (Opción A)

- **Bloque:** `P-05-IMP4` (post-auditoría `IMP4-T05`) · **Tarea:** `IMP4-T05-fix` · **Riesgo:** 2
- **Autorización:** Lino/CTO eligieron **Opción A** el `2026-11-27`: corregir `D01`, `D05`, `D10`, `D02`, `D04`, `U04` y `U01` antes de `P-05b`.
- **Roles:** `Developer` (lote/visor de archivos) + `Designer` (visor de comprobante, equipo y ajustes), con `Tester` independiente al final.
- **Base:** HEAD `e32d16a` · **Fecha:** `2026-11-27` · **P4 = 0** · 100 % datos sintéticos.
- **Fuente:** `reports/implementation/IMP4/IMP4-T05-chaos-tester.md` y `reports/verification/P05-IMP4-chaos-architect.md`.

---

## 1. Alcance autorizado (7 correcciones)

| ID | Sev. | Corrección | Criterio verificable |
|---|---|---|---|
| `FIX-01` (`D01`) | ALTA | «Volver a cargar» en `/import-review` debe **subir de verdad** el archivo elegido para una fila omitida/ilegible, reemplazar la fila y permitir incluirla en «Guardar lote». Si no se implementa, la acción debe deshabilitarse con explicación. | Elegir `boleta-sunat.png` sobre la fila `imagen-borrosa.png`: 1 `POST /documents`, la fila pasa a borrador con `documentId`, miniatura y «Guardar lote» la incluye; 0 filas por el ilegible original. |
| `FIX-02` (`D05`) | ALTA | Ocultar «Eliminar» cuando `canDelete=false`; si el backend responde `403`, cerrar el diálogo y mostrar un mensaje claro. Sin `pageerror`. | `user` abre comprobante de `admin`: 0 botones «Eliminar» en el visor; si se fuerza el DELETE, mensaje claro, diálogo cerrado y 0 `pageerror`. |
| `FIX-03` (`D10`) | MEDIA | La **primera** llegada a `/unreadable-review` debe mostrar la imagen local original (sin `ObjectURL` revocado). | `naturalWidth > 0` y `naturalHeight > 0` en la primera carga; 0 `ERR_FILE_NOT_FOUND` del blob; la alerta y «Volver a cargar» siguen funcionando. |
| `FIX-04` (`D02`) | MEDIA | F5 en `/import-review` debe reconciliar la revisión con la BD: una fila eliminada no reaparece. | Eliminar un borrador, F5: la fila no vuelve; 0 `404` de miniatura por documentos inexistentes; contadores coherentes. |
| `FIX-05` (`D04`) | MEDIA | `user` que abre `/team` por URL: redirección a Inicio o vista de solo lectura, nunca error genérico ni `403` en consola. | `user` en `/team`: sin `GET /users` fallido; aviso de permiso claro o redirección; 0 `console.error`. |
| `FIX-06` (`U04`) | MEDIA | Mínimo de contraseña único **12** en UI y mensaje correcto ES/EN. | Nueva contraseña de 8–11: bloqueada en cliente con mensaje «al menos 12»; no se envía PATCH; 12+ sigue funcionando. |
| `FIX-07` (`U01`) | MEDIA | Validación por campo de montos (Subtotal, IGV, Descuentos, Otros cargos, Total): numérico y ≥ 0; error junto al campo y guardado bloqueado. | `abc`/`-5` en un monto: mensaje específico bajo el campo, 0 PATCH, resto del formulario intacto. |

**Fuera de alcance (diferido a `P-05b`):** `D03` (ítems «-»), `D06` (favicon 404), `D07`/`D09` (cookie vs bearer), `D08` (mensaje genérico de importación), `U03` (consulta vacía), `U05` (mensajes de corruptos).

---

## 2. Propiedad exclusiva de archivos

| Rol | Archivos (frontend, sin contratos ni backend) |
|---|---|
| **Developer** | `frontend/src/features/library/ImportReviewView.tsx` (FIX-01, FIX-04), `frontend/src/features/library/UnreadableReviewView.tsx` (FIX-03), pruebas nuevas `tests/frontend/imp4-t05-fix-lote.test.tsx`. |
| **Designer** | `frontend/src/features/viewer/ReceiptEditor.tsx` (FIX-02, FIX-07), `frontend/src/features/viewer/DocumentView.tsx` (FIX-02), `frontend/src/features/team/TeamView.tsx` + `frontend/src/shared/api/hooks.ts` si hace falta `enabled` (FIX-05), `frontend/src/features/settings/components/PersonalTab.tsx` + `frontend/src/shared/i18n/dictionaries.ts` (FIX-06 y textos nuevos), pruebas nuevas `tests/frontend/imp4-t05-fix-visor.test.tsx`. |

Sin solapamiento de archivos. Ningún cambio en `backend/`, contratos OpenAPI/TS, `docs/images/`, `STATE.md` ni `docs/sdd/tasks.md`.

---

## 3. Método obligatorio (SDD + TDD)

1. **RED real:** escribir primero la prueba de regresión en `tests/frontend/` y ejecutarla fallando por el comportamiento actual; guardar evidencia RED.
2. **GREEN:** implementación mínima completa; ejecutar la prueba focalizada y la suite frontend completa (`223 + nuevas`, 0 failed).
3. **REFACTOR:** limpiar sin cambiar comportamiento; re-verificar.
4. `tsc --noEmit`, `eslint src`, `pnpm build` en 0; `check-hygiene.py = 0` tras cada evidencia.
5. Reportes append-only: `IMP4-T05-fix-developer.md` y `IMP4-T05-fix-designer.md`, con causa raíz, archivos/líneas, RED/GREEN, comandos y resultado.
6. Commit local por rol en `main` (sin `git push`), solo con sus archivos y su reporte/evidencias.
7. Sin dependencias nuevas (G-8), sin Docker (G-7), sin LLM reales (G-5), sin `%TEMP%`, sin borrar `temporary/` (G-11).

---

## 4. Verificación independiente (Tester)

1. Revisar HEAD y que solo se tocaron archivos de alcance; `git diff` de `backend/`, contratos y `tests/e2e/` sin cambios.
2. Re-ejecutar la **batería adversaria de 20 escenarios** (script de `temporary/chaos-qa/`) y confirmar que `FIX-01..07` quedan resueltos, sin regresiones en los 10 escenarios `OK`, y que persisten solo los diferidos autorizados (`D03`, `D06`, `D07/D09`, `D08`, `U03`, `U05`).
3. Re-ejecutar el **Gate E2E Human-Like** (`tests/e2e/test_e2e_battery.py`) → **44/44 PASSED**.
4. DoD completo: backend 556+556 (ambos órdenes), frontend (223 + nuevas) 0 failed, ruff/mypy/tsc/eslint/build/contratos/guardia 4/4/audits en 0, higiene 0, teardown 0, `temporary/` intacto, `IMP`/`IMP2` restaurados, 0 push.
5. Reporte `IMP4-T05-fix-tester.md` con dictamen por `FIX-01..07` y evidencia normalizada `IMP4-T05-fix-*` (P4 = 0).

---

## 5. Cierre

El Architect consolida en `reports/verification/P05-IMP4-chaos-architect.md` (addendum) y deja el bloque listo para revisión CTO + validación de Lino antes de `P-05b`. Sin `git push` (G-12).
