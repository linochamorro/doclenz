# F04-T01 — Descubrimiento visual, verificación de acceso y shell

- **Fase:** `F04` (Fase 4 — Frontend, Harness 2 / OpenCode, en paralelo con `F02`/Codex)
- **Paquete:** `docs/sdd/packages/P-04-frontend-ui.md`
- **Rol responsable:** Architect (coordinación) + Designer (dirección visual)
- **Riesgo:** 2
- **Criterios:** `CA-01`, `CA-02`, `CA-03`
- **Estado:** `EN CURSO — DIRECCIÓN APROBADA`; Lino eligió la **Dirección A · Mesa de trabajo Navy** el `2026-11-21`. Implementación de T01 delegada al Designer.
- **Fecha:** `2026-11-21`
- **Higiene:** `P4 = 0`; la ruta exacta del proyecto se suministró **solo en prompts en memoria** de los subagentes, nunca se escribe en archivos ni reportes en disco.

---

## 1. Paso 0 — Verificación obligatoria de agentes, skills y proactividad (`CA-01`)

### 1.1 Contratos de rol leídos por el harness principal (Architect)

| Contrato | Resultado |
|---|---|
| `.agents/roles/architect.md` (versión `2026-11-21`) | LEÍDO íntegramente |
| `.agents/roles/designer.md` | LEÍDO íntegramente |
| `.agents/roles/developer.md` | LEÍDO íntegramente |
| `.agents/roles/tester.md` | LEÍDO íntegramente |
| `.agents/roles/auditor.md` | LEÍDO íntegramente |

Además: `AGENTS.md` local, `STATE.md` (solo lectura), `docs/sdd/{constitution,spec,plan}.md`, `docs/sdd/packages/P-04-frontend-ui.md`, `docs/architecture/04-api-and-component-contract.md` y `frontend/src/shared/api/schema.ts` (solo lectura, sin modificar).

### 1.2 Skills asignadas leídas por el harness principal

| Skill | Ruta relativa | Resultado |
|---|---|---|
| `ui-ux-pro-max` | `.agents/skills/ui-ux-pro-max/SKILL.md` (+ `references/query-contract.md`) | LEÍDA |
| `impeccable` | `.agents/skills/impeccable/SKILL.md` | LEÍDA |
| `browser-qa` | `.agents/skills/browser-qa/SKILL.md` | LEÍDA |
| `security-audit` | `.agents/skills/security-audit/SKILL.md` | LEÍDA |

### 1.3 Invocación real de subagentes independientes

Se lanzaron **cuatro probes independientes** (uno por rol), cada uno con la ruta exacta del proyecto en su prompt en memoria y la instrucción de normalizar cualquier salida en disco a rutas relativas (`P4 = 0`). Todos respondieron desde la ruta correcta y confirmaron lectura íntegra de su contrato y sus skills:

| Rol | Contrato | Skill(s) verificada(s) | Paquete P-04 | Fallos |
|---|---|---|---|---|
| `Designer` | SÍ | `ui-ux-pro-max`, `impeccable`, `browser-qa` | — | NINGUNO |
| `Developer` | SÍ | `root-cause-diagnosis` | SÍ | NINGUNO |
| `Tester` | SÍ | `browser-qa` | SÍ | NINGUNO |
| `Auditor` | SÍ | `security-audit` | SÍ | NINGUNO |

Evidencia cronológica de los cuatro probes: sesiones de subagente completadas el `2026-11-21` (transcripción conservada en el hilo de ejecución; ningún probe escribió archivos, usó `%TEMP%` ni ejecutó Git).

**Dictamen Paso 0:** acceso operativo real confirmado. No se decayó a `NEEDS_CONTEXT`.

### 1.4 Protocolo de proactividad obligatoria

- No se produjo `CommandNotFound` ni obstáculo operativo: `python scripts/search.py` respondió correctamente desde `.agents/skills/ui-ux-pro-max/`.
- No se amplió `G-8`: `ui-ux-pro-max` funciona con Python estándar ya presente; no se instalaron herramientas.
- Cualquier error de ruta/CWD propio se corrige reintentando autónomamente antes de escalar.

### 1.5 Reglas anti-colisión confirmadas (ola paralela `F02 || F04`)

- SIN tocar: `backend/**`, `tests/unit/**`, `tests/integration/**`, `frontend/src/shared/api/schema.ts` (solo lectura), `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json`, `STATE.md`, `docs/sdd/tasks.md`.
- SIN operaciones de escritura Git (`git add` / `commit` / `push`): `G-6` pausado. Solo lectura permitida.
- SIN gradientes (`linear-gradient` / `radial-gradient`), Docker (`G-7`), APIs LLM reales (`G-5`), `%TEMP%`, rutas absolutas del host en disco ni etiquetas `RIESGO ACEPTADO` sin `G-10`.
- Tipos `F02`/`F03` se definirán en `frontend/src/shared/api/v1-planned-types.ts`, sin mutar `schema.ts`.

---

## 2. Descubrimiento visual con `ui-ux-pro-max` (`CA-02`)

### 2.1 Consultas ejecutadas (catálogo offline, normalizadas al inglés)

| Consulta | Dominio | Categoría / resultado principal |
|---|---|---|
| `document management dashboard knowledge workers` (`-p DocLenz`) | design-system | `Flat Design` · Light+Dark · sin sombras/gradientes · bajo riesgo de accesibilidad |
| `professional sober trust` | color | 3 paletas: `Trust teal + professional blue`, `Professional navy + blue CTA`, `Professional blue + deal green` |
| `professional readable dense` | typography | `Corporate Trust` = Lexend (títulos) + Source Sans 3 (cuerpo), accesibilidad excelente; alternativa académica Cormorant Garamond / Crimson Pro |
| `search results citations table` | ux | empty state accionable, autocompletado con debounce, tablas con `overflow-x-auto` en móvil |

### 2.2 Verificación propia (criterio de Designer, no del catálogo)

- El catálogo devolvió un patrón de *marketing showcase* que **se descarta** por no corresponder a una herramienta interna de trabajo.
- Se conserva `Flat Design` por ser el único estilo del catálogo que cumple **cero gradientes y cero sombras** con soporte explícito Light/Dark.
- Contrastes WCAG AA recalculados por separado (no asumidos del catálogo): todos los pares de texto pasan `>= 4.5:1` salvo dos acentos que se corrigen en el diseño:
  - `#D97706` (ámbar del catálogo) = `3.19:1` → se sustituye por `#B45309` (`5.02:1`).
  - `#059669` (verde del catálogo) = `3.77:1` → se sustituye por `#047857` (`5.48:1`).
- Se descartan familias serif para cuerpo de texto en tablas densas; se reserva (si se elige la dirección de archivo) solo para títulos de gran tamaño.
- Ninguna dirección usa `linear-gradient` / `radial-gradient`, iconos emoji ni motion gratuito; todas respetan `prefers-reduced-motion`.

### 2.3 Direcciones materialmente distintas preparadas para elección de Lino

| ID | Nombre | Diferencia material | Tipografía | Paleta | Densidad / navegación |
|---|---|---|---|---|---|
| **A** | *Mesa de trabajo Navy* | Jerarquía editorial, sobria y corporativa | Lexend + Source Sans 3 | Navy `#0F172A` + azul `#0369A1` | Media-alta · barra lateral izquierda + barra superior |
| **B** | *Archivo Teal* | Carácter de biblioteca/registro, tarjetas con notas al pie de cita | Crimson Pro (títulos) + Source Sans 3 | Teal `#0F766E` + ámbar corregido `#B45309` | Media · navegación superior + fichas |
| **C** | *Consola Blue* | Master-detail de alta densidad para corrección de campos | Inter / system-ui (familia única) | Azul `#2563EB` + verde corregido `#047857` | Alta · rail de iconos + lista + visor partido |

Cada dirección se materializa en mockups representativos con **tema claro y oscuro** y pantallas de **biblioteca/visor** y **búsqueda con citas**, presentados a Lino en este hilo antes de implementar.

---

## 3. Elección de Lino y estado (`CA-02` satisfecho)

- **Fecha:** `2026-11-21`. **Respuesta exacta:** «A · Mesa de trabajo Navy (Recomendada)».
- La dirección A quedó fijada como fuente visual aprobada en `docs/architecture/05-ui-design-direction.md` (tokens, tipografía, composición, restricciones y registro de direcciones descartadas).
- Direcciones B y C quedan solo como evidencia comparativa en `reports/implementation/F04/evidence/F04-T01-visual-directions.html`; **no se implementan**.

## 4. Próximos pasos

- (1) Designer implementa tokens Claro/Oscuro, diccionario i18n `ES`/`EN`, cliente API tipado (`schema.ts` solo lectura + `v1-planned-types.ts`) y shell responsivo bajo TDD (`>= 5 pruebas`, RED→GREEN→REFACTOR) — delegado y en curso.
- (2) Tester independiente reejecuta pruebas y checks; cierre en `reports/implementation/F04/F04-T01-architect.md`.
- (3) Continuar autónomamente con `F04-T02` … `F04-T04` hasta `reports/verification/F04-architect.md`.
- **Sin ejecutar hasta la aprobación:** código de producto en `frontend/`, dependencias nuevas, tests, reportes de implementación posteriores, Git.
