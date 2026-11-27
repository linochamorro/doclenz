# IMP4-T02 — Reporte del Tester independiente

**Tarea:** `IMP4-T02` — Contratos OpenAPI/TS + Barra de progreso + `DropZone` limpio + Visor lectura/edición con imagen
**Bloque:** `P-05-IMP4` · **Criterios:** `CA-04`, `CA-05`, `CA-06` · **Riesgo:** 2
**Fecha:** `2026-11-26` · **Harness:** Pi (`agentScope: "project"`)
**Rol:** Tester independiente (sin edición de `backend/`, `frontend/` ni `tests/`; solo verificación)

---

## 1. Veredicto por criterio

| Criterio | Veredicto | Evidencia clave |
|---|---|---|
| **CA-04** Contratos OpenAPI/TS sin drift | `PASSED` | `export-contracts.py --check = 0`; `test_contract_guard.py` 4/4 |
| **CA-05** `DropZone` + progreso + draft + ilegal (≥ 8 pruebas) | `PASSED` | 18 pruebas en `imp4-t02-progreso-navegacion.test.tsx` (18/18); ≥ 8 cumplido con holgura |
| **CA-06** Visor `confirmed` lectura/edición con imagen (≥ 8 pruebas) | `PASSED` | 13 pruebas en `imp4-t02-visor-diseno.test.tsx` (13/13); ≥ 8 cumplido con holgura |

**Veredicto final:** `PASSED` (todos los criterios PASS, suite frontend 202/202, 0 failed).

---

## 2. Metodología aplicada

- Independencia total: no se editó `backend/`, `frontend/` ni `tests/`. Se verificó contra los criterios del SDD/paquete, no contra la interpretación del implementador.
- Datos 100 % sintéticos en todas las pruebas.
- Re-colect y reejecución real por `archivo::test` sin duplicar conteos.
- Ninguna aserción de ausencia usada como único soporte de PASSED donde el requisito exige efecto real (las ausencias validadas, ej. "no Descargar original" en draft, son requisitos explícitos del criterio y van acompañadas de aserciones de presencia).
- Salidas normalizadas: P4 = 0 (cero rutas absolutas de host, cero `/@fs/`, cero secretos).
- Teardown: `vitest run` y `pytest` finalizan por sí solos; 0 procesos ni puertos propios dejados activos; nada escrito en `%TEMP%`; `temporary/` intacto (G-11).

---

## 3. CA-04 — Contratos regenerados sin drift y guardia 4/4

**Veredicto: `PASSED`**

Ejecutado desde `<PROJECT_ROOT>/backend/` con el venv del proyecto:

```
export-contracts.py --check
-> Contratos sincronizados y hashes validos
EXIT_CODE=0
```

- Sin drift en `docs/architecture/openapi-v1.json`, `frontend/src/shared/api/schema.ts` y `docs/architecture/contracts-manifest.json`.
- Advertencia pre-existing de FastAPI (`duplicate Operation ID delete_document`) informada por el implementador; no afecta a `--check` ni a los contratos generados.

Guardia SHA-256 (`tests/unit/test_contract_guard.py`, 4 tests):

```
tests/unit/test_contract_guard.py::test_current_contract_artifacts_match_manifest PASSED
tests/unit/test_contract_guard.py::test_guard_rejects_mutated_openapi_bytes PASSED
tests/unit/test_contract_guard.py::test_guard_rejects_mutated_typescript_bytes PASSED
tests/unit/test_contract_guard.py::test_sha256_is_calculated_from_exact_read_bytes PASSED
4 passed in 0.15s
EXIT_CODE=0
```

Guardia: **4/4** ✅. Rechaza mutación de bytes OpenAPI y TypeScript y valida que el SHA-256 se calcula sobre los bytes exactos leídos.

---

## 4. CA-05 — `DropZone` con botón estilizado, barra de progreso real, draft e ilegal (≥ 8 pruebas)

**Veredicto: `PASSED`**

Archivo reejecutado por `archivo::test`:

```
vitest run tests/frontend/imp4-t02-progreso-navegacion.test.tsx
Test Files  1 passed (1)
Tests  18 passed (18)
EXIT_CODE=0
```

**Desglose aritmético (sin duplicar):**
- Pruebas 1–5: botón «Seleccionar archivo» con `<input type="file">` oculto asociado, barra `role="progressbar"` con `aria-valuenow`/mín/máx y porcentaje, fase OCR al 100 %, advertencia multiuso, rechazo cliente > 50 MB.
- Pruebas 6–10: envío de `review_status: "draft"` en `FormData` (201 → navegación al visor), `422 UNREADABLE_RECEIPT` → `/unreadable-review` con `File` en memoria (sin BD), `422 NOT_A_RECEIPT` y `415` con rechazo claro, fases reales de subida/procesamiento.
- Pruebas 11–18: vista de archivo ilegible — alerta de cabecera, imagen local (`URL.createObjectURL`) + nombre, botones «Volver a cargar» y «Volver a Biblioteca», navegación a `/library`, recarga 201 → visor, recarga `UNREADABLE_RECEIPT` → misma vista conservando `File`, error sin clave de archivo, botón deshabilitado con `aria-busy` durante re-envío.

**Total CA-05:** 18 pruebas, 18 pasadas, 0 fallidas ≥ 8 ✅.
Aserciones de efecto real comprobadas: `form.get("review_status") === "draft"`, `storeMock` invocado con el `File`, `navigateMock` con `/unreadable-review?file=` y `/library`, `updateReceipt`/`deleteDocument` invocados, progreso con `aria-busy`.

---

## 5. CA-06 — Visor `confirmed`: imagen/PDF real, pestaña `Imagen | Texto OCR`, solo lectura, `Descargar original`, `Editar`/`Eliminar` → `/library` (≥ 8 pruebas)

**Veredicto: `PASSED`**

Archivo reejecutado por `archivo::test`:

```
vitest run tests/frontend/imp4-t02-visor-diseno.test.tsx
Test Files  1 passed (1)
Tests  13 passed (13)
EXIT_CODE=0
```

**Desglose aritmético (sin duplicar):**
- Pruebas 1–6: borrador — banner de estado, **no** «Descargar original», columna derecha en edición con inputs y tabla de ítems, «Añadir ítem» con clase `button-add-item`, «Eliminar» y «Guardar` en misma línea (`.action-line`), «Guardar» invoca `useUpdateReceipt`.
- Pruebas 7–10: confirmado — «Descargar original» en cabecera, columna derecha solo lectura (0 inputs tipo `textbox`), «Editar» activa modo edición (aparece «Añadir ítem»), «Eliminar» con `alertdialog` → `deleteDocument("doc-confirmed")` → navegación a `/library`.
- Pruebas 11–13: pestañas `Imagen | Texto OCR` (`role="tab"`), selector de página cuando `page_count > 1`, traducción ES/EN.

**Total CA-06:** 13 pruebas, 13 pasadas, 0 fallidas ≥ 8 ✅.
Aserciones de efecto real comprobadas: clics sobre «Editar»/«Eliminar», invocación de mutaciones mocks, redirección `navigateMock` a `/library`, renderizado de pestañas y tabla de ítems.

---

## 6. Suite frontend completa

```
vitest run (desde <PROJECT_ROOT>/frontend)
Test Files  29 passed (29)
Tests  202 passed (202)
EXIT_CODE=0
```

**Resultado: `0 failed`** ✅. Consistencia aritmética: línea base 189 tests / 28 archivos + 13 tests del nuevo archivo de visor = 202 tests / 29 archivos; el archivo de progreso/navegación (18 tests) ya estaba incluido en la línea base de 189.

Calidad de código reportada por el implementador/designer y verificada en evidencias: `tsc --noEmit` 0 errores, `eslint src` 0 errores, `vite build` 0 errores.

---

## 7. Higiene

```
check-hygiene.py
-> check-hygiene: 0 findings (P4=0, no secrets or prohibited indexed files)
EXIT_CODE=0
```

**P4 = 0** ✅. Este reporte usa únicamente rutas relativas/`<PROJECT_ROOT>`.

---

## 8. Evidencias de referencia

- `reports/implementation/IMP4/evidence/IMP4-T02-contracts-check.txt` — `export-contracts.py --check = 0`
- `reports/implementation/IMP4/evidence/IMP4-T02-frontend-tests.txt` — suite frontend del implementador (189/189)
- `reports/implementation/IMP4/evidence/IMP4-T02-quality-checks.txt` — tsc/eslint/vite build en 0
- `reports/implementation/IMP4/evidence/IMP4-T02-hygiene.txt` — check-hygiene 0 findings
- `reports/implementation/IMP4/evidence/IMP4-T02-designer-frontend-tests.txt` — suite frontend del diseñador (202/202)
- `reports/implementation/IMP4/evidence/IMP4-T02-designer-quality-checks.txt` — tsc/eslint/vite build en 0
- `reports/implementation/IMP4/evidence/IMP4-T02-designer-hygiene.txt` — check-hygiene 0 findings

---

## 9. Conclusión

Todos los criterios de aceptación de `IMP4-T02` se verifican como `PASSED`:

- **CA-04:** contratos sin drift (`--check = 0`) y guardia SHA-256 `4/4`.
- **CA-05:** `DropZone` estilizado con barra de progreso real; flujo `draft` (sin *Descargar original*, *Añadir ítem* remarcado, *Eliminar*/*Guardar* debajo); archivo ilegible con vista previa local + alerta + *Volver a cargar* sin guardar en BD — 18 pruebas ≥ 8.
- **CA-06:** visor `confirmed` con imagen/PDF real a la izquierda, pestaña `Imagen | Texto OCR`, datos solo lectura a la derecha, *Descargar original* en cabecera, *Editar*/*Eliminar* (redirige a `/library`) al final — 13 pruebas ≥ 8.

Suite frontend: **202/202, 0 failed**. Contratos y guardia: **verdes**. Higiene: **P4 = 0**.

El entregable queda en `reports/implementation/IMP4/IMP4-T02-tester.md`. Pendiente al cierre del bloque: commit local del implementador en `main` (sin `git push`) y continuación con `IMP4-T03`.
