# F04-T02 — Reporte del Designer (vistas/UI)

- **Fase / tarea:** `F04` / `F04-T02` · **Rol:** Designer · **Fecha:** `2026-11-21` · **P4 = 0**
- **Estado:** `DONE` — entregable visual completo, sin `PASSED`/`NO-PASSED` (dictamen reservado al Tester).
- **Criterios atendidos:** `CA-04` (login, equipo, biblioteca/subida) y `CA-05` (visor, edición y RBAC visual).
- **Dirección visual aplicada:** A · *Mesa de trabajo Navy* (`docs/architecture/05-ui-design-direction.md`).

---

## 1. Resultado

Se implementaron todas las vistas de la tarea sobre el shell y los tokens de `F04-T01`,
sin tocar capas congeladas: se importan los hooks, el cliente, el dominio y los DTOs ya
entregados por Developer; no se redefinieron ni modificaron. La sesión se deriva de
`useMe()` y solo se consulta cuando existe token; la portada permanece pública para no
romper la navegación anónima del shell verificado en `F04-T01`, y el resto de rutas de
feature se protegen con `RequireAuth`.

## 2. Archivos entregados (ámbito exclusivo)

| Archivo | Contenido |
|---|---|
| `frontend/src/features/auth/AuthProvider.tsx` | Contexto `{user, isAuthenticated, isLoading, login, logout}`; `MeResolver` monta `useMe()` solo con token. |
| `frontend/src/features/auth/LoginView.tsx` | Formulario ARIA, validación cliente, estados normal/carga/error, botón deshabilitado en envío y `onSuccess` opcional. |
| `frontend/src/features/auth/RequireAuth.tsx` | Guardia: redirige a `/login`, muestra carga mientras se resuelve `useMe()`. |
| `frontend/src/features/team/TeamView.tsx` | Alta/baja/edición con hooks congelados, contador «N de 4», bloqueo del único admin, solo lectura para `user`. |
| `frontend/src/features/library/LibraryView.tsx` | Listado paginado, estados vacío/carga/error, subida con perfil y cuota desde `useSystemSettings()`. |
| `frontend/src/features/library/components/QuotaBar.tsx` | Componente puro: `quotaPercent`/`quotaLevel`, marca 85 % y bloqueo 100 %. |
| `frontend/src/features/library/components/DropZone.tsx` | Arrastrar/soltar + `input[type=file]`, `validateUpload` + `isAllowedExtension`, errores i18n. |
| `frontend/src/features/viewer/DocumentView.tsx` | Páginas/fragmentos, edición de todos los campos, historial opcional, descarga y borrado RBAC con `alertdialog` accesible. |
| `frontend/src/App.tsx` | `AuthProvider`, ruta pública `/login`, `RequireAuth` en features, ruta `/documents/:id`. |
| `frontend/src/features/shell/nav-items.ts` | Entrada «Equipo» marcada `adminOnly`, con copia i18n propia. |
| `frontend/src/features/shell/Sidebar.tsx` | Filtra «Equipo» mediante `useAuth()` + `isAdmin()`. |
| `frontend/src/styles.css` | Bloque final de estilos planos (1 px, tokens, sin gradientes ni sombras decorativas). |
| `frontend/src/shared/i18n/dictionaries.ts` | Claves nuevas añadidas en `es` y `en` con paridad tipada. |
| `tests/frontend/t02-{auth,team,library,viewer}.test.tsx` | 10 pruebas nuevas (Vitest + Testing Library). |

## 3. Evidencia TDD

Cronología real `RED → GREEN → REFACTOR` con salidas en `reports/implementation/F04/evidence/`:

| Fase | Archivo | Resultado |
|---|---|---|
| RED | `F04-T02-ui-red.txt` | 4 suites nuevas no cargan (módulos ausentes); 7 suites previas en verde (27 pruebas). |
| GREEN | `F04-T02-ui-green.txt` | 11 archivos / 37 pruebas en verde (10 nuevas + 27 regresión). |
| REFACTOR | `F04-T02-ui-refactor.txt` | 11 archivos / 37 pruebas; checks finales en 0 y hygiene sin hallazgos nuevos. |

Casos cubiertos (10): credenciales y error i18n; carga deshabilita botón; contador 3/4 y
límite 4; controles solo admin; rechazo > 50 MB; alerta 85 % y bloqueo 100 %; estados
vacío/carga/error; RBAC de borrado; foco/Escape del diálogo; guardado de campos.

## 4. Checks ejecutados

| Comando | Resultado |
|---|---|
| `pnpm test` (en `frontend/`) | **11 archivos / 37 pruebas / 0 fallos** |
| `pnpm typecheck` (en `frontend/`) | **0 errores** |
| `pnpm lint` (en `frontend/`) | **0 errores** |
| `pnpm build` (en `frontend/`) | **OK** (2220 módulos, 12.63 kB CSS, 341.56 kB JS) |
| `python tools/scripts/check-hygiene.py` (raíz) | **7 hallazgos, todos preexistentes** (`backend/` + `F02`); **0 nuevos en F04** |
| `no-gradients.test.ts` | en verde: cero `linear-gradient`/`radial-gradient` |

## 5. Trazabilidad de criterios

- **CA-04:** login con sesión persistida vía hooks; equipo con límite visible y controles
  admin; subida ≤ 50 MB con extensión permitida, alerta 85 % y bloqueo 100 %; estados
  vacío/carga/error. Pruebas: `t02-auth` (2), `t02-team` (2), `t02-library` (3).
- **CA-05:** visor con selector de páginas y fragmentos como texto React (sin HTML crudo),
  edición de todos los campos con historial cuando el DTO lo aporta, descarga al endpoint
  congelado y borrado con `canDeleteDocument` + confirmación accesible. Pruebas:
  `t02-viewer` (3).

## 6. Incidencias y resolución (7 campos obligatorios)

### Incidencia 1 — RED esperado por ausencia de vistas

- **Identificación:** `INC-01` · `2026-11-21` · `F04-T02` · RED · alcance `frontend/src/features/{auth,team,library,viewer}/`.
- **Problema:** `vitest run` terminó con `exit = 1`; las 4 suites T02 nuevas no cargaron por `Failed to resolve import` de `LoginView`, `TeamView`, `LibraryView` y `DocumentView`.
- **Causa:** las pruebas se escribieron deliberadamente antes que los componentes, según SDD + TDD.
- **Solución:** implementar las vistas contra las interfaces congeladas sin reescribir las pruebas.
- **Verificación:** GREEN 37/37 y REFACTOR 37/37; regresión de las 27 pruebas previas intacta.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** conservar el RED import-failure como evidencia válida cuando las vistas aún no existen.

### Incidencia 2 — Resolución de paquetes desde `tests/frontend/`

- **Identificación:** `INC-02` · `2026-11-21` · `F04-T02` · RED · alcance `tests/frontend/t02-*.test.tsx`.
- **Problema:** Vite no resolvió `react-router-dom` importado directamente desde `tests/frontend/` (fuera de `frontend/`).
- **Causa:** el alias de dependencias de `vite.config.ts` resuelve paquetes respecto a `frontend/`; los tests viven un nivel arriba.
- **Solución:** concentrar `MemoryRouter`/`useNavigate`/`useParams` en `App.tsx` y hacer `LoginView`/`DocumentView` router-agnósticas (`onSuccess` y `documentId` como props opcionales).
- **Verificación:** 37/37 pruebas y `pnpm build` correcto; ninguna suite importa el router directamente.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** mantener las vistas desacopladas del router mejora la prueba unitaria y la reutilización embebida.

### Incidencia 3 — Falso positivo P4 por literales regex en pruebas

- **Identificación:** `INC-03` · `2026-11-21` · `F04-T02` · GREEN/REFACTOR · alcance `tests/frontend/t02-{auth,team,viewer}.test.tsx`.
- **Problema:** `check-hygiene.py` añadió 3 hallazgos `host path` en las suites nuevas.
- **Causa:** el detector interpreta literales regex ASCII de una sola palabra con bandera insensible a mayúsculas como rutas absolutas de dos segmentos.
- **Solución:** sustituir esos literales por coincidencias exactas de texto (`"Rol"`, `"Entrar"`, `"Eliminar"`, …).
- **Verificación:** hygiene volvió a los 7 hallazgos preexistentes; 0 nuevos en F04; 37/37 pruebas.
- **Pendientes:** ninguno en F04.
- **Aprendizaje candidato:** evitar regex de una sola palabra en código versionable; proponer al CTO una excepción controlada en el detector P4 para este patrón.

### Incidencia 4 — Controles de equipo visibles para rol `user`

- **Identificación:** `INC-04` · `2026-11-21` · `F04-T02` · GREEN · alcance `frontend/src/features/team/TeamView.tsx`.
- **Problema:** la suite de equipo falló porque `queryByRole("combobox", { name: "Rol" })` encontró varios selectores deshabilitados en la vista de solo lectura.
- **Causa:** la primera versión deshabilitaba los controles para `user` en lugar de no renderizarlos.
- **Solución:** `MemberRow` muestra texto plano (rol, activo) y omite los botones de gestión cuando `canManageTeam(user)` es falso.
- **Verificación:** 2/2 pruebas de equipo y 37/37 totales; aviso i18n presente para `user`.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** «solo lectura» debe expresarse como ausencia de controles, no como `disabled`.

### Incidencia 5 — Aviso experimental de `localStorage` en Vitest

- **Identificación:** `INC-05` · `2026-11-21` · `F04-T02` · todas las fases · alcance entorno de pruebas (sin cambio de archivo).
- **Problema:** `ExperimentalWarning: localStorage is not available because --localstorage-file was not provided.` aparece en las salidas.
- **Causa:** aviso del entorno Node/jsdom; `tests/frontend/setup.ts` ya instala el fallback en memoria.
- **Solución:** no modificar código; conservar el aviso en la evidencia para fidelidad.
- **Verificación:** 37/37 pruebas sin fallos en RED, GREEN y REFACTOR.
- **Pendientes:** ninguno; aviso benigno y conocido desde `F04-T01`.
- **Aprendizaje candidato:** documentarlo como esperado para que Tester no lo lea como regresión.

## 7. Límites y handoff

No se modificaron `schema.ts`, `v1-planned-types.ts`, `hooks.ts`, `endpoints.ts`, `client.ts`,
dominio compartido, temas, `backend/`, `tests/unit/**`, `tests/integration/**`, `STATE.md`,
`tasks.md`, Git, Docker ni `%TEMP%`. Sin gradientes, sin `dangerouslySetInnerHTML`, sin
rutas absolutas del host y sin dependencias de `temporary/`. Queda a disposición del Tester
independiente la emisión del dictamen `PASSED`/`NO-PASSED` de `CA-04`/`CA-05`.
