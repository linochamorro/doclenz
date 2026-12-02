# IMP8-T02 — Developer · Loop 1 correctivo (hallazgos `LOW`/`INFO` del Auditor)

- **Bloque:** `P-05-IMP8` · **Tarea:** `IMP8-T02` · **Rol:** `developer` · **Fecha:** `2026-12-02`
- **Base Git:** `6a9ce3f` (`test(IMP8-T01): cover home shortcuts, upload phases and full-width fields in e2e`), sin `git push`.
- **Alcance:** corregir `A01`, `A02`, `A03` e `I01` del dictamen `reports/audits/IMP8/IMP8-T02-auditor.md` con TDD RED → GREEN, sin tocar `backend/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `temporary/`, `IMP/`, `IMP2/` ni `%TEMP%`. Sin dependencias nuevas, sin Docker, sin datos reales.
- **P4 = 0** · 100 % datos sintéticos · Sin `G-10`.

## 1. Hallazgos corregidos

| ID | Sev. | Corrección | Archivos |
|---|---|---|---|
| `IMP8-T02-A01` | `LOW` | La fase `processing` muestra **nombre saneado + porcentaje**; se añade `processingNoName` para el caso sin nombre | `UploadProgressMeter.tsx`, `dictionaries.ts` |
| `IMP8-T02-A02` | `LOW` | `mountedRef` impide arrancar/mantener el ticker y actualizar estado tras el cleanup; se limpia en `finally` y en el cleanup | `uploadWorkflow.ts` |
| `IMP8-T02-A03` | `LOW` | `Importar carpeta` se deshabilita durante `uploading`; `Subir comprobante` se deshabilita con `importOpen`/`importState.kind === "loading"`; `aria-busy` coherente | `HomeView.tsx` |
| `IMP8-T02-I01` | `INFO` | `<progress role="progressbar">` gana `aria-label={t("library.upload.progress")}` | `UploadProgressMeter.tsx` |

## 2. `A01` — nombre saneado en la fase de OCR

- **Causa raíz:** `library.upload.processing` se diseñó como texto genérico (`… {percent} %`) para no repetir el nombre en cada tick; `CA-02` exige nombre saneado también en esa fase.
- **Fix:** ES `Procesando OCR y extrayendo datos… {percent} %: {name}` y EN `Processing OCR and extracting data… {percent}%: {name}`; nueva clave `library.upload.processingNoName` en ES/EN para el caso sin nombre. `UploadProgressMeter` elige una sola etiqueta viva (`role="status"`, `aria-live="polite"`) según haya nombre o no. El nombre sigue pasando por `safeDisplayName` (sin rutas).
- **Prueba:** `imp8-t01-progress-ui` test 2 usa una ruta relativa (`carpeta/sintetica/factura.pdf`) y exige `Procesando OCR y extrayendo datos… 43 %: factura.pdf` y ausencia de `carpeta/sintetica`; test 2b exige la variante `processingNoName`. `S61` añade la aserción **sin relajar** la existente: cada muestra `processing` contiene `factura-sunat.pdf` y su valor numérico, y el texto global sigue sin `/` ni `\`.
- **Evidencia E2E (loop 1):** `S61` registró 6 muestras `0, 35, 38, 40, 43, 100`; las cuatro muestras `processing` pasaron las nuevas aserciones.

## 3. `A02` — ticker tras el desmontaje

- **Causa raíz:** el cleanup cancelaba el intervalo al desmontar, pero el callback `onProgress` del XHR sigue vivo en el cliente y podía llamar a `startTicker()` después.
- **Fix:** `mountedRef` se pone a `true` al montar y a `false` en el cleanup (junto a `stopTicker()`). Se consulta antes de `startTicker()`, dentro del tick, al inicio de `onProgress` y en cada actualización de estado de las ramas de éxito/error (`flushSync`, `setProgress`, `setErrorKey`). `busyRef` se libera en `finally`, como antes.
- **Prueba:** `imp8-t01-workflow` test 9 — subida con promesa pendiente, desmontaje antes del primer `processing`, emisión tardía del evento y avance del reloj: `vi.getTimerCount() === 0` y `console.error` sin llamadas.

## 4. `A03` — acciones de Inicio excluyentes

- **Causa raíz:** ambos flujos comparten vista pero no estado; los dos navegan al terminar (`/documents/:id` y `/import-review`).
- **Fix:** `importing = importOpen || importState.kind === "loading"`. `Subir comprobante` queda `disabled`/`aria-busy` con `uploading || importing`; `Importar carpeta` queda `disabled` con `uploading || importing` y `aria-busy` con `uploading`. Así no se abre el selector durante la importación ni el modal durante la subida.
- **Prueba:** `imp8-t01-home-ui` test 7 (subida en curso ⇒ importar deshabilitado; un clic no abre diálogo ni navega) y test 8 (modal abierto ⇒ subir deshabilitado, sin doble apertura); se conservan los tests 1–6.

## 5. `I01` — nombre accesible de la barra

- **Fix:** `aria-label={t("library.upload.progress")}` en el `<progress>`, manteniendo `role="progressbar"`, `aria-valuenow/min/max`, `value` y `max`.
- **Prueba:** `imp8-t01-progress-ui` test 1 exige `toHaveAccessibleName("Progreso de subida")`.

## 6. TDD — RED → GREEN

- **RED:** `pnpm --dir frontend exec vitest run` sobre los 4 archivos implicados → **6 failed / 34 passed**: `A01` (2), `I01` (1), `A02` (1), `A03` (2). Evidencia: `evidence/IMP8-T02-loop1-red.txt`.
- **GREEN:** misma selección → **40 passed / 0 failed** (4 archivos). Evidencia: `evidence/IMP8-T02-loop1-green.txt`.
- Se actualizó la aserción legacy `imp4-t02` test 3 al texto nuevo (nombre incluido); no se recortó cobertura.

## 7. Verificación frontend

| Comando | Resultado |
|---|---|
| `pnpm --dir frontend test -- --run` | **50 archivos / 404 tests passed / 0 failed** (línea base 400 + 4 nuevas) |
| `pnpm --dir frontend typecheck` | **0 errores** |
| `pnpm --dir frontend lint` | **0 errores** |
| `pnpm --dir frontend build` | **OK** (2247 módulos; solo el aviso preexistente de chunk > 500 kB) |

Evidencias: `IMP8-T02-loop1-suite.txt`, `IMP8-T02-loop1-static.txt`.

## 8. Gate E2E completo

Comando:

```
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP8/evidence \
DOCLENZ_E2E_EVIDENCE_STEM=IMP8-T02-loop1-e2e \
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

| Comprobación | Resultado |
|---|---|
| Nodos | **64 passed / 0 failed** en `4:51` |
| `S60` / `S61` / `S62` | **PASSED** (3/3) |
| `S56`..`S59` | **PASSED** (4/4, sin regresión) |
| Escenarios del grabador | 63 PASSED (62 + `S30`) · 16 capturas |
| `pageerror` | **0** |
| HTTP 5xx | **0** (74 eventos de red, todos 4xx esperados: 401/404/415/422) |
| Consola propia | 0 `console.error`; solo `Failed to load resource` de 4xx esperadas |
| `S61` | 6 muestras `0, 35, 38, 40, 43, 100`; `at_navigation = 100/completed`; etiqueta única; nombre+porcentaje en `processing` |

Evidencias: `IMP8-T02-loop1-e2e-gate-run.txt`, `IMP8-T02-loop1-e2e-green.txt`, `IMP8-T02-loop1-e2e-results.json`, `IMP8-T02-loop1-e2e-results.txt`, `IMP8-T02-loop1-e2e-console.{txt,json}`.

## 9. Teardown e higiene

- `port 8000: 0 listeners`, `port 5173: 0 listeners`, workdir aislado eliminado; sin procesos residuales.
- `docs/images/` restaurado a `HEAD` (`imp-05-viewer-receipt-items-{light,dark}.png` sin cambios en el índice de trabajo).
- `temporary/`, `IMP/` e `IMP2/` intactos; sin `%TEMP%`.
- `python tools/scripts/check-hygiene.py` → **0 findings (P4=0)**. Evidencia: `IMP8-T02-loop1-hygiene.txt` (rutas de logs normalizadas a `<PROJECT_ROOT>`).

## 10. Diferidos a `P-05b` (sin `G-10`)

Estos hallazgos **no** se corrigen en este loop y no se declara ningún `RIESGO ACEPTADO`:

| ID | Motivo de diferimiento |
|---|---|
| `IMP8-T02-A04` | Fast path del OCR (< 220 ms): el avance `35→92` no siempre es observable; en este Gate sí lo fue (`38/40/43`). Requiere caso lento real o duración mínima. |
| `IMP8-T02-A05` | Flake preexistente de tiempo en `imp-t02-auth-ux` test 14 (no modificado); necesita timeout/espera determinista. |
| `IMP8-T02-A06` | `S61` depende de observar `processing` y monkey-patcha `rAF`/`pushState`; variante sin dependencia de esa fase. |
| `IMP8-T02-I02` | `GET /quota` y `GET /profiles` en cada visita a Inicio (`staleTime` 0). |
| `IMP8-T02-I03` | Rama `files` de `summarizeBatchSelection` y claves `selection.files/emptyFiles/noSupportedFiles` sin camino de UI. |
| `IMP8-T02-I04` | Cobertura viva parcial de `S60` (100 % antes de navegar desde Inicio) y `S62` (edición a 360×800, `issuer_name`). |
| `IMP8-T02-I05` | Guía de validación de Lino de `P-05-IMP7`: se resuelve publicando `reports/verification/P05-IMP8-architect.md` en el cierre documental (no se edita el reporte histórico). |
| `IMP8-T02-I06` | Default del arnés E2E apunta a evidencias de `IMP5`; se mantiene el uso explícito de variables. |
| `IMP8-T02-I07` | `ALLOWED_EXTENSIONS` de cliente más amplio que `ADR-002` (preexistente). |

## 11. Archivos tocados

| Archivo | Cambio |
|---|---|
| `frontend/src/features/library/components/UploadProgressMeter.tsx` | `processing` con nombre/`processingNoName` + `aria-label` |
| `frontend/src/features/library/uploadWorkflow.ts` | `mountedRef` y guardas de ticker/estado |
| `frontend/src/features/home/HomeView.tsx` | Exclusión mutua de acciones + `aria-busy` |
| `frontend/src/shared/i18n/dictionaries.ts` | Claves `processing`/`processingNoName` ES/EN |
| `tests/frontend/imp8-t01-progress-ui.test.tsx` | Nombre en `processing`, `processingNoName` y nombre accesible |
| `tests/frontend/imp8-t01-workflow.test.tsx` | Test 9 de desmontaje/ticker |
| `tests/frontend/imp8-t01-home-ui.test.tsx` | Tests 7–8 de exclusión mutua |
| `tests/frontend/imp4-t02-progreso-navegacion.test.tsx` | Texto esperado de `processing` con nombre |
| `tests/e2e/battery.py` (`S61`) | Aserción de nombre+porcentaje en `processing` |
| `reports/implementation/IMP8/IMP8-T02-developer.md` | Este reporte |
| `reports/implementation/IMP8/evidence/IMP8-T02-loop1-*` | Evidencias RED/GREEN/suite/static/E2E/higiene |

- **Commit local:** `fix(IMP8-T02): name OCR phase, guard upload timers and serialize home actions` (sin `git push`).

- Developer (OpenCode Harness, sesión hija) · `2026-12-02`
