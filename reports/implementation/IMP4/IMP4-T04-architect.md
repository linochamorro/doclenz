# IMP4-T04 — Cierre del Architect — Gate E2E 44/44 y cierre de `P-05-IMP4`

**Tarea:** `IMP4-T04` — Gate E2E Human-Like real + renovación de capturas + DoD en 0 + parada para Lino.
**Bloque / paquete:** `P-05-IMP4` · `docs/sdd/packages/P-05-IMP4-ux-draft-preview-batch.md` · **Criterios:** `CA-08`, `CA-09`.
**Rol:** Architect (orquestador, inspección directa de código y cierre documental).
**Fecha:** `2026-11-27` · **HEAD confirmado:** `6e9b034` (`git rev-parse --short HEAD`) · **P4 = 0**.

---

## 1. Resumen ejecutivo

`IMP4-T04` queda **PASSED**. El Gate E2E Human-Like real sobre `6e9b034` alcanza **44/44 nodos PASSED / 0 FAILED / 0 skipped**:

| Grupo | Total | PASSED | FAILED |
|---|---|---|---|
| Escenarios `S00..S42` (sin S30) | 42 | 42 | 0 |
| `S30` (CA-07: capturas del Visor) | 1 | 1 | 0 |
| `test_e2e_screenshots` | 1 | 1 | 0 |
| **Total nodos** | **44** | **44** | **0** |

La persistencia de la edición del visor ya funcionaba en producto. Los tres fallos restantes sobre `4395937` eran **defectos del arnés** en `tests/e2e/battery.py`, corregidos en dos loops acotados y verificados por el Tester independiente:

1. **S19 / S36 — value tracker de React:** `page.evaluate("el.value = ...")` no actualizaba el estado controlado de `ReceiptEditor`; se sustituyó por `page.fill(...)` nativo (commit `c4f406e`).
2. **S19 / S36 — modo lectura tras F5:** tras recargar, `DocumentView` reinicia `editMode=false` y `ReceiptEditor` renderiza `#receipt-issuer_name` como `<span class="readonly-value">`; `page.input_value()` exige un `<input>`. Se valida el valor visible con `inner_text()` y se pulsa «Editar» antes de leer los inputs. En S36 se entra en edición antes de `.receipt-reextract button` (oculto en lectura) y se espera `input#receipt-issuer_name` (commit `6e9b034`).
3. **S24 — selector obsoleto:** el botón «Eliminar» del documento propio vive ahora en `.receipt-editor .form-actions`; se actualizó solo la espera del documento propio. La comprobación del documento ajeno y el `403` de API se mantienen sin relajar (`c4f406e`).

**Cero cambios de producto** en los dos loops: `git diff c4f406e 6e9b034 -- backend frontend docs/sdd tools` = vacío. Ninguna aserción se relajó; S19 y S36 ganaron verificación de modo lectura + modo edición.

Evidencia principal: `reports/implementation/IMP4/evidence/IMP4-T04-e2e-opencode-final-6e9b034.txt` (P4 = 0). Dictamen independiente: `reports/implementation/IMP4/IMP4-T04-tester.md §20`.

---

## 2. Paso 0 — verificación de agentes, subagentes y skills

Declarado en `reports/implementation/IMP4/IMP4-T04-task.md §1.1` y en `STATE.md`:

- **Contratos de rol:** `.agents/roles/{architect,developer,designer,tester,auditor}.md` legibles y aplicados.
- **Subagentes independientes:** `Developer` y `Tester` se ejecutaron en sesiones hijas separadas; el Architect no aplicó sus cambios ni emitió su dictamen. La ruta exacta del proyecto se pasó solo en el prompt en memoria (`P4 = 0` en disco).
- **Skills:** `browser-qa`, `impeccable`, `root-cause-diagnosis`, `performance-review`, `security-audit` y `ui-ux-pro-max` presentes en `.agents/skills/` y expuestas por el harness.
- **Resultado:** sin `NEEDS_CONTEXT`.

---

## 3. Inspección directa de código (Loop 2)

Antes de despachar el segundo loop se leyó el flujo real, no solo la prueba:

- `frontend/src/features/viewer/DocumentView.tsx`: `mode={isDraft || editMode ? "edit" : "read"}` y `editMode` es estado local que se reinicia al recargar; el header ya no monta «Eliminar» para comprobantes (`!receipt`).
- `frontend/src/features/viewer/ReceiptEditor.tsx`: `FieldGroup` renderiza `<input id="receipt-issuer_name">` solo si `editable`; en lectura renderiza `<span id="receipt-issuer_name" class="readonly-value">`. `ReextractActions` recibe `visible={editable}`. El botón «Eliminar» se monta en `.form-actions` (`button.button-danger`).
- `tests/e2e/battery.py`: S19/S36 leían `input_value` en modo lectura; S24 esperaba el botón en `.document-actions`.

Conclusión: producto correcto; arnés desalineado con el flujo `draft → confirmed → read`. Sin parches ciegos.

---

## 4. DoD y calidad (CA-09)

| Control | Resultado | Evidencia |
|---|---|---|
| E2E real (`uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short`) | **44 passed / 0 failed / 0 skipped** | `IMP4-T04-e2e-opencode-final-6e9b034.txt` |
| Backend orden canónico | 556 passed, 3 skipped, 0 failed | `IMP4-T04-final-backend-canonical.txt` |
| Backend orden invertido | 556 passed, 3 skipped, 0 failed | `IMP4-T04-final-backend-inverted.txt` |
| Frontend Vitest | 223/223, 30 archivos, 0 failed | `IMP4-T04-final-frontend.txt` |
| `tsc` / `eslint` / `pnpm build` | 0 / 0 / 0 errores | `IMP4-T04-final-frontend.txt` |
| `ruff` / `mypy --strict` | 0 / 0 (82 archivos) | `IMP4-T04-final-quality.txt` |
| `export-contracts.py --check` | 0 drift | `IMP4-T04-final-quality.txt` |
| Guardia SHA-256 | 4/4 passed | `IMP4-T04-final-quality.txt` |
| `uv audit` / `pnpm audit` | 0 / 0 vulnerabilidades | `IMP4-T04-final-quality.txt` |
| `check-hygiene.py` | 0 findings (P4 = 0) tras cada escritura | `IMP4-T04-final-hygiene.txt` |
| Teardown | 0 listeners en 8000/5173; 0 procesos Uvicorn/Vite; 0 artefactos propios en `%TEMP%` | `IMP4-T04-final-teardown.txt` |

Aritmética CA-08: `42 escenarios + 1 (S30) + 1 (test_e2e_screenshots) = 44 nodos`; `44 PASSED / 0 FAILED`.
Aritmética CA-09: `18/18` controles en verde.

---

## 5. Teardown, límites e integridad histórica

- `reports/implementation/IMP2/evidence/`: 26 hashes idénticos antes/después; `git diff` y `git status --porcelain` vacíos.
- `reports/implementation/IMP/evidence/`: 47 hashes idénticos; diff y status vacíos.
- Evidencias previas conservadas sin sobrescribir (`IMP4-T04-e2e-opencode-final.txt` mantiene el intento NO-PASSED).
- `temporary/`: intacto (G-11). Sin `git push` (G-12), sin remotos.
- Sin Docker (G-7), sin dependencias nuevas (G-8), sin APIs LLM reales (G-5), sin escritura en `%TEMP%`, 100 % datos sintéticos.
- `docs/images/imp-05-viewer-receipt-items-{light,dark}.png`: capturas CA-07 renovadas por el arnés (1440×900, legibles, 16 existentes verificadas).

---

## 6. Historial de loops (append-only)

| Loop | Commit | Fallo | Causa raíz | Corrección | Resultado |
|---|---|---|---|---|---|
| 1 | `c4f406e` | S19/S36: el valor editado no se persistía; S24: timeout de «Eliminar» | `page.evaluate` rompía el value tracker de React; selector `.document-actions` obsoleto | `page.fill`; selector `.receipt-editor .form-actions` en documento propio | 42/44 (S19/S36 fallan ya solo en la lectura post-F5) |
| 2 | `6e9b034` | S19/S36: `input_value` sobre `<span>` en modo lectura | `editMode` se reinicia tras F5; `ReextractActions` oculto en lectura | `inner_text()` + «Editar» + espera de `input#receipt-issuer_name`; espera explícita del input en `wait_for_function` | **44/44 PASSED** |

Dentro del límite anti-bucle (2 loops con causa raíz demostrada, sin relajar aserciones).

---

## 7. Veredicto de criterios

| Criterio | Veredicto | Detalle |
|---|---|---|
| **CA-08** Gate E2E Human-Like real (`continue-on-failure`, 0 muletas) | **PASSED** | 44/44 nodos; 42/42 escenarios + S30 + capturas; 0 fallos, 0 skipped; capturas CA-07 renovadas |
| **CA-09** DoD completo | **PASSED** | 18/18 controles en verde; higiene 0 (P4 = 0); teardown 0; `temporary/` intacto; 0 push; IMP2/IMP restaurados |

**`IMP4-T04` = PASSED.** Se detiene conforme al plan para revisión del CTO y validación de Lino antes de `P-05b`.

---

## 8. Firma

- Architect: `architect` (OpenCode Harness, `agentScope: "project"`)
- Fecha: `2026-11-27`
- Datos: 100 % sintéticos · Sin Docker · Sin LLM reales · Sin dependencias nuevas · Sin `%TEMP%` · `temporary/` intacto
