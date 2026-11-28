# IMP4-T06 — Consistencia Inicio ↔ Biblioteca y borrado tolerante a archivo ausente

- **Bloque:** `P-05-IMP4` (post-cierre) · **Tarea:** `IMP4-T06` · **Riesgo:** 2 · **Método:** SDD + TDD
- **Roles:** `Developer` (implementación) + `Tester` independiente (verificación); `Architect` coordina y cierra.
- **Base:** HEAD `fe10fc9` · **Fecha:** `2026-11-28` · **P4 = 0** · 100 % datos sintéticos.
- **Origen:** inconsistencia real detectada por Lino: Inicio muestra 0 comprobantes y `/library` muestra 2 filas huérfanas (`receipt = null`) de pruebas previas.

---

## 1. Paso 0 — Verificación obligatoria (OpenCode Harness)

Se confirma y declara explícitamente:

- **Contratos de rol:** `.agents/roles/{architect,developer,designer,tester,auditor}.md` existen y son legibles; el `Tester` mantiene independencia total y no edita `tests/`.
- **Subagentes independientes:** el harness invoca sesiones hijas reales (`Developer` y `Tester`) sin suplantarlas; el Architect no implementa producto ni emite el dictamen de pruebas. La ruta exacta del proyecto se pasa solo en el prompt en memoria (`P4 = 0` en archivos).
- **Skills:** `.agents/skills/{root-cause-diagnosis,browser-qa,security-audit,performance-review,impeccable,ui-ux-pro-max}` presentes y expuestas por el harness.
- **Resultado:** sin `NEEDS_CONTEXT`.

---

## 2. Causa raíz verificada (CTO + comprobación del Architect)

- `GET /api/v1/receipts/summary` (`backend/app/modules/receipts/service.py`, `build_summary`) usa `INNER JOIN receipts → documents` con `review_status = "confirmed"`.
- `GET /api/v1/documents` (`backend/app/modules/ingestion/routes.py`, `list_documents`) filtra solo por `Document.review_status == "confirmed"`, sin exigir `Receipt`; expone huérfanos con `receipt = None`.
- `DELETE /api/v1/documents/{id}` devuelve `409 DOCUMENT_FILE_UNAVAILABLE` si el archivo físico falta, aunque la fila de BD exista.
- BD local `data/doclenz.db`: **2 documentos confirmed, 0 receipts, 1 usuario**; ambos huérfanos apuntan a archivos existentes en `data/documents/`.

---

## 3. Alcance y requisitos

### 3.1 `Developer` — consistencia y borrado (TDD)

1. **Listado consistente (`CA-01`):** `list_documents` debe listar solo documentos `confirmed` **con fila `Receipt` asociada** (unión/`JOIN` o `EXISTS`), de modo que Inicio y Biblioteca coincidan. Un documento confirmed sin receipt no aparece en `GET /api/v1/documents` ni en `GET /api/v1/receipts/summary` (ambos 0).
   - Revisar tests legacy que inserten `Document` directo sin `Receipt` y esperen listarlo (p. ej. `tests/integration/ingestion/test_document_list_route.py`); adecuarlos al dominio actual **sin reducir cobertura** (crear `Receipt` sintético asociado o usar el flujo de subida).
2. **Borrado tolerante (`CA-02`):** en `delete_document`, si `storage.read()` lanza `FileNotFoundError` (archivo físico ausente), **no** devolver `409`; eliminar la fila de BD con cascada (`receipts`/`receipt_items`/`document_pages`/`document_chunks`) y devolver **204**. Mantener el rollback seguro y la restauración del archivo cuando el archivo sí existía y falla el commit.
3. **Pruebas TDD nuevas (`CA-04`)** en `tests/integration/ingestion/` (o `tests/unit/`):
   - Caso 1: `Document` confirmed sin `Receipt` → `GET /api/v1/receipts/summary` y `GET /api/v1/documents` devuelven 0 / no lo exponen.
   - Caso 2: `DELETE /documents/{id}` con archivo físico ausente → `204`, fila y cascadas eliminadas, 0 huérfanos.
   - Ciclo RED real → GREEN → REFACTOR con evidencia.
4. **Saneamiento de la BD local (`CA-03`):** con la app parada, respaldar `data/doclenz.db` en `temporary/IMP4-T06-backup/`, identificar documentos confirmed sin `receipt` (y restos de pruebas equivalentes) y eliminarlos de forma segura **sin tocar usuarios ni configuración**; borrar también sus archivos físicos si existen. Verificar después: `documents = 0`, `receipts = 0`, `users = 1`, y `GET /api/v1/receipts/summary` y `GET /api/v1/documents` = 0 (o comprobación SQL equivalente). No versionar la BD (ignorada por Git).

### 3.2 `Tester` independiente

- Verificar `CA-01..CA-04` con evidencia real, incluyendo la BD local saneada y la consistencia Inicio/Biblioteca.
- Re-ejecutar: backend canónico e invertido (`0 failed`), frontend (`0 failed`), **Gate E2E 44/44** (se afecta listado/borrado de API), `ruff`, `mypy --strict`, `export-contracts.py --check`, guardia SHA-256 `4/4`, `check-hygiene.py = 0 (P4 = 0)`, teardown 0 listeners en 8000/5173.
- Reporte `reports/implementation/IMP4/IMP4-T06-tester.md` + evidencias `IMP4-T06-*` normalizadas.

### 3.3 `Architect`

- Cierre `reports/implementation/IMP4/IMP4-T06-architect.md`, actualización de `docs/sdd/tasks.md` y `STATE.md`, `check-hygiene.py = 0`, commit local en `main` sin `git push` y detención para revisión CTO + validación de Lino antes de `P-05b`.

---

## 4. Criterios de aceptación

| ID | Criterio | Verifica |
|---|---|---|
| `CA-01` | Inicio y Biblioteca consistentes: un `Document` confirmed sin `Receipt` no aparece en ninguna de las dos superficies (0/0). | Tester |
| `CA-02` | `DELETE /documents/{id}` con archivo físico ausente devuelve `204`, borra fila y cascadas; sin huérfanos. | Tester |
| `CA-03` | `data/doclenz.db` local saneada: 0 documentos/receipts huérfanos, usuarios y configuración intactos; Inicio y Biblioteca en 0. | Tester |
| `CA-04` | TDD RED→GREEN con las 2 pruebas nuevas; suites backend/frontend/E2E y DoD en 0; higiene 0 (P4 = 0); teardown 0. | Tester |

---

## 5. Límites

Prohibido: datos privados reales; editar `tests/` desde `Tester`; borrar `temporary/` (G-11); `git push` (G-12); dependencias nuevas (G-8); Docker (G-7); APIs LLM reales (G-5); escribir en `%TEMP%`; sobreescribir `reports/implementation/IMP/` o `IMP2/`. La BD local se respalda antes de sanear y no se versiona.
