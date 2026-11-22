# F04-T02 — Dictamen del Tester independiente

- **Fase / tarea:** `F04` / `F04-T02` · **Rol:** Tester independiente · **Fecha:** `2026-11-21`
- **Paquete:** `docs/sdd/packages/P-04-frontend-ui.md` §6 (`CA-04`, `CA-05`) · **P4 = 0**
- **Dictamen:** **`PASSED`** (dictamen único; no se emite `NEEDS_CONTEXT` ni escalado)

---

## 1. Entrada leída

`AGENTS.md`, `.agents/roles/tester.md`, `docs/sdd/packages/P-04-frontend-ui.md`,
`STATE.md`, `reports/implementation/F04/F04-T02-task.md`,
`reports/implementation/F04/F04-T02-developer.md`,
`reports/implementation/F04/F04-T02-designer.md`,
`reports/implementation/F04/F04-T01-architect.md` y las seis evidencias
`F04-T02-{domain,ui}-{red,green,refactor}.txt`.

Verificación directa del código entregado: `frontend/src/App.tsx`,
`features/auth/{AuthProvider,LoginView,RequireAuth}.tsx`,
`features/team/TeamView.tsx`, `features/library/{LibraryView.tsx,components/QuotaBar.tsx,components/DropZone.tsx}`,
`features/viewer/DocumentView.tsx`, `features/shell/{nav-items.ts,Views.tsx}`,
`shared/domain/{rbac,quotas,upload}.ts`, `shared/api/{client,endpoints,hooks}.ts`,
`shared/i18n/dictionaries.ts` y las cinco suites `tests/frontend/t02-*.test.ts(x)`.

---

## 2. Reejecución independiente (no delegada en los implementadores)

| Comando (directorio relativo) | Resultado observado |
|---|---|
| `pnpm typecheck` (`frontend/`) | **`0 errores`** |
| `pnpm lint` (`frontend/`) | **`0 errores`** |
| `pnpm test` (`frontend/`) | **11 archivos / 37 pruebas / 0 fallos** (`exit 0`) |
| `pnpm build` (`frontend/`) | **OK**, 2220 módulos, CSS 12.63 kB, JS 341.56 kB (`exit 0`) |
| `pnpm audit` (`frontend/`) | **No known vulnerabilities found** |
| `python tools/scripts/check-hygiene.py` (raíz) | **7 hallazgos, todos preexistentes** (`backend/` + `F02`); **0 nuevos en el alcance F04** |
| `git diff --exit-code -- frontend/src/shared/api/schema.ts` (raíz) | **sin salida, `exit 0`** — contrato congelado intacto |

Salida íntegra y normalizada (`P4 = 0`) en
`reports/implementation/F04/evidence/F04-T02-tester-reejecucion.txt`.
El aviso `ExperimentalWarning: localStorage` de Node/jsdom aparece en la corrida,
es benigno y ya estaba registrado en `F04-T01`/`F04-T02` (`INC-03`/`INC-05`); no se
contabiliza como fallo ni como regresión.

---

## 3. Verificación por criterio

### CA-04 — Login, equipo, biblioteca/subida (≥ 8 pruebas, 0 fallos)

**Pruebas:** `t02-auth` (2) + `t02-team` (2) + `t02-library` (3) +
`t02-domain` bloque cuota/validación/extensiones (7) = **14 pruebas ≥ 8, 0 fallos**.

- **Login:** error 401 i18n y envío de `{username, password}` verificados en
  `t02-auth`; estado de carga deshabilita el botón y lo rehabilita al resolver.
  Por inspección directa: validación de campos vacíos (`auth.error.required`) y
  `onSuccess()` tras acceso correcto en `LoginView.tsx`; sesión persistida por los
  hooks congelados (`useLogin`/`useLogout`). Cubre normal / carga / error / validación.
- **Equipo:** contador «N de 4» y botón «Añadir usuario» deshabilitado al llegar a 4
  (`t02-team` + `canAddTeamMember` en dominio, `MAX_TEAM_MEMBERS = 4`); controles de
  gestión solo para administrador (`user` ve texto plano y aviso i18n); bloqueo del
  único admin por inspección directa (`soloAdmin = role === "admin" && adminCount === 1`
  deshabilita el selector de rol y «Eliminar», con título `team.soloAdmin`).
- **Biblioteca/subida:** rechazo cliente de > 50 MB sin invocar la mutación
  (`MAX_UPLOAD_BYTES = 50 MiB`, `file_too_large`); extensiones permitidas con
  prioridad de tamaño (`t02-domain`); estados vacío / carga / error (`t02-library`);
  barra de cuota con marca y mensaje al 85 % y bloqueo al 100 %
  (`aria-valuenow = 85`, `data-level = blocked`).

### CA-05 — Visor, edición y RBAC visual (≥ 6 pruebas, 0 fallos)

**Pruebas:** `t02-viewer` (3) + `t02-domain` bloque RBAC (5, tres de ellos sobre
`canDeleteDocument`) = **8 pruebas ≥ 6, 0 fallos**.

- **Visor:** páginas/fragmentos como texto React (sin HTML crudo), edición de todos
  los campos con guardado del valor modificado conservando los demás, historial
  opcional y descarga al endpoint congelado (`endpoints.documentDownload(id)` sobre
  `API_BASE`). Verificado en `t02-viewer` e inspección de `DocumentView.tsx`.
- **RBAC visual:** `DocumentView` calcula `canDelete = canDeleteDocument(user, detail)`
  importado de `frontend/src/shared/domain/rbac.ts`. La matriz verifyca: `admin`
  siempre `true`; `user` solo si `uploaded_by === user.id`; anónimo siempre `false`.
  `t02-viewer` comprueba los tres escenarios en UI y `t02-domain` en dominio.
- **Diálogo accesible:** `role="alertdialog"`, `aria-modal="true"`,
  `aria-labelledby`/`aria-describedby`, foco asignado por `ref` al abrir y cierre con
  `Escape` (`onKeyDown`); verificado en `t02-viewer`.

No se detectaron aserciones de ausencia usadas como `PASSED`: las comprobaciones
negativas (`queryByRole(...).not.toBeInTheDocument()`) son la forma correcta de
verificar la regla RBAC («`user` no ve Eliminar en documentos ajenos») y la sustitución
de controles por texto plano en modo solo lectura.

---

## 4. Verificaciones transversales

- **`schema.ts` congelado:** `git diff --exit-code -- frontend/src/shared/api/schema.ts`
  → `exit 0`, sin salida. Sin cambios laterales en contratos F01.
- **Cero gradientes / XSS:** búsqueda de `linear-gradient|radial-gradient|
  dangerouslySetInnerHTML` en `frontend/src` → **0 coincidencias**; además,
  `tests/frontend/no-gradients.test.ts` sigue en verde dentro de las 37 pruebas.
- **Paridad ES/EN:** `en: Record<TranslationKey, string>` en
  `frontend/src/shared/i18n/dictionaries.ts`; con `tsc --noEmit` en 0, cualquier clave
  faltante o sobrante sería error de compilación. **Paridad garantizada.**
- **Higiene (`P4 = 0`):** los 7 hallazgos son exactamente los preexistentes
  (`backend/app/adapters/storage/local_quota.py` y seis en `reports/**/F02/**`).
  **Cero hallazgos nuevos** en `frontend/`, `tests/frontend/`,
  `docs/architecture/05-ui-design-direction.md` ni `reports/implementation/F04/`,
  incluidos este reporte y su evidencia. No se invoca `G-9` ni se declara
  `RIESGO ACEPTADO`.
- **Valoración de la decisión de enrutamiento (no corregida):** revisión de `App.tsx`,
  `RequireAuth.tsx`, `AuthProvider.tsx`, `nav-items.ts` y `Views.tsx`. La ruta `/` renderiza
  `PlaceholderView` con copy i18n estático y sin ninguna llamada API ni dato de usuario;
  `/login` es pública. El resto de superficies —`/documents/:id` y todas las entradas de
  `NAV_ITEMS` distintas de `/` (`/library`, `/search`, `/profiles`, `/evals`, `/settings`,
  `/team`)— están envueltas en `RequireAuth`, que redirige a `/login` cuando no hay token
  (`isAuthenticated = hasToken`). `MeResolver` solo monta `useMe()` con token y la guardia
  muestra carga mientras se resuelve, sin redirección prematura. **Conclusión: ninguna
  vista con datos (documentos, biblioteca, equipo, perfiles, evals, configuración) es
  accesible sin sesión.** La decisión es coherente con la navegación anónima del shell
  verificada en `F04-T01`; se registra como observación no bloqueante y no se modifica,
  conforme a la instrucción de evaluar sin corregir.

---

## 5. Cronología TDD RED → GREEN → REFACTOR

| Bloque | RED | GREEN | REFACTOR |
|---|---|---|---|
| Dominio | `18:31:52` — fallo de resolución de los 3 imports, 0 pruebas, `exit 1` | `18:32:12` — 12/12, `exit 0` | `18:33:54` — 12/12, `exit 0` (tras `endpoints.ts`/`hooks.ts` y saneado P4) |
| UI | 4 suites nuevas no cargan (módulos ausentes); 7 previas en verde, 27 pruebas | 11 archivos / 37 pruebas | 11 archivos / 37 pruebas + `tsc`/`eslint`/`build`/hygiene |

La secuencia es real y cronológica: el RED falla por módulos inexistentes, el GREEN los
introduce sin reescribir las pruebas y el REFACTOR conserva el comportamiento y añade los
checks de calidad. Coincide con los reportes de Developer y Designer y con el cierre de
`F04-T01`. No hay salto directo a verde ni evidencia reconstruida a posteriori.

---

## 6. Teardown

Tras la reejecución: **0 procesos/puertos propios** activos (sin listeners en
5173/8000/3000/4173/5174); el único proceso `node` observado pertenece al otro harness en
paralelo (`F02`, app-server de Codex), ajeno a esta verificación. **0 archivos escritos en
%TEMP%** por este rol. El directorio `dist/` generado por `pnpm build` está ignorado por
Git y no aparece como cambio versionable. No se ejecutaron `git add`/`commit`/`push`,
Docker, APIs externas ni servicios reales.

---

## 7. Hallazgos (7 campos obligatorios, append-only)

**Sin hallazgos.** No se registran incidencias `NO-PASSED`, regresiones ni defectos
nuevos en `F04-T02`; por tanto no procede abrir entradas con los siete campos
obligatorios (identificación, problema, causa, solución, verificación, pendientes y
aprendizaje). Los 7 hallazgos de higiene listados en §4 son preexistentes y ajenos al
álcance, y no se contabilizan como hallazgos de esta tarea.

---

## Dictamen final

**`PASSED`** para `CA-04` y `CA-05`. `CA-04`: 14 pruebas ≥ 8, 0 fallos. `CA-05`:
8 pruebas ≥ 6, 0 fallos. Suite completa: 11 archivos / 37 pruebas / 0 fallos.
`pnpm typecheck`, `pnpm lint`, `pnpm test`, `pnpm build` y `pnpm audit` en 0;
`schema.ts` intacto; cero gradientes y cero `dangerouslySetInnerHTML`; paridad ES/EN
garantizada por tipos; higiene sin hallazgos nuevos en el alcance F04; cronología
RED → GREEN → REFACTOR real; teardown limpio. Sin aserciones de ausencia como `PASSED`,
sin `RIESGO ACEPTADO` y sin revisión de Auditor pendiente para esta tarea (riesgo 2).

**Reporte:** `reports/implementation/F04/F04-T02-tester.md`
**Evidencia:** `reports/implementation/F04/evidence/F04-T02-tester-reejecucion.txt`

---

## 8. Addendum (append-only) — revalidación de higiene posterior

Tras emitir el dictamen se repitió `python tools/scripts/check-hygiene.py`: el número de
hallazgos pasó de 7 a 2 (`reports/audits/F02/F02-T01-auditor.md` y
`reports/implementation/F02/F02-T01-task.md`) por trabajo concurrente del harness `F02`
en paralelo. Ninguno de los dos pertenece al alcance `F04`. Se reafirma: **0 hallazgos
nuevos** en `frontend/`, `tests/frontend/`, `docs/architecture/05-ui-design-direction.md`
ni `reports/implementation/F04/`, incluidos este reporte y su evidencia (verificación
adicional de búsqueda de patrones de ruta absoluta en ambos archivos → 0 coincidencias).
El dictamen `PASSED` no se ve afectado.
