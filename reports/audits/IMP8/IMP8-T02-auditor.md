# Auditoría estática y de seguridad — `IMP8-T02` (`P-05-IMP8`: accesos reales, progreso vivo, campos completos y modal de carpeta)

- **Tarea:** `IMP8-T02` · **Bloque:** `P-05-IMP8` · **Riesgo:** `2` (auditoría estática y de seguridad)
- **Rol:** `Auditor` independiente, sesión hija separada. Solo lectura del producto; únicamente se escribió este reporte.
- **Base auditada:** `HEAD 6a9ce3f` (`test(IMP8-T01): cover home shortcuts, upload phases and full-width fields in e2e`), sin `git push`.
- **Rango de diff:** `b2b566c..6a9ce3f` (`562f2d1` hooks compartidos · `7990908` UI/i18n/estilos · `6a9ce3f` arnés E2E y escenarios nuevos).
- **Fecha:** `2026-12-02` · **P4 = 0** · 100 % datos sintéticos · Sin secretos · Sin `G-10`.
- **Dictamen:** **`READY_WITH_CONCERNS`** — **0 `CRITICAL` / 0 `HIGH`**; 0 `MEDIUM`, 6 `LOW` y 7 `INFO`.
- **Inventario:** 0 `CRITICAL` · 0 `HIGH` · 0 `MEDIUM` · 6 `LOW` · 7 `INFO` · **0 `RIESGO ACEPTADO`**.

---

## 1. Alcance y método

**Leído (solo lectura):**

- Gobernanza: `AGENTS.md`, `STATE.md`, `.agents/roles/auditor.md` y `reports/implementation/IMP8/IMP8-T02-task.md`.
- Paquete: `docs/sdd/packages/P-05-IMP8-ux-polish-shortcuts-editor.md` y `reports/implementation/IMP8/IMP8-T01-task.md`.
- Reportes del bloque: `reports/implementation/IMP8/IMP8-T01-developer.md`, `IMP8-T01-designer.md` y evidencias `IMP8-T01-*` (`reports/implementation/IMP8/evidence/`).
- Reporte previo de referencia: `reports/audits/IMP7/IMP7-T03-auditor.md` (hallazgos y diferidos vigentes).
- Frontend: `frontend/src/features/library/{uploadWorkflow,importWorkflow}.ts`, `features/library/{LibraryView.tsx,importFolder.ts}`, `features/library/components/{DropZone,UploadProgressMeter,ImportFolderDialog}.tsx`, `features/home/HomeView.tsx`, `features/search/SearchView.tsx`, `features/viewer/ReceiptEditor.tsx`, `features/receipts/receiptModel.ts`, `shared/ui/paint.ts`, `shared/api/{client,hooks}.ts`, `shared/domain/{upload,quotas,rbac}.ts`, `shared/i18n/dictionaries.ts`, `styles.css`.
- Pruebas y arnés: `tests/frontend/imp8-t01-*.test.tsx`, ajustes legacy (`imp-t02-auth-ux`, `imp4-t02-progreso-navegacion`, `imp6-t02-ui`, `imp7-t02-ui`, `imp7-t02-loop1`, `imp7-t03-progress`, `t03-search`, `App`, `shell`, `i18n`, `f05-t01-a11y`), `tests/e2e/battery.py` (`S56`–`S62`), `tests/e2e/run_battery.py` y `tests/e2e/support/results.py`.
- Contrato de UI: `docs/architecture/04-api-and-component-contract.md` §9 (corregido) y §10 (nuevo).

**Comandos de verificación ejecutados (solo lectura):**

| Check | Comando | Resultado real |
|---|---|---|
| Contratos | `uv run --project backend python tools/scripts/export-contracts.py --check` | `Contratos sincronizados y hashes válidos` (0 drift) |
| Guardia | `uv run --project backend pytest tests/unit/test_contract_guard.py -q` | **4 passed** |
| Ruff | `uv run ruff check .` (desde `backend/`) | `All checks passed` |
| Mypy | `uv run mypy --strict app` (desde `backend/`) | **0 issues, 87 archivos** |
| Typecheck | `pnpm --dir frontend typecheck` | **0** (`tsc --noEmit`) |
| Lint | `pnpm --dir frontend lint` | **0** (`eslint src`) |
| Build | `pnpm --dir frontend build` | **OK** (2247 módulos; aviso preexistente de chunk > 500 kB) |
| Frontend tests | `pnpm --dir frontend test -- --run` | **50 archivos / 400 tests** (3 corridas: 400/400, 399/400, 400/400; ver `A05`) |
| `uv audit` | `uv audit` (desde `backend/`) | **0 vulnerabilidades / 74 paquetes** |
| `pnpm audit` | `pnpm --dir frontend audit --audit-level=low` | `No known vulnerabilities found` (incluye `dev`) |
| Higiene | `python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** |

**Cobertura Git:** árbol de trabajo en `HEAD 6a9ce3f`; se inspeccionó el diff real de los tres commits. No hay remoto, no se recorrió historial remoto, no se ejecutó el Gate E2E, ni servidores, ni Docker, ni LLM reales, ni se usó `%TEMP%`. No se ejecutó la suite de `pytest` de backend (0 archivos de backend en el diff; esa regresión corresponde al Tester).

**Método:** lectura íntegra de los flujos nuevos y de los ajustes a pruebas, anclaje de cada hallazgo a `archivo:línea`, inspección de las aserciones E2E/unitarias (búsqueda explícita de `force`, `nth()`, `page.route`, mocks y debilitamiento), verificación determinista de contratos, estáticos, dependencias e higiene, y contraste de las cifras del reporte con las evidencias.

---

## 2. Veredicto

El bloque es **sólido y coherente con `CA-01`..`CA-04`**:

- **`CA-01`:** los tres accesos de Inicio ejecutan la acción real: el `<input type="file" accept=".pdf,.png,.jpg,.jpeg,.webp">` se abre de forma síncrona dentro del `onClick` (`HomeView.tsx:119-123,173-192`), la subida reutiliza `useReceiptUpload` (`as_draft` real vía `review_status=draft`), el modal de carpeta es el mismo componente y no se navega (`HomeView.tsx:194-202,222-233`) y `Buscar` es un `Link` a `/search?focus=query` con foco resuelto en `SearchView.tsx:171-188`. No hay doble montaje del diálogo (renderizado condicional en ambas vistas) ni lógica duplicada: `LibraryView` bajó de ~448 a ~300 líneas y ambos hooks son la única fuente.
- **`CA-02`:** una sola etiqueta viva (`UploadProgressMeter.tsx:48-69`), `<progress value max={100} role="progressbar" aria-valuenow aria-valuemin aria-valuemax>`, `role="status" aria-live="polite"`, fases `0–35 / 35–92 / 100` coherentes con `uploadWorkflow.ts:50-56,135-176`, temporizador cancelado en éxito, error y desmontaje (`:68-76,171,181`), `flushSync` + `nextPaintFrame()` antes de navegar (`:174-178,190-195`) y `LibraryView` ya no pinta el `<p class="state-loading">` duplicado. Evidencia real del Gate: `at_navigation = 100/completed`, `labelCount = 1`, `progressCount = 1`, `statusTexts = 1`, `panelOccurrences = 1`.
- **`CA-03`:** `FieldDef` gana `layout`/`multiline`; direcciones `full` + `<textarea rows={2}>` en edición y `span.readonly-value-multiline` (`pre-wrap`, `overflow-wrap: anywhere`) en lectura; nombre de cliente `full`; descripción de ítem `textarea rows={2}` con `min-width: 260px` dentro de `.table-scroll`. Medición real: `ratio = 1`, `gaps = 0`, `overflow = 0` en 1440×900 y 360×800, Claro/Oscuro, ES/EN (S62). `toPatchPayload` sigue enviando todos los campos y la persistencia de textos > 150 caracteres con salto de línea se verificó por API.
- **`CA-04`:** el modal ya no tiene «Seleccionar archivos» ni `import-files-input` (0 ocurrencias en `frontend/src`); conserva `webkitdirectory multiple`, nota de permiso, checkbox recursivo, resumen, límites `200 / 50 MB / 512 MB` (+ 5 niveles), progreso real y ruta manual. Los `data-testid` del Gate (`import-folder-input`, `import-progress`, `import-progress-text`, `import-folder-summary`, `import-duplicate-*`, `import-save-blocked`) están intactos y `S57`/`S58`/`S59` conservan progreso, duplicados y regreso a `/import-review`.
- **Seguridad/privacidad:** sin rutas de host (higiene 0), sin `str(exc)` (todo pasa por `uploadErrorKey`/`importRequestErrorKey`), sin HTML crudo (React escapa; el texto largo se pinta con `textContent`), sin cambios de contrato backend (0 archivos de `backend/` en el diff; contratos 0 drift y guardia 4/4), sin dependencias nuevas (`uv`/`pnpm` audit 0).
- **Pruebas:** no se usó `force`, `nth()` posicional ni `page.route`; los ajustes legacy **conservan o refuerzan** la cobertura (p. ej. `imp4-t02` test 10 pasa de «2 etiquetas duplicadas» a «1 sola etiqueta + `aria-valuenow` 35»). `S61` mide de verdad (`MutationObserver` + muestreo 20 ms + foto en `pushState`) y `S62` verifica el texto completo y el overflow por combinación.

No hay `CRITICAL` ni `HIGH`. El veredicto formal es **`READY_WITH_CONCERNS`** por seis `LOW` (uno de conformidad literal menor con `CA-02`, uno de ciclo de vida del temporizador, uno de concurrencia preexistente, uno de observabilidad del «fast path» y dos de determinismo/cobertura de pruebas) y siete `INFO`, todos diferibles a `P-05b` sin acción de producto en `IMP8-T02`.

---

## 3. Inventario de hallazgos

> Evidencia: `REPRODUCED` = reproducible en vivo o con comando; `CORROBORATED` = el código/prueba prueba el hecho sin ejecución; `INDICATIVE` = requiere confirmación en vivo. Cobertura: `SUFFICIENT` / `LIMITED`. Ningún hallazgo se declara aceptado.

| ID | Sev. | Problema | Evidencia | Cobertura | Recomendación |
|---|---|---|---|---|---|
| `IMP8-T02-A01` | `LOW` | La fase `processing` no muestra el nombre saneado del archivo, aunque `CA-02` pide «porcentaje numérico claro y nombre saneado del archivo» | `CORROBORATED` | `SUFFICIENT` | `DEFER` (`P-05b`) |
| `IMP8-T02-A02` | `LOW` | Si la vista se desmonta antes del primer evento `processing`, el `setInterval` puede arrancar después del cleanup (temporizador vivo hasta que responda el servidor) | `CORROBORATED` | `SUFFICIENT` | `DEFER` (`P-05b`) |
| `IMP8-T02-A03` | `LOW` | «Subir comprobante» e «Importar carpeta» pueden ejecutarse en paralelo en Inicio: dos navegaciones compiten y el primer flujo pierde su estado visible (preexistente, ahora más visible) | `CORROBORATED` | `LIMITED` | `DEFER` (`P-05b`) |
| `IMP8-T02-A04` | `LOW` | «Fast path»: con OCR < 220 ms la barra salta `0 → 35 → 100`; el avance suave `35→92` no fue observable en el Gate y solo está cubierto con *fake timers* | `REPRODUCED` | `SUFFICIENT` | `DEFER` (`P-05b`) |
| `IMP8-T02-A05` | `LOW` | `imp-t02-auth-ux` test 14 (B08, locale/footer) falló 1 de 2 corridas completas (399/400) y pasó al repetir y en 4/4 aisladas: flake preexistente de tiempo | `REPRODUCED` | `SUFFICIENT` | `DEFER` (`P-05b`) |
| `IMP8-T02-A06` | `LOW` | `S61` exige observar la fase `processing`; si React agrupa esa actualización con `completed`, la aserción fallaría (riesgo de flake). Además monkey-patcha `requestAnimationFrame`/`history.pushState` | `CORROBORATED` | `LIMITED` | `DEFER` (documentar) |
| `IMP8-T02-I01` | `INFO` | `<progress role="progressbar">` no tiene nombre accesible propio; el texto vive en el `role="status"` hermano (contexto por región/sección) | `CORROBORATED` | `SUFFICIENT` | `DEFER` (`P-05b`) |
| `IMP8-T02-I02` | `INFO` | `/home` ahora dispara `GET /quota` y `GET /profiles` en cada visita (staleTime 0) además del resumen | `CORROBORATED` | `SUFFICIENT` | `DEFER` (`P-05b`) |
| `IMP8-T02-I03` | `INFO` | Código/claves muertas: rama `"files"` de `summarizeBatchSelection` sin camino de UI y claves `selection.files`, `emptyFiles`, `noSupportedFiles` sin uso | `CORROBORATED` | `SUFFICIENT` | `DEFER` (`P-05b`) |
| `IMP8-T02-I04` | `INFO` | Cobertura limitada: `S60` no comprueba el 100 % antes de navegar desde Inicio; `S62` no mide edición a 360×800 ni el ancho de `issuer_name` (`twoThirds`) | `CORROBORATED` | `LIMITED` | `DEFER` (`P-05b`) |
| `IMP8-T02-I05` | `INFO` | Deriva documental: la guía de validación de Lino de `P-05-IMP7` sigue pidiendo probar «Seleccionar archivos», ya retirado | `CORROBORATED` | `SUFFICIENT` | `REMEDIATE` (guía `P-05-IMP8`) |
| `IMP8-T02-I06` | `INFO` | El arnés conserva por defecto `reports/implementation/IMP5/evidence` + `IMP5-T04-e2e`; sin variables de entorno el Gate sobreescribe evidencias de IMP5 | `CORROBORATED` | `SUFFICIENT` | `DEFER` (operativo) |
| `IMP8-T02-I07` | `INFO` | `ALLOWED_EXTENSIONS` de cliente (`txt`, `md`, `bmp`, `gif`, `heic`…) es más amplia que `ADR-002`; el `accept` nuevo sí es correcto (preexistente) | `CORROBORATED` | `SUFFICIENT` | `DEFER` (`P-05b`) |

---

## 4. Hallazgos detallados (7 campos)

### 4.1 `IMP8-T02-A01` — La fase de OCR no repite el nombre del archivo · **LOW**

| Campo | Detalle |
|---|---|
| **Problema** | `CA-02` pide «porcentaje numérico claro y nombre saneado del archivo»; la etiqueta de `processing` solo muestra el porcentaje. |
| **Activo/escenario** | Carga individual desde Biblioteca o Inicio mientras el servidor ejecuta el OCR. |
| **Evidencia** | `frontend/src/shared/i18n/dictionaries.ts:266` y `:905` (`"Procesando OCR y extrayendo datos… {percent} %"`, sin `{name}`); `UploadProgressMeter.tsx:40-42` usa esa variante. En `uploading` (`:36-39`) y `completed` (`:43-45`) sí se muestra el nombre. |
| **Causa raíz** | La fase intermedia se diseñó como texto genérico para no repetir el nombre cada 220 ms; la lectura literal de `CA-02` admite el nombre en las tres fases. |
| **Impacto** | Menor: el usuario acaba de elegir el archivo y el nombre sigue visible antes (Subiendo) y después (Completado). No hay pérdida de información ni de accesibilidad; es una desviación literal de criterio. |
| **Probabilidad / confianza** | Alta de observar el texto; impacto bajo. `CORROBORATED`. |
| **Recomendación `DEFER`** | Añadir el nombre a `library.upload.processing` (`Procesando {name}: {percent} %`) o un `aria-label` con el nombre; cambio de una clave i18n + prueba. Diferido a `P-05b` (no bloquea `CA-02`: la etapa, el porcentaje y la barra accesible están correctos). |
| **Prueba exigida** | UI: en `processing` la etiqueta contiene el nombre saneado y el porcentaje; E2E: el texto vivo de S61 incluye el nombre en las tres fases. |

### 4.2 `IMP8-T02-A02` — Temporizador iniciado tras el desmontaje · **LOW**

| Campo | Detalle |
|---|---|
| **Problema** | El cleanup del hook cancela el intervalo al desmontar, pero el callback `onProgress` del XHR sigue vivo y puede llamar a `startTicker()` después del desmontaje. |
| **Activo/escenario** | El usuario inicia una subida y navega a otra vista (sidebar/`Buscar`) antes de que el archivo termine de enviarse. |
| **Evidencia** | `frontend/src/features/library/uploadWorkflow.ts:76` (cleanup), `:78-92` (`startTicker`), `:161-162` (arranque desde `onProgress`); `client.ts:69-85` mantiene los callbacks del XHR tras el desmontaje del consumidor. |
| **Causa raíz** | No hay bandera de montaje: `processingRef` solo evita el doble arranque, no el arranque tardío. |
| **Impacto** | Bajo y acotado: el intervalo late cada 220 ms con `setProgress` sobre un componente desmontado (no-op en React 18/19) y muere cuando la subida resuelve o falla, porque las ramas de éxito/error llaman a `stopTicker()` (`:171,181`). Sin corrupción de datos ni fugas de archivos. |
| **Probabilidad / confianza** | Media (navegar durante el OCR es posible); impacto mínimo. `CORROBORATED`. |
| **Recomendación `DEFER`** | `mountedRef` que se ponga a `false` en el cleanup y se consulte antes de `startTicker()`/`setProgress` (o `AbortController` en el XHR). Diferido a `P-05b`; no afecta `CA-02` ni el resultado del usuario. |
| **Prueba exigida** | Hook: desmontar tras `uploading` y antes de `processing`; avanzar el reloj y verificar que no se programa ningún intervalo nuevo (`vi.getTimerCount() === 0`). |

### 4.3 `IMP8-T02-A03` — Subida individual e importación pueden competir · **LOW (preexistente)**

| Campo | Detalle |
|---|---|
| **Problema** | En Inicio, el botón «Importar carpeta» no se deshabilita mientras hay una subida individual en curso (y viceversa); ambos flujos terminan en navegaciones distintas. |
| **Activo/escenario** | El usuario suelta/elegir un archivo y, mientras el OCR corre, abre el modal y lanza un lote de carpeta. |
| **Evidencia** | `frontend/src/features/home/HomeView.tsx:173-182` (`disabled` solo en «Subir comprobante`), `:194-202` (importar siempre habilitado); `uploadWorkflow.ts:174-178` y `importWorkflow.ts:129-139` navegan cada uno al terminar; `ImportFolderDialog.tsx:389-391` solo bloquea «Cancelar» durante `busy`. |
| **Causa raíz** | Los dos workflows son independientes por diseño (hook por vista) y no se coordina la exclusión mutua; en Biblioteca el mismo patrón existía desde `IMP7` (botón de importar habilitado durante la subida). |
| **Impacto** | Bajo: la última navegación gana; el otro flujo termina en segundo plano (el lote escribe su resumen en `sessionStorage` y el borrador individual queda creado). Recuperable, sin pérdida de archivos ni de datos persistidos; puede confundir la revisión. |
| **Probabilidad / confianza** | Baja (requiere dos acciones deliberadas en segundos). `CORROBORATED`; no se reprodujo en vivo. |
| **Recomendación `DEFER`** | Deshabilitar «Importar carpeta» mientras `uploadWorkflow.progress !== null` y «Subir comprobante» mientras `folderImport.importState.kind === "loading"` (2 líneas en `HomeView`/`LibraryView`). Diferido a `P-05b`; no es regresión de este bloque. |
| **Prueba exigida** | UI: con `progress` activo el botón de carpeta está `disabled`; con `importState.kind = "loading"` el de subida está `disabled`. |

### 4.4 `IMP8-T02-A04` — El avance suave `35→92` no fue observable en el Gate · **LOW**

| Campo | Detalle |
|---|---|
| **Problema** | Con el backend caliente el OCR de un PDF digital responde antes del primer tick de 220 ms; la barra muestra `0 → 35 → 100` y la fase `processing` queda en su valor inicial. El «avance progresivo suave» de `CA-02` solo está demostrado con *fake timers*. |
| **Activo/escenario** | Carga individual de un comprobante digital pequeño/mediano en un equipo local ya caliente. |
| **Evidencia** | `reports/implementation/IMP8/evidence/IMP8-T01-dev-e2e-results.json` (`S61.progress`: `values [0,35,100]`, `processing_samples [35]`, `fast_processing_without_tick: true`, `at_navigation 100/completed`); `uploadWorkflow.ts:56,78-92`; cubierto por `tests/frontend/imp8-t01-workflow.test.tsx:193-208`. |
| **Causa raíz** | El ticker es temporizado (220 ms) y el OCR local puede durar menos; no existe una duración mínima de la fase `processing`. |
| **Impacto** | Bajo y no engañoso: la barra nunca marca 100 % antes de la respuesta del servidor (`PROCESSING_END = 92` y `completed` solo con la respuesta), y el pulso CSS solo actúa en `processing`. La desviación es de *observabilidad del criterio*, no de comportamiento incorrecto. Está documentada por el Developer (§8.6). |
| **Probabilidad / confianza** | Alta con PDFs digitales; menor con escaneos lentos. `REPRODUCED` (evidencia del Gate). |
| **Recomendación `DEFER`** | En `P-05b`, añadir al Gate un caso lento real (p. ej. PDF escaneado de varias páginas) que observe `36..92`; opcionalmente, una duración mínima de 400-600 ms para la fase `processing`. No cambiar el producto en `IMP8-T02`. |
| **Prueba exigida** | E2E: carga de un fixture lento → al menos una muestra `processing` con `36 ≤ value ≤ 92` y `completed` en 100 antes de `pushState`. |

### 4.5 `IMP8-T02-A05` — Flake del test 14 de `imp-t02-auth-ux` · **LOW (preexistente)**

| Campo | Detalle |
|---|---|
| **Problema** | La suite frontend no es 100 % determinista: una de dos corridas completas terminó 399/400 por el test 14 (cambio ES/EN en el Footer mientras `/login` resuelve `isLoading`). |
| **Activo/escenario** | `pnpm --dir frontend test -- --run` en frío y con workers paralelos. |
| **Evidencia** | Corrida 1: `Test Files 1 failed | 49 passed`, `Tests 1 failed | 399 passed`; el fallo es `tests/frontend/imp-t02-auth-ux.test.tsx:390` (`findByRole("heading", { name: "Sign in" })`, timeout por defecto 1 s). Corridas 2 y 3: 400/400; 4/4 corridas aisladas del archivo: 20/20. El test 14 no fue modificado en el diff (solo el test 17). |
| **Causa raíz** | Test dependiente de tiempo (B08): el cambio de locale y el montaje de `LoginRoute` compiten con el límite de 1 s de `findByRole` bajo carga de transformación. |
| **Impacto** | Bajo: no hay defecto de producto; afecta la reproducibilidad de la cifra «400/400» y puede generar un rojo espurio en CI/local. |
| **Probabilidad / confianza** | Baja-media; reproducido 1/2 corridas completas. `REPRODUCED`. |
| **Recomendación `DEFER`** | `findByRole(..., { timeout: 3000 })` o esperar el estado estable antes de cambiar el locale. Diferido a `P-05b` (test preexistente, fuera del alcance de `IMP8`); el Tester debe repetir la suite y registrar el resultado real. |
| **Prueba exigida** | 10 corridas de la suite completa sin fallos, o justificación del `timeout` con la espera determinista. |

### 4.6 `IMP8-T02-A06` — `S61` depende de observar la fase `processing` · **LOW**

| Campo | Detalle |
|---|---|
| **Problema** | `S61` exige `{"uploading","processing","completed"} <= phases`; si React agrupara la actualización de `processing` con `completed`, el escenario fallaría por timing y no por defecto real. También instrumenta el runtime (`requestAnimationFrame`, `history.pushState`). |
| **Activo/escenario** | Gate E2E con servidor ya caliente y respuesta muy rápida. |
| **Evidencia** | `tests/e2e/battery.py:3772-3892` (`assert {"uploading","processing","completed"} <= phases`), `:540-612` (wrapper de `requestAnimationFrame` y `pushState`, `setInterval` de 20 ms sin restaurar); evidencia real: 3 muestras, una `processing`. |
| **Causa raíz** | La fase intermedia se emite en un callback del XHR y la resolución de la promesa puede agruparse con ella; la rama «fast path» ya tolera el salto de valor, pero no la ausencia total de la fase. |
| **Impacto** | Bajo: la evidencia del Gate es válida (pasó 64/64); el riesgo es un falso negativo intermitente en re-ejecuciones. La instrumentación es la misma técnica de `IMP7-T03-A09` y no oculta fallos (registra antes de delegar). |
| **Probabilidad / confianza** | Baja con servidor local (la respuesta llega en otra tarea); no reproducida. `CORROBORATED`. |
| **Recomendación `DEFER`** | Aceptar `phases <= {uploading, processing, completed}` con `completed` obligatorio, o forzar la observación de `processing` mediante una carga lenta. Diferido a `P-05b`; el Tester puede re-ejecutar `S61` y anotar la variante. |
| **Prueba exigida** | 3 corridas consecutivas de `S61` sin fallo, o variante que no dependa de observar `processing`. |

### 4.7 `IMP8-T02-I01` — `progressbar` sin nombre accesible propio · **INFO**

- **Problema:** `<progress role="progressbar">` se anuncia con el valor, pero su nombre accesible depende del contexto (sección «Accesos rápidos» en Inicio, región «Progreso de subida» en `DropZone`); no tiene `aria-label`/`aria-labelledby`.
- **Evidencia:** `UploadProgressMeter.tsx:53-60`; `DropZone.tsx:134-142`; `HomeView.tsx:209-214`.
- **Impacto / remediación:** Bajo; no incumple WCAG AA por sí mismo (el estado se anuncia por `role="status"`). Añadir `aria-label={t("library.upload.progress")}` en `P-05b`.
- **Estado:** abierto · `DEFER`.

### 4.8 `IMP8-T02-I02` — Peticiones adicionales en Inicio · **INFO**

- **Problema:** `useReceiptUpload()` (`useQuota`) y `useFolderImportWorkflow()` (`useProfiles`) se instancian al montar `/home`, aunque el usuario no suba ni importe; React Query no define `staleTime`.
- **Evidencia:** `HomeView.tsx:113-114`; `uploadWorkflow.ts:61`; `importWorkflow.ts:55`; `hooks.ts:789-795`.
- **Impacto / remediación:** Bajo (servidor local, caché por `queryKey`, deduplicación); si se quiere, resolver cuota/perfiles solo al abrir la acción. `DEFER` (`P-05b`).

### 4.9 `IMP8-T02-I03` — Código y claves sin camino de UI · **INFO**

- **Problema:** la rama `source === "files"` de `summarizeBatchSelection` ya no es alcanzable y las claves `library.importFolder.selection.files`, `.emptyFiles` y `.noSupportedFiles` no se usan.
- **Evidencia:** `frontend/src/features/library/importFolder.ts:193-211`; `dictionaries.ts:323,327,332,962,966,971`; `ImportFolderDialog.tsx` ya no referencia la rama `files`; `tests/frontend/imp7-t02-ui.test.tsx:756-758` mantiene las claves en la lista de paridad.
- **Impacto / remediación:** Nulo funcional; limpieza de deuda. Retirar rama y claves (o documentar la API interna) en `P-05b`. `DEFER`.

### 4.10 `IMP8-T02-I04` — Cobertura viva parcial en `S60`/`S62` · **INFO**

- **Problema:** `S60` verifica que el medidor de Inicio aparece y que se navega al visor, pero no la foto de `100/completed` antes de navegar desde Inicio ni el rechazo `UNREADABLE_RECEIPT` desde Inicio; `S62` mide edición y lectura a 1440×900 pero a 360×800 solo lectura, y no mide el ancho de `issuer_name`.
- **Evidencia:** `tests/e2e/battery.py:3648-3771` (`S60`), `:3893-4167` (`S62`); `imp8-t01-workflow.test.tsx:174-243` cubre el hook con *fake timers*.
- **Impacto / remediación:** Bajo; el hook es único para ambas vistas y `S61` cubre la regla del 100 %. Añadir en `P-05b` el snapshot de Inicio y la edición a 360. `DEFER`.

### 4.11 `IMP8-T02-I05` — Guía de validación de Lino desactualizada · **INFO**

- **Problema:** el paso de validación manual de `P-05-IMP7` sigue pidiendo probar «Seleccionar archivos», que `CA-04` retiró.
- **Evidencia:** `reports/verification/P05-IMP7-architect.md:14,27,57`; `STATE.md` (pendiente 1) remite a esa guía.
- **Impacto / remediación:** Bajo (documento histórico append-only); el cierre `P-05-IMP8` debe publicar `reports/verification/P05-IMP8-architect.md` con la guía nueva y Lino debe usar esa. `REMEDIATE` en el cierre documental de `IMP8-T02` (no editar el reporte histórico).

### 4.12 `IMP8-T02-I06` — Valor por defecto de evidencias E2E apunta a IMP5 · **INFO**

- **Problema:** sin `DOCLENZ_E2E_EVIDENCE_DIR`/`DOCLENZ_E2E_EVIDENCE_STEM`, el arnés escribe en `reports/implementation/IMP5/evidence` con prefijo `IMP5-T04-e2e`.
- **Evidencia:** `tests/e2e/run_battery.py:55-60`; evidencias `IMP8-T01-dev-e2e-*` escritas con las variables.
- **Impacto / remediación:** Operativo: una corrida del Tester sin variables sobreescribiría evidencias de IMP5. Mantener las variables en el comando del Gate y/o cambiar el default a un directorio del bloque vigente en `P-05b`. `DEFER`.

### 4.13 `IMP8-T02-I07` — Lista de extensiones de cliente más amplia que `ADR-002` · **INFO (preexistente)**

- **Problema:** `ALLOWED_EXTENSIONS` acepta en cliente `txt`, `md`, `bmp`, `tif(f)`, `gif`, `heic`, `heif`; el backend rechaza no-comprobantes (`415`/`NOT_A_RECEIPT`). El `accept` nuevo de Inicio sí es el correcto (`.pdf,.png,.jpg,.jpeg,.webp`).
- **Evidencia:** `frontend/src/shared/domain/upload.ts:6-19`; `HomeView.tsx:26-27,188`; `DropZone.tsx:126` (`application/pdf,image/*`).
- **Impacto / remediación:** Bajo (una petición desperdiciada con error claro y traducido; sin bypass de magic bytes). Alinear la lista con `ADR-002` en `P-05b`. `DEFER`.

---

## 5. Focos obligatorios verificados

### 5.1 `CA-01` — Inicio
| Requisito | Evidencia | Estado |
|---|---|---|
| Input oculto abierto dentro del gesto | `HomeView.tsx:119-123,182-192`; `S60` usa `expect_file_chooser` real; `imp8-t01-home-ui` test 1 verifica el `click` sobre el input | **CUMPLE** |
| `accept` correcto | `HomeView.tsx:27,188` (`.pdf,.png,.jpg,.jpeg,.webp`) | **CUMPLE** |
| `as_draft` | `useUploadDocument` envía `review_status=draft` (`hooks.ts:254-265`); `S60` verifica `review_status=draft` por API | **CUMPLE** |
| Sin doble montaje del modal | Render condicional único en `HomeView.tsx:222-233` y `LibraryView.tsx:285-296`; servicio único `useFolderImportWorkflow` | **CUMPLE** |
| Foco de `#search-query` solo con `?focus=query` | `SearchView.tsx:171-188`; tests 4 y 5 de `imp8-t01-home-ui`; `S60` foco real | **CUMPLE** |
| Reutilización real de hooks (sin duplicar lógica) | `LibraryView.tsx` eliminó handlers/estado/`flushSync`/constantes; solo 2 hooks; `imp8-t01-workflow` cubre ambos | **CUMPLE** |
| Errores/progreso | `HomeView.tsx:209-219`; `uploadErrorKey` (nunca `str(exc)`); validación local sin API | **CUMPLE** |
| a11y (nombre, `aria-busy`, teclado) | `<button>` nativo con texto, `disabled`/`aria-busy` (`:173-182`); `Link` para Buscar (abre en pestaña/teclado) | **CUMPLE** con `I01`/`A02` |

### 5.2 `CA-02` — Progreso
| Requisito | Evidencia | Estado |
|---|---|---|
| Una sola etiqueta viva | `UploadProgressMeter.tsx:61-67`; `LibraryView` retiró el `<p role="status">`; `S61` mide `labelCount = 1`, `statusTexts = 1`, `panelOccurrences = 1` | **CUMPLE** |
| `<progress value/max/aria-valuenow>` | `UploadProgressMeter.tsx:53-60`; `S61` verifica `ariaNow == value` y `max == 100` | **CUMPLE** |
| `aria-live` | `role="status" aria-live="polite"` | **CUMPLE** |
| Fases `0–35 / 35–92 / 100` | `uploadWorkflow.ts:50-56,135-176`; `S61` fases y valores; unit tests con *fake timers* | **CUMPLE** con `A04` |
| Limpieza de intervalos | `:68-76,171,181`; unit test 1 (tras navegar) | **CUMPLE** con `A02` (desmontaje previo a `processing`) |
| 100 % antes de navegar | `:174-178`; foto en `pushState` de `S61` = `100/completed` | **CUMPLE** |
| Sin progreso engañoso | Tope 92 hasta la respuesta real; `completed` solo en éxito/rechazo legible | **CUMPLE** |
| Residual «fast path» | `S61` evidencia `0→35→100`; documentado §8.6; no degrada el CA (no marca 100 antes de tiempo) | **JUSTIFICADO** · `A04` |

### 5.3 `CA-03` — Campos
| Requisito | Evidencia | Estado |
|---|---|---|
| `FieldDef` layout/multiline | `ReceiptEditor.tsx:77-89,101-122` | **CUMPLE** |
| `textarea` accesibles (`label`, `rows`, `id`) | `:194-206` (`label htmlFor`, `rows={2}`, `id`); `:608-639` ítem con `sr-only` label | **CUMPLE** |
| Lectura multilínea | `:225-236` + `styles.css:2235-2239` (`pre-wrap`, `overflow-wrap: anywhere`); `S62` mide `whiteSpace` y `scrollWidth <= clientWidth` | **CUMPLE** |
| Grilla full/twoThirds | `styles.css:2215-2233` (1/2/3 columnas por breakpoint); `S62` `ratio = 1`, `gaps = 0` para `field-full` | **CUMPLE** |
| Descripción sin recorte | `styles.css:2274-2292` (`min-width: 260px` dentro de `.table-scroll`); `S62` compara el texto íntegro | **CUMPLE** |
| 0 overflow 1440/360, Claro/Oscuro, ES/EN | `S62` 4 combinaciones con `overflow = 0` (detalle abajo) | **CUMPLE** con `I04` (edición a 360 no medida) |
| ES/EN | Claves existentes; `S62` verifica «Issuer address»/«Dirección del emisor» | **CUMPLE** |

Medición real de `S62` (`IMP8-T01-dev-e2e-results.json`): `1440x900-light-es`, `1440x900-dark-en`, `360x800-light-en`, `360x800-dark-es` → `overflow = 0`; lectura: `issuer_address` 232 caracteres/5 líneas, `customer_address` 185/3, `customer_name` 158/3; `scrollWidth == clientWidth` en los tres.

### 5.4 `CA-04` — Modal
| Requisito | Evidencia | Estado |
|---|---|---|
| Sin «Seleccionar archivos»/`import-files-input` | 0 ocurrencias en `frontend/src`; `S56` y `imp8-t01-import-dialog` lo exigen | **CUMPLE** |
| `webkitdirectory`, nota, recursivo, resumen, progreso, ruta manual | `ImportFolderDialog.tsx:240-256,259-301,303-322,324-351`; `S56`/`S57` | **CUMPLE** |
| Progreso/duplicados/`/import-review` intactos | `S57` (`0→3`, 3 POST secuenciales, fallo tolerado), `S58` (3 decisiones + `403`), `S59` (`keep_draft` + regreso) | **CUMPLE** |
| `data-testid` del Gate | `import-folder-input`, `import-progress`, `import-progress-text`, `import-folder-summary`, `import-duplicate-*`, `import-save-blocked` presentes | **CUMPLE** |

### 5.5 Seguridad / privacidad
- Sin rutas de host en código, docs, reportes ni evidencias: `check-hygiene = 0 (P4 = 0)`; nombres saneados con `safeDisplayName` (`importFolder.ts:101-107`, separadores `\` y `/`, máx. 120).
- Sin `str(exc)`: `uploadErrorKey` (`receiptModel.ts:194-...`) e `importRequestErrorKey` (`importFolder.ts:94-...`); `ApiError` guarda `detail` solo internamente.
- Sin XSS: textos largos renderizados con React/`textContent`; sin `dangerouslySetInnerHTML` en los componentes tocados.
- Sin fugas de archivos/URLs: el `File` ilegible sigue en el `Map` en memoria (`client.ts:29-43`), `100 %` se pinta antes de `storeUnreadableFile`; el título usa `file.name`.
- Sin cambios de contrato backend ni CSRF: 0 archivos de `backend/` en el diff; escrituras siguen usando XHR con cookie (`withCredentials`) y `Origin` del backend.
- Dependencias: sin altas/bajas en `package.json`/`pyproject.toml`; `uv audit` 0 (74) y `pnpm audit` 0 (incluye `dev`).

### 5.6 Pruebas
- **Sin muletas nuevas:** 0 `force`, 0 `nth()` posicional, 0 `page.route`/`context.route`, 0 overrides de red; el arnés solo instrumenta (`MutationObserver`, muestreo 20 ms, wrapper de `rAF`/`pushState` para la foto previa a la navegación).
- **Aserciones no debilitadas:** `S56` conserva cancelación sin peticiones y suma ausencia explícita del origen archivos; `S57` conserva `0→100`, 3 POST, `max_in_flight = 1` y el fallo intermedio; `S58` conserva las 3 decisiones y el `403`; `S59` conserva `keep_draft` y el regreso. Se reescribieron para el origen único, no se recortaron.
- **`S61` mide de verdad:** `<progress>` real, `aria-valuenow`, fase, etiqueta única, ocurrencias del texto en el panel, nombre sin rutas, un solo POST/201 y `100/completed` en la foto de `pushState`.
- **`S62` verifica textos completos y overflow:** estructura (`textarea rows=2`, `field-full`), persistencia por API, lectura íntegra (`pre-wrap`, líneas ≥ 2, `scrollWidth <= clientWidth`), ancho de fila y `overflow = 0` en 4 combinaciones reales.
- **Ajustes legacy:** `imp-t02-auth-ux` test 17 ahora exige botones reales + `Link` con `?focus=query` + input oculto; `imp4-t02` test 10 pasa de «2 textos» a «1 texto + `aria-valuenow` 35»; `imp7-t02-ui` test 1 se reescribe a solo-carpeta y test 12 prohíbe `import-files-input`; `imp7-t02-loop1`/`imp7-t03-progress` conservan el 100 % antes de navegar; `t03-search`/`imp6-t02-ui` solo añaden `MemoryRouter`. Cobertura igual o mayor; únicos recortes intencionales: la rama `files` (retirada por `CA-04`) y el estado `processing` al 100 % en el test 3 legacy, que es un estado que el producto ya no produce (`I03`).

### 5.7 Contratos / dependencias
| Comprobación | Resultado |
|---|---|
| `export-contracts.py --check` | 0 drift (`Contratos sincronizados y hashes válidos`) |
| Guardia de contrato | 4/4 `passed` |
| `operationId` | sin cambios en `openapi-v1.json`/`schema.ts` en el diff |
| Backend en el diff | 0 archivos · 0 cambios de esquema/DTO |
| `uv audit` / `pnpm audit` | 0 / 0 |
| Dependencias nuevas | 0 |

---

## 6. Contratos, a11y, i18n e higiene

- **Contrato de UI:** `docs/architecture/04-api-and-component-contract.md:123-129` (§10) documenta los cuatro CA nuevos; §9 quedó corregido para el origen único. Coherente con el código y sin tocar `docs/architecture/openapi-v1.json`.
- **a11y:** `role="dialog" aria-modal aria-labelledby aria-describedby` y foco atrapado con `initialFocusRef` intactos; progreso con `role="progressbar"` + `aria-valuenow` y etiqueta `role="status" aria-live="polite"`; errores `role="alert"`; botón de subida con nombre textual y `aria-busy`; foco programático verificable; `Escape` cierra el diálogo (preexistente, ver `A03` contextual). Observación menor `I01` (nombre accesible del `progressbar`) y preexistente `<label for>` apuntando a `<span>` en lectura.
- **i18n:** 5 claves de progreso nuevas completas en ES/EN (`dictionaries.ts:264-268,903-907`), retiradas `selectFiles` y `limits.textFiles`; `en` está tipado como `Record<TranslationKey,string>`, así que la paridad la garantiza el compilador y `i18n.test.tsx` en verde. Sin textos muertos visibles; quedan claves sin uso (`I03`).
- **Temas/responsive:** solo tokens semánticos, 0 gradientes (test `no-gradients`), pulso por opacidad con `prefers-reduced-motion` (`styles.css:898-921`), grilla `min-width: 0` y colapso de `twoThirds` a fila completa < 1024 px; overflow real 0 en las 4 combinaciones del Gate.
- **Higiene/privacidad:** `check-hygiene = 0 (P4 = 0)`; 0 rutas absolutas del host en este reporte; sin datos reales (fixtures sintéticos); sin `%TEMP%`; `temporary/` intacto; `docs/images/` restaurado a `HEAD` según la evidencia del Gate; 0 push.

---

## 7. Dictamen

**`READY_WITH_CONCERNS`.**

- **`CRITICAL`: 0 · `HIGH`: 0.** No se identificó riesgo de seguridad, pérdida de datos, escalada de privilegios ni regresión funcional de `CA-01`..`CA-04`.
- Los seis `LOW` son de conformidad literal menor (`A01`), ciclo de vida acotado (`A02`), concurrencia preexistente recuperable (`A03`), observabilidad del criterio (`A04`) y determinismo/cobertura de pruebas (`A05`, `A06`). Ninguno exige cambio de producto para cerrar `IMP8-T02`; todos quedan **diferidos a `P-05b`** con prueba exigida.
- Los siete `INFO` son deuda menor de a11y/rendimiento/código muerto/documentación operativa; `I05` (guía de Lino) debe resolverse en el cierre documental publicando la guía nueva de `P-05-IMP8`, sin editar el reporte histórico.
- **Sin `RIESGO ACEPTADO`:** no se usa esa etiqueta en ningún hallazgo, por lo que no se requiere `G-10`.

## 8. Residuales y próximos pasos

1. **Tester (`IMP8-T02`):** repetir la suite frontend completa (registrar si aparece el flake `A05`), Gate E2E real con `DOCLENZ_E2E_EVIDENCE_DIR`/`DOCLENZ_E2E_EVIDENCE_STEM` apuntando a `reports/implementation/IMP8/evidence` e `IMP8-T02-*`, backend canónico e invertido y teardown de puertos. No reutilizar el default de `run_battery.py` (`I06`).
2. **Cierre documental:** `reports/verification/P05-IMP8-architect.md` con guía corta para Lino que sustituya la de `P-05-IMP7` (`I05`), y actualización de `STATE.md`/`tasks.md` por el Architect.
3. **`P-05b` (diferidos, sin `G-10`):** `A01` nombre en la fase de OCR, `A02` bandera de montaje, `A03` exclusión mutua de acciones, `A04` caso lento real del progreso, `A05` timeout del test de locale, `A06` variante de `S61` sin dependencia de observar `processing`, `I01` nombre accesible del `progressbar`, `I02` consultas diferidas en Inicio, `I03` limpieza de rama/claves `files`, `I04` cobertura viva de `S60`/`S62`, `I07` alineación de extensiones de cliente con `ADR-002`.
4. **Residual heredado de `IMP7` que sigue vigente** (no re-auditado aquí, sin cambios en este diff): `IMP7-T03-A03` (propiedad en `GET`/`PATCH` de comprobante), `A04`, `A07`–`A10`. Se mantienen en `P-05b` según el dictamen previo.

- Auditor (OpenCode Harness, sesión hija independiente) · `2026-12-02`
