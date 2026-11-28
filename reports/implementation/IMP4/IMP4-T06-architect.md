# IMP4-T06 — Cierre del Architect — consistencia Inicio ↔ Biblioteca y borrado tolerante

**Tarea:** `IMP4-T06` · **Bloque:** `P-05-IMP4` (micro-tarea post-cierre) · **Riesgo:** 2
**Rol:** Architect (coordinación y cierre; sin implementar producto ni sustituir al Tester)
**Fecha:** `2026-11-28` · **HEAD confirmado:** `a0d756e` · **P4 = 0**
**Base:** `fe10fc9` · **Informe independiente:** `reports/implementation/IMP4/IMP4-T06-tester.md`

---

## 1. Resumen ejecutivo

`IMP4-T06` queda **PASSED**. Se corrigió la inconsistencia real reportada por Lino (Inicio 0 comprobantes vs `/library` 2 filas huérfanas con `receipt = null`) y se hizo tolerante el borrado cuando el archivo físico ya no existe.

| CA | Criterio | Veredicto |
|---|---|---|
| `CA-01` | Un `Document` confirmed sin `Receipt` no aparece en Inicio ni en Biblioteca (0/0) | **PASSED** |
| `CA-02` | `DELETE` con archivo físico ausente → `204` + cascada, sin huérfanos | **PASSED** |
| `CA-03` | `data/doclenz.db` saneada (0 documentos/receipts, 1 usuario intacto) | **PASSED** |
| `CA-04` | TDD RED→GREEN + suites/DoD/E2E 44/44 + higiene/teardown | **PASSED** |

**Sin cambios de producto fuera de backend** (`frontend/`, contratos y `tests/e2e/` intactos). Commit local `a0d756e`, sin `git push`.

---

## 2. Causa raíz y corrección

1. **Listado inconsistente (`CA-01`).** `build_summary()` ya hacía `INNER JOIN receipts → documents (confirmed)`, pero `list_documents()` filtraba solo por `Document.review_status == "confirmed"`. La corrección exige `Receipt` en la misma sentencia (`JOIN receipts`), incluido el `total` paginado. `Receipt.document_id` es único: no duplica filas.
2. **Borrado bloqueado (`CA-02`).** `delete_document()` traducía `FileNotFoundError` a `409 DOCUMENT_FILE_UNAVAILABLE`. Ahora distingue:
   - `FileNotFoundError` → `original = None`, elimina la fila con cascadas ORM y responde `204`;
   - `OSError`/`StoragePathError` → se mantiene `409`;
   - si el archivo existía y falla el commit, se conserva el rollback y la restauración del binario.
3. **Residuos locales (`CA-03`).** Se respaldó `data/doclenz.db` y se eliminaron 2 documentos confirmed sin `Receipt` (y 3 archivos físicos no referenciados). Usuarios y configuración intactos.

**Test legacy adaptado:** `tests/integration/ingestion/test_document_list_route.py` insertaba un `Document` sin `Receipt`; ahora crea `Document` + `Receipt` sintéticos y conserva las aserciones de DTO/paginación, añadiendo el `receipt` embebido. Cobertura no reducida.

---

## 3. TDD y evidencia RED → GREEN

- **RED real** (`IMP4-T06-dev-red.txt`): `2 failed` — listado devolvía `total=1` con huérfano y `DELETE` devolvía `409` en lugar de `204`.
- **GREEN focalizado** (`IMP4-T06-dev-green-focused.txt`): `3 passed` (2 nuevas + legacy adaptada).
- **REFACTOR:** sin ramas duplicadas; `JOIN` 1:1 reutilizado para filas y total; `original: bytes | None`.

---

## 4. Saneamiento de la BD local (`CA-03`)

Backup verificado en `temporary/IMP4-T06-backup/doclenz.db.bak` (253 952 B, SHA-256 idéntico).

| Momento | documents | receipts | receipt_items | document_pages | document_chunks | users | huérfanos |
|---|---:|---:|---:|---:|---:|---:|---:|
| Antes (backup) | 2 | 0 | 0 | 0 | 0 | 1 | 2 |
| Después (actual) | 0 | 0 | 0 | 0 | 0 | 1 | 0 |

IDs sintéticos saneados: `920a00e3-…d21da`, `b9f43853-…e88470`. Usuario `admin` intacto. La BD no se versiona (`data/` ignorado por Git).

---

## 5. Verificación independiente (Tester)

- **Focalizado:** 3 passed.
- **Backend canónico:** 558 passed, 3 skipped, 0 failed (266 s).
- **Backend invertido:** 558 passed, 3 skipped, 0 failed (260 s).
- **Frontend:** 238/238 (32 archivos); `typecheck`/`lint`/`build` = 0.
- **Gate E2E Human-Like:** **44/44 PASSED** (216 s; 42 escenarios + S30 + `test_e2e_screenshots`).
- `ruff` 0; `mypy --strict` 0 (82 archivos); contratos 0 drift; guardia SHA-256 4/4.
- `check-hygiene.py = 0 findings (P4 = 0)` tras cada escritura.
- `IMP2/evidence` (26) e `IMP/evidence` (47) restaurados e idénticos por hash; `docs/images` restaurado.

**Dictamen:** **`CONFORME / PASSED`** (`IMP4-T06-tester.md`).

---

## 6. Límites, teardown y trazabilidad

- 0 listeners en 8000/5173; 0 procesos propios; 0 artefactos propios en `%TEMP%`.
- `temporary/` intacto (G-11); backup de la BD conservado.
- Sin cambios en `frontend/`, contratos, `tests/e2e/`, `docs/images/`, `IMP/` ni `IMP2/`.
- Sin Docker (G-7), sin dependencias nuevas (G-8), sin APIs LLM reales (G-5), 100 % datos sintéticos.
- 0 `git push` (G-12). Commit local `a0d756e` + commit de cierre documental.

**Observación no bloqueante:** warning preexistente de *operation ID* duplicado `delete_document` (módulos `ingestion` y `contracts`), ajeno a esta tarea y sin efecto en pruebas; se anota para `P-05b`.

---

## 7. Veredicto y detención

**`IMP4-T06` = `PASSED`.** Se actualizan `docs/sdd/tasks.md` y `STATE.md`, se ejecuta el commit local en `main` sin `git push` y **se detiene** para revisión del CTO y validación de Lino antes de `P-05b`.

- Architect: `architect` (OpenCode Harness, `agentScope: "project"`)
- Fecha: `2026-11-28`
- Datos: 100 % sintéticos · Sin Docker · Sin LLM reales · Sin dependencias nuevas · Sin `%TEMP%` · `temporary/` intacto
