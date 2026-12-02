# IMP7-T01 — Encargo de tarea (Backend: duplicados + reemplazo seguro + contratos)

- **Bloque:** `P-05-IMP7` · **Tarea:** `IMP7-T01` · **Riesgo:** 3
- **Paquete:** `docs/sdd/packages/P-05-IMP7-batch-ux-progress-duplicates.md`
- **Base Git:** `719f644` (`P-05-IMP6` cerrado) · **Fecha:** `2026-12-02`
- **Cobertura:** `CA-03` (backend) y soporte de contratos para `CA-04`.
- **P4 = 0** · Sin `git push` (`G-12`) · Sin borrar `temporary/` (`G-11`) · Sin Docker (`G-7`) · Sin LLM reales (`G-5`).

## 1. Paso 0 — acceso operativo real (Architect, OpenCode Harness)

| Verificación | Resultado |
|---|---|
| `AGENTS.md`, `STATE.md`, paquete `P-05-IMP7` y `.agents/roles/architect.md` leídos | CONFIRMADO |
| Cinco contratos de rol en `.agents/roles/` (`architect`, `developer`, `designer`, `tester`, `auditor`) | PRESENTES Y LEGIBLES |
| Seis skills en `.agents/skills/` (`browser-qa`, `impeccable`, `performance-review`, `root-cause-diagnosis`, `security-audit`, `ui-ux-pro-max`) | PRESENTES |
| Subagentes independientes | `Developer`, `Designer`, `Auditor` y `Tester` en sesiones hijas separadas, sin suplantación; la ruta del proyecto viaja solo en memoria |
| Base Git | `719f644`; árbol limpio salvo `.pi/` local y el paquete nuevo sin versionar |
| Gates | `G-5`/`G-7`/`G-11`/`G-12` cerrados; solo commits locales |

Sin `NEEDS_CONTEXT`.

## 2. Alcance backend

1. **Normalización y detección de duplicados** por `(receipt_type.lower(), series.strip().upper(), correlative.strip())`, solo cuando los tres existen.
2. **Endpoint dedicado** `POST /api/v1/documents/check-duplicates` (cookie/CSRF `Origin`):
   - Entrada `{ document_ids: [...] }` (1..200, deduplicada).
   - Por cada borrador: `document_id`, `receipt_type`, `series`, `correlative`, `matches` (confirmados con la misma tupla, excluyendo el propio id) y `batch_duplicate_ids` (otros ids del mismo lote con la misma tupla).
   - Cada match: `document_id`, `receipt_number`, `issuer_name`, `issue_date`, `total_amount`, `can_replace` (`admin` o propietario del documento existente).
   - Ignora ids inexistentes/ajenos/sin comprobante sin filtrar datos de otros usuarios.
3. **`POST /api/v1/documents/confirm-batch` con `replace_pairs`** (`[{document_id, replace_document_id}]`, opcional):
   - Validación **atómica previa** de todos los pares: nuevo borrador propio (o admin) con `Receipt`; existente confirmado; `403 FORBIDDEN` si un `user` intenta reemplazar un comprobante ajeno **sin borrar ni confirmar nada**.
   - Reemplazo: elimina el documento anterior (cascada BD + archivo físico, tolerando `FileNotFoundError`) y confirma el nuevo.
   - Compatibilidad: sin `replace_pairs` se conserva exactamente el comportamiento y la forma de respuesta actuales.
4. **Contratos:** regenerar `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json` y `frontend/src/shared/api/schema.ts` con `0 drift`, guardia `4/4` y `operationId` únicos.
5. **TDD real:** pruebas RED antes de implementar y GREEN después, en `tests/unit/` y `tests/integration/ingestion/`.

## 3. Criterios de salida

- `check-duplicates` y `replace_pairs` con pruebas que cubren: coincidencia confirmada, sin coincidencia, tupla incompleta, duplicado intra-lote, `can_replace` admin/propietario/ajeno, `403` sin efectos colaterales, reemplazo exitoso, archivo físico ausente tolerado y `keep both`.
- Backend canónico e invertido en verde, `ruff` 0, `mypy --strict` 0, contratos `--check = 0` y guardia `4/4`.
- `check-hygiene.py = 0 (P4 = 0)`; sin tocar `frontend/src/**` salvo `schema.ts` regenerado; sin tocar `tests/e2e/`; sin push.

## 4. Handoff

`IMP7-T02` consume el endpoint y los tipos generados para la UI de duplicados y el reemplazo por lote.

- Architect: `architect` (OpenCode Harness) · `2026-12-02`
