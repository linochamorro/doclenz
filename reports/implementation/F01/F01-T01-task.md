# F01-T01 — Contrato de tarea

**Estado:** `IN_PROGRESS`  
**Fecha:** `2026-11-21`  
**Propietario:** `Developer`  
**Riesgo:** `2`  
**Criterios:** `CA-01`, `CA-02` de `docs/sdd/packages/P-01-core-contracts.md`.

## Paso 0 — acceso real (antes de F01-T01)

- Architect releyó `.agents/roles/architect.md` y `docs/sdd/packages/P-01-core-contracts.md`, junto con `AGENTS.md`, `STATE.md`, SDD aprobado, arquitectura/ADRs y contratos Developer/Tester/Auditor.
- Developer probe: leyó `.agents/roles/developer.md`, `security-audit/SKILL.md`, `root-cause-diagnosis/SKILL.md`; subagente independiente invocable.
- Tester probe: leyó `.agents/roles/tester.md` y ambas skills; subagente independiente invocable.
- Auditor probe: leyó `.agents/roles/auditor.md` y ambas skills; subagente independiente invocable.
- Los tres prompts en memoria incluyeron la raíz exacta autorizada; la ruta del host se omite de este reporte para mantener P4=0.
- Arquitectura verificada en este checkout: `00-overview.md`, `01-stack.md`, `02-technical-decisions-review.md`, `03-data-model-and-storage-contract.md`, `04-api-and-component-contract.md`. El archivo `02` tiene nombre distinto al patrón abreviado citado en el encargo; se leyó el archivo presente.
- Skills leídas localmente: `.agents/skills/security-audit/SKILL.md` y `.agents/skills/root-cause-diagnosis/SKILL.md`.

## Alcance y secuencia

1. CA-01: commit inicial exclusivamente local de la base F00 en `main`, sin remoto, luego de verificar reportes oficiales completos, `.env` ignorado y `check-hygiene.py = 0`.
2. CA-02: dominio puro bajo TDD en `tests/unit/`: perfiles documentales (5 base + ilimitados), validaciones generales y por perfil sin contaminación cruzada, cuota (512 MB, alerta 85 %, reserva de 2 GB, archivos de 50 MB) y RBAC (máximo 4 cuentas; user solo borra propios). Mínimo 18 pruebas nuevas.
3. Developer preserva las salidas cronológicas RED → GREEN → REFACTOR dentro del proyecto y entrega reporte/evidencias; Tester valida independientemente antes del commit de los cambios F01-T01.

## Límites

Sin Docker, APIs LLM reales, OCR/embeddings pesados, remoto/push, secretos en logs, `%TEMP%` ni cambios SDD/ADR. Solo rutas relativas o `<PROJECT_ROOT>` en disco. El commit inicial F00 no incluye implementación F01.


## Addendum Architect — CA-01 commit inicial F00

- Paso 0 de agentes/skills confirmado antes de esta tarea (detalle arriba).
- Ejecutado commit local inicial de F00 en `main`; commit registrado en `evidence/F01-T01-f00-initial-commit.txt`.
- Precondiciones verificadas antes del commit: informes F00 completos, `.env` ignorado, `check-hygiene.py` con 0 hallazgos/P4=0. Sin remoto configurado y sin `git push`.
- El commit contiene la base F00; no incorpora el presente trabajo F01 ni implementación de dominio.
- CA-01 se considera satisfecho; CA-02 (dominio TDD) sigue `IN_PROGRESS`.

## Addendum Architect — cierre F01-T01

**Estado final:** `PASSED` en CA-01/CA-02 el 2026-11-21. Tester independiente aceptó la cobertura y TDD. Commit inicial F00 `11564c7`; check-hygiene tras reportes = 0/P4=0. El detalle, incluida la corrección/reversión de deltas de formato fuera de scope, está en `F01-T01-architect.md`.
