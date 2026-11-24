# IMP-T03 — Dictamen del Tester independiente

- **Bloque:** `P-05-IMP` · **Tarea:** `IMP-T03` · **Rol:** Tester (dictamen único `PASSED` / `NO-PASSED`)
- **Fecha:** `2026-11-23` · **Criterios:** `CA-07` (≥ 14 pruebas frontend, 0 fallos) y `CA-08`
- **Dictamen final:** **`PASSED`** — `CA-07 PASSED` · `CA-08 PASSED`
- **Evidencias:** `reports/implementation/IMP/evidence/IMP-T03-tester-*.txt` (6 archivos, P4 = 0)

---

## 1. Entrada y método

Leídos: contrato local de Tester, paquete `P-05-IMP` (CA-07/CA-08 y §5), `IMP-T03-task.md`, reportes del Developer y del Designer, evidencias `IMP-T03-*`, `IMP-T02-architect.md` y `STATE.md`. Reejecución independiente desde `frontend/` (tooling autorizado). Sin edición de código, pruebas ni reportes ajenos: solo este archivo y mis evidencias. Sin Git de escritura, `%TEMP%`, rutas de host ni Docker. Toda salida normalizada a `<PROJECT_ROOT>`; `check-hygiene.py = 0` tras cada escritura de evidencia y al cierre.

**Re-collect obligatorio por `archivo::test`** (no conteo declarado). **Aritmética verificada por re-collect + reejecución verbose + barrido anti-flakiness**, sin duplicar tests entre CA-06 / CA-07 / CA-08.

---

## 2. Desglose aritmético (`archivo::test`)

### CA-07 — Biblioteca, importación y visor (umbral ≥ 14)

| # | `archivo::test` | Cobertura |
|---|---|---|
| 1 | `tests/frontend/imp-t03-receipts-ui.test.tsx::1` | sin selector de perfil; `accept` PDF/imágenes |
| 2 | `tests/frontend/imp-t03-receipts-ui.test.tsx::2` | filtro Todos/Boletas/Facturas |
| 3 | `tests/frontend/imp-t03-receipts-ui.test.tsx::3` | badge + serie-número + emisor+RUC + fecha + moneda+total |
| 4 | `tests/frontend/imp-t03-receipts-ui.test.tsx::4` | borrado RBAC admin/propio/anon |
| 5 | `tests/frontend/imp-t03-receipts-ui.test.tsx::5` | aviso `NOT_A_RECEIPT` en ES |
| 6 | `tests/frontend/imp-t03-receipts-ui.test.tsx::6` | aviso `UNREADABLE_RECEIPT` con mayor calidad |
| 7 | `tests/frontend/imp-t03-receipts-ui.test.tsx::7` | aviso `UNSUPPORTED_MEDIA_TYPE` |
| 8 | `tests/frontend/imp-t03-receipts-ui.test.tsx::8` | paridad ES/EN de los tres avisos |
| 9 | `tests/frontend/imp-t03-receipts-ui.test.tsx::9` | razones traducidas en resumen de importación |
| 10 | `tests/frontend/imp-t03-receipts-ui.test.tsx::10` | todos los códigos de motivo dedicados |
| 11 | `tests/frontend/imp-t03-receipts-ui.test.tsx::11` | ficha (20 etiquetas cabecera/emisor/cliente/montos) |
| 12 | `tests/frontend/imp-t03-receipts-ui.test.tsx::12` | alertas de validación visibles |
| 13 | `tests/frontend/imp-t03-receipts-ui.test.tsx::13` | tabla de ítems: editar, añadir, eliminar |
| 14 | `tests/frontend/imp-t03-receipts-ui.test.tsx::14` | guardado vía `useUpdateReceipt` con payload completo |
| 15 | `tests/frontend/imp-t03-receipts-ui.test.tsx::15` | persistencia tras remontar (equivalente a F5) |
| 16 | `tests/frontend/imp-t03-api.test.ts::1` | ruta relativa PATCH `/documents/{id}/receipt` |
| 17 | `tests/frontend/imp-t03-api.test.ts::2` | ruta relativa GET del resumen |
| 18 | `tests/frontend/imp-t03-api.test.ts::3` | `useUpdateReceipt` hace PATCH y devuelve detalle con `receipt` |
| 19 | `tests/frontend/imp-t03-api.test.ts::4` | `useReceiptSummary` consulta GET y tipa con DTO congelado |
| 20 | `tests/frontend/imp-t03-api.test.ts::5` | `useSearch` traduce `receipt_type=boleta` a `profile_id` sin enviar el literal |
| 21 | `tests/frontend/imp-t03-api.test.ts::6` | `useSearch` con `receipt_type=all` omite el filtro |
| 22 | `tests/frontend/imp-t03-api.test.ts::7` | `useDocuments` conserva el bloque `receipt` del DTO |

**Aritmética CA-07 = 15 (UI) + 7 (API) = 22 ≥ 14**, con **0 fallos** (UI 20/20, API 7/7; las 5 pruebas UI restantes se contabilizan en CA-08). La aritmética propia del Developer se verificó por re-collect: 7/7 en verde.

### CA-08 — Búsqueda/Consulta/Evals, a11y y calidad

| # | `archivo::test` | Cobertura |
|---|---|---|
| 1 | `tests/frontend/imp-t03-receipts-ui.test.tsx::16` | filtro Todos/Boleta/Factura + fechas + placeholder RUC/razón social/serie/producto |
| 2 | `tests/frontend/imp-t03-receipts-ui.test.tsx::17` | tipo enviado como `profile_id` en la petición |
| 3 | `tests/frontend/imp-t03-receipts-ui.test.tsx::18` | Evals: dataset de comprobantes (clasificación/rechazo, campos/ítems) |
| 4 | `tests/frontend/imp-t03-receipts-ui.test.tsx::19` | paridad ES/EN de 43 claves nuevas sin valores vacíos ni textos calcados |
| 5 | `tests/frontend/imp-t03-receipts-ui.test.tsx::20` | 0 gradientes y tokens semánticos en fuentes nuevas |

Complemento en la suite permanente (todas en verde): `no-gradients.test.ts::1` (0 gradientes global), `f05-t01-a11y.test.tsx` (focus trap y teclado en diálogos), `f05-t00-import-folder.test.tsx::2,::10` (Escape/Tab y Claro/Oscuro), `theme.test.tsx` (WCAG AA Claro/Oscuro). `pnpm typecheck / lint / build / audit` → **EXIT=0** en los cuatro (`IMP-T03-tester-checks.txt`).

---

## 3. Comportamiento real y asertos asíncronos

Se verificó con `findByRole` / `findAllByRole` / `findByText` / `findByLabelText` / `waitFor`, evitando la carrera que afectó a T02 (`TES-01`):

- **Biblioteca:** ausencia de selector de perfil y `accept` restringido son requisitos literales del paquete; el resto se valida por efecto real (filtrado, cita de datos, RBAC con 2/1/0 botones de borrado para admin/user/anon).
- **Avisos:** se comprueba el texto renderizado en `role="alert"` tras rechazo real (`ApiError` 422/415), con sugerencia de mayor calidad, y su paridad ES/EN.
- **Importación:** resumen `imported/skipped/failed` con razones traducidas y distinto del fallback `UNKNOWN`.
- **Visor:** ficha de 20 etiquetas, alertas visibles, tabla editable (cantidad, añadir/eliminar filas), guardado con payload snake_case completo y persistencia tras remontar el componente (equivalente a F5).
- **Búsqueda/Evals:** filtro de tipo, placeholder de comprobantes y etiquetas del dataset; el tipo se traduce a `profile_id` sin filtrar el contrato congelado.

**Cláusula anti-aserción de ausencia:** los requisitos que exigen persistencia o efecto real (guardado, edición de ítems, persistencia F5, mensajes de error, traducciones) se validan por efecto observado, no por ausencia. Las únicas comprobaciones de ausencia corresponden a requisitos de ausencia explícitos del SDD (sin selector de perfil, sin borrado ajeno, sin `receipt_type` en el wire, sin gradientes).

**Barrido anti-flakiness:** 3 corridas del archivo UI (1 cold + 2 con `--sequence.shuffle`) → **20/20, EXIT=0** en las tres (`IMP-T03-tester-flakiness.txt`). Sin carrera detectada.

---

## 4. No duplicación con CA-06 y coherencia de interfaz

- `imp-t02-auth-ux.test.tsx` (CA-06) cubre 20 pruebas de AuthProvider/`401`/vista fantasma, `/login`, Topbar, Footer, navegación e Inicio. `imp-t03-*` cubre exclusivamente biblioteca, importación, visor, búsqueda, Evals y calidad visual. **0 solapamientos.**
- Interfaz del Developer intacta: `HomeView.tsx` sigue importando y usando `useReceiptsSummary()` (exportado en `hooks.ts:361`); `useReceiptSummary()` (singular) comparte la clave `keys.receiptsSummary`; `useUpdateReceipt` y `endpoints.documentReceipt` verificados en verde.
- **Contratos sin cambios:** `git diff --stat` sobre `openapi-v1.json`, `contracts-manifest.json` y `schema.ts` → sin diff; `export-contracts.py --check` → 0 drift; `test_contract_guard.py` → 4/4.

---

## 5. Gobernanza, suite global y teardown

| Verificación | Resultado | Evidencia |
|---|---|---|
| Suite frontend completa | **142/142 en 24 archivos, 0 fallos** | `IMP-T03-tester-suite.txt` |
| `pnpm typecheck` / `lint` / `build` / `audit` | 4/4 EXIT=0 | `IMP-T03-tester-checks.txt` |
| `check-hygiene.py` (cierre) | 0 findings (P4=0) | `IMP-T03-tester-governance.txt` |
| Contratos (diff / `--check` / guardia) | sin diff / 0 drift / 4/4 | `IMP-T03-tester-governance.txt` |
| Re-collect `archivo::test` | 20 UI + 7 API = 27 | `IMP-T03-tester-collect.txt` |
| Anti-flakiness | 3/3 corridas 20/20 | `IMP-T03-tester-flakiness.txt` |
| `temporary/` | intacto (0 entradas; scripts efímeros del Tester retirados) | `IMP-T03-tester-governance.txt` |
| Teardown | 0 listeners en 8000/5173, 0 procesos propios | `IMP-T03-tester-governance.txt` |

---

## 6. Incidencias del Tester

- **TES-01 (tooling propio, resuelto en la misma sesión):** la primera versión del barrido anti-flakiness pasó mal los argumentos a `vitest` (`EXIT=1`, 0 pruebas ejecutadas) y la del guardia usó una ruta inexistente. No afectaron al producto; ambas evidencias se corrigieron con comandos explícitos y quedaron en verde (3/3 corridas 20/20; guardia 4/4). Queda registrado en las propias evidencias por trazabilidad.
- Sin fallos de producto, sin regresiones, sin aritmética no verificada y sin revisión obligatoria de Auditor pendiente para `CA-07`/`CA-08` (riesgo 2, sin `HIGH`/`CRITICAL` nuevos).

---

## 7. Dictamen final

**`CA-07 PASSED`** (22 = 15 UI + 7 API ≥ 14, 0 fallos) · **`CA-08 PASSED`** (5 pruebas UI + suite de a11y/gradientes en verde; typecheck/lint/build/audit a 0).

**`IMP-T03 = PASSED`.**

Ruta del reporte: `reports/implementation/IMP/IMP-T03-tester.md`
