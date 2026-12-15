# IMP20-T02 — Designer: eliminar respaldo y «Actualización del sistema»

- **Bloque:** `P-05-IMP20` · **Tarea:** `IMP20-T02` · **Riesgo:** 2
- **Base:** `cae28c4` · **Fecha:** `2026-12-14` · **Rol:** Designer
- **Skill:** `.agents/skills/impeccable/` (`0.1.5`, engine no disponible → procedimiento manual `audit` + `polish` + `harden`)
- **P4 = 0** en archivos propios · **Sin commit ni push**
- **G-11:** `temporary/` no fue leído, tocado ni borrado. Datos 100 % sintéticos; sin datos reales de Lino.

## 1. Estado

**CONFORME (implementación y verificación de tarea)** para `CA-01` (eliminar respaldo) y `CA-04` («Actualización del sistema») en el ámbito `frontend/`, `tests/frontend/` y `docs/architecture/04-api-and-component-contract.md`. Pendiente la verificación independiente de `IMP20-T03` (Tester/Auditor/E2E).

No se tocó `backend/`, `tests/unit/`, `tests/integration/`, `tests/e2e/`, `tools/`, `VERSION`, `frontend/src/shared/api/schema.ts`, `STATE.md`, `docs/sdd/`, `temporary/`, `IMP/`, `IMP2/` ni `docs/images/`. El Developer trabaja en paralelo en `IMP20-T01` (se observaron sus cambios en backend/schema y sus servidores 5173/8000; no se modificaron ni detuvieron).

## 2. Archivos modificados / creados

| Archivo | Cambio |
|---|---|
| `frontend/src/shared/api/endpoints.ts` | `deleteBackup(filename)`, `updateStatus()`, `updateInspect()`, `updateApply()` con `route(...)`/`encodeURIComponent`. |
| `frontend/src/shared/api/v1-planned-types.ts` | `UpdateLastStatus`, `UpdateStatusResponse`, `UpdateInspectionResponse`, `UpdateApplyResponse`. |
| `frontend/src/shared/api/hooks.ts` | `keys.updateStatus`; `useDeleteBackup()` (DELETE + invalida `backups` y `quota`), `useUpdateStatus(enabled)`, `useInspectUpdate()` (multipart `file`), `useApplyUpdate()` (multipart `file` + `confirm=true`, invalida status). |
| `frontend/src/features/settings/components/SystemTab.tsx` | `CA-01`: grupo `.backup-actions` con Descargar + Eliminar (solo admin), diálogo propio con `useFocusTrap`, confirmación, refresco, limpieza de `selectedBackup`, estados; `CA-04`: subsección «Actualización del sistema», selector `.zip` oculto accesible, tarjeta de inspección, avisos, confirmación, `applied`, `restarting` + polling controlado a `/api/v1/health`, limpieza de timer, ayuda `deleteBackupErrorKey`, `updateErrorKey`, `sanitizeUpdateFilename`, `formatVersion`, `probeUpdateHealth`, constantes de polling. |
| `frontend/src/shared/i18n/dictionaries.ts` | Claves ES/EN con paridad tipada para borrado y actualización (39 claves nuevas por idioma). |
| `frontend/src/styles.css` | `.backup-actions`, `.settings-update-*`, `.update-inspect-card`, `.update-inspect-warning`, `.update-restarting`; `flex-wrap`, `min-width: 0`, `overflow-wrap: anywhere`, tokens semánticos Claro/Oscuro, cero gradientes. |
| `docs/architecture/04-api-and-component-contract.md` | Nueva §22 con contratos de UI de `IMP20-T02`. |
| `tests/frontend/imp20-t02-api.test.tsx` (nuevo) | 7 pruebas: endpoints, hooks reales, FormData, invalidación y `ApiError.code`. |
| `tests/frontend/imp20-t02-delete-backup.test.tsx` (nuevo) | 10 pruebas: botones, diálogo/Escape/Cancelar, DELETE + refresco + limpieza, selección preservada, deshabilitado, errores, RBAC, EN, contraste/CSS, i18n. |
| `tests/frontend/imp20-t02-update-ui.test.tsx` (nuevo) | 16 pruebas: versión, selector `.zip`, inspect, tarjeta, avisos, confirmación, `applied`, `restarting` + polling/timeout/limpieza, errores, `update_supported`, carga/error, RBAC, EN, CSS, i18n. |
| `tests/frontend/{t04-settings,f05-t01-a11y,imp13-t02-paseb,imp14-t02-designer,imp16-t01-storage-path,imp19-t02-designer,imp5-t02-auth-quota,imp5-t03-pagination-backup,imp5-t03-ui}.test.tsx` | Mocks de hooks ampliados con `useDeleteBackup`, `useUpdateStatus`, `useInspectUpdate` y `useApplyUpdate`; ninguna aserción existente debilitada. |

## 3. CA-01 — Eliminar respaldo

- Cada fila de `[data-testid="settings-backups"]` renderiza `.backup-actions` con «Descargar» y, solo con `canManageSystem(user)` (`admin`), «Eliminar» (`.button-danger.button-compact`, `aria-label="Eliminar {filename}"` / `Delete {filename}`).
- Contraste destructivo medido en navegador sobre el fondo real del botón: **4.83:1 Claro** (`#DC2626` sobre `#FFFFFF`) y **6.18:1 Oscuro** (`#F87171` sobre `#111C2E`), por encima de 3:1. En 360 px los botones bajan de línea dentro de la fila sin overflow horizontal.
- «Eliminar» abre `[data-testid="settings-delete-backup-dialog"]` (`role="dialog"`, `aria-modal="true"`, `useFocusTrap`, Escape cancela, foco inicial dentro) con el `filename` exacto y aviso de acción irreversible; es distinto de «Crear respaldo» y de Recuperación.
- Confirmar invoca `useDeleteBackup().mutateAsync(filename)` → `DELETE /api/v1/settings/backups/{filename}`; deshabilita todos los botones de borrado y muestra «Eliminando…» mientras la petición está en curso; al éxito refresca `backups`, limpia `selectedBackup` solo si era el eliminado, muestra `Respaldo eliminado: {filename}` con `role="status"` y cierra. Si se elimina otro respaldo, la selección vigente se conserva.
- Error: `deleteBackupErrorKey` traduce `INVALID_BACKUP_NAME` → `…deleteError.invalid`, `BACKUP_NOT_FOUND`/404 → `.notFound`, 401 → `.unauthorized`, 403 → `.forbidden`, resto → `.deleteError`. Cierra el diálogo y muestra el mensaje con `role="alert"` sin `str(exc)`.
- `user` sin permisos no ve botones «Eliminar» ni la sección de actualización.

## 4. CA-04 — «Actualización del sistema»

- Subsección `[data-testid="settings-update-section"]` solo para `admin`, renderizada **después** de Recuperación. `useUpdateStatus(canManageSystem(user))` no consulta el endpoint para `user`.
- Muestra `Versión actual: v{current_version}` (`formatVersion` idempotente si ya trae `v`) y estados explícitos de carga (`role="status"`) y error (`role="alert"`).
- Selector: botón «Seleccionar archivo .zip» + `<input type="file" accept=".zip,application/zip" data-testid="settings-update-file" class="visually-hidden-file">`; nunca hay campo de texto de ruta.
- Al elegir un `.zip`, llama a `inspect` con el `File` (secuencia para descartar respuestas obsoletas), muestra «Inspeccionando actualización…» y luego `[data-testid="update-inspect-card"]` con:
  - nombre saneado por `sanitizeUpdateFilename` (solo basamento; sin `/`, `\`, controles; fallback `actualizacion.zip`),
  - `v1.0.0 → v1.1.0`,
  - `{count} archivos · {tamaño}` con `formatFileSize` según idioma,
  - «Integridad SHA-256 verificada» / `SHA-256 integrity verified`,
  - avisos `update-same-version-warning` y `update-downgrade-warning` cuando `is_same_version` / `is_downgrade`.
- «Aplicar actualización» queda deshabilitado sin inspección válida, durante inspección/aplicación/reinicio o si `update_supported === false` (aviso `update-unsupported` y selector deshabilitado). Abre `[data-testid="settings-update-confirm-dialog"]` (`role="dialog"`, `aria-modal="true"`, `useFocusTrap`, Escape/Cancelar no aplican) con aviso explícito de respaldo preventivo automático y de conservación intacta de comprobantes, usuarios y configuraciones locales; confirmar ejecuta apply con el `File` y `confirm=true` (hooks).
- `applied` (`restart_required: false`): confirmación inmediata `Actualización aplicada. Nueva versión: v1.1.0.` (`role="status"`), refetch de status y versión actual actualizada.
- `restart_required: true` / `status === "restarting"`: muestra «Aplicando actualización y reiniciando DocLenz…» (`role="status"`), sondea `GET /api/v1/health` cada **2000 ms** hasta **45 intentos** (≈ 90 s) hasta `200`; luego refetch de status, muestra la nueva versión y limpia el temporizador al desmontar o cambiar de estado. Si se agota el máximo, muestra `update.error.restartTimeout` (`role="alert"`). En la prueba de limpieza, tras desmontar y avanzar 20 s no se invoca `fetch`.
- `updateErrorKey`: `INVALID_UPDATE_ARCHIVE`, `UPDATE_MANIFEST_INVALID`, `UPDATE_HASH_MISMATCH`, `UPDATE_PROTECTED_PATH`, `UPDATE_TOO_LARGE`, `UPDATE_CONFIRMATION_REQUIRED`, 401, 403, 413, 422 y genérico; sin exponer `str(exc)` ni rutas.
- ES/EN completos (incluido diálogo, avisos, reinicio y errores); Claro/Oscuro; 360 px sin overflow horizontal; sin gradientes.

## 5. TDD RED → GREEN

- **RED real:** `IMP20-T02-red.txt` — 3 suites nuevas, **32 de 33 pruebas fallando** (`endpoints.deleteBackup is not a function`, `actual.useDeleteBackup is not a function` y componentes aún sin secciones/handlers). La prueba RBAC de `user` pasaba por ausencia de los controles (aserción de comportamiento que luego queda respaldada por las pruebas de admin).
- **GREEN focalizado:** `IMP20-T02-green.txt` — 3 archivos / **33 pruebas passed**.
- **Suite completa:** `IMP20-T02-suite.txt` — **90 archivos / 742 pruebas passed** (709 previas + 33 nuevas). Sin debilitar aserciones; los 9 archivos existentes solo ampliaron sus mocks con los hooks nuevos.

## 6. Verificación estática y calidad

| Comando | Resultado | Evidencia |
|---|---|---|
| `pnpm --dir frontend typecheck` | 0 errores | `IMP20-T02-quality.txt` |
| `pnpm --dir frontend lint` | 0 errores | `IMP20-T02-quality.txt` |
| `pnpm --dir frontend build` | OK (solo warning preexistente de chunk > 500 kB) | `IMP20-T02-quality.txt` |
| `pnpm --dir frontend test` | **742/742** (90 archivos) | `IMP20-T02-suite.txt` |
| `python tools/scripts/check-hygiene.py` | Repositorio completo: **4 findings heredados de otros actores** en `docs/sdd/packages/P-05-IMP20-backup-delete-installer-ui-updater.md`, `reports/implementation/IMP20/IMP20-T01-task.md`, `reports/implementation/IMP20/IMP20-T02-task.md` e `IMP20-T01-red.txt` (host path). **Archivos del ámbito Designer: 0 findings.** | `IMP20-T02-hygiene.txt` |

Los 4 findings de higiene están en archivos creados por Architect/Developer fuera del ámbito exclusivo de Designer; no se editaron para no invadir su propiedad. Deben normalizarse antes del commit de cierre para obtener `check-hygiene.py = 0`.

## 7. Evidencia visual (`impeccable`, procedimiento manual)

- **Engine:** `engine-probe` → «engine 0.1.5 no disponible. Configura IMPECCABLE_BIN o instala el binario versionado con autorizacion explicita» (`IMP20-T02-impeccable-probe.txt`). Se aplicó el procedimiento manual (`audit` + `polish` + `harden`) sobre la dirección aprobada (Dirección A · Mesa de trabajo Navy, tokens semánticos, cero gradientes).
- **Entorno:** Vite real (`pnpm --dir frontend dev --port 5199 --strictPort`) + respuestas `/api/v1/**` sintéticas interceptadas en Chromium headless con Playwright; sin backend real ni datos reales. El servidor propio se detuvo al terminar (puerto 5199 libre).
- **Capturas principales (6)** — Configuración → Sistema con respaldos y tarjeta de inspección: `IMP20-T02-settings-{light,dark}-{1366x768,1440x900,360x800}.png`.
- **Diálogos (12):** `IMP20-T02-delete-dialog-{light,dark}-{1366x768,1440x900,360x800}.png` y `IMP20-T02-update-confirm-{light,dark}-{1366x768,1440x900,360x800}.png`; ambos con `role="dialog"`, `aria-modal="true"` y foco dentro del diálogo.
- **Extras (4):** `IMP20-T02-settings-en-1440x900-light.png`, `IMP20-T02-update-applied-1440x900-dark.png`, `IMP20-T02-update-restarting-light-1440x900.png`, `IMP20-T02-update-restarting-dark-360x800.png`.
- **Mediciones (`IMP20-T02-measurements.json`):**

| Tema / viewport | Overflow horizontal | Contraste «Eliminar» | Borde | Tarjeta |
|---|---|---|---|---|
| Claro 1366×768 | 0 px | 4.83:1 | 4.83:1 | Sí |
| Claro 1440×900 | 0 px | 4.83:1 | 4.83:1 | Sí |
| Claro 360×800 | 0 px | 4.83:1 | 4.83:1 | Sí |
| Oscuro 1366×768 | 0 px | 6.18:1 | 6.18:1 | Sí |
| Oscuro 1440×900 | 0 px | 6.18:1 | 6.18:1 | Sí |
| Oscuro 360×800 | 0 px | 6.18:1 | 6.18:1 | Sí |

- `applied` observado: `Actualización aplicada. Nueva versión: v1.1.0.`; `restarting` observado en Claro 1440 y Oscuro 360: `Aplicando actualización y reiniciando DocLenz…` con overflow horizontal 0.
- **Consola/página:** 0 `pageerror` y 0 `console.error` en todos los flujos normales/diálogos/EN/applied. En las capturas de `restarting` el mock de `/api/v1/health` responde 503 de forma deliberada para mantener el estado visible (no es un fallo de consola).
- **Limitaciones:** la captura usa respuestas sintéticas interceptadas, no el backend real en ejecución (Developer en paralelo); la integración real corresponde a `IMP20-T03`. En 360 se usó 360×800 (mismo criterio que la evidencia de `IMP19-T02`).

## 8. Handoff a `IMP20-T03`

- `testids` nuevos: `settings-delete-backup`, `settings-delete-backup-dialog`, `delete-backup-success`, `settings-update-section`, `settings-update-file`, `update-select-file`, `update-current-version`, `update-inspecting`, `update-inspect-card`, `update-same-version-warning`, `update-downgrade-warning`, `update-apply`, `settings-update-confirm-dialog`, `update-confirm-apply`, `update-applied`, `update-restarting`, `update-unsupported`, `update-status-loading`, `update-status-error`, `update-inspect-error`, `update-apply-error`.
- `tests/e2e/battery.py` (fuera de mi ámbito) debe añadir escenarios para `CA-01` y `CA-04` y valorar el flujo real de `restarting` con el backend/`apply-update.ps1`; no se tocó `tests/e2e/`.
- Para `check-hygiene.py = 0` global, Architect/Developer deben normalizar los 4 findings heredados listados en §6.
- El Developer regeneró `frontend/src/shared/api/schema.ts` en paralelo; no fue tocado por Designer. Los tipos de actualización viven en `v1-planned-types.ts` y `typecheck`/`test` pasan con el estado actual.

## 9. Riesgos y residuales

| ID | Severidad | Descripción | Estado |
|---|---|---|---|
| `R01` | MEDIA (handoff) | La verificación en vivo de `DELETE` y del actualizador contra el backend real (incluido reinicio gestionado) queda para `IMP20-T03`. | Diferido a Tester/Auditor |
| `R02` | MEDIA (repo) | `check-hygiene.py` reporta 4 findings en `P-05-IMP20...md`, `IMP20-T01-task.md`, `IMP20-T02-task.md` e `IMP20-T01-red.txt`, fuera del ámbito Designer; mis archivos tienen 0. | Requiere normalización por Architect/Developer |
| `R03` | BAJA | Evidencia visual tomada con API sintética interceptada sobre Vite, no contra Uvicorn real. | Mitigado en `IMP20-T03` con E2E real |
| `R04` | INFO | En 360 px se evidencia 360×800 (viewport móvil estándar usado en IMP19); no hay overflow horizontal en ninguno de los 6 casos. | Sin acción |
| `R05` | INFO | `updateErrorKey` mapea además 413 → `tooLarge` y 422 sin código → `invalid`; cualquier error de red/desconocido cae al genérico traducido sin exponer detalles. | Sin acción |

## Loop 2 — Remediación Auditor `L05` (2026-12-14, HEAD `152fe5f`)

### Hallazgo corregido
`L05` (LOW): tras `apply` en modo `restarting`, un `200` de `/api/v1/health` a los 2 s (posiblemente del proceso anterior aún vivo) detenía el polling y mostraba `applied` con `target_version` sin verificar que el `current_version` reconsultado fuera la versión objetivo.

### Cambio aplicado
- `frontend/src/features/settings/components/SystemTab.tsx`:
  - `refetchStatusAndSync()` ahora devuelve `Promise<string | null>` con la `current_version` reconsultada (o `null` si no hay dato/falla).
  - En el efecto de polling, tras `health === 200` se refresca `update/status` y **solo** se ejecuta `setRestarting(false)` + `setAppliedVersion(restartTargetVersion)` si `confirmedVersion !== null` y `formatVersion(confirmedVersion) === formatVersion(restartTargetVersion)`.
  - Si el status sigue devolviendo la versión anterior u otro valor, **no** se muestra `update-applied` ni se apaga `update-restarting`: se programa el siguiente tick hasta el máximo de 45 intentos (≈ 90 s) y, al agotarse, se mantiene el `restartTimeout` traducido en `role="alert"`.
  - La limpieza del temporizador/bandera `cancelled` al desmontar o cambiar de estado se conserva.
- `docs/architecture/04-api-and-component-contract.md` (§22): precisa que un `200` de health no basta y que `applied` requiere `current_version == restartTargetVersion`; añade `imp20-t02-loop2` a las pruebas.

### TDD RED → GREEN
- **RED real:** `tests/frontend/imp20-t02-loop2.test.tsx` (3 pruebas) falló **3/3** antes del fix (`IMP20-T02-loop2-red.txt`): el primer tick con health 200 y status viejo hacía desaparecer `update-restarting` y mostraba `applied`.
- **GREEN focalizado:** `IMP20-T02-loop2-green.txt` — 1 archivo / **3 pruebas passed**; junto con `imp20-t02-update-ui` (que mantiene su mock de status con `1.1.0` tras reinicio) fueron **19/19 passed**.
- Pruebas nuevas: (1) health 200 con status viejo → sigue `restarting`, sin `update-applied`; siguiente tick con status `1.1.0` → recién muestra `applied` y versión nueva; (2) status que nunca coincide → 45 intentos, `restartTimeout`, sin `update-applied`; (3) desmontaje tras health 200 con status viejo → no hay más polling ni refetch.
- Sin debilitar aserciones existentes.

### Verificación Loop 2
| Comando | Resultado | Evidencia |
|---|---|---|
| `pnpm --dir frontend typecheck` | 0 errores | verificado en sesión |
| `pnpm --dir frontend lint` | 0 errores | verificado en sesión |
| `pnpm --dir frontend build` | OK (solo warning preexistente de chunk > 500 kB) | verificado en sesión |
| `pnpm --dir frontend test` | **91 archivos / 745 pruebas passed** (709 base + 33 loop 1 + 3 loop 2) | `IMP20-T02-loop2-suite.txt` |
| `python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** | `IMP20-T02-loop2-hygiene.txt` |

Sin cambios de CSS/UX en Loop 2; las capturas y mediciones de §7 siguen vigentes. No hubo commit ni push; `temporary/` permanece intacto.

### Riesgo residual Loop 2
| ID | Severidad | Descripción | Estado |
|---|---|---|---|
| `R06` | INFO | Si el proceso viejo responde health 200 y el worker de actualización nunca cambia `current_version`, la UI permanece en `restarting` hasta el timeout de ~90 s y muestra `restartTimeout` (comportamiento seguro y explícito). | Aceptado como diseño; sin acción |
