# IMP-T01 — Fix arranque + modelo comprobantes SUNAT + ingesta/clasificador/extractor

- **Bloque:** `P-05-IMP` (mejora tras Ronda 1 exploratoria de Lino) · **Riesgo:** 3 (Auditor PRE y POST obligatorios)
- **Paquete:** `docs/sdd/packages/P-05-IMP-receipts-auth-ux.md` · **Criterios:** `CA-01`..`CA-04`
- **Rol:** Developer + Auditor (PRE/POST) · **Estado:** `EN CURSO — Paso 0 verificado; Auditor PRE previo a código`
- **Fecha:** `2026-11-23` · **P4 = 0** (ruta exacta del proyecto solo en prompts en memoria)

---

## 1. Paso 0 — Verificación obligatoria

### 1.1 Contratos y skills
Leídos íntegramente los cinco contratos de rol: `architect.md`, `developer.md`, `designer.md`, `tester.md`, `auditor.md`. Skills accesibles y leídas: `security-audit`, `browser-qa`, `ui-ux-pro-max`, `impeccable`, `root-cause-diagnosis`, `performance-review`.

### 1.2 Subagentes independientes
Cuatro probes (Developer, Designer, Tester, Auditor), todos con la ruta exacta del proyecto **en memoria** y sin escritura en disco:

| Rol | Contrato | Skills verificadas | Paquete IMP | Otro | Fallos |
|---|---|---|---|---|---|
| `Developer` | SÍ | `root-cause-diagnosis`, `performance-review` | SÍ | `engine.py` leído | NINGUNO |
| `Designer` | SÍ | `ui-ux-pro-max`, `impeccable`, `browser-qa` | SÍ | dirección visual leída | NINGUNO |
| `Tester` | SÍ | `browser-qa` | SÍ | CA-01..14 y reglas §5 confirmadas | NINGUNO |
| `Auditor` | SÍ | `security-audit`, `performance-review` | SÍ | modelo de datos leído, PRE/POST confirmados | NINGUNO |

**Dictamen Paso 0:** acceso operativo real; sin `NEEDS_CONTEXT`. Los subagentes arrancan en el workspaceRoot del harness: se les pasa siempre la ruta exacta en memoria; cualquier error de ruta/CWD en el prompt se corrige y reintenta autónomamente.

### 1.3 Línea base
Git: 16 commits limpios en `main` hasta `e08c036`, sin push; gobernanza de apertura P-05-IMP pendiente de commit. `check-hygiene.py = 0 findings`. Sin Docker, LLM reales ni borrado de `temporary/`.

### 1.4 Hallazgo de acceso relevante
El Developer confirmó que `backend/app/adapters/db/engine.py` **ya normaliza** la URL SQLite relativa dentro de `make_engine()` (resuelve contra la raíz y hace `mkdir`), pero no está extraída como helper compartido: coincide con lo que exige IMP-T01 para reutilizarla en `bootstrap.py` y `alembic/env.py`.

---

## 2. Alcance de IMP-T01 (CA-02, CA-03, CA-04)
1. **Fix `F05-T04-B01`**: helper compartido de normalización SQLite relativa usado por `engine.py`, `bootstrap.py` y `alembic/env.py`; prueba de regresión con `cwd=backend/` y `sqlite:///data/doclenz.db` (≥6 pruebas, CA-02).
2. **Migración dual** `receipts` (1:1 con `documents`, ON DELETE CASCADE) y `receipt_items` (1:N, ON DELETE CASCADE); catálogo fijo de 2 perfiles (`boleta`, `factura`) y `POST/PATCH/DELETE /api/v1/profiles` deshabilitados (GET solo lectura).
3. **Ingesta solo PDF/imágenes**: `.txt`/`.md` → `415` en subida individual y lote; clasificador/extractor determinista SUNAT con rechazo sin persistir de `NOT_A_RECEIPT` (422) y `UNREADABLE_RECEIPT` (422); cabecera, emisor, cliente, montos, `receipt_items[]`, confianza y warnings (≥20 pruebas, CA-03).
4. **Endpoints y búsqueda**: `PATCH /api/v1/documents/{id}/receipt`, `GET /api/v1/receipts/summary`, indexación de RUC/serie/producto y *Evals* de comprobantes en orden canónico e invertido (CA-04).

## 3. Límites
Sin Docker (G-7), LLM reales (G-5), push (G-12), borrado de `temporary/` (G-11), `%TEMP%`, rutas de host en disco, `RIESGO ACEPTADO` sin `G-10` ni commits sin reportes. Auditor PRE antes de implementar y POST tras la verificación funcional.
