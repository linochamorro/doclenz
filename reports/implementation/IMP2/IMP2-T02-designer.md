# IMP2-T02 — Entrega del Designer (Visor limpio y re-extracción)

- **Tarea:** `IMP2-T02` — Contratos + Visor limpio + botón «Re-extraer datos» · **Bloque:** `P-05-IMP2`.
- **Criterio atendido:** `CA-05` (≥ 8 pruebas frontend y suite frontend con 0 fallos). `CA-04` (contratos) pertenece al Developer/Tester.
- **Rol:** Designer. No emite dictamen de verificación: competencia del Tester en `IMP2-T02-tester.md`.
- **Fecha:** `2026-11-24` · **Estado:** `DONE` · **Higiene:** `check-hygiene.py = 0` tras cada escritura de evidencia (P4 = 0).
- **Datos:** 100 % sintéticos. Sin secretos, rutas del host, Docker, LLM reales ni dependencias nuevas.

---

## 1. Resumen ejecutivo

1. **Visor limpio.** Cuando `receipt !== null`, la tarjeta heredada «Campos extraídos» (`viewer-fields`) desaparece por completo del DOM y `ReceiptEditor` («Datos del comprobante») ocupa directamente la columna derecha de `.viewer-grid`, junto al panel de páginas/texto OCR. Los documentos legacy sin comprobante conservan su ficha de campos.
2. **Sincronización.** `DocumentView` deriva `receiptSyncKey` del DTO (`JSON.stringify(detail.receipt)`) y lo usa como `key` del editor: cuando llegan datos nuevos del backend (por ejemplo tras re-extraer), el formulario se remonta con cabecera, emisor, cliente, montos, ítems y alertas vigentes, sin depender de un `useEffect` desactualizado.
3. **Re-extracción.** Nuevo hook `useReextractReceipt(id)` con `POST /api/v1/documents/{id}/reextract` vía `request`, tipado con `DocumentDetailResponse` del `schema.ts` congelado, sin `any` ni mocks en producto. Invalida detalle, listado, resumen y búsquedas reutilizando `invalidateReceiptViews`. La ruta se compone dentro de `hooks.ts` porque `endpoints.ts` queda fuera del ámbito exclusivo de esta tarea.
4. **Botón y estados.** «Re-extraer datos» / «Re-extract data» en la cabecera del editor, con estado normal, carga (`aria-busy` + deshabilitado, «Re-extrayendo…» / «Re-extracting…»), confirmación («Datos re-extraídos.» / «Data re-extracted.») y error traducido («No se pudo re-extraer los datos. Inténtalo de nuevo.» / «The data could not be re-extracted. Please try again.»). Foco visible, `role="status"` y `role="alert"`.
5. **Dirección visual A.** Cero gradientes, tokens semánticos, superficies planas con borde de 1 px, tipografía y ritmo vertical existentes. El grid es de una columna en móvil (390 × 844) y de dos a partir de 768 px (1440 × 900); los controles de re-extracción usan `flex-wrap` y la tabla de ítems `overflow-x-auto`.

---

## 2. Archivos modificados / creados

| Archivo | Cambio |
|---|---|
| `frontend/src/shared/api/hooks.ts` | Nuevo `useReextractReceipt(id)` (mutación `POST .../{id}/reextract`, retorno `DocumentDetailResponse`, invalidaciones). Reutiliza `invalidateReceiptViews`. |
| `frontend/src/features/viewer/DocumentView.tsx` | `ReceiptEditor` movido al interior de `.viewer-grid` como columna derecha; tarjeta `viewer-fields` condicionada a `receipt === null`; `receiptSyncKey` derivado del DTO como `key` del editor. |
| `frontend/src/features/viewer/ReceiptEditor.tsx` | Botón de re-extracción, estados normal/carga/confirmación/error y componente local `ReextractActions` extraído en REFACTOR. |
| `frontend/src/shared/i18n/dictionaries.ts` | 4 claves nuevas (`viewer.receipt.reextract*`) en ES y EN, con paridad tipada. |
| `frontend/src/styles.css` | `.viewer-grid > .receipt-editor`, `.receipt-editor-header` y `.receipt-reextract` (flex-wrap); sin gradientes. |
| `tests/frontend/imp2-t02-clean-viewer.test.tsx` | **Nuevo**, 14 pruebas CA-05 del visor limpio. |
| `tests/frontend/imp2-t02-reextract-hook.test.ts` | **Nuevo**, 2 pruebas del hook y sus invalidaciones. |
| `tests/frontend/imp-t03-receipts-ui.test.tsx` | Mock existente ampliado con `useReextractReceipt` (necesario porque el visor ahora consume el hook). Sin cambios en sus aserciones. |

**No modificados:** `frontend/src/shared/api/schema.ts`, `endpoints.ts`, `client.ts`, `v1-planned-types.ts`, `receiptModel.ts`, `backend/**`, `STATE.md`, `tasks.md`, contratos OpenAPI, `docs/architecture/**`.

---

## 3. Desglose aritmético por re-collect (`CA-05 = N = 16 ≥ 8`)

Re-collect con `pnpm exec vitest run ... --reporter=verbose` sobre los dos archivos nuevos y reejecución posterior; cada línea es `archivo::test`, sin duplicar conteos. Listado completo en `IMP2-T02-ui-green.txt`.

| N.º | `archivo::test` | Resultado |
|---:|---|:---:|
| 1 | `tests/frontend/imp2-t02-clean-viewer.test.tsx::1. no muestra la tarjeta heredada «Campos extraídos» en un comprobante` | ✓ |
| 2 | `tests/frontend/imp2-t02-clean-viewer.test.tsx::2. coloca «Datos del comprobante» en la columna derecha de .viewer-grid` | ✓ |
| 3 | `tests/frontend/imp2-t02-clean-viewer.test.tsx::3. muestra la cabecera del comprobante con valores poblados` | ✓ |
| 4 | `tests/frontend/imp2-t02-clean-viewer.test.tsx::4. muestra emisor, cliente y montos con valores poblados` | ✓ |
| 5 | `tests/frontend/imp2-t02-clean-viewer.test.tsx::5. muestra las alertas de validación del comprobante` | ✓ |
| 6 | `tests/frontend/imp2-t02-clean-viewer.test.tsx::6. muestra la tabla de ítems con las líneas extraídas` | ✓ |
| 7 | `tests/frontend/imp2-t02-clean-viewer.test.tsx::7. ofrece «Re-extraer datos» e invoca la mutación con el id del documento` | ✓ |
| 8 | `tests/frontend/imp2-t02-clean-viewer.test.tsx::8. marca aria-busy y deshabilita el botón mientras re-extrae` | ✓ |
| 9 | `tests/frontend/imp2-t02-clean-viewer.test.tsx::9. muestra confirmación traducida tras una re-extracción correcta` | ✓ |
| 10 | `tests/frontend/imp2-t02-clean-viewer.test.tsx::10. muestra error traducido si falla la re-extracción` | ✓ |
| 11 | `tests/frontend/imp2-t02-clean-viewer.test.tsx::11. refresca campos, ítems y alertas cuando llegan nuevos datos del backend` | ✓ |
| 12 | `tests/frontend/imp2-t02-clean-viewer.test.tsx::12. traduce al inglés el botón, el estado de carga y la confirmación` | ✓ |
| 13 | `tests/frontend/imp2-t02-clean-viewer.test.tsx::13. conserva «Campos extraídos» en documentos legacy sin comprobante` | ✓ |
| 14 | `tests/frontend/imp2-t02-clean-viewer.test.tsx::16. mantiene el grid de una columna en móvil y dos en escritorio, sin gradientes` | ✓ |
| 15 | `tests/frontend/imp2-t02-reextract-hook.test.ts::14. hace POST al endpoint de re-extracción y devuelve el detalle tipado` | ✓ |
| 16 | `tests/frontend/imp2-t02-reextract-hook.test.ts::15. invalida detalle, listado, resumen y búsquedas tras el éxito` | ✓ |
| | **CA-05 total** | **16/16** |

**Suite frontend completa:** 26 archivos, **158 pruebas, 0 fallos** (`IMP2-T02-ui-refactor.txt`).

---

## 4. TDD real y evidencia

| Fase | Evidencia | Resultado |
|---|---|---|
| **RED** | `reports/implementation/IMP2/evidence/IMP2-T02-ui-red.txt` | Antes de implementar: tarjeta «Campos extraídos» presente, `viewer-grid` con `viewer-fields` en segundo lugar, botón inexistente y hook sin exportar; 10 fallos / 5 aciertos en el primer re-collect de las pruebas nuevas (16 pruebas tras añadir la regresión responsive). |
| **GREEN** | `reports/implementation/IMP2/evidence/IMP2-T02-ui-green.txt` | Tras implementar: los 16 `archivo::test` en verde; salida `exit=0`. |
| **REFACTOR** | `reports/implementation/IMP2/evidence/IMP2-T02-ui-refactor.txt` | Extracción de `ReextractActions` sin cambio de comportamiento; suite completa 158/158. |
| **Checks** | `reports/implementation/IMP2/evidence/IMP2-T02-frontend-checks.txt` | `typecheck`, `lint`, `test`, `build`, `audit` e higiene, todos con `exit=0`. |

Todas las evidencias tienen rutas del host normalizadas a `<PROJECT_ROOT>` y fueron reescritas tras cada escritura con `check-hygiene.py = 0`. Los asertos de interfaz usan `findByRole`/`waitFor`, nunca retardos fijos.

---

## 5. Checks ejecutados

| Check | Resultado |
|---|---|
| `pnpm typecheck` | `tsc --noEmit` sin errores (`exit=0`). |
| `pnpm lint` | `eslint src` sin hallazgos (`exit=0`). |
| `pnpm test` | 26 archivos / 158 pruebas / 0 fallos (`exit=0`). |
| `pnpm build` | `tsc --noEmit && vite build`: 2241 módulos, compilación correcta (`exit=0`). |
| `pnpm audit` | `No known vulnerabilities found` (`exit=0`). |
| `check-hygiene.py` | `0 findings (P4=0, no secrets or prohibited indexed files)`. |

---

## 6. Incidencias (7 campos)

### INC-01
1. **ID:** `INC-01`.
2. **Severidad:** `INFO`.
3. **Descripción:** el primer barrido completo tras el GREEN fallaron 5 pruebas heredadas de `imp-t03-receipts-ui.test.tsx` (visor de comprobantes) con «No "useReextractReceipt" export is defined on the mock».
4. **Causa raíz:** ese arnés simula todo el módulo `hooks` y `ReceiptEditor` empezó a consumir el nuevo hook; el mock no lo exponía.
5. **Solución:** añadir `useReextractReceipt` al mock y a su reset en `beforeEach`, sin tocar las aserciones heredadas.
6. **Verificación:** suite completa 26/26 archivos y 158/158 pruebas, 0 fallos, en la ejecución REFACTOR.
7. **Alcance:** `tests/frontend/imp-t03-receipts-ui.test.tsx` — **modificado**; producto sin cambios por este motivo.

### INC-02
1. **ID:** `INC-02`.
2. **Severidad:** `INFO`.
3. **Descripción:** la ruta de re-extracción se compone dentro de `useReextractReceipt` en lugar de centralizarse en `endpoints.ts`.
4. **Causa raíz:** `frontend/src/shared/api/endpoints.ts` no figura en el ámbito de escritura exclusivo de este encargo; el hook debía quedar funcional sin depender de cambios ajenos.
5. **Solución:** conservar la composición local con `encodeURIComponent(id)` y proponer al Developer/Architect centralizarla en `endpoints.documentReextract` si se amplía el ámbito.
6. **Verificación:** prueba 15 del hook comprueba la URL exacta `/api/v1/documents/{id}/reextract` y el cuerpo sin datos; sin rutas del host en código.
7. **Alcance:** `frontend/src/shared/api/hooks.ts` — **modificado**; `endpoints.ts` — **no modificado**.

### INC-03
1. **ID:** `INC-03`.
2. **Severidad:** `INFO`.
3. **Descripción:** el contrato de roles pide actualizar `docs/architecture/04-api-and-component-contract.md` antes del handoff, pero ese documento está fuera del ámbito exclusivo asignado.
4. **Causa raíz:** `CA-04` (regeneración y documentación de contratos) pertenece a Developer/Tester en esta tarea; el Designer solo consume el `schema.ts` regenerado.
5. **Solución:** que Developer/Architect registren el nuevo endpoint en el documento de contratos al cerrar `IMP2-T02`.
6. **Verificación:** el hook compila contra `DocumentDetailResponse` de `schema.ts` sin casts ni `any`; `pnpm typecheck` y `pnpm build` en verde.
7. **Alcance:** `docs/architecture/**` — **no modificado**; sin drift introducido por esta entrega.

### INC-04
1. **ID:** `INC-04`.
2. **Severidad:** `LOW`.
3. **Descripción:** Vitest emite `ExperimentalWarning: localStorage is not available because --localstorage-file was not provided` en cada worker.
4. **Causa raíz:** advertencia de Node/jsdom, ya mitigada por el polyfill de `tests/frontend/setup.ts` que todas las pruebas cargan.
5. **Solución:** no introducir cambios; registrar la advertencia como ruido conocido del arnés.
6. **Verificación:** las pruebas que escriben/leen `doclenz.locale` (ES/EN) pasan; 158/158 con 0 fallos.
7. **Alcance:** `tests/frontend/setup.ts` y configuración de Vitest — **no modificados**.

### INC-05
1. **ID:** `INC-05`.
2. **Severidad:** `INFO`.
3. **Descripción:** el arnés de hook no puede importar `@tanstack/react-query` directamente desde `tests/` (Vite solo resuelve el paquete desde `frontend/src`).
4. **Causa raíz:** configuración de alias existente en `vite.config.ts`, fuera del ámbito de esta tarea.
5. **Solución:** verificar las invalidaciones de forma conductual: montar consultas activas (detalle, listado, resumen y búsqueda) con `QueryProvider` y comprobar que se refetch tras la mutación.
6. **Verificación:** prueba 16 del desglose comprueba las cuatro refetch; `exit=0` en el GREEN.
7. **Alcance:** `tests/frontend/imp2-t02-reextract-hook.test.ts` — **nuevo**; `vite.config.ts` — **no modificado**.

---

## 7. Límites y cobertura no ejecutada

- No se emite dictamen de verificación: corresponde al Tester en `IMP2-T02-tester.md`.
- El QA visual en navegador real (viewports 390 × 844 y 1440 × 900, capturas renovadas, Gate E2E Human-Like) pertenece a `IMP2-T03`; aquí se cubre la estructura responsive de forma determinista con la prueba 14 del desglose y la revisión de tokens/foco/ARIA, sin capturas ni navegador.
- Sin `git push`, sin commits, sin `temporary/`, sin `%TEMP%`, sin Docker (`G-7`), sin LLM reales (`G-5`), sin dependencias nuevas (`G-8`), sin datos reales y sin `RIESGO ACEPTADO` sin `G-10`.
- No se inicia `IMP2-T03`.
