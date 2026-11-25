# IMP2-T02 — Dictamen del Tester independiente

- **Tarea:** `IMP2-T02` — Contratos regenerados + Visor limpio + botón «Re-extraer datos» · **Bloque:** `P-05-IMP2`.
- **Criterios:** `CA-04` (contratos) y `CA-05` (visor ≥ 8 pruebas frontend).
- **Rol:** Tester independiente · **Fecha:** `2026-11-24` · **Riesgo:** 2.
- **Evidencias:** `reports/implementation/IMP2/evidence/IMP2-T02-tester-{ca04,ca05,governance}.txt`.
- **Higiene:** `check-hygiene.py = 0` tras cada escritura (**P4 = 0**) · **Datos:** 100 % sintéticos (0 reales).

---

## DICTAMEN FINAL: **PASSED**

`CA-04 PASSED` · `CA-05 PASSED` · 0 fallos · 0 regresiones · 0 aserciones de ausencia usadas como base del dictamen · aritmética verificada por re-collect y reejecución.

---

## 1. `CA-04` — Contratos sin drift y guardia SHA-256 (verificado)

| # | Verificación (reejecutada por el Tester) | Resultado |
|---:|---|:---:|
| 1 | `export-contracts.py --check` | `EXIT_CODE=0`, 0 drift |
| 2 | `pytest tests/unit/test_contract_guard.py -v` | 4 recolectados / 4 PASSED / 0 fallos → **4/4** |
| 3 | SHA-256 de los 3 artefactos vs. manifiesto y vs. hashes del Developer | `7b7bddae…b713`, `3e6f4730…17d2`, `74ceed70…4fa3` → coinciden los 3 |
| 4 | `POST /api/v1/documents/{document_id}/reextract` en el OpenAPI | presente (ruta, `operationId`, respuestas 200/403/422) |
| 5 | DTO en `frontend/src/shared/api/schema.ts` | `DocumentDetailResponse` expuesto; `200` referencia ese DTO |
| 6 | Cambios ajenos a la regeneración | `backend/**` sin diff, `schema.ts` sin diff, exportador sin cambios |

El hash de `schema.ts` permanece estable porque el endpoint reutiliza el DTO congelado; la novedad es la ruta en el OpenAPI y el nuevo hash del manifiesto. El `UserWarning` de `operationId` duplicado es preexistente (OBS-03 de `IMP2-T01`), no bloqueante.

## 2. `CA-05` — Visor limpio y re-extracción (verificado)

**Re-collect `archivo::test` sin duplicar (16 entradas, 16/16 en verde, ≥ 8):**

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

**Aritmética:** 14 + 2 = **16 ≥ 8**, 16/16, 0 fallos, ninguna entrada duplicada. La numeración de los `it()` no es consecutiva; el conteo es por pruebas realmente recolectadas.

**Suite frontend completa:** 26 archivos, **158/158**, 0 fallos. Antiflaciness: 3 corridas consecutivas del par de archivos, 16/16 en cada una.

**Efecto real (cláusula anti-aserción de ausencia):** el dictamen no se apoya en comprobar que «falta» algo. Se acredita con el efecto positivo de la ficha nueva: `DocumentView.tsx` renderiza `ReceiptEditor` como segundo hijo de `.viewer-grid` cuando `receipt !== null` (prueba 2), con cabecera/emisor/cliente/montos/alertas/ítems poblados (pruebas 3-6); el botón invoca `POST .../reextract` con URL exacta verificada en la prueba 14, con `aria-busy`, confirmación y error en ES/EN (pruebas 7-10, 12); la sincronización por `key={JSON.stringify(detail.receipt)}` renueva el formulario sin dejarlo en blanco (prueba 11). La tarjeta `viewer-fields` queda condicionada a documentos legacy (`receipt === null`). Las aserciones `queryBy*` son complementarias, no la base del veredicto.

**Calidad transversal:** 0 gradientes en `frontend/src/**` (búsqueda directa + pruebas 16 y 20); WCAG AA verificado por 9 pares de contraste en cada tema (mínimo 4.83:1, 0 fallos bajo 4.5:1) y foco visible en Claro/Oscuro; paridad ES/EN de todas las claves (prueba 19) y de las 4 claves nuevas de re-extracción; `pnpm typecheck`, `lint`, `build`, `audit` en 0.

## 3. Incidencias y observaciones

**0 fallos bloqueantes** → no se registran incidencias con los 7 campos obligatorios (aplica solo a fallos).

- **OBS-T02-01 (INFO):** `UserWarning` preexistente de `operationId` duplicado para `delete_document` al importar la app para exportar contratos. Ya reportada como OBS-03 por el Architect en `IMP2-T01`; ajena a esta regeneración, sin efecto en `--check` ni en la guardia.
- **OBS-T02-02 (LOW):** `ExperimentalWarning` de Node/jsdom sobre `localStorage` en cada worker de Vitest; mitigado por `tests/frontend/setup.ts`. No afecta a los 158/158.
- **OBS-T02-03 (INFO):** la comprobación visual en navegador real (390×844 y 1440×900, capturas renovadas, Gate E2E Human-Like) queda para `IMP2-T03`; en `IMP2-T02` se cubre la estructura responsive de forma determinista (prueba 16) y el contraste por tokens. No se inicia `IMP2-T03`.

## 4. Límites y teardown

- El Tester no editó código, pruebas ni reportes ajenos; solo este reporte y sus 3 evidencias.
- Higiene 0 tras cada escritura; P4 = 0; sin `%TEMP%`, sin rutas de host, sin secretos, sin datos reales.
- Sin Docker (`G-7`), sin LLM reales (`G-5`), sin dependencias nuevas (`G-8`), sin borrado de `temporary/` preexistente (`G-11`), sin `git push` (`G-12`), sin `RIESGO ACEPTADO` sin `G-10`.
- Teardown: 0 servidores iniciados por el Tester; 0 listeners en puertos 8000 y 5173 al cierre.
- No se emite commit (requiere cierre formal del bloque por el Architect).

---

**Dictamen: `PASSED`** — `CA-04` y `CA-05` conformes; entregable listo para la revisión del Architect y para el cierre de `IMP2-T02`.
