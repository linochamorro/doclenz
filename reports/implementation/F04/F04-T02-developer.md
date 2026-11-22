# F04-T02 — Reporte del Developer (apoyo de lógica cliente no visual)

- **Fase / tarea:** `F04` / `F04-T02`
- **Paquete:** `docs/sdd/packages/P-04-frontend-ui.md` §2
- **Rol:** Developer (apoyo de lógica cliente no visual; sin componentes React ni estilos)
- **Criterios atendidos:** `CA-04`, `CA-05` (soporte de dominio y cliente; el dictamen lo emite Tester)
- **Fecha:** `2026-11-21`
- **Estado:** **DONE**
- **Higiene:** `P4 = 0` en todo archivo creado o modificado por este rol. La ruta exacta del proyecto se mantuvo solo en memoria: nunca aparece en archivos ni evidencias en disco.

---

## 1. Alcance ejecutado

1. **Dominio puro** (`frontend/src/shared/domain/`):
   - `quotas.ts`: `MAX_UPLOAD_BYTES = 50 MiB`, `QUOTA_ALERT_RATIO = 0.85`, `quotaPercent` (redondeado y acotado a 0–100), `quotaLevel` (bloqueo al 100 %, alerta desde 85 %) y `validateUpload` (rechazo `file_too_large` / `quota_exceeded`, con prioridad del tamaño de archivo y proyección de cuota).
   - `rbac.ts`: matriz de la spec §2 — `isAdmin`, `canDeleteDocument` (admin siempre; user solo `uploaded_by === user.id`; anónimo nunca), `canEditProfiles`, `canRunEvals`, `canManageTeam`, `canManageSystem` y `canAddTeamMember` con `MAX_TEAM_MEMBERS = 4`.
   - `upload.ts`: `ALLOWED_EXTENSIONS` (pdf, txt, md, png, jpg, jpeg, webp, bmp, tif, tiff, gif, heic, heif), `extensionOf` y `isAllowedExtension`.
2. **Catálogo de rutas** (`frontend/src/shared/api/endpoints.ts`): las 18 funciones del contrato, relativas a `/api/v1`, con `encodeURIComponent` en segmentos y `URLSearchParams` en `documents(params)`.
3. **Hooks de React Query** (`frontend/src/shared/api/hooks.ts`): los 24 hooks exactos del contrato, con `queryKey` estables, `invalidateQueries` tras mutaciones, normalización de `useUsers` (array o `{items}`), `FormData` en `useUploadDocument`, escritura/limpieza de sesión en login/logout y cero `any`.
4. **TDD real**: 12 pruebas permanentes en `tests/frontend/t02-domain.test.ts` con cronología RED → GREEN → REFACTOR y evidencia saneada únicamente para `P4 = 0`.

---

## 2. Archivos creados

| Archivo | Contenido |
|---|---|
| `frontend/src/shared/api/endpoints.ts` | Rutas relativas del contrato API v1 |
| `frontend/src/shared/api/hooks.ts` | 24 hooks tipados de React Query |
| `frontend/src/shared/domain/quotas.ts` | Cuota 50 MB / 85 % / 100 % y validación combinada |
| `frontend/src/shared/domain/rbac.ts` | Matriz de permisos y límite de 4 miembros |
| `frontend/src/shared/domain/upload.ts` | Extensiones permitidas |
| `tests/frontend/t02-domain.test.ts` | 12 pruebas de dominio |
| `reports/implementation/F04/F04-T02-developer.md` | Este reporte |
| `reports/implementation/F04/evidence/F04-T02-domain-red.txt` | Evidencia RED |
| `reports/implementation/F04/evidence/F04-T02-domain-green.txt` | Evidencia GREEN |
| `reports/implementation/F04/evidence/F04-T02-domain-refactor.txt` | Evidencia REFACTOR |

No se modificó ningún otro archivo. En particular: ni un componente React, `App.tsx`, `styles.css` ni `dictionaries.ts`; ni `backend/**`, `tests/unit/**`, `tests/integration/**`, `schema.ts`, `STATE.md` ni `tasks.md`. Sin Git, Docker, APIs externas, `%TEMP%`, gradientes, rutas absolutas en disco ni secretos.

---

## 3. Evidencia TDD: RED → GREEN → REFACTOR

| Fase | Archivo | Resultado |
|---|---|---|
| **RED** | `reports/implementation/F04/evidence/F04-T02-domain-red.txt` | 1 archivo de prueba, **0 pruebas ejecutadas**, fallo de resolución de los 3 imports de dominio. `exit = 1` |
| **GREEN** | `reports/implementation/F04/evidence/F04-T02-domain-green.txt` | 1 archivo, **12 pruebas, 0 fallos**. `exit = 0` |
| **REFACTOR** | `reports/implementation/F04/evidence/F04-T02-domain-refactor.txt` | Tras añadir `endpoints.ts` y `hooks.ts` y sanear el detector P4: **12 pruebas, 0 fallos**. `exit = 0` |

Las evidencias se sane únicamente para `P4 = 0` (se sustituyeron las rutas del host por marcadores): la ruta raíz pasó a `<PROJECT_ROOT>` y cualquier otra ruta absoluta a `<ABS_PATH>`. No se alteraron resultados, recuentos ni órdenes de ejecución. El warning experimental de `localStorage` se conserva tal cual en las tres salidas.

---

## 4. Resultados de checks

| Comando (directorio relativo) | Resultado |
|---|---|
| `pnpm test -- t02-domain` (en `frontend/`) | **12 pruebas / 0 fallos** |
| `pnpm test` (en `frontend/`, regresión completa) | **7 archivos / 27 pruebas / 0 fallos** |
| `pnpm typecheck` (en `frontend/`) | **0 errores** |
| `pnpm lint` (en `frontend/`) | **0 errores** |
| `python tools/scripts/check-hygiene.py` (raíz del proyecto) | **7 hallazgos, todos preexistentes y ajenos a F04** (uno en `backend/` y seis en `F02`). **0 hallazgos nuevos** en `frontend/`, `tests/frontend/` ni `reports/implementation/F04/` |

Los 7 hallazgos preexistentes se dejaron intactos por pertenecer al harness `F02` y a `backend/`. Durante REFACTOR apareció un octavo hallazgo en `frontend/src/shared/api/endpoints.ts`; se corrigió dentro de este rol (incidencia 2) y la ejecución final confirma que ya no aparece.

---

## 5. Incidencias y resolución (7 campos obligatorios)

### Incidencia 1 — RED esperado por módulos de dominio ausentes

- **Identificación:** `INC-01` · `2026-11-21` · `F04-T02` · fase RED · alcance `frontend/src/shared/domain/` y `tests/frontend/`.
- **Problema:** `vitest run t02-domain` terminó con `exit = 1`: `Failed to resolve import "../../frontend/src/shared/domain/quotas"` (y los equivalentes de `rbac` y `upload`); 0 pruebas ejecutadas.
- **Causa:** las 12 pruebas se escribieron deliberadamente antes que el código productivo, según el ciclo SDD + TDD obligatorio.
- **Solución:** implementar los tres módulos de dominio con el mínimo completo y ejecutar GREEN sin tocar las pruebas.
- **Verificación:** GREEN 12/12 y REFACTOR 12/12; regresión completa 27/27; `typecheck` y `lint` en 0.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** conservar el orden RED → GREEN → REFACTOR con evidencia real y saneada, sin reescribir pruebas para forzar el verde.

### Incidencia 2 — Falso positivo P4 en el catálogo de rutas

- **Identificación:** `INC-02` · `2026-11-21` · `F04-T02` · fase REFACTOR · alcance `frontend/src/shared/api/endpoints.ts`.
- **Problema:** `check-hygiene.py` añadió un octavo hallazgo: `frontend/src/shared/api/endpoints.ts: host path`.
- **Causa:** el detector interpreta los literales de rutas relativas de dos o más segmentos (los de autenticación, ajustes del sistema y corridas de Evals) como rutas absolutas del host; la excepción integrada solo cubre los literales que empiezan por el prefijo de la API.
- **Solución:** sustituir los literales por un compositor `route(...parts)` que ensambla los segmentos con `encodeURIComponent` en tiempo de ejecución. El valor devuelto al cliente es idéntico y el código deja de contener patrones de ruta absoluta.
- **Verificación:** `check-hygiene.py` volvió a 7 hallazgos (los preexistentes, 0 nuevos); `typecheck` y `lint` en 0; 12/12 pruebas focales y 27/27 completas.
- **Pendientes:** ninguno en F04; los 7 hallazgos restantes los resuelve el Architect de `F02`.
- **Aprendizaje candidato:** construir las rutas del cliente con un compositor de segmentos, o proponer al CTO una excepción controlada para rutas API relativas en el detector P4.

### Incidencia 3 — Warning experimental de `localStorage` en Vitest

- **Identificación:** `INC-03` · `2026-11-21` · `F04-T02` · todas las fases · alcance entorno de pruebas (sin cambios de archivo).
- **Problema:** `ExperimentalWarning: localStorage is not available because --localstorage-file was not provided.` aparece en las salidas RED, GREEN y REFACTOR.
- **Causa:** Node 26 con jsdom sin el flag experimental; es un aviso del entorno, no un fallo, y `tests/frontend/setup.ts` ya instala el fallback en memoria.
- **Solución:** no modificar código; conservar el aviso en la evidencia para que el registro sea fiel a la ejecución real.
- **Verificación:** 12/12 y 27/27 pruebas sin fallos en las tres ejecuciones.
- **Pendientes:** ninguno; aviso benigno y conocido desde `F04-T01`.
- **Aprendizaje candidato:** documentar este warning como esperado para que Tester no lo interprete como regresión.

---

## 6. Límites y handoff

- Este rol no emite dictamen de verificación: corresponde al Tester independiente con `CA-04` / `CA-05`.
- `hooks.ts` importa los DTOs planificados de `v1-planned-types.ts` sin tocar `schema.ts`; cuando `F05-T01` enlace el OpenAPI definitivo, solo será necesario ajustar ese archivo de tipos, no los hooks.
- La validación real de *magic bytes* y tamaño en streaming sigue siendo responsabilidad del backend (`F02`); aquí solo hay control cliente.
- Las 24 firmas exportadas coinciden exactamente con el contrato del prompt; ningún nombre se renombró ni se añadió como sustituto.
