# IMP4-T06 · Tester Report — verificación independiente

- **Tarea:** `IMP4-T06` · **Bloque:** `P-05-IMP4` (post-cierre) · **Riesgo:** 2
- **Rol:** Tester independiente (sesión hija separada) · **Fecha:** `2026-11-28`
- **HEAD verificado:** `a0d756e` (`a0d756e68d7b15bd581a60c91ca36b260742dce6`) · **Base:** `fe10fc9`
- **Raíz verificada con `git rev-parse --show-toplevel`:** correcta.
- **Datos:** 100 % sintéticos · **P4 = 0** · App y servidores detenidos durante la inspección de BD.

---

## 1. Alcance del commit

`git diff --name-only HEAD~1 HEAD` devuelve **13 archivos**, todos dentro del alcance autorizado:

- Producto: `backend/app/modules/ingestion/routes.py`.
- Pruebas: `tests/integration/ingestion/test_document_list_route.py` (adaptada) y `tests/integration/ingestion/test_documents_consistency.py` (nueva, 2 pruebas).
- Reporte/evidencias del Developer: `IMP4-T06-developer.md` + 9 `IMP4-T06-dev-*.txt`.

`git diff HEAD~1 HEAD -- frontend tests/e2e docs/sdd` → **salida vacía**. Sin cambios laterales ni en contratos, dependencias o configuración. `STATE.md`, `.pi/` y `IMP4-T06-task.md` aparecen fuera del commit (trabajo previo del Architect; no forman parte de `a0d756e`).

**Resultado: PASSED.**

---

## 2. Criterios de aceptación

| ID | Criterio verificado | Evidencia | Dictamen |
|---|---|---|---|
| `CA-01` | `Document` confirmed sin `Receipt` no aparece en `GET /api/v1/receipts/summary` ni en `GET /api/v1/documents`; el listado con `Receipt` sí aparece (control positivo) | `test_documents_consistency.py` + `test_document_list_route.py`; 3 passed; diff `JOIN receipts` | **PASSED** |
| `CA-02` | `DELETE /api/v1/documents/{id}` con archivo ausente → 204 y cascadas en 0 (documents/receipts/receipt_items/document_pages/document_chunks) | Prueba crea por subida real, confirma `Receipt`, borra archivo físico y verifica 5 conteos = 0; diff de `delete_document` | **PASSED** |
| `CA-03` | BD local saneada: 0 documentos/receipts/huérfanos, 1 usuario admin intacto; respaldo disponible | Consulta SQLite `mode=ro` actual vs `temporary/IMP4-T06-backup/doclenz.db.bak` | **PASSED** |
| `CA-04` | TDD RED→GREEN, suites backend/frontend/E2E y DoD en 0, higiene 0 (P4 = 0), teardown 0 | Evidencias `IMP4-T06-tester-*`; RED del Developer 2 failed | **PASSED** |

### 2.1 CA-01 / CA-02 — efecto real, no aserción de ausencia

- **CA-01:** el escenario inserta un `Document` confirmed **sin** `Receipt` y exige `total_count = 0` y `total = 0 / items = []`. El control positivo vive en la prueba legacy adaptada: un `Document` **con** `Receipt` sintético devuelve `total = 1` e incluye `item["receipt"]["id"]`. Así se descarta que el listado se haya vaciado de forma indiscriminada.
- **CA-02:** la prueba crea el documento por `POST /api/v1/documents` (201), **asserta que la fila `Receipt` existe**, elimina el archivo físico y exige `DELETE → 204`; después cuenta 0 filas en las cinco tablas. Los modelos declaran cascadas ORM (`Document.receipt`, `Receipt.items`, `pages`, `chunks`) y el engine activa `PRAGMA foreign_keys=ON`.
- **TDD:** `IMP4-T06-dev-red.txt` muestra **2 failed** reales antes del cambio: `assert 1 == 0` (listado huérfano) y `assert 409 == 204` (DELETE). GREEN focalizado: 3 passed. Cronología válida.

Comando focalizado re-ejecutado:

```text
cd backend && uv run python -m pytest ../tests/integration/ingestion/test_documents_consistency.py ../tests/integration/ingestion/test_document_list_route.py -q
→ 3 passed, 1 warning (3.97 s)
```

> Nota de ejecución (no defecto): `uv run pytest` sin `-m` no añade `backend/` a `sys.path` y falla con `ModuleNotFoundError: app`. Se usó `uv run python -m pytest`, equivalente funcional al comando canónico del proyecto.

---

## 3. CA-03 — BD local antes/después

Consulta **solo lectura** (`mode=ro`), sin arrancar servidores y sin modificar la BD:

| Momento | documents | receipts | receipt_items | document_pages | document_chunks | users | role admin | huérfanos confirmed |
|---|---|---|---|---|---|---|---|---|
| Antes (respaldo) | 2 | 0 | 0 | 0 | 0 | 1 | 1 | 2 |
| Después (actual) | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 0 |

- Respaldo `temporary/IMP4-T06-backup/doclenz.db.bak` presente, 253 952 bytes, SHA-256 `5BA063B295A25EACC0C0C75A0A0333DAC3D7FD2404E8EFBEFF68F01905F41688`.
- El respaldo reproduce de forma independiente el estado defectuoso (2 huérfanos); la BD actual queda en 0/0.
- Usuario admin conservado (1); sin tocar usuarios ni configuración. BD ignorada por Git y no modificada por el Tester.

---

## 4. Suites y DoD (CA-04)

| Verificación | Resultado |
|---|---|
| Backend canónico (`unit integration evals`) | **558 passed, 3 skipped, 0 failed** (266.29 s) |
| Backend invertido (`evals integration unit`) | **558 passed, 3 skipped, 0 failed** (259.51 s) |
| Frontend (`pnpm test -- --run`) | **238/238 passed**, 32 archivos, 0 failed |
| Typecheck / Lint / Build | exit 0 / 0 / 0 |
| Ruff / Mypy `--strict` | All checks passed / 82 archivos sin errores |
| Contratos `--check` | 0 drift; guardia SHA-256 **4/4** |
| Higiene | **0 findings (P4 = 0)** |

**Aritmética:** backend base 556 passed + 2 pruebas nuevas = **558 passed**; 3 skipped constantes. El orden invertido da el mismo conteo → sin dependencia de orden.

---

## 5. Gate E2E Human-Like

```text
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
→ 44 passed, 0 failed (216.17 s)
```

42 escenarios `S00..S42` + `S30` + `test_e2e_screenshots` = **44/44**. Arranque real de API (8000) y UI (5173) por el arnés, sin rutas de red simuladas, teardown automático. Se respaldaron y restauraron `reports/implementation/IMP2/evidence/` (26 archivos) e `IMP/evidence/` (47 archivos): comparación de hashes **IDENTICAL**, `git status` de esas rutas y `docs/images` vacío.

---

## 6. Higiene y teardown

- `check-hygiene.py` → **0 findings (P4 = 0)** tras las escrituras de evidencia.
- Listeners en 8000/5173: **0**. Procesos propios activos: **0**.
- `temporary/` no se borró (G-11); pasó de 49 a 65+ entradas por scratch del Tester.
- `docs/images` sin cambios; sin `git push` (0 remotos); sin commit del Tester; 0 evidencias en `%TEMP%` (solo la base automática de pytest, ajena a esta tarea).

---

## 7. Fallos (formato de 7 campos)

Sin fallos bloqueantes ni observaciones que impidan el cierre.

| # | Descripción | Causa | Impacto | Acción | Estado | Responsable |
|---|---|---|---|---|---|---|
| — | Ninguno | — | — | — | — | — |

---

## 8. Dictamen

**CONFORME / PASSED** — `CA-01`, `CA-02`, `CA-03` y `CA-04` verificados de forma independiente con efecto real, suites backend canónica/invertida en 0 failed, frontend 238/238, Gate E2E 44/44, DoD estático y contratos en 0, BD local saneada (2→0 huérfanos, 1 usuario), higiene P4 = 0 y teardown completo.
