# P-05-IMP4 — Auditoría QA exploratoria adversaria (`IMP4-T05`) — Cierre y retorno al CTO

**Bloque:** `P-05-IMP4` (post-cierre) · **Tarea:** `IMP4-T05` · **Riesgo:** 2
**Rol:** Architect (coordinación y revisión crítica, sin implementar ni suplantar al Tester)
**Harness:** OpenCode Harness (`agentScope: "project"`) · **Fecha:** `2026-11-27` · **HEAD:** `e32d16a` · **P4 = 0**
**Tester independiente:** `reports/implementation/IMP4/IMP4-T05-chaos-tester.md`

---

## 1. Dictamen

| Métrica | Resultado |
|---|---|
| Escenarios ejecutados | **20 / 20** (`continue-on-failure`, ninguno omitido) |
| `OK` | **10** |
| `DEFECTO` | **7** escenarios (9 hallazgos: 2 `ALTA`, 3 `MEDIA`, 4 `BAJA`) |
| `MEJORA UX` | **3** escenarios (4 hallazgos: 2 `MEDIA`, 2 `BAJA`) |
| Errores JS de aplicación (`console.error`) | **0** de 30 registros (29 son red 4xx emitida por el navegador + 1 blob revocado) |
| `pageerror` | **1** (`FORBIDDEN` por promesa no capturada al confirmar borrado ajeno) |
| HTTP `5xx` | **0** (UI y API) |
| HTTP `4xx` | 39, todos esperados por el caos |

**Dictamen: `NO CONFORME` para cerrar sin correcciones.** El producto resiste bien el caos (0 `5xx`, 0 corrupción, RBAC de backend correcto, XSS neutralizado, búsqueda hostil estable), pero hay **dos defectos `ALTA`** que ofrecen acciones que mienten o exponen permisos, y un `MEDIA` que incumple el requisito de imagen original en `/unreadable-review`.

Esta es una auditoría de solo lectura: **no se corrigió nada ni se tocó `backend/`, `frontend/` o `tests/`**.

---

## 2. Verificación de independencia y entorno

- El `Tester` corrió en una sesión hija separada; el Architect no ejecutó la batería ni redactó su informe.
- Paso 0 declarado en `reports/implementation/IMP4/IMP4-T05-chaos-task.md`: contratos de rol, subagente independiente y seis skills accesibles, con `browser-qa` cargada.
- Arranque real con `tests/e2e/support/runtime.py` (sin editar `tests/`): Uvicorn `app.main:app` en 8000 + Vite en 5173, BD SQLite aislada en `tests/.tmp/e2e-<uuid>`, `LLM_ENABLED=false`, seed sintético `admin`/`user`.
- Playwright CLI real (`sync_playwright`, Chromium/Edge 158, headless), viewports 1440×900 y 390×844. **0 muletas:** sin `page.route`, `context.route`, mocks ni credenciales demo.
- Verificación del Architect: `git status` no muestra cambios en `backend/`, `frontend/` ni `tests/`; `check-hygiene.py = 0 findings (P4 = 0)`; 0 listeners en 8000/5173; conteos del JSON de resultados coinciden con el informe (`30/1/0`, `20` escenarios, `10/7/3`).

---

## 3. Tabla consolidada de los 20 escenarios

| ID | Escenario | Estado | Hallazgo |
|---|---|---|---|
| A1 | Acceso sin sesión a 8 rutas | `DEFECTO` BAJA | Redirección correcta; `favicon.ico` 404 en consola (D06) |
| A2 | Login vacío/parcial/espacios/3 fallos | `OK` | Avisos claros, sin crash |
| A3 | Borrar token y navegar/actuar | `DEFECTO` BAJA | Cookie HttpOnly mantiene sesión; sin revalidación (D07/D09) |
| B4 | 3 archivos en DropZone | `OK` | Aviso + se crea 1 documento; UI usable |
| B5 | Archivos inválidos/maliciosos | `MEJORA UX` BAJA | 0 filas; mensajes imprecisos (U05) |
| B6 | Borrosa → `/unreadable-review` → recargar | `DEFECTO` MEDIA | Primera vista con imagen rota 2×2 px (D10); 0+1 filas correctas |
| B7 | Borrador caótico + doble clic | `DEFECTO` BAJA + UX MEDIA | 2 ítems vacíos como «-» (D03); error de montos genérico (U01) |
| B8 | Eliminar/Cancelar/confirmar | `OK` | 0 huérfanos |
| C9 | Confirmado solo lectura + descarga | `OK` | Bytes y SHA-256 idénticos |
| C10 | Editar → Cancelar | `OK` | Sin PATCH ni persistencia |
| C11 | XSS/caracteres extremos | `OK` | Texto literal, 0 ejecución, 0 consola |
| C12 | Documento inexistente | `OK` | 404 controlado |
| D13 | Rutas de importación inválidas | `DEFECTO` BAJA | Sin filtración; un aviso genérico para 4 causas (D08) |
| D14 | Carpeta vacía | `OK` | 0/0, sin 500 |
| D15 | Lote mixto completo | `DEFECTO` ALTA + MEDIA | «Volver a cargar» no sube nada (D01); F5 resucita eliminados (D02) |
| E16 | Búsqueda hostil | `OK` | 200, vacío limpio, 0 5xx |
| E17 | Consulta vacía + LLM sin consentimiento | `MEJORA UX` BAJA | 422 `LLM_DISABLED`; pregunta vacía se envía (U03) |
| E18 | Cuota/contraseña/5.º usuario/único admin | `MEJORA UX` MEDIA | Todo bloqueado; mínimo UI 8 vs backend 12 (U04) |
| E19 | RBAC `user` | `DEFECTO` ALTA + MEDIA | Eliminar ajeno visible + 403 silencioso + `pageerror` (D05); `/team` error genérico (D04) |
| E20 | 390×844 + tema/idioma rápidos | `OK` | 0 consola, 0 5xx |

---

## 4. Hallazgos priorizados y causa raíz revisada

Causa raíz comprobada por el Architect en código de solo lectura (sin modificar nada):

| ID | Sev. | Hallazgo | Causa raíz comprobada |
|---|---|---|---|
| `D01` | **ALTA** | «Volver a cargar» de un omitido/ilegible no sube nada: solo cambia la fila a «Con alertas»; el lote se guarda sin ese archivo | `ImportReviewView.handleReload()` solo hace `setRows(kind: "warnings")`; no llama a `useUploadDocument` ni reemplaza el `documentId` |
| `D05` | **ALTA** | «Eliminar» visible en comprobante ajeno; DELETE 403 y el diálogo queda abierto sin mensaje; 1 `pageerror` | `ReceiptEditor` recibe `canDelete` pero no lo usa; `DocumentView.handleConfirmDelete` no captura el rechazo |
| `D02` | MEDIA | F5 en `/import-review` resucita filas eliminadas | `ImportReviewView` reconstruye desde `sessionStorage` (`loadBatch`) sin reconciliar con BD |
| `D10` | MEDIA | Primera llegada a `/unreadable-review` con imagen rota 2×2 px (`naturalWidth=0`) | `UnreadableReviewView` consume la clave de un solo uso (`takeUnreadableFile`) y revoca el `ObjectURL` en cleanup; el doble efecto de `StrictMode` deja la URL revocada antes de cargar |
| `D04` | MEDIA | `user` en `/team` por URL ve error genérico | `GET /api/v1/users` responde 403 y la vista no distingue permiso de error de sistema |
| `U04` | MEDIA | Contraseña: UI acepta 8, backend exige 12 | Validación de UI desalineada con `NewPassword` (12) y mensaje genérico |
| `U01` | MEDIA | Montos inválidos sin validación por campo | Un único `form-error` para el 422 de Pydantic |
| `D03` | BAJA | Ítems vacíos se guardan como «-» | `toPatchPayload` sustituye descripción vacía por «-» sin bloquear |
| `D06` | BAJA | `favicon.ico` 404 en cada carga | No hay favicon servido/declarado |
| `D07`/`D09` | BAJA | Borrar bearer no cierra sesión (cookie sigue autenticando) | Divergencia bearer local vs cookie HttpOnly; falta decisión de fuente única |
| `D08` | BAJA | Importar carpeta: un aviso genérico para 4 causas | `reasonTranslationKey` no se usa para errores de petición |
| `U03`/`U05` | BAJA | Consulta vacía se envía; mensajes imprecisos en corruptos | Validación/mapeo de errores incompletos |

**Falsos positivos declarados por el Tester:** tres expectativas corregidas en el arnés (texto B5, copy B6, orden D15). El doble clic genera 2 PATCH/2 `confirm-batch` inocuos, sin 5xx: se registra como observación, no defecto.

---

## 5. Lo que resistió bien

- **0 HTTP `5xx`** en toda la batería y **0 errores JS de aplicación**.
- **Ingesta y validación:** 7 archivos inválidos/maliciosos → 0 filas; borrosa → 0 filas + 1 borrador válido; cuota y contraseñas bloqueadas; 5.º usuario `409 USER_LIMIT_REACHED`; único `admin` protegido `409 ADMIN_REQUIRED`.
- **Borradores:** F5 conserva el borrador y lo mantiene oculto en Inicio/Biblioteca/Búsqueda.
- **Visor:** solo lectura real, descarga con bytes/SHA-256 idénticos, Cancelar sin persistencia, XSS neutralizado, documento inexistente controlado.
- **Búsqueda:** sintaxis FTS hostil y rango invertido estables (200, 0 5xx).
- **RBAC de backend:** DELETE ajeno 403, Evals 403, `/users` 403; Sistema oculto para `user`.
- **Responsive/temas/i18n:** 390×844 + cambios rápidos Claro/Oscuro y ES/EN sin errores ni 5xx.

---

## 6. Recomendación al CTO y a Lino

**No cerrar `P-05b` sin atender, como mínimo, los dos `ALTA` y el `MEDIA` de requisito.** Propuesta de alcance acotado (nueva micro-tarea `IMP4-T05-fix`, riesgo 1–2, TDD, sin tocar contratos):

1. **Bloqueante (antes de `P-05b`):**
   - `D01` — «Volver a cargar» en `/import-review` debe subir el archivo elegido y reemplazar la fila, o deshabilitarse si no está implementado.
   - `D05` — ocultar «Eliminar» cuando `canDelete=false` y manejar el 403 con cierre de diálogo + mensaje (elimina el `pageerror`).
   - `D10` — imagen original visible en la primera llegada a `/unreadable-review` (no revocar el `ObjectURL` antes de cargar).
2. **Alta prioridad UX/consistencia (puede ir en el mismo bloque o en `P-05b`):**
   - `D02` (reconciliar lote tras F5), `D04` (redirección/solo lectura en `/team`), `U04` (mínimo de contraseña único 12), `U01` (validación por campo).
3. **Pulido menor para `P-05b`:** `D03`, `D06`, `D08`, `U03`, `U05` y decisión documentada sobre `D07`/`D09` (cookie vs bearer como fuente única de sesión).

**Opciones para Lino:**
- **A (recomendada):** autorizar `IMP4-T05-fix` con el bloque 1 + 2 antes de `P-05b`, re-ejecutar esta batería y el Gate E2E, y luego publicar.
- **B:** corregir solo el bloque 1 y diferir el resto a `P-05b`, aceptando el riesgo UX residual documentado (sin `G-10` no se etiqueta como «riesgo aceptado»; quedaría como pendiente).
- **C:** publicar tal cual y abrir correcciones post-publicación (no recomendada: expone acciones que mienten y un botón prohibido).

---

## 7. Evidencia, higiene y teardown

- Informe del Tester: `reports/implementation/IMP4/IMP4-T05-chaos-tester.md` (20 escenarios, 7 campos por hallazgo).
- Evidencias: `reports/implementation/IMP4/evidence/IMP4-T05-chaos-{results.json,console.txt,network.txt,pageerrors.txt}` + 9 capturas PNG de los defectos.
- Scripts efímeros y logs en `temporary/chaos-qa/`; BD/workdir `tests/.tmp/e2e-<uuid>` eliminado.
- `check-hygiene.py = 0 findings (P4 = 0)`; 0 listeners en 8000/5173; 0 procesos propios; 0 artefactos en `%TEMP%`.
- Sin cambios en `backend/`, `frontend/` ni `tests/`; sin commit ni `git push` (auditoría de solo lectura).
- Desviación divulgada por el Tester: normalizó dos rutas de ejemplo del task file (`documents/…`, `C:<sep>Windows`) solo para mantener P4; no cambió el alcance.

---

## 8. Firma

- Architect: `architect` (OpenCode Harness, `agentScope: "project"`)
- Fecha: `2026-11-27`
- Datos: 100 % sintéticos · Sin Docker · Sin LLM reales · Sin dependencias nuevas · Sin `%TEMP%` · `temporary/` intacto

---

## 9. Addendum — `IMP4-T05-fix` aplicado (Opción A) y verificación final (`2026-11-28`)

**Autorización:** Lino/CTO eligieron la **Opción A** el `2026-11-27`. El bloqueo `CONFORME` de §6 se ejecutó como micro-tarea `IMP4-T05-fix` (riesgo 2, TDD), sin tocar backend ni contratos.

**Commits locales (sin push):**
- `7780741` — auditoría `IMP4-T05` (informe, evidencias y este documento).
- `41a542e` — correcciones `D01`, `D02`, `D05`, `D10`, `D04`, `U01`, `U04` + 15 pruebas de regresión (8 archivos frontend + 3 tests).

**Dictamen independiente del Tester sobre `41a542e`:** **`CONFORME / PASSED`** (`reports/implementation/IMP4/IMP4-T05-fix-tester.md`).

### 9.1 Resultado antes / después

| Métrica | Línea base `e32d16a` | Final `41a542e` |
|---|---|---|
| `OK` | 10 | **14** |
| `DEFECTO` | 7 escenarios (2 `ALTA`) | **4 escenarios, todos diferidos** |
| `MEJORA UX` | 3 escenarios | **2 escenarios, diferidas** |
| `pageerror` | 1 | **0** |
| `console.error` | 30 (0 JS de app) | **22** (0 JS de app) |
| HTTP `5xx` | 0 | **0** |
| Regresiones / defectos nuevos | — | **0 / 0** |

**`FIX-01..07`: 7/7 `PASSED`** con efecto real:
- `FIX-01`: 1 `POST /documents`; fila reemplazada por `boleta-sunat.png` con comprobante, miniatura y borrador real; incluida y confirmada en «Guardar lote»; 0 filas del ilegible.
- `FIX-02`: 0 botones «Eliminar» en comprobante ajeno; `403` forzado sin `pageerror`; el admin conserva la acción.
- `FIX-03`: primera vista de `/unreadable-review` con `naturalWidth=900`; 0 `ERR_FILE_NOT_FOUND` del blob.
- `FIX-04`: F5 conserva 4 filas, 0 resucitadas, 0 `404` de miniatura; contadores 4/2/0/2.
- `FIX-05`: `/team` muestra aviso de solo lectura sin `GET /users` fallido ni error genérico.
- `FIX-06`: 8 y 11 caracteres bloqueados con «al menos 12» sin `PATCH`; 12+ funciona (ES/EN).
- `FIX-07`: `abc`/`-5` bloqueados con error por campo y `aria-invalid`, 0 `PATCH`; válidos → 1 `PATCH`.

### 9.2 Gate E2E y DoD sobre `41a542e`

- **Gate E2E Human-Like: 44/44 PASSED**, 0 failed (42 escenarios + S30 + `test_e2e_screenshots`).
- Backend: **556/3/0** en orden canónico y **556/3/0** invertido.
- Frontend: **238/238** (32 archivos, 15 pruebas nuevas).
- `typecheck`/`lint`/`build` 0; `ruff` 0; `mypy --strict` 0 (82 archivos); contratos 0 drift; guardia SHA-256 4/4; `uv audit` 0/72; `pnpm audit` 0; `check-hygiene = 0 findings (P4 = 0)`.
- Teardown: 0 listeners en 8000/5173, 0 procesos propios, 0 artefactos propios en `%TEMP%`, `temporary/` intacto, `IMP`/`IMP2` y `docs/images` restaurados, 0 push.

### 9.3 Residuales autorizados para `P-05b`

`D03` (ítems vacíos como «-»), `D06` (favicon 404), `D07`/`D09` (cookie vs bearer), `D08` (aviso genérico de importación), `U03` (consulta vacía), `U05` (mensajes de corruptos). **Ninguno nuevo.**

### 9.4 Dictamen final

**`IMP4-T05-fix` = `CONFORME / PASSED`.** El estado `NO CONFORME` de §1 queda superseded: aplicaba a la línea base `e32d16a`; sobre `41a542e` los 7 defectos priorizados están resueltos con efecto real, sin regresiones y con el Gate E2E en 44/44. `P-05-IMP4` sigue **APROBADO POR CTO** y queda listo para la **validación de Lino** y, después, `P-05b`.

**Evidencias:** `reports/implementation/IMP4/evidence/IMP4-T05-fix-verify-{chaos-results.json,console.txt,network.txt,pageerrors.txt,e2e.txt,quality.txt,teardown.txt,scope.txt}` + capturas de los 7 fixes.

- Architect: `architect` (OpenCode Harness, `agentScope: "project"`) · `2026-11-28`
