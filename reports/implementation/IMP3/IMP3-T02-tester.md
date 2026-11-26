# IMP3-T02 — Tester (verificación independiente)

**Bloque:** `P-05-IMP3` · **Tarea:** `IMP3-T02` · **Rol:** Tester (independiente)
**Proyecto:** `<PROJECT_ROOT>` (ruta del host solo en memoria del agente; en el reporte y evidencias se usa `<PROJECT_ROOT>` / `<VENV>`)
**Fecha:** `2026-11-25` · **Datos:** 100 % sintéticos · **P4 = 0**

---

## 1. Método de verificación

No se editó código de producto (`backend/`, `frontend/`), pruebas permanentes (`tests/`) ni snapshots. Se reejecutó de forma independiente sobre la rama `main` (commit base `28acf8a`, sin push):

1. `export-contracts.py --check` (propia ejecución).
2. `pytest tests/unit/test_contract_guard.py` (propia ejecución).
3. `vitest run` suite frontend completa (propia ejecución).
4. Re-colecto aritmético de `tests/frontend/imp3-t02.test.tsx` por `archivo::test` (vitest `--reporter=verbose`).
5. `tsc --noEmit`, `eslint src`, `vite build` (propia ejecución).
6. `check-hygiene.py` tras cada escritura de evidencia (propia ejecución).

Evidencias propias en `reports/implementation/IMP3/evidence/` (prefijo `IMP3-T02-tester-evidence-*`). Se verificó el TDD cronológico `RED → GREEN → REFACTOR` reportado por el desarrollador (RED: ruta `/import-review` inexistente, componente ausente, claves faltantes; GREEN: 13/13 pasan) sin excepción `G-9` registrada en `task.md` — no aplica.

---

## 2. Veredicto por criterio

| Criterio | Requisito | Resultado | Veredicto |
|---|---|---|---|
| **CA-03** | `export-contracts.py --check = 0` y guardia SHA-256 `4/4` | `0` sin drift; `4 passed` | **PASSED** |
| **CA-04** | `DropZone` tope 1 doc + advertencia multi-archivo; `ImportFolderDialog` límites 200/50 MB/512 MB/5 niveles; ≥ 5 pruebas frontend | 6 pruebas CA-04 (1..6), todas PASSED | **PASSED** |
| **CA-05** | `/import-review` abierto al finalizar lote; estado por archivo (`Editar` en OK; `Aceptar`+`Editar` en alertas; motivo en ilegibles/fallidos); paridad ES/EN + WCAG AA; ≥ 6 pruebas frontend + suite `0 failed` | 7 pruebas CA-05 (7..13), todas PASSED; suite 171 passed / 0 failed | **PASSED** |

**Dictamen global: `PASSED` en los 3 criterios (CA-03, CA-04, CA-05). No hay fallos bloqueantes.**

---

## 3. Evidencia de re-ejecución (arí­tmética real, sin duplicar conteos)

### 3.1 Contratos OpenAPI/TS (CA-03)

**`export-contracts.py --check`** → `Contratos sincronizados y hashes válidos`, `EXIT 0`. Drift = 0.

**Guardia SHA-256 `tests/unit/test_contract_guard.py`** → 4/4:

```
tests/unit/test_contract_guard.py::test_current_contract_artifacts_match_manifest PASSED
tests/unit/test_contract_guard.py::test_guard_rejects_mutated_openapi_bytes PASSED
tests/unit/test_contract_guard.py::test_guard_rejects_mutated_typescript_bytes PASSED
tests/unit/test_contract_guard.py::test_sha256_is_calculated_from_exact_read_bytes PASSED
4 passed in 0.08s
EXIT 0
```

Artefactos verificados: `docs/architecture/openapi-v1.json` (`FolderImportResponse.imported_items` + schema `FolderImportSuccessItem` con `document_id`, `name`, `receipt_type`, `receipt_number`, `validation_warnings`; campos existentes intactos), `frontend/src/shared/api/schema.ts` regenerado, `docs/architecture/contracts-manifest.json` hashes actualizados, `frontend/src/shared/api/v1-planned-types.ts` (`ImportFolderSuccessItem`, `ImportFolderSummary.imported_items`).

Evidencia: `evidence/IMP3-T02-tester-evidence-export-contracts-check.txt`, `evidence/IMP3-T02-tester-evidence-contract-guard.txt`.

### 3.2 Suite frontend completa (CA-04 / CA-05)

**`vitest run`** (independiente):

```
Test Files  27 passed (27)
      Tests  171 passed (171)
   0 failed
```

Suite frontend: **171 passed / 0 failed**. También pasan como parte de ella: `no-gradients.test.ts` (escanea todo `src/` incluido `ImportReviewView.tsx` y `styles.css` — cero gradientes), `f05-t01-a11y.test.tsx` (focus trap de diálogos, sin muletas) e `i18n.test.tsx`.

Evidencia: `evidence/IMP3-T02-tester-evidence-vitest-full.txt`.

### 3.3 Re-colecto aritmético de `tests/frontend/imp3-t02.test.tsx` (vitest `--reporter=verbose`)

```
Test Files  1 passed (1)
      Tests  13 passed (13)
```

Desglose por criterio:

**CA-04 — 6 pruebas (requiere ≥ 5):** ✓
1. tarjeta "Solo se sube 1 documento por vez" (ES)
2. tarjeta "Only 1 document is uploaded at a time" (EN)
3. soltar varios archivos: `role="alert"` visible ("Se detectaron 2 archivos … solo se cargará el primero"), `onFile` 1 vez con `files[0]`
4. soltar un archivo: sin alerta, se procesa ese archivo
5. `ImportFolderDialog` muestra "Hasta 200 archivos · 50 MB por archivo · 512 MB en total por lote · hasta 5 niveles de subcarpetas" (ES)
6. mismo aviso en inglés (EN)

**CA-05 — 7 pruebas (requiere ≥ 6):** ✓
7. sin lote en `sessionStorage`: estado vacío + botón a Biblioteca
8. resumen del lote + cada ítem: "Cargado correctamente" y **solo `Editar`** (sin `Aceptar`) en correcto; badge "Con alertas de validación", texto de alerta, `Aceptar` + `Editar` en ítem con advertencias
9. `Aceptar` marca el ítem como "Autorizado en la revisión"
10. omitidos/fallidos muestran motivo traducido (formato no admitido / ilegible)
11. `Editar` enlaza a `/documents/:id` (ruta de 1 segmento)
12. "Volver a Biblioteca" navega a `/library`
13. paridad ES/EN de claves `view.importReview.*` (claves `es`/`en` tipadas, no vacías; render EN: "Batch review", "Files found: 4", "With validation warnings", "Accept …")

Ninguna prueba es aserción de ausencia aislada: las ausencias (p. ej. sin `Aceptar` en fila correcta) van acompañadas de aserciones positivas del comportamiento exigido (badge, botón `Editar`, texto de alerta, enlace al visor).

Evidencia: `evidence/IMP3-T02-tester-evidence-vitest-imp3-t02.txt`.

### 3.4 Calidad e higiene (propia ejecución)

| Comando | Resultado |
|---|---|
| `tsc --noEmit` (frontend) | 0 errors, EXIT 0 |
| `eslint src` (frontend) | 0 errors, EXIT 0 |
| `vite build` (frontend) | built OK, EXIT 0 |
| `check-hygiene.py` | 0 findings (P4 = 0), EXIT 0 |

Evidencia: `evidence/IMP3-T02-tester-evidence-{tsc,eslint,build,check-hygiene}.txt`.

Nota sobre backend: `IMP3-T02` no toca código de backend (solo contratos generados desde `app.openapi()`); el suite backend ya fue verificado en `IMP3-T01` (497 passed / 3 skipped / 0 failed, ambos órdenes) y no hay cambios laterales en esta tarea. Los contratos fueron validados con `--check = 0` y guardia 4/4 arriba.

---

## 4. Teardown y límites

- 0 procesos/puertos propios activos tras las ejecuciones (vitest/tsc/eslint/build son de un solo disparo; no se dejó servidor en 8000/5173).
- 0 escrituras en `%TEMP%`; evidencias solo en `reports/implementation/IMP3/evidence/`.
- `temporary/` intacto (no se borró, G-11); sin `git push` ni remoto (G-12); sin APIs LLM reales (G-5); sin dependencias nuevas (G-8); sin Docker (G-7).
- Todo con datos 100 % sintéticos (`File` sintéticos, `sessionStorage` acotada `doclenz.importReviewBatch`, lote mixto sintético).

---

## 5. Dictamen

| Criterio | Veredicto |
|---|---|
| CA-03 Contratos OpenAPI/TS sin drift + guardia 4/4 | **PASSED** |
| CA-04 Topes en UI (`DropZone` + `ImportFolderDialog`, ≥ 5 pruebas) | **PASSED** |
| CA-05 Página `/import-review` (≥ 6 pruebas + suite `0 failed`) | **PASSED** |

**Resultado global de `IMP3-T02`: `PASSED`.** Se puede continuar hacia `IMP3-T03` (Gate E2E Human-Like y DoD de bloque).

Ruta del reporte: `reports/implementation/IMP3/IMP3-T02-tester.md`
