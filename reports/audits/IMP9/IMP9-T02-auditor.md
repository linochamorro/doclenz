# Auditoría estática y de seguridad — `IMP9-T02` (`P-05-IMP9`: sesión de 8 h, retorno a la ruta interrumpida y dos orígenes de importación)

- **Tarea:** `IMP9-T02` · **Bloque:** `P-05-IMP9` · **Riesgo:** `2` (auditoría estática y de seguridad)
- **Rol:** `Auditor` independiente, sesión hija separada. Solo lectura del producto, pruebas, contratos y estado; únicamente se escribió este reporte.
- **Base auditada:** `HEAD dec6694` (`test(IMP9-T01): cover restored file origin and session recovery in e2e`), sin `git push`.
- **Rango de diff:** `70acfec..dec6694` (`5bd4060` TTL/retorno · `d888787` dos orígenes · `dec6694` S56/S63 y evidencias).
- **Fecha:** `2026-12-02` · **P4 = 0** · 100 % datos sintéticos · Sin secretos · Sin `G-10`.
- **Dictamen:** **`READY_WITH_CONCERNS`** — **0 `CRITICAL` / 0 `HIGH`**; 0 `MEDIUM`, 3 `LOW` y 6 `INFO`.
- **Inventario:** 0 `CRITICAL` · 0 `HIGH` · **0 `MEDIUM`** · 3 `LOW` · 6 `INFO` · **0 `RIESGO ACEPTADO`**.

---

## 1. Alcance, método y cobertura

**Leído (solo lectura):**

- Gobernanza: `AGENTS.md`, `STATE.md`, `.agents/roles/auditor.md`, `reports/implementation/IMP9/IMP9-T01-task.md` e `IMP9-T02-task.md`.
- Reportes del bloque: `reports/implementation/IMP9/IMP9-T01-developer.md`, `IMP9-T01-designer.md` y evidencias `reports/implementation/IMP9/evidence/IMP9-T01-*`.
- Producto backend: `backend/app/modules/auth/routes.py`, `backend/app/core/dependencies.py`, `backend/app/modules/ingestion/{validation,folder_import}.py`.
- Producto frontend: `frontend/src/App.tsx`, `features/auth/{RequireAuth,AuthProvider,LoginView}.tsx`, `features/library/components/ImportFolderDialog.tsx`, `features/library/{importFolder.ts,importWorkflow.ts}`, `shared/api/hooks.ts`, `shared/i18n/dictionaries.ts`, `styles.css` y `shared/api/client.ts`.
- Pruebas: `tests/integration/test_auth_rbac.py`, `tests/frontend/imp9-t01-{session-return,import-origins}.test.tsx`, ajustes `imp7-t02-ui`, `imp8-t01-import-dialog`, `imp8-t01-home-ui`, y `tests/e2e/battery.py` (`S56`, `S63`).
- Contrato de UI: `docs/architecture/04-api-and-component-contract.md` §5 (`Sesión de jornada`), §6 (retorno), §9/§10/§11.
- Evidencias de corrida: `IMP9-T01-e2e-gate.txt`, `IMP9-T01-e2e-results.json/.txt`, `IMP9-T01-e2e-console.*`, `IMP9-T01-dev-session-*` y `IMP9-T01-ui-*`.

**Checks ejecutados por el Auditor (solo lectura, sin Gate ni servidores):**

| Check | Comando | Resultado real |
|---|---|---|
| Higiene | `python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** |
| Contratos | `uv run --project backend python tools/scripts/export-contracts.py --check` | `Contratos sincronizados y hashes válidos` (0 drift) |
| Guardia | `uv run --project backend python -m pytest tests/unit/test_contract_guard.py -q` | **4 passed** |
| Ruff | `uv run ruff check .` (desde `backend/`) | `All checks passed` |
| Mypy | `uv run mypy --strict app` (desde `backend/`) | **0 issues, 87 archivos** |
| Typecheck | `pnpm --dir frontend typecheck` | **0** (`tsc --noEmit`) |
| Lint | `pnpm --dir frontend lint` | **0** (`eslint src`) |
| Auth backend | `uv run --project backend python -m pytest -c backend/pyproject.toml tests/integration/test_auth_rbac.py -q` | **31 passed** (incluye `expires_in=28800` y `exp−iat=28800`) |
| Frontend focalizado | `pnpm --dir frontend test -- --run` sobre las 4 suites del bloque | **4 archivos / 24 tests passed** |
| Whitespace del diff | `git diff --check 70acfec..dec6694` | 2 avisos en evidencias `.txt` (ver `I03`) |

**Cobertura y límites:**

- **Git:** se auditó `HEAD dec6694` y el diff completo de los tres commits. **No** se ejecutó el Gate E2E, ni servidores en `8000/5173`, ni Docker, ni LLM reales, ni `%TEMP%`; el Gate y la regresión funcional corresponden al Tester.
- El árbol de trabajo tiene `STATE.md` modificado (solo metadatos de fase, fuera del diff) y `.pi/` sin versionar; **ambos quedan fuera del alcance** (`I05`). El código de producto auditado coincide exactamente con `HEAD`.
- `uv audit`/`pnpm audit` no se repitieron porque el diff **no añade ni cambia dependencias** (0 archivos de `pyproject.toml`, `uv.lock`, `package.json` o `pnpm-lock.yaml`); el dictamen de dependencias vigente es el de `P-05-IMP8` (0).
- Cobertura estática: `SUFFICIENT`. Cobertura del límite literal de 8 h: `LIMITED` (no se esperan 8 h ni se manipula el reloj; ver Foco 1 y Foco 4). Cobertura E2E del envío real de archivos sueltos: `LIMITED` (`A03`).

---

## 2. Veredicto por foco

### Foco 1 — Sesión de 8 h (cookie, JWT, `sv`, logout)

- `TOKEN_TTL_SECONDS = 8 * 60 * 60` (`backend/app/modules/auth/routes.py:29-31`) alimenta **una sola vez** las tres superficies: `exp = now + TTL` (`:57-58`), `expires_in` (`:81`) y `max_age` de `set_cookie` (`:72-80`). No hay valores duplicados ni desfase funcional.
- **Cookie y JWT:** `exp` es absoluto en hora del servidor y `Max-Age` es relativo desde la recepción de la respuesta; ambos valen 28 800 s. La única diferencia es la latencia de red/browser (milisegundos), por lo que la cookie puede sobrevivir unos ms al token. Consecuencia: como máximo un `401` extra que ya está contemplado; no hay ventana en la que falte cookie con token válido.
- **Seguridad intacta:** `HttpOnly`, `SameSite=Lax`, `Secure` condicional a HTTPS, `Path=/api/v1`, `sv` y CSRF por `Origin` no cambian (`routes.py:72-80`, `core/dependencies.py:62-80,97-103`). `logout` sigue incrementando `session_version` (`routes.py:84-124`) y las pruebas de revocación existentes siguen en verde (31/31 en `test_auth_rbac.py`).
- **Riesgo razonable para app local:** sí. Es un equipo de 1 `admin` + 3 `users`, API en loopback y cookie `HttpOnly`; el TTL de jornada elimina el defecto real (lote de OCR > 15 min). Residual: no hay *idle timeout* ni refresco deslizante, y la ventana de exposición de una cookie robada/olvidada crece de 15 min a 8 h (`I06`). No se detecta debilitamiento de autenticación, RBAC ni revocación.

### Foco 2 — Retorno a la ruta interrumpida

- `RequireAuth` guarda `pathname + search` en `state.from` y navega con `replace` (`frontend/src/features/auth/RequireAuth.tsx:25-34`); `LoginRoute` vuelve a `from` tanto si ya hay sesión como tras `onSuccess`, y también con `replace` (`frontend/src/App.tsx:36-54`). Con `from` ausente o inválido cae en `/`.
- **Validación:** `safeInternalPath` exige `string`, inicio `/` y rechaza `//` (`App.tsx:29-34`). Cubre `https://…` y `//evil…`; **no** cubre variantes con barra invertida (`/\evil…`), que WHATWG URL interpreta como origen externo (`A02`, LOW, no explotable por navegación actual).
- **Sin bucles ni open-redirect:** `from` solo puede nacer de `location.pathname` (URL ya normalizada por el navegador) o de estado de historial escrito por código de la app; React Router usa `history.pushState`, que **rechaza** URLs de otro origen con `SecurityError` en vez de navegar. Un `from: "/login"` fabricado produce un salto redundante que termina (el `Navigate` reemplaza sin estado) — no es bucle.
- **Visita directa:** `/login` sin `from` va a `/` (test 4 de `imp9-t01-session-return` y paso 5 de `S63`). **Query:** se conserva (`pathname + search`, test 1). **Hash:** no se conserva (`I01`, ninguna ruta del producto usa anclas). **Datos filtrados:** `from` queda en `history.state` del mismo origen (ruta y query visibles en la URL de todas formas); no transporta tokens ni contenido del comprobante.

### Foco 3 — Restauración de «Seleccionar archivos»

- **Dos orígenes:** carpeta primero (`webkitdirectory`, `multiple`, `data-testid="import-folder-input"`) y archivos después (`multiple`, sin `webkitdirectory`, `accept=".pdf,.png,.jpg,.jpeg,.webp"`, `data-testid="import-files-input"`) en `ImportFolderDialog.tsx:248-308`. El `accept` coincide exactamente con `BATCH_EXTENSIONS` del backend (`backend/app/modules/ingestion/folder_import.py:236`) y con `SUPPORTED_BATCH_EXTENSIONS` del cliente (`importFolder.ts:118`).
- **Resumen por origen:** `applySelection(files, recursive, source)` centraliza estado y resumen (`ImportFolderDialog.tsx:166-174`); `summarizeBatchSelection(..., "files")` no evalúa jerarquía y no puede producir «no es una carpeta» (`importFolder.ts:163-224`); el grupo accesible cambia de nombre (`selection.labelFiles` / `selection.label`) y solo muestra «Carpeta: {name}» con carpeta (`:310-347`).
- **Checkbox:** solo se renderiza con `source !== "files"` (`:349-362`); los límites ocultan «5 niveles» con archivos sueltos y los conservan con carpeta o sin selección (`:233-246`).
- **Pista y aviso del navegador:** `folderPermissionNote` sigue bajo la carpeta y `filesHint` («Evita la confirmación del navegador» / «Skips the browser confirmation») bajo archivos, enlazadas con `aria-describedby` (`:258,287`); ambas visibles en E2E `S56`.
- **i18n:** claves nuevas completas en ES/EN (`dictionaries.ts:305-311,949-955`) y paridad garantizada por el tipo `Record<TranslationKey, string>`. **Pendiente de copy:** el título y la descripción del modal siguen siendo exclusivos de carpeta («Importar carpeta» / «Importa documentos de una carpeta local del equipo», `dictionaries.ts:285-286,929-930` y `ImportFolderDialog.tsx:229-232`), aunque el modal ya ofrece dos orígenes (`A01`, LOW).
- **A11y:** ambos botones son controles reales con nombre accesible, inputs ocultos no tabulables (`aria-hidden` + `tabIndex={-1}`) abiertos por gesto de usuario, foco atrapado con foco inicial en «Seleccionar carpeta», resumen con `role="group"`, errores `role="alert"` y progreso `aria-live="polite"`. Única observación menor: el nombre accesible del grupo y el rótulo visible dicen ambos «Archivos seleccionados» (`I04`).
- **Sin roturas:** progreso (`BatchProgressMeter`, `flushSync` + frame), duplicados, `/import-review`, `as_draft`/`keep_draft` y ruta manual no cambian de comportamiento (`importWorkflow.ts:108-145` y `hooks.ts:562-620` intactos). El submit prioriza lote sobre ruta manual si ambos están listos, comportamiento preexistente.

### Foco 4 — Pruebas

- **Sin muletas nuevas:** 0 `page.route`/`context.route`, 0 `force=True`, 0 `nth()` posicional y 0 mocks en el Gate; `set_input_files` es el mecanismo legítimo para inputs `type=file` ocultos. Las ausencias exigidas (`sin checkbox`, `sin error de carpeta`, `0 peticiones`) acompañan siempre a un efecto positivo verificado (resumen real, fila restaurada, URL final, cookie real).
- **No se debilitaron aserciones:** los ajustes de `imp7-t02-ui`, `imp8-t01-import-dialog` y `imp8-t01-home-ui` **invierten** comprobaciones de ausencia por presencia de ambos orígenes y añaden las claves nuevas a la lista de paridad; progreso, duplicados y ruta manual siguen cubiertos. `S56` pasó de «modal solo carpeta» a dos orígenes con atributos, resúmenes y límites reales.
- **¿`S63` mide de verdad 8 h?** Mide la **emisión** de la sesión: `expires_in == 28800`, `Max-Age=28800`, `HttpOnly`, `SameSite=Lax`, `Path=/api/v1`, cookie del contexto con `httpOnly`/`sameSite`, y un `401` real de `/api/v1/auth/me` tras borrar cookies (`battery.py:4244,4250-4270,4299-4311`). El claim `exp` (exp−iat = 28 800) lo verifica la integración backend (`test_auth_rbac.py:120-127`). No espera 8 h ni manipula el reloj (correcto), por lo que el **límite temporal exacto** no se ejercita E2E: cobertura `LIMITED`, sin riesgo porque PyJWT valida `exp` en cada request.
- **Recuperación del lote:** `S63` crea un lote real, comprueba la fila y el `document_id` en `sessionStorage`, simula vencimiento, verifica `401` y `history.state.usr.from = "/import-review"`, vuelve a iniciar sesión y exige URL final `/import-review`, fila restaurada y mismos `document_id` (`battery.py:4208-4371`). La restauración visible depende del resumen de `sessionStorage` y de los borradores del servidor; el escenario no re-consulta el servidor de forma independiente, pero el flujo de usuario es real.
- **`S56` cubre ambos orígenes**, pero **no envía** la selección de archivos sueltos: verifica resumen, límites, ausencia de error/checkbox y cancelación sin peticiones (`battery.py:3228-3281`). El camino de subida de archivos sueltos está cubierto a nivel de hook (`imp7-t02-api` test 2 usa `File` sin `webkitRelativePath`, `hooks.ts:365-390` incluye `depth === null`), así que no hay defecto funcional; es una brecha de cobertura E2E (`A03`, LOW).
- El reporte declara 65 nodos y las evidencias lo confirman (`IMP9-T01-e2e-gate.txt:74`: **65 passed in 291.12 s**; `results.txt`: 64 escenarios, 64 PASSED; `S56` 3.44 s y `S63` 5.00 s en `results.json`).

### Foco 5 — Seguridad, higiene y contratos

- **Sin secretos ni rutas de host:** `check-hygiene.py = 0` y revisión manual de evidencias: 0 `eyJ`, 0 `doclenz_session=<valor>`, 0 rutas absolutas; `S63` parsea `Set-Cookie` sin exponer el valor (`value_exposed: false`, `_parse_set_cookie` en `battery.py:367-386`).
- **Contratos:** 0 drift y guardia 4/4 (verificado por el Auditor). El contrato `expires_in: number` no cambia; solo documenta el TTL (`docs/architecture/04…:21`).
- **Dependencias:** ninguna nueva (diff sin lockfiles/manifiestos). **Sin Docker, sin LLM, sin `G-10`.**
- **Backend:** solo cambia la constante de TTL; `ruff`, `mypy --strict` y la suite de auth en verde.
- **Frontend:** `tsc`/`eslint` en 0; 24/24 en las suites focalizadas; el diff no introduce `dangerouslySetInnerHTML`, `str(exc)` ni rutas del servidor en la UI.

### Foco 6 — Regresiones IMP7/IMP8 y auth/UX

- **Progreso, duplicados y `keep_draft`:** sin cambios en `useImportBatchSequential`, `ImportReviewView`, `PATCH keep_draft` ni en los testids (`import-progress`, `import-progress-text`, `import-duplicate-*`, `import-save-blocked`). `S57`–`S62` y `S30`/capturas pasan en el Gate (65/65).
- **Auth/UX:** `S01`/`S02`/`S06`/`S07` (login, rutas protegidas, logout, 401 sin vista fantasma) siguen PASSED. El retorno añade estado de navegación, no cambia el layout de `/login` ni el sidebar.
- **Riesgos del TTL largo:** ninguno funcional observado; la ventana de sesión más larga y la ausencia de *idle timeout* son decisión de producto documentada (`I06`). **Riesgo del modal de dos orígenes:** ninguno funcional; solo copy desactualizado (`A01`) y la brecha de cobertura de envío de archivos sueltos (`A03`).

---

## 3. Inventario de hallazgos

> Evidencia: `REPRODUCED` = reproducible con comando; `CORROBORATED` = el código/prueba demuestra el hecho sin ejecución; `INDICATIVE` = requiere confirmación en vivo. La cobertura global se declara en §1 y en cada foco. Ningún hallazgo se declara aceptado.

| ID | Sev. | Archivo:línea | Causa | Impacto | Remediación | Estado | Evidencia |
|---|---|---|---|---|---|---|---|
| `IMP9-T02-A01` | `LOW` | `frontend/src/shared/i18n/dictionaries.ts:285-286,929-930` · `ImportFolderDialog.tsx:229-232` | Claves de título/descripción heredadas de `IMP6`/`IMP8` sin revisar al añadir el segundo origen | Copy contradictorio con la acción disponible; sin efecto funcional | Texto neutral + prueba del encabezado | `ABIERTO` — `DEFER` (`P-05b`) | `CORROBORATED` |
| `IMP9-T02-A02` | `LOW` | `frontend/src/App.tsx:29-34` | Filtro de prefijos sin canonicalizar `\` a `/` | Guardia incompleta; no es open-redirect alcanzable (`pushState` + `pathname` normalizado) | Allowlist/origen + casos `/\` y `/login` | `ABIERTO` — `REMEDIATE` | `CORROBORATED` |
| `IMP9-T02-A03` | `LOW` | `tests/e2e/battery.py:3228-3281` | `S56` asigna el input sin enviar el lote de archivos sueltos | Brecha de cobertura E2E; el camino de subida está cubierto por hook | Envío real de 2 archivos en `S56` | `ABIERTO` — `DEFER` (Tester/`P-05b`) | `CORROBORATED` |
| `IMP9-T02-I01` | `INFO` | `frontend/src/features/auth/RequireAuth.tsx:32` | `from` usa `pathname + search`, sin `hash` | Ninguna ruta usa anclas hoy; retorno correcto | Incluir `hash` si se añaden anclas | `ABIERTO` — `DEFER` | `CORROBORATED` |
| `IMP9-T02-I02` | `INFO` | `frontend/src/features/library/importWorkflow.ts:137` | El resumen se guarda solo al completar; no hay refresco deslizante | Expiración a mitad de subida pierde el contexto de `/import-review` (borradores persisten) | Documentar o refresco por actividad | `ABIERTO` — `DEFER` | `CORROBORATED` |
| `IMP9-T02-I03` | `INFO` | `tests/e2e/battery.py:3279` | Margen fijo de 400 ms para la comprobación negativa «0 peticiones» | Determinismo menor; no afecta al producto | Comprobación determinista o mantener el margen | `ABIERTO` — `DEFER` | `REPRODUCED` |
| `IMP9-T02-I04` | `INFO` | `ImportFolderDialog.tsx:310-330` | `aria-label` del grupo y `<p>` visible con el mismo texto | Anuncio duplicado en lectores de pantalla | Nombre del grupo más específico | `ABIERTO` — `DEFER` | `CORROBORATED` |
| `IMP9-T02-I05` | `INFO` | `STATE.md` (árbol) · `.pi/` (sin versionar) | Artefactos de trabajo fuera del diff | Riesgo de versionar ruido antes de `G-12` | No versionar `.pi/`; cerrar `STATE.md` | `ABIERTO` — `DEFER` | `REPRODUCED` |
| `IMP9-T02-I06` | `INFO` | `backend/app/modules/auth/routes.py:29-81` · `STATE.md:388` | TTL largo sin *idle timeout*; token también en el cuerpo; `Secure` solo con HTTPS | Ventana de exposición mayor; aceptable en loopback | *Idle timeout*/HTTPS si se publica | `ABIERTO` — `DEFER` (`P-05b`) | `CORROBORATED` |

---

## 4. Hallazgos `LOW` detallados (7 campos)

### 4.1 `IMP9-T02-A01` — El copy del modal sigue siendo exclusivo de carpeta · **LOW**

| Campo | Detalle |
|---|---|
| **Problema** | El modal ahora ofrece «Seleccionar archivos» y «Seleccionar carpeta», pero su título sigue diciendo «Importar carpeta» y su descripción «Importa documentos de una carpeta local del equipo» (EN: «Import folder» / «Import documents from a local folder on this machine»). |
| **Activo/escenario** | Usuario que abre el modal desde Inicio o Biblioteca y elige el origen de archivos sueltos: el encabezado y la descripción contradicen la acción disponible. |
| **Evidencia** | `frontend/src/shared/i18n/dictionaries.ts:285-286` (ES) y `:929-930` (EN); render en `frontend/src/features/library/components/ImportFolderDialog.tsx:229-232`; el test `tests/frontend/imp8-t01-home-ui.test.tsx:175` fija el encabezado «Importar carpeta». |
| **Causa raíz** | `IMP9-T01` añadió las claves nuevas (`selectFiles`, `filesHint`, `limits.textFiles`) sin revisar las claves de título/descripción heredadas de `IMP6`/`IMP8`. |
| **Impacto** | Bajo y solo de copy: no afecta al flujo, a los límites, a la accesibilidad ni a los datos. Puede confundir sobre si el modal acepta archivos sueltos, que es precisamente lo que Lino pidió restaurar. |
| **Probabilidad / confianza** | Alta de observarse; impacto cosmético. `CORROBORATED`. |
| **Recomendación `DEFER`** | Renombrar a un texto neutral («Importar comprobantes» / «Import documents») y describir ambos orígenes; ajustar el encabezado esperado en `imp8-t01-home-ui`. Cambio de 4 claves + 1 prueba; diferible a `P-05b` sin bloquear `CA-04`. |
| **Prueba exigida** | UI ES/EN: el título/descripción mencionan archivos o carpeta (o son neutrales) y ambos orígenes siguen visibles; `S56` conserva los botones y sus pistas. |

### 4.2 `IMP9-T02-A02` — `safeInternalPath` acepta `/\host` · **LOW**

| Campo | Detalle |
|---|---|
| **Problema** | La guardia solo comprueba `startsWith("/")` y `!startsWith("//")`. Un valor `/\evil.example` (barra invertida) pasa el filtro; el parser WHATWG normaliza la barra invertida y resuelve `http://evil.example/` (verificado con `new URL("/\\evil.example", "http://127.0.0.1:5173/")` → `http://evil.example/`). Tampoco se rechazan caracteres de control ni `/login`. |
| **Activo/escenario** | `state.from` inyectado en el historial (script del mismo origen, extensión o manipulación manual de `history.state`) que apunte a `/\evil.example`. |
| **Evidencia** | `frontend/src/App.tsx:29-34`; consumidores en `:41-54`; único productor legítimo `RequireAuth.tsx:32` (`location.pathname + location.search`, ya normalizado por el navegador, sin barras invertidas). Pruebas actuales solo cubren `https://…` y `//…` (`tests/frontend/imp9-t01-session-return.test.tsx:131-148`). |
| **Causa raíz** | Filtro basado solo en prefijos; no se contempla la canonicalización de `\` a `/` del parser de URLs. |
| **Impacto** | **No hay open-redirect explotable hoy:** `location.pathname` no puede contener `\` y el estado de historial solo lo escribe código de la app; además React Router navega con `history.pushState`, que rechaza URLs de otro origen con `SecurityError` (no navega). En el peor caso —si algún día se inyectara el estado— el resultado sería una excepción de navegación, no una salida a un dominio externo. Es una debilidad de defensa en profundidad, no una vulnerabilidad alcanzable. |
| **Probabilidad / confianza** | Baja de explotación; alta de reproducir la resolución de URL. `CORROBORATED`. |
| **Recomendación `REMEDIATE`** | Endurecer a una allowlist de ruta interna: rechazar `\`, caracteres de control y `//`; opcionalmente parsear con `new URL(from, window.location.origin)` y exigir `origin === window.location.origin` y `pathname` que empiece por `/`; añadir caso `"/\\evil.example"` y `"/login"` a la prueba. Cambio pequeño, sin impacto funcional. |
| **Prueba exigida** | Unitario: `from` `"/\\evil.example"`, `"/login"` y `"https://evil"` terminan en `/`; `"/import-review?x=1"` y `"/%5Cevil"` se conservan como rutas internas. |

### 4.3 `IMP9-T02-A03` — `S56` no envía archivos sueltos ni prueba el clic del botón · **LOW (cobertura)**

| Campo | Detalle |
|---|---|
| **Problema** | El escenario verifica que ambos botones/inputs existen y que el resumen de archivos es correcto, pero **no pulsa «Importar»** con la selección de archivos ni hace clic en «Seleccionar archivos» (usa `set_input_files` directamente). El Gate no demuestra el recorrido completo archivos sueltos → `import-batch` → `/import-review`. |
| **Activo/escenario** | Regresión futura en `onImportBatch`, en `selectBatchFiles` para archivos sin `webkitRelativePath` o en el filtrado por profundidad que rompa solo el origen de archivos. |
| **Evidencia** | `tests/e2e/battery.py:3228-3245` (solo resumen) y `:3276-3281` (cancela sin enviar); `_select_import_files` en `:354-364`. El envío sí está cubierto a nivel de hook en `tests/frontend/imp7-t02-api.test.tsx:157-198` con `File` sin `webkitRelativePath` y en `frontend/src/shared/api/hooks.ts:365-390` (`depth === null` se incluye). |
| **Causa raíz** | Para evitar el diálogo nativo se asigna el input directamente; no se añadió un envío real del origen de archivos al escenario. |
| **Impacto** | Bajo: no hay defecto funcional (el hook acepta archivos sueltos y el lote secuencial los sube), pero una regresión del cableado UI→hook en ese origen pasaría el Gate. |
| **Probabilidad / confianza** | Media de regresión futura; el comportamiento actual es correcto. `CORROBORATED`. |
| **Recomendación `DEFER`** | En el siguiente pase E2E (Tester o `P-05b`), añadir a `S56` un envío de 2 archivos sueltos reales con verificación de `import-batch`, progreso y fila en `/import-review`, y limpiar los borradores. Alternativa mínima: espiar `HTMLInputElement.prototype.click` en un test de componente al pulsar el botón. |
| **Prueba exigida** | E2E: seleccionar archivos sueltos → `Importar` → 2 POST `import-batch` reales → `/import-review` con 2 filas → limpieza. |

---

## 5. Observaciones `INFO`

| ID | Detalle |
|---|---|
| `IMP9-T02-I01` | `RequireAuth.tsx:32` guarda `pathname + search`, sin `location.hash`. Ninguna ruta del producto usa anclas (`/search?focus=query` usa query), por lo que el retorno es correcto hoy; si se añaden anclas, conviene incluir `location.hash`. |
| `IMP9-T02-I02` | El TTL de 8 h no elimina el caso «sesión expira a mitad de subida»: el resumen se escribe en `sessionStorage` solo al completar (`importWorkflow.ts:137`), así que el retorno lleva a `/library` o `/`, no a `/import-review`, aunque los borradores ya creados persisten. Con OCR de minutos por archivo y 200 archivos es un caso extremo; no hay refresco silencioso por decisión documentada (`docs/architecture/04…:21`). |
| `IMP9-T02-I03` | `battery.py:3279` usa `page.wait_for_timeout(400)` para la comprobación negativa «0 peticiones» tras cerrar el modal; es un margen fijo, no una espera de producto, y acompaña a aserciones positivas. `git diff --check` reporta un salto de línea final en `IMP9-T01-dev-session-frontend-suite.txt` y un espacio final en `IMP9-T01-e2e-loop1-gate-failed.txt` (evidencias, no código). |
| `IMP9-T02-I04` | En `ImportFolderDialog.tsx:310-330`, el `aria-label` del grupo y el `<p>` visible repiten «Archivos seleccionados»; un lector de pantalla lo anuncia dos veces. Se puede dejar el `aria-label` y marcar el rótulo visible como parte del contenido, o usar un nombre más específico («Resumen de archivos seleccionados»). |
| `IMP9-T02-I05` | El árbol de trabajo contiene `STATE.md` modificado (metadatos de fase) y `.pi/` sin versionar. Fuera del diff y del alcance; antes de `G-12` hay que asegurar que `.pi/` no se versiona y que `STATE.md` se cierra en el commit de gobernanza. |
| `IMP9-T02-I06` | TTL de 8 h sin *idle timeout* ni revocación por inactividad; `access_token` sigue en el JSON de login (el frontend usa la cookie `HttpOnly`) y `Secure` depende de HTTPS. Para app local en loopback con 1 `admin` + 3 `users` es un riesgo bajo y coherente con `ADR-001`/`G-3`; si se publica fuera de loopback, conviene un *idle timeout* o exigir HTTPS. |

---

## 6. Declaración explícita de severidades

- **`CRITICAL`: 0.**
- **`HIGH`: 0.**
- **`MEDIUM`: 0.**
- **`LOW`: 3** (`A01`, `A02`, `A03`).
- **`INFO`: 6** (`I01`–`I06`).
- **`RIESGO ACEPTADO`: 0.** Ningún hallazgo se marca como aceptado; no se invoca `G-10` (sigue pendiente). Las recomendaciones `DEFER` son propuestas de planificación, no aceptación de riesgo, y requieren decisión del CTO/Lino.

---

## 7. Dictamen

**`READY_WITH_CONCERNS`.**

El correctivo `P-05-IMP9` cumple el encargo: la sesión pasa a 8 h con `exp`, `expires_in` y `Max-Age` alineados desde una sola constante, sin tocar `HttpOnly`/`SameSite`/`Secure`/`Path`/`sv`/CSRF ni debilitar la revocación por `session_version` o el logout; el retorno a la ruta interrumpida funciona, conserva la query y no abre un redirect externo ni bucles; el modal vuelve a ofrecer archivos sueltos y carpeta con `accept` correcto, resúmenes y límites por origen, checkbox solo de carpeta, pistas accesibles e i18n ES/EN de las claves nuevas. Las pruebas no se debilitaron, el Gate registra 65/65 y las evidencias son coherentes; contratos 0 drift, guardia 4/4, `ruff`/`mypy`/`tsc`/`eslint` en 0, higiene 0 y sin dependencias nuevas.

Las reservas son menores y no bloquean: copy del título/descripción todavía exclusivo de carpeta (`A01`), endurecimiento de `safeInternalPath` contra barras invertidas (`A02`) y una brecha de cobertura E2E del envío real de archivos sueltos (`A03`), más seis observaciones informativas. **No hay `CRITICAL` ni `HIGH`.**

---

## 8. Residuales y recomendaciones (sin `G-10`)

1. **`A01`** — Neutralizar el copy del modal y actualizar la prueba del encabezado (`P-05b`, cambio de 4 claves + 1 test).
2. **`A02`** — Endurecer `safeInternalPath` (rechazar `\`, controles, `//` y opcionalmente `/login`) con casos de prueba; recomendado antes de `G-12` por ser defensa en profundidad barata.
3. **`A03`** — Añadir a `S56` un envío real de archivos sueltos con `import-batch` y verificación en `/import-review`, o espiar el clic del botón en componente (Tester/`P-05b`).
4. **`I02`/`I06`** — Documentar en `P-05b` la ausencia de refresco deslizante e *idle timeout*, y evaluar si el producto lo necesita antes de publicar fuera de loopback (`G-12`).
5. **`I05`** — No versionar `.pi/`; cerrar `STATE.md` con el commit de gobernanza del bloque.
6. **Diferidos de bloques previos** (sin cambios): LOW/INFO de `IMP7`/`IMP8` y `A03` de `P-05-IMP7` siguen vigentes y no se ven afectados por este diff.

**Checks del Tester/Architect pendientes y fuera de este dictamen:** Gate E2E completo, backend canónico/invertido completo, `pnpm`/`uv audit`, `pnpm build`, teardown y validación de `temporary/`/`IMP/`/`IMP2/`. El Auditor no los ejecutó (no se tocan puertos ni el Gate) y no emite el `PASSED` funcional.

- Auditor (OpenCode Harness, sesión hija independiente) · `2026-12-02`
