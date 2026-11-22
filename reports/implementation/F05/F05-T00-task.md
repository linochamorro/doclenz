# F05-T00 — Ingesta por lote desde carpeta (`RF-02b`) + Auditoría PRE/POST

- **Fase:** `P-05a` (Fase Final, Bloque 1) · **Harness:** `OpenCode` (integrador único: backend + frontend + E2E)
- **Paquete:** `docs/sdd/packages/P-05a-integration-batch-e2e.md` · **Riesgo:** 3 (Auditor PRE y POST obligatorios)
- **Criterios:** `CA-01`, `CA-02` (≥14 backend), `CA-03` (≥6 frontend), `CA-04` (Auditor PRE+POST)
- **Estado:** `EN CURSO — Paso 0 verificado; Auditor PRE previo a la implementación`
- **Fecha:** `2026-11-22` · **P4 = 0** (ruta exacta del proyecto solo en prompts en memoria)

---

## 1. Paso 0 — Verificación obligatoria (`CA-01`)

### 1.1 Contratos y skills
Leídos íntegramente los cinco contratos: `architect.md`, `developer.md`, `designer.md`, `tester.md`, `auditor.md`. Skills accesibles: `security-audit`, `browser-qa`, `impeccable`, `performance-review`, `root-cause-diagnosis` (más `ui-ux-pro-max`, ya usada en F04).

### 1.2 Subagentes independientes
Cuatro probes (Developer, Designer, Tester, Auditor), todos con la ruta exacta del proyecto en prompts en memoria y sin escritura en disco:

| Rol | Contrato | Skills verificadas | Paquete P-05a | Otro | Fallos |
|---|---|---|---|---|---|
| `Developer` | SÍ | `root-cause-diagnosis`, `performance-review` | SÍ | `backend/app/main.py` leído | NINGUNO |
| `Designer` | SÍ | `browser-qa`, `impeccable` | SÍ | `05-ui-design-direction.md` leída | NINGUNO |
| `Tester` | SÍ | `browser-qa` | SÍ | reglas E2E confirmadas | NINGUNO |
| `Auditor` | SÍ | `security-audit`, `performance-review` | SÍ | PRE+POST confirmados | NINGUNO |

**Dictamen Paso 0:** acceso operativo real; sin `NEEDS_CONTEXT`.

### 1.3 Proactividad y entorno E2E
- `playwright.exe` 1.63.0 disponible en el sistema; `msedge.exe`, `chrome.exe` y caché `ms-playwright` presentes. **No se instalará nada** bajo G-8 (acotado).
- Línea base: `git status` con 5 entradas de gobernanza/CTO (AGENTS.md, STATE.md, tasks.md y el propio paquete P-05a) aún sin commitear; `check-hygiene.py = 0 findings`; 12 commits limpios en `main` hasta `ecd7feb`.
- Reglas activas: desglose aritmético por criterio `≥ N`, normalización P4 en tracebacks y **higiene = 0 tras cada escritura de evidencia**.

---

## 2. Alcance de la tarea

1. **Backend `RF-02b`** (`POST /api/v1/documents/import-folder`, habilitado para `admin` y `user` por decisión de Lino 2026-11-22): `folder_path`, `profile_id`, `recursive=false`, profundidad máx. 5; bloqueo de rutas críticas del SO (p. ej. `Windows/System32`, `/etc`, `/proc`), anti-symlinks que salgan de la raíz, *magic bytes* y ≤ 50 MB por archivo, cuota con reserva 2 GB y parada limpia al 100 %, OCR + indexación híbrida, resumen `imported`/`skipped`/`failed` en `continue-on-error` y `uploaded_by = current_user.id`.
2. **Frontend**: modal/pestaña «Importar carpeta» en Biblioteca, dirección **A · Mesa de trabajo Navy**, 0 gradientes, ES/EN, Claro/Oscuro, estados y accesibilidad; ≥6 pruebas.
3. **Aislamiento del estado global OCR de F02**: la suite backend debe pasar en orden canónico **e invertido** (observación no bloqueante registrada en F03).
4. **Auditor PRE** (antes de implementar) y **POST** (tras verificación funcional), con hallazgos en `reports/audits/F05/F05-T00-auditor.md`, sin `RIESGO ACEPTADO` sin `G-10`.

## 3. Límites
Sin Docker (G-7), LLM reales (G-5), push/remoto (G-12), borrado de `temporary/` (G-11), muletas E2E, `%TEMP%`, rutas de host en disco, gradientes ni commits sin reportes. `STATE.md`/`tasks.md` solo por Architect al cierre.
