# F00-T01 — Verificación previa de acceso (paso 0)

**Estado:** `NEEDS_CONTEXT` — detenido antes de iniciar F00-T01  
**Fecha:** `2026-11-21`  
**Responsable:** `Architect (Codex)`  
**Riesgo:** `2`  
**Fuente de aceptación:** `docs/sdd/packages/P-00-foundation-env.md`, CA-01

## Objetivo

Confirmar que Codex puede leer los contratos y skills del proyecto y que puede invocar subagentes independientes con acceso operativo a este workspace para Developer, Tester y Auditor.

## Verificación realizada

- Harness principal: leído `AGENTS.md`, `STATE.md`, SDD aprobado, arquitectura, ADR-001..ADR-003 y paquete P-00.
- Contratos del workspace: `architect.md`, `developer.md`, `tester.md` y `auditor.md` presentes y legibles desde el harness principal.
- Skills: `security-audit` y `root-cause-diagnosis` presentes y leídas; también se confirmó presencia y lectura de `browser-qa`, `ui-ux-pro-max`, `impeccable` y `performance-review`.
- Invocación: se lanzaron tres probes independientes para Developer, Tester y Auditor. Los tres fueron invocables como subagentes; no editaron archivos.
- Acceso de subagentes al proyecto: **fallido**. Cada probe indicó que no podía localizar el workspace DocLenz en su contexto de ejecución ni leer el contrato de rol solicitado. El primer probe resolvió una ruta de proyecto equivocada (`projects/business/doclenz`); los otros dos tampoco encontraron el workspace. No se leyó un contrato alternativo ni se simuló su uso.

## Resultado y bloqueo

`CA-01` no puede marcarse satisfecho: la lectura del harness principal y la capacidad de lanzamiento están comprobadas, pero no el acceso de los subagentes al workspace y sus contratos. Conforme al paso 0 obligatorio de P-00, detener antes de `F00-T01` y solicitar corrección del contexto/enlace de workspace de subagentes. Tras resolverlo, repetir únicamente este paso 0 y continuar solo cuando los tres roles puedan leer sus contratos desde el proyecto.

## Cambios y límites

- No inició la tarea funcional F00-T01.
- No se inicializó Git ni se ejecutaron comandos Git.
- No hubo instalaciones, código de producto, pruebas, Docker, APIs externas ni escrituras en `%TEMP%`.
- Este reporte y `STATE.md` son los únicos archivos modificados en esta sesión.
- `P4 = 0`: el reporte usa rutas relativas y no contiene rutas absolutas del host.

---

## Addendum — reintento correcto de paso 0 (2026-11-21)

**Estado CA-01:** `SATISFECHO` — verificación repetida con la ruta de proyecto correcta, pasada en memoria a los tres subagentes desde `workspaceRoot`.

- **Developer:** invocación independiente completada; `.agents/roles/developer.md`, `security-audit/SKILL.md` y `root-cause-diagnosis/SKILL.md` legibles.
- **Tester:** invocación independiente completada; `.agents/roles/tester.md` y los seis skills requeridos legibles.
- **Auditor:** invocación independiente completada; `.agents/roles/auditor.md`, `security-audit/SKILL.md` y `root-cause-diagnosis/SKILL.md` legibles.
- **Architect:** `.agents/roles/architect.md` y fuentes obligatorias leídas en el harness principal.
- **Resultado:** acceso real a contratos/skills y capacidad de invocación independiente confirmados. El NEEDS_CONTEXT previo se debió al prompt de ruta incompleto; se conserva el registro anterior por append-only y queda corregido por este addendum.
- **Acciones de los probes:** solo lectura; no editaron archivos ni ejecutaron pruebas.
- **Decisión:** continuar autónomamente con F00-T01.

---

## Contrato de ejecución — F00-T01

**Estado:** `IN_PROGRESS`  
**Propietario:** `Developer`  
**Criterios:** `CA-01` (cerrado por addendum anterior) y `CA-02` del paquete P-00.

### Alcance

1. Inicializar o verificar Git local con nombre de repo `doclenz`, rama `main`; no configurar remoto, no hacer push.
2. Crear `.gitignore` estricto para `.env`, `.env.*` excepto `.env.example`, entornos virtuales, `node_modules`, datos y bases locales, `.local`, `temporary`, caches y secretos.
3. Crear `.env.example` completo para configuración base local, incluyendo `DOCLENZ_DB_BACKEND=sqlite`, `LLM_ENABLED=false`, host/puerto/API prefix y settings seguros necesarios; sin claves ni valores secretos.
4. Crear `.env` local con valores de desarrollo no secretos; nunca reportar su contenido real.
5. Probar `git check-ignore .env`, rama/estado y ausencia de remoto; normalizar toda evidencia a rutas relativas y mantener P4=0.

### Límites

Sin dependencias ni producto en esta tarea. No commits hasta tener reportes oficiales completos y `check-hygiene = 0` (se implementa en T03). No escribir rutas absolutas del host en archivos/reportes ni usar `%TEMP%`.

### Secuencia exigida

Developer debe documentar inspección inicial, decisiones, comandos/salidas normalizados y cualquier problema en `F00-T01-developer.md`. Architect revisará el alcance; Tester independiente emitirá `PASSED`/`NO-PASSED` para CA-02 antes de cerrar la tarea.
