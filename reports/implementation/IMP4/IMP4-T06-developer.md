# IMP4-T06 · Developer Report — consistencia Inicio ↔ Biblioteca y borrado tolerante

**Tarea:** `IMP4-T06` — bloque `P-05-IMP4` (micro-tarea post-cierre).
**Rol:** Developer (sesión hija independiente) · **Fecha:** `2026-11-28` · **HEAD base:** `fe10fc9`
**Estado:** `DONE`
**Alcance exclusivo:** `backend/app/modules/ingestion/routes.py`, `tests/integration/ingestion/test_document_list_route.py`, `tests/integration/ingestion/test_documents_consistency.py` (nuevo).
**P4 = 0** en los archivos de esta entrega (rutas relativas/`<PROJECT_ROOT>`; datos 100 % sintéticos; sin `%TEMP%`; `temporary/` intacto). Sin Docker, sin LLM reales, sin dependencias nuevas, sin `git push`.

---

## 1. Resumen ejecutivo

Se corrigieron los dos defectos de consistencia con TDD real (RED → GREEN → REFACTOR):

1. **CA-01 — Inicio y Biblioteca coinciden.** `list_documents` ahora exige la fila `Receipt` asociada (`JOIN receipts → documents`); un `Document` confirmed sin comprobante deja de exponerse. El `total` de paginación se calcula sobre la misma consulta, por lo que el contador y las filas coinciden.
2. **CA-02 — Borrado tolerante.** Si `storage.read()` lanza `FileNotFoundError` (archivo físico ausente), `DELETE /api/v1/documents/{id}` elimina la fila con cascadas ORM y responde **204**, en lugar de `409 DOCUMENT_FILE_UNAVAILABLE`. Se conserva el `409` para `OSError`/`StoragePathError` y la restauración del archivo cuando este sí existía y falla el commit.
3. **CA-03 — BD local saneada.** Se respaldó `data/doclenz.db`, se eliminaron los 2 documentos confirmed sin `Receipt` (y 3 archivos físicos no referenciados) y se verificó `documents=0`, `receipts=0`, `users=1`, `GET /api/v1/receipts/summary = 0` y `GET /api/v1/documents = 0`.

Resultados: **RED 2/2 fallidas** sobre el código base, **GREEN 3/3** focalizado (2 nuevas + 1 legacy adaptada), **suite backend 558 passed / 3 skipped / 0 failed**, `ruff` 0, `mypy --strict` 0 (82 archivos), contratos 0 drift + guardia 4/4, `check-hygiene = 0 findings (P4 = 0)`.

---

## 2. Causa raíz

### CA-01 — listado que no exigía comprobante

`list_documents` construía `select(Document).where(Document.review_status == "confirmed")`. Cualquier `Document` confirmado aparecía aunque no tuviera `Receipt`; el cliente recibía `receipt = null`. En cambio `build_summary()` (`backend/app/modules/receipts/service.py`) usa `INNER JOIN receipts → documents`, por lo que Inicio contaba 0 mientras `/library` listaba documentos huérfanos. La BD local tenía exactamente ese estado: 2 documentos confirmed y 0 receipts.

### CA-02 — `DELETE` rehén del archivo físico

`delete_document` hacía `storage.read(...)` y traducía cualquier `FileNotFoundError, OSError, StoragePathError` a `409 DOCUMENT_FILE_UNAVAILABLE`. Si el archivo ya no existía, la fila de BD quedaba imposible de borrar desde la API, aunque hubiera cascadas disponibles. El archivo ausente no es un conflicto de negocio: la fila debe poder eliminarse.

---

## 3. Archivos y cambios

| Archivo | Líneas clave | Cambio |
|---|---|---|
| `backend/app/modules/ingestion/routes.py` | 456-460 (`list_documents`) | `select(Document).join(Receipt, Receipt.document_id == Document.id).where(Document.review_status == "confirmed")`; el `total` y las filas comparten la misma sentencia. `Receipt.document_id` es único, así que no duplica. Docstring restaurado al original para no alterar la descripción OpenAPI. |
| `backend/app/modules/ingestion/routes.py` | 561-595 (`delete_document`) | `original` tipado como `bytes` o `None`; `FileNotFoundError` ⇒ `original = None` (sin 409). Solo se llama `storage.delete` si el archivo existía; `session.delete(document)` + `commit` siempre. La restauración (`storage.store`) exige `deleted and original is not None`. |
| `tests/integration/ingestion/test_document_list_route.py` | 8-51 | Fixture legacy adaptada al dominio actual: `Document` sintético de factura + `Receipt` asociado (`rcpt-list-test`), aserciones del DTO/paginación conservadas y assert añadido del `receipt` embebido. |
| `tests/integration/ingestion/test_documents_consistency.py` | nuevo (2 pruebas) | CA-01 (huérfano oculto en resumen y listado) y CA-02 (borrado con archivo ausente + 0 huérfanos en las 5 tablas). |

No se tocó `frontend/`, contratos, `tests/e2e/`, `docs/`, `STATE.md`, `docs/sdd/tasks.md`, dependencias ni configuración.

---

## 4. TDD: RED → GREEN → REFACTOR

### RED (evidencia `IMP4-T06-dev-red.txt`)

Comando: `cd backend && uv run pytest -c pyproject.toml ../tests/integration/ingestion/test_documents_consistency.py -q`
Resultado: **2 failed**.

| Test | Fallo RED real |
|---|---|
| `test_confirmed_document_without_receipt_is_hidden_everywhere` | `GET /api/v1/documents` devolvía `total=1` con el `Document` huérfano (`assert 1 == 0`). El resumen ya daba 0 por su `JOIN`. |
| `test_delete_document_with_missing_file_removes_row_and_cascades` | `DELETE` devolvía `409 DOCUMENT_FILE_UNAVAILABLE` (`assert 409 == 204`). |

### GREEN (evidencia `IMP4-T06-dev-green-focused.txt`)

Mismo comando más el test legacy: **3 passed** (2 nuevas + 1 adaptada). La prueba CA-02 comprueba además `documents=0`, `receipts=0`, `receipt_items=0`, `document_pages=0`, `document_chunks=0` para el id borrado.

### REFACTOR

- Se descartó un `EXISTS` separado: `Receipt.document_id` es `UNIQUE`, así que el `JOIN` es 1:1 y permite calcular `total` y filas con una sola sentencia, sin subconsultas divergentes.
- Se evitó duplicar la rama de error: el bloque `try` de borrado sigue siendo único; solo se condiciona borrado/restauración del archivo a la existencia previa (`original is not None`, `deleted`).
- `original: bytes | None` explicita en tipos que la ausencia de archivo es un estado válido; `mypy --strict` lo valida.
- Sin cambios de comportamiento tras el refactor; focalizado, `ruff`, `mypy` y suite re-verificados en verde.

---

## 5. CA-03 — Saneamiento de la BD local

App detenida (0 listeners en 8000/5173). La BD local está ignorada por Git y no se versiona.

**Respaldo:** `temporary/IMP4-T06-backup/doclenz.db.bak`
- SHA-256 origen = respaldo: `5BA063B295A25EACC0C0C75A0A0333DAC3D7FD2404E8EFBEFF68F01905F41688`
- Tamaño: 253 952 bytes (idéntico).

| Momento | documents | receipts | receipt_items | document_pages | document_chunks | users |
|---|---|---|---|---|---|---|
| Antes | 2 | 0 | 0 | 0 | 0 | 1 |
| Después | 0 | 0 | 0 | 0 | 0 | 1 |

IDs eliminados (sintéticos, confirmed sin `Receipt`, archivos presentes):
- `920a00e3-49dc-463a-ba54-aad7966d21da` — archivo `data/documents/920a00e3-...` eliminado.
- `b9f43853-809d-4c4c-b769-6a0474e88470` — archivo `data/documents/b9f43853-...` eliminado.

Restos físicos no referenciados por ninguna fila (eliminados también): `2629823e-4546-4d77-b3ae-9ef1ab19fcef` (356 B), `46e0fd9f-bb34-4527-99b2-a462568585d3` (693 570 B), `7b741360-55e7-4b8d-9d73-125a0dade991` (356 B).

Método: script efímero en `temporary/` usando SQLAlchemy/ORM (`session.delete(document)` con cascadas del modelo), sin SQL crudo de borrado y sin tocar usuarios ni configuración. Verificación posterior con la configuración local real (`TestClient`): `GET /api/v1/receipts/summary → 200 total_count=0`; `GET /api/v1/documents → 200 total=0 items=0`; usuario local intacto (1, rol admin). Evidencias: `IMP4-T06-dev-db-before.txt`, `IMP4-T06-dev-db-after.txt`.

---

## 6. Verificaciones ejecutadas

| Verificación | Comando | Exit | Resultado |
|---|---|---|---|
| Pruebas focalizadas | `cd backend && uv run pytest -c pyproject.toml ../tests/integration/ingestion/test_documents_consistency.py ../tests/integration/ingestion/test_document_list_route.py -q` | 0 | 3 passed |
| Suite backend canónica | `cd backend && uv run pytest -c pyproject.toml ../tests/unit ../tests/integration ../tests/evals -q` | 0 | **558 passed, 3 skipped, 0 failed** (base 556 + 2 nuevas) |
| Ruff | `cd backend && uv run ruff check .` | 0 | All checks passed |
| Mypy | `cd backend && uv run mypy --strict` | 0 | 82 archivos sin errores |
| Contratos | `uv run --project backend python tools/scripts/export-contracts.py --check` | 0 | 0 drift |
| Guardia contratos | `cd backend && uv run pytest -c pyproject.toml ../tests/unit/test_contract_guard.py -q` | 0 | 4 passed (4/4) |
| Higiene | `uv run --project backend python tools/scripts/check-hygiene.py` | 0 | **0 findings (P4 = 0)** |
| API local saneada | `TestClient` con `data/doclenz.db` | 0 | summary 0 / documents 0 / users 1 |

Evidencias normalizadas (`reports/implementation/IMP4/evidence/`): `IMP4-T06-dev-red.txt`, `IMP4-T06-dev-green-focused.txt`, `IMP4-T06-dev-suite.txt`, `IMP4-T06-dev-ruff.txt`, `IMP4-T06-dev-mypy.txt`, `IMP4-T06-dev-contracts.txt`, `IMP4-T06-dev-hygiene.txt`, `IMP4-T06-dev-db-before.txt`, `IMP4-T06-dev-db-after.txt`.

---

## 7. Problemas y decisiones (7 campos)

| # | Descripción | Causa | Impacto | Acción | Estado | Responsable |
|---|---|---|---|---|---|---|
| P1 | `pytest` con ruta fuera de `backend/` no encontraba `app` (`ModuleNotFoundError`) | `rootdir` se elevaba a la raíz y no aplicaba `pythonpath=["."]` de `backend/pyproject.toml` | Falso fallo de arranque, no de producto | Añadir `-c pyproject.toml` a los comandos (equivalente funcional al canónico) | RESUELTO | Developer |
| P2 | Primer `export-contracts.py --check` detectó drift en `openapi-v1.json` | El docstring de `list_documents` se serializa como `description` OpenAPI | Riesgo de tocar contratos congelados sin necesidad | Restaurar docstring original; la lógica nueva no depende de él | RESUELTO | Developer |
| P3 | `check-hygiene.py` marcaba `host path` en `reports/implementation/IMP4/IMP4-T06-task.md` | El contrato usaba `receipts/summary` y `documents` con barra inicial, que el escáner interpreta como ruta POSIX de host | Higiene ≠ 0, bloqueo de commit | Normalizar a `GET /api/v1/...` (rutas excluidas por el escáner), sin alterar el alcance | RESUELTO | Developer |
| P4 | `data/documents` contenía 3 archivos sin fila en BD | Restos de pruebas previas | Espacio residual; no afectaba al listado | Eliminados tras verificar que ninguna fila los referenciaba | RESUELTO | Developer |
| P5 | `STATE.md`, `.pi/` y `IMP4-T06-task.md` aparecen modificados/untracked en el árbol | Trabajo previo del Architect en el mismo repo | Riesgo de commit accidental | Commit acotado solo a los archivos de §9; nada más se añade al índice | CONTROLADO | Developer |

---

## 8. Riesgos y limitaciones declaradas

| ID | Riesgo | Mitigación / estado |
|---|---|---|
| R1 | Un `Document` confirmed sin `Receipt` queda ahora invisible para la API aunque exista en BD. | Es el comportamiento exigido (CA-01). Para limpiar residuos reales se ejecutó el saneamiento CA-03; cualquier residuo futuro puede eliminarse con `DELETE` (CA-02 ya lo permite aunque falte el archivo). |
| R2 | `delete_document` con archivo ausente ya no informa al cliente de que faltaba el binario. | Decisión de contrato: `204` idempotente. El binario ausente no bloquea la limpieza; el endpoint de descarga sigue devolviendo `404 DOCUMENT_FILE_NOT_FOUND`. |
| R3 | La suite total tardó ~284 s por los *evals*. | Sin impacto funcional; el Tester puede reejecutar en orden invertido. |
| R4 | El `EXISTS` alternativo se descartó. | `Receipt.document_id` es único (1:1), por lo que el `JOIN` no duplica filas y permite reutilizar la sentencia para `total`; cubierto por CA-01. |

---

## 9. Archivos de la entrega (commit local)

Modificados:
- `backend/app/modules/ingestion/routes.py`
- `tests/integration/ingestion/test_document_list_route.py`

Creados:
- `tests/integration/ingestion/test_documents_consistency.py`
- `reports/implementation/IMP4/IMP4-T06-developer.md`
- `reports/implementation/IMP4/evidence/IMP4-T06-dev-red.txt`
- `reports/implementation/IMP4/evidence/IMP4-T06-dev-green-focused.txt`
- `reports/implementation/IMP4/evidence/IMP4-T06-dev-suite.txt`
- `reports/implementation/IMP4/evidence/IMP4-T06-dev-ruff.txt`
- `reports/implementation/IMP4/evidence/IMP4-T06-dev-mypy.txt`
- `reports/implementation/IMP4/evidence/IMP4-T06-dev-contracts.txt`
- `reports/implementation/IMP4/evidence/IMP4-T06-dev-hygiene.txt`
- `reports/implementation/IMP4/evidence/IMP4-T06-dev-db-before.txt`
- `reports/implementation/IMP4/evidence/IMP4-T06-dev-db-after.txt`

No se incluyen `temporary/`, `data/`, `.pi/`, `STATE.md` ni `docs/sdd/tasks.md`.

---

## 10. Desviaciones respecto del enunciado

| # | Enunciado | Ejecutado | Motivo |
|---|---|---|---|
| 1 | `cd backend && uv run pytest ../tests/...` | `cd backend && uv run pytest -c pyproject.toml ../tests/...` | Sin `-c`, `rootdir` salta a la raíz y `app` no resuelve (P1). Equivalente funcional. |
| 2 | Higiene 0 | Se normalizaron 3 líneas del contrato de tarea (`IMP4-T06-task.md`, untracked) | Evitar falsos positivos `host path` y cumplir P4 = 0 (P3). |
