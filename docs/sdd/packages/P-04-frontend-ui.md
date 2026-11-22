# P-04 — Fase 4: Frontend React/TS, dirección visual sobria, ES/EN y Claro/Oscuro (Harness 2 — Frontend)

- **Estado:** `LISTO PARA DESPACHO EN PARALELO CON P-02 (AUTORIZADO POR LINO EL 2026-11-21)`
- **Fase del roadmap:** Fase 4 (`F04` en [docs/sdd/tasks.md](../tasks.md))
- **Prioridad:** `P0`
- **Harness asignado:** `OpenCode` (`Harness 2 — Frontend`, en paralelo con `Codex / P-02`)
- **Coordinación:** Architect de `F04` (retorna al CTO) · Roles autorizados: `Designer`, `Developer` (apoyo lógica cliente/API no visual si hace falta), `Tester`, `Auditor` (riesgo 2 en `F04-T04`: XSS en Markdown/citas, manejo de sesión/CSRF y accesibilidad).

---

## 0. Paso previo obligatorio — Verificación de acceso, proactividad y reglas anti-colisión multi-harness

1. **Verificación de agentes y skills (Paso 0):** antes de `F04-T01`, confirmar y registrar en `reports/implementation/F04/F04-T01-task.md` el acceso operativo a `.agents/roles/{architect,designer,developer,tester,auditor}.md`, invocación independiente de subagentes pasando **siempre** la ruta exacta del proyecto en memoria (`projects/portfolio/doclenz` o su ruta absoluta; `P4 = 0` aplica solo a archivos/reportes en disco), y acceso a `.agents/skills/{ui-ux-pro-max,impeccable,browser-qa,security-audit}/`.
2. **Protocolo de Proactividad Obligatoria (`2026-11-21`):** prohibido detenerse o escalar `NEEDS_CONTEXT` al primer `CommandNotFound` u obstáculo operativo. Agotar primero equivalentes ya presentes (`pnpm audit`, `vitest`, `tsc`, `eslint`, `node`) sin ampliar `G-8`, corregir autónomamente errores propios de ruta/prompt y resolver ajustes tácticos de tooling/lint/P4 con el equipo.
3. **Reglas estrictas anti-colisión (paralelismo activo con `Harness 1 / F02`):**
   - **PROHIBIDO tocar:** `backend/**`, `tests/unit/**`, `tests/integration/**`, `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json`, `frontend/src/shared/api/schema.ts` (solo lectura — protegido por guardia SHA-256 de `F01`), `STATE.md`, `docs/sdd/tasks.md` y cualquier operación de escritura en `.git/` (`git add` / `git commit` quedan **pausados** durante el paralelismo para no colisionar con `Harness 1`).
   - **Tipos de cliente durante el paralelismo:** importar los tipos `F01` desde `frontend/src/shared/api/schema.ts` (sin modificarlo) y definir los tipos de las rutas `F02`/`F03` en un archivo propio `frontend/src/shared/api/v1-planned-types.ts` alineado 1:1 al contrato especificado en §2 (en `F05-T01` se enlazará con el `schema.ts` definitivo tras regenerar OpenAPI).

---

## 1. Objetivo y resultado verificable

Construir toda la interfaz web de **DocLenz** en `frontend/` con pruebas permanentes en `tests/frontend/`:
1. **Dirección visual aprobada por Lino (`F04-T01`):** estilo **profesional y sobrio, paleta profesional, CERO gradientes** (`linear-gradient`/`radial-gradient` prohibidos), temas **Claro y Oscuro** (contraste WCAG AA `>= 4.5:1`), internacionalización completa **Español (`es`) / Inglés (`en`)** y shell de navegación responsivo.
2. **Flujos completos con control visual de permisos (`admin` vs `user`):**
   - Login, perfil/preferencias personales (idioma, tema, cambio de contraseña) y gestión de equipo (máx. 4 cuentas, solo `admin`).
   - Biblioteca y subida de documentos (arrastrar/soltar hasta 50 MB, selector de perfil, barra de cuota con alerta 85 % y bloqueo 100 %), visor de documento/páginas/citas y edición completa de todos los campos extraídos; botón eliminar visible solo para `admin` o cuando `uploaded_by === currentUser.id`.
   - Perfiles documentales y reglas (solo `admin` crea/edita/elimina; `user` solo lectura).
   - Búsqueda híbrida (perfil, fecha exacta, rango, frase exacta p. ej. `"Suiza Labs"`, modo híbrido/léxico/semántico) mostrando **todas** las coincidencias paginadas con resaltado seguro y enlaces de cita `[documento, página, fragmento]` al visor; consulta local determinista + modo LLM opcional con **confirmación explícita de envío solo-fragmentos** y botón inmediato para volver a modo local.
   - Panel visual de *Evals* (métricas OCR CER/WER, extracción, `Recall@K`/`MRR`, exactitud de citas; `admin` ejecuta corridas, `user` solo lectura) y menú de configuración (Preferencias personales vs. Administración del sistema: ruta/cuota, LLM y respaldo).
3. **Calidad y seguridad frontend:** estados normal, vacío, carga y error en todas las vistas; renderizado seguro contra XSS de Markdown y fragmentos resaltados; navegación por teclado/ARIA; `tsc`, `eslint`, `vitest`, `pnpm build` y `pnpm audit` en `0`.

---

## 2. Contrato API v1 de referencia (alineado 1:1 con `F01` + `P-02` + `F03`)

- **Congelados en `schema.ts` (`F01`, solo lectura):** `GET /api/v1/health`, `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me`, `PATCH /api/v1/auth/me/preferences`, `GET/POST/PATCH/DELETE /api/v1/users*`, `DELETE /api/v1/documents/{document_id}`.
- **Rutas `F02` (definir DTOs en `v1-planned-types.ts`):**
  - `GET /api/v1/documents?profile_id=&page=&page_size=`
  - `POST /api/v1/documents` (`multipart/form-data`: `file`, `profile_id`, `title?`, `document_date?`)
  - `GET /api/v1/documents/{document_id}`, `GET /api/v1/documents/{document_id}/download`, `PATCH /api/v1/documents/{document_id}/fields`
  - `GET/POST/PATCH/DELETE /api/v1/profiles*`
  - `GET/PATCH /api/v1/settings/system`, `POST /api/v1/settings/backup`
- **Rutas `F03` (definir DTOs en `v1-planned-types.ts`):**
  - `POST /api/v1/search` (`{query, profile_id?, date_eq?, date_from?, date_to?, mode, page, page_size}`) → `{items: SearchResult[], total, page, page_size}`
  - `POST /api/v1/query` (`{question, filters?, mode: 'local_extractive' | 'llm_assisted', external_llm_consent: boolean}`) → `{answer, mode_used, provider, citations[]}`
  - `GET/POST /api/v1/evals/runs`, `GET /api/v1/evals/runs/{run_id}`

---

## 3. Dependencias y gates de entrada

- **Precondición cerrada:** `F01` aprobada por CTO; `frontend/src/shared/api/schema.ts` congelado.
- **G-2 (`F04`):** `RESUELTO` (2026-11-21).
- **G-5 (APIs LLM reales) y G-7 (Docker):** `NO AUTORIZADOS`.
- **G-6 (Git):** **PAUSADO EN ESCRITURA DURANTE PARALELISMO** (solo lectura `git status`/`git diff`; sin `git add`/`git commit`/`git push`).
- **G-8 (`F04`):** `AUTORIZADO PARA F04` — `react-router-dom`, `@tanstack/react-query`, `lucide-react`, `@testing-library/react`, `@testing-library/jest-dom`, `@testing-library/user-event`, `jsdom` (verificar `pnpm audit` limpio tras instalar).

---

## 4. Ámbito exclusivo de archivos (`Harness 2 — Frontend`)

| Área | Rutas de escritura exclusivas | Rol propietario | ¿Compartido? |
|---|---|---|---|
| Código frontend | `frontend/src/**` (**EXCEPTO** `frontend/src/shared/api/schema.ts`), `frontend/index.html`, `frontend/package.json`, `frontend/pnpm-lock.yaml`, `frontend/vite.config.ts`, `frontend/tsconfig*.json` | Designer / Developer | No |
| Pruebas frontend | `tests/frontend/**` | Designer / Developer | No |
| Doc visual propia | `docs/architecture/05-ui-design-direction.md` | Designer | No |
| Reportes `F04` | `reports/implementation/F04/**`, `reports/audits/F04/**`, `reports/verification/F04-architect.md` | Roles de `F04` | No |

---

## 5. Tareas de la fase (¡ATENCIÓN a la pausa de elección visual de Lino en `F04-T01`!)

| ID | Tarea | Depende de | Rol | Riesgo | Criterios |
|---|---|---|---|---:|---|
| `F04-T01` | Descubrimiento visual con `.agents/skills/ui-ux-pro-max/`: preparar **2–3 propuestas visuales sobrias sin gradientes** (Claro/Oscuro, pantallas representativas) y **presentarlas directamente a Lino para su elección** antes de implementar pantallas definitivas; tras aprobación, implementar tokens semánticos Claro/Oscuro (cero gradientes), diccionario i18n `ES`/`EN`, cliente API tipado y shell de navegación | Paso 0 | Designer | 2 | `CA-01`, `CA-02`, `CA-03` |
| `F04-T02` | Vistas de autenticación, gestión de equipo (máx. 4, solo `admin`), biblioteca/subida de documentos (≤ 50 MB, barra de cuota con alerta 85 % y bloqueo 100 %), visor de páginas/citas y edición completa de campos (`user` solo ve botón eliminar en documentos propios) | `F04-T01` | Designer + Developer | 2 | `CA-04`, `CA-05` |
| `F04-T03` | Vistas de perfiles documentales y reglas (solo edición `admin`), búsqueda híbrida exhaustiva (tipo, fecha, rango, frases) con resaltado seguro de citas y consulta local determinista / LLM opcional con aviso de privacidad, consentimiento explícito y toggle inmediato a local | `F04-T02` | Designer | 2 | `CA-06`, `CA-07` |
| `F04-T04` | Panel visual de *Evals* (`admin` ejecuta, `user` solo lectura), menú de configuración (Personal vs. Sistema/Almacenamiento/LLM/Respaldo), QA de accesibilidad/teclado/contraste/temas/idiomas, pruebas en `tests/frontend/` + revisión de **Auditor** (XSS en Markdown/citas, CSRF/sesión, cero gradientes y `pnpm audit`) | `F04-T03` | Designer + Auditor | 2 | `CA-08`, `CA-09`, `CA-10` |

---

## 6. Criterios de aceptación y verificación

| ID | Criterio verificable | Método | Verificador | Evidencia |
|---|---|---|---|---|
| `CA-01` | Paso 0 verificado (subagentes y skills `ui-ux-pro-max`, `impeccable`, `browser-qa`, `security-audit`) + confirmación de no tocar archivos fuera de ámbito `F04` | Documental | Architect / Tester | `F04-T01-task.md` |
| `CA-02` | 2–3 direcciones visuales sobrias sin gradientes presentadas a Lino y elección aprobada registrada en `docs/architecture/05-ui-design-direction.md` | Aprobación humana | Architect + Lino | `docs/architecture/05-ui-design-direction.md` |
| `CA-03` | Tokens Claro/Oscuro sin ningún `gradient` en CSS/TSX, cambio en vivo `ES`/`EN` y `light`/`dark`, shell responsivo y pruebas TDD (`≥ 5 pruebas, 0 fallos`) | TDD (`vitest`) | Tester | Evidencia `RED/GREEN` + verificación estática cero gradientes |
| `CA-04` | Login, gestión de equipo (límite 4 visible, controles solo `admin`) y subida de documentos (validación cliente ≤ 50 MB, cuota 85 %/100 %, estados vacío/carga/error) bajo TDD (`≥ 8 pruebas, 0 fallos`) | TDD (`vitest`) | Tester | Evidencia `RED/GREEN` + `vitest` |
| `CA-05` | Visor de documento/páginas, edición de todos los campos y regla visual RBAC verificada: botón eliminar habilitado para `admin` siempre y para `user` únicamente cuando `uploaded_by === currentUser.id` (`≥ 6 pruebas, 0 fallos`) | TDD (`vitest`) | Tester | Evidencia `RED/GREEN` + `vitest` |
| `CA-06` | Perfiles documentales (edición bloqueada en UI para `user`), búsqueda híbrida con filtros (perfil, fecha exacta, rango, frase exacta) mostrando paginación completa y navegación por citas `[documento, página, fragmento]` (`≥ 8 pruebas, 0 fallos`) | TDD (`vitest`) | Tester | Evidencia `RED/GREEN` + `vitest` |
| `CA-07` | Consulta local determinista por defecto + flujo LLM opcional exigiendo confirmación explícita de envío solo-fragmentos y toggle inmediato a modo local (`≥ 5 pruebas, 0 fallos`) | TDD (`vitest`) | Tester | Evidencia `RED/GREEN` + `vitest` |
| `CA-08` | Panel *Evals* (4 grupos de métricas visibles, ejecución solo `admin`) y Configuración dividida Personal vs. Sistema (ruta/cuota/LLM/respaldo) bajo TDD (`≥ 6 pruebas, 0 fallos`) | TDD (`vitest`) | Tester | Evidencia `RED/GREEN` + `vitest` |
| `CA-09` | Auditor (`reports/audits/F04/F04-T04-auditor.md`) verifica ausencia de XSS en renderizado de Markdown/citas/snippets, manejo seguro de cookies/Origin, cero gradientes, accesibilidad/teclado básica y `pnpm audit` sin `CRITICAL`/`HIGH` sin dictamen | Auditoría | Auditor | `reports/audits/F04/F04-T04-auditor.md` |
| `CA-10` | `pnpm typecheck`, `pnpm lint`, `pnpm test`, `pnpm build`, `pnpm audit` y `check-hygiene.py = 0` (`P4 = 0`), teardown limpio (`0` listeners/procesos, `0` archivos en `%TEMP%`), `schema.ts` sin modificar y cero cambios fuera de `F04` | Higiene + DoD | Tester + Architect | `reports/verification/F04-architect.md` |

---

## 7. Condiciones de cierre de la fase (DoD)

- Dirección visual aprobada por Lino documentada en `docs/architecture/05-ui-design-direction.md`.
- `F04-T01` a `F04-T04` en `PASSED` por Tester independiente; Auditor en `F04-T04` sin bloqueantes.
- `tsc --noEmit`, `eslint`, `vitest`, `pnpm build`, `pnpm audit` y `check-hygiene.py` en `0`; teardown en `0`.
- Verificación explícita de que no se tocó `backend/`, `frontend/src/shared/api/schema.ts`, `STATE.md`, `tasks.md` ni `.git/` (sin commits).
- Informe consolidado de retorno en `reports/verification/F04-architect.md`.
