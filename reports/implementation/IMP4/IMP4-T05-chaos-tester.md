# IMP4-T05 — Tester independiente: auditoría QA exploratoria adversaria («humano que falla constantemente»)

**Proyecto:** DocLenz (`<PROJECT_ROOT>`)
**Bloque:** `P-05-IMP4` (post-cierre) · **Tarea:** `IMP4-T05`
**Rol:** Tester independiente (sesión hija separada; el Architect no ejecutó ni suplantó esta batería)
**Fecha:** `2026-11-27` · **HEAD:** `e32d16a` (`e32d16a302f078b5e884372510a6443a9711372c`)
**Alcance:** auditoría exploratoria de solo lectura. **No se corrigió ningún defecto de producto.**
**P4 = 0** (sin rutas absolutas, sin secretos, sin escrituras en `%TEMP%`).
**Datos:** 100 % sintéticos · `LLM_ENABLED=false` · `LLM_PROVIDER=disabled`.

---

## 1. Dictamen global

| Métrica | Resultado |
|---|---|
| Escenarios ejecutados | **20 / 20** (`continue-on-failure`, ninguno omitido) |
| `OK` | **10** |
| `DEFECTO` | **7** |
| `MEJORA UX` | **3** |
| HTTP `5xx` (navegador + API) | **0** |
| `console.error` | **30** (29 logs de red 4xx del navegador + 1 blob revocado; **0 errores JS de aplicación**) |
| `pageerror` | **1** (`FORBIDDEN` por promesa no capturada en el borrado ajeno) |
| Defectos `ALTA` | **2** |
| Defectos `MEDIA` | **3** |
| Defectos `BAJA` | **4** |
| Mejoras UX (`MEDIA`/`BAJA`) | **2 / 2** |

**Dictamen de calidad: NO CONFORME para cerrar sin correcciones.** El producto resiste la mayor parte del caos sin `500`, sin corrupción de BD y con RBAC de backend correcto, pero hay **dos defectos `ALTA`** en flujos visibles de lote y permisos, y **un `MEDIA`** que incumple un requisito explícito de `IMP4-T02` (imagen original en `/unreadable-review` desde la primera llegada). No se emite `PASSED` de aceptación: esta tarea es auditoría, no corrección.

---

## 2. Entorno real ejecutado (cero muletas)

- **Arranque:** `start_environment()` de `tests/e2e/support/runtime.py`, sin editar `tests/`: Uvicorn real en `127.0.0.1:8000` (`app.main:app`) + Vite real en `127.0.0.1:5173` (`pnpm dev`), con BD SQLite aislada en `tests/.tmp/e2e-<uuid>`, almacenamiento y fixtures sintéticos provisionados por `provision.py`.
- **Seed sintético:** `admin` y `user` (credenciales del arnés, nunca reales). Sin credenciales demo ni overrides.
- **LLM:** `LLM_ENABLED=false` y `LLM_PROVIDER=disabled` verificados en `api/v1/health`.
- **Navegador:** Playwright CLI del venv de `backend/`, Chromium real **canal `msedge` 158.0.4370.45**, headless.
- **Viewports:** `1440×900` (A1–E19) y `390×844` (E20).
- **Cero muletas:** sin `page.route`, `context.route`, mocks, relojes falsos, `localStorage` inyectado ni respuestas simuladas. Solo se usó `DataTransfer`/`File` del propio navegador para simular el arrastre de 3 archivos (ver §7).
- **Script:** `temporary/chaos-qa/chaos_qa.py` (efímero) + `probe_b6.py` (diagnóstico focalizado). Logs en `temporary/chaos-qa/`.
- **Captura global por escenario:** `console` tipo `error`, `pageerror`, toda respuesta HTTP `≥ 500` (método/URL/estado) y `4xx` para diagnóstico; validaciones visibles en ES; efecto real en BD vía API y consulta directa a la SQLite aislada.
- **Continua tras fallo:** cada escenario abrió contexto/página propios; ninguno abortó la batería.

**Evidencias normalizadas:** `reports/implementation/IMP4/evidence/IMP4-T05-chaos-*` (JSON/TXT + 9 PNG). No se tocó `IMP4-T04-*`, `IMP/` ni `IMP2/`.

---

## 3. Conteo exacto de consola, pageerror y HTTP 5xx

| Categoría | Total | Desglose |
|---|---:|---|
| `console.error` | **30** | 29 × `Failed to load resource` (respuestas 4xx del navegador) + 1 × `net::ERR_FILE_NOT_FOUND` de un `blob:` revocado (B6) |
| Errores JS de aplicación (`console.error`) | **0** | — |
| `pageerror` | **1** | E19: `FORBIDDEN` (promesa rechazada sin `catch` al confirmar borrado ajeno) |
| HTTP `5xx` | **0** | 0 en UI (proxy Vite) y 0 en llamadas directas a la API |
| HTTP `4xx` observados | 39 eventos | 401×3, 403×8, 404×6, 409×4, 415×4, 422×14 (esperados por el caos; incluye duplicados API+UI de sondas) |

**Desglose de los 30 `console.error` por escenario:**

| Escenario | Eventos | Naturaleza |
|---|---:|---|
| A1 | 2 | `favicon.ico` 404 (defecto `BAJA` D06) |
| A2 | 3 | 401 de login incorrecto (ruido de red esperado) |
| B5 | 7 | 415/422 de rechazos esperados |
| B6 | 3 | 2 × 422 esperados + 1 × `ERR_FILE_NOT_FOUND` del blob (defecto D10) |
| B7 | 2 | 422 de PATCH inválido con doble clic (sin 5xx) |
| B8 | 1 | 404 de la comprobación posterior al borrado (esperado) |
| C12 | 2 | 404 de documento inexistente (esperado) |
| D13 | 4 | 422/403 de rutas inválidas (esperado) |
| D15 | 2 | 404 de miniatura de la fila resucitada tras F5 (consecuencia de D02) |
| E18 | 1 | 422 de contraseña de 8 caracteres (defecto UX U04) |
| E19 | 3 | 403 de `/users` (×2) y 403 del DELETE ajeno (defecto D05) |
| Resto | 0 | A3, B4, C9, C10, C11, D14, E16, E17, E20 |

> Los logs «Failed to load resource» de 401/403/404/415/422 son emitidos por el navegador para respuestas HTTP esperadas; **no son excepciones JavaScript**. Se contabilizan completos por transparencia y se separan de los errores de aplicación (0).

---

## 4. Tabla de los 20 escenarios

| # | Escenario | Estado | Resultado verificable |
|---|---|---|---|
| **A1** | Acceso directo sin sesión a 8 rutas | **DEFECTO (`BAJA`)** | 8/8 redirigen a `/login` con vista limpia y sin sidebar; **2 `console.error` por `favicon.ico` 404** (D06). |
| **A2** | Login vacío/parcial/espacios/3 fallos | **OK** | Avisos de campos obligatorios, credenciales inválidas ×3 sin bloqueo, espacios recortados y login correcto posterior. |
| **A3** | Borrar token del storage y navegar/actuar | **DEFECTO (`BAJA`)** | No hay revalidación: la cookie HttpOnly mantiene la sesión; navegar sigue autenticado y la subida responde 201 (D07/D09). F5 completo sí redirige a `/login`. |
| **B4** | 3 archivos a la vez en DropZone | **OK** | Aviso «3 archivos… solo se cargará el primero»; se crea **1** documento y la UI queda usable. |
| **B5** | `.txt`, `.md`, PDF falso/0 bytes/truncado, PNG 0 bytes, pasarela | **MEJORA UX (`BAJA`)** | **0 filas** en documentos/recibos/ítems para los 7 archivos; rechazo visible. Mensajes imprecisos en archivos corruptos (U05). |
| **B6** | Imagen borrosa → `/unreadable-review` → recargar | **DEFECTO (`MEDIA`)** | 0 filas por 2 ilegibles y **1 borrador** por la boleta válida. **La primera vista muestra la imagen rota** (2×2 px, `ERR_FILE_NOT_FOUND`); tras «Volver a cargar» sí se ve (D10). |
| **B7** | Borrador: F5, oculto, ítems vacíos, montos inválidos, RUC/fecha, doble clic | **DEFECTO (`BAJA`)** + UX `MEDIA` | F5 conserva el borrador; oculto en Inicio/Biblioteca/Búsqueda; doble clic = 2 PATCH 422, **0 `500`**; RUC `123` y fecha vacía se guardan con alertas; **2 ítems vacíos persisten como «-»** (D03). Error de montos genérico (U01). |
| **B8** | Eliminar → Cancelar → Eliminar → confirmar | **OK** | Cancelar no borra; confirmar redirige a `/library`, 404 posterior y **0 huérfanos** en `receipts`/`receipt_items`. |
| **C9** | Confirmado en solo lectura + descarga | **OK** | Campos `<span>` sin inputs; «Descargar original» entrega **bytes idénticos** (mismo tamaño y SHA-256). |
| **C10** | Editar y Cancelar | **OK** | Sin `PATCH`; tras F5 el emisor y el ítem originales permanecen. |
| **C11** | XSS/caracteres extremos | **OK** | `<script>`/`onerror` se muestran como texto literal; `window.__xss` indefinido; 0 nodos inyectados; 0 `console.error`. |
| **C12** | Documento inexistente autenticado | **OK** | Estado «No se encontró el documento», 404 controlado, sin crash. |
| **D13** | Ruta vacía/inexistente/archivo/sistema/`..` | **DEFECTO (`BAJA`)** | Botón deshabilitado con ruta vacía; backend responde 422/403 con códigos distintos y **sin filtrar rutas**. La UI muestra **un único aviso genérico** para las 4 causas (D08). |
| **D14** | Carpeta vacía | **OK** | Resumen 0 encontrados/0 importados, sin filas, sin `500`, 0 documentos. |
| **D15** | Lote mixto: ver, eliminar, recargar, F5, guardar | **DEFECTO (`ALTA` + `MEDIA`)** | 5 filas, miniaturas y orden correctos; «Ver completo»/volver OK; eliminar 1 borra en BD; **«Volver a cargar» no sube nada** (D01); **F5 resucita la fila eliminada** (D02); doble «Guardar lote» = 2 POST, sin `500`, confirmados. |
| **E16** | Búsqueda hostil | **OK** | `""`, `***???((()))`, `OR AND NOT`, `""`, `<script>`, rango invertido y sin resultados: todos `200`, estado vacío limpio, **0 `5xx`**. |
| **E17** | Consulta vacía + LLM sin consentimiento | **MEJORA UX (`BAJA`)** | Toggle LLM no ofrecido con `LLM_ENABLED=false`; `llm_assisted` responde **422 `LLM_DISABLED`** con y sin consentimiento. La pregunta vacía se envía igual (U03). |
| **E18** | Cuota, contraseña, 5.º usuario, único admin | **MEJORA UX (`MEDIA`)** | Cuota `100`/`-5`/`abc`/vacía bloqueadas en UI sin PATCH; 5.º usuario **409 `USER_LIMIT_REACHED`**; degradar/desactivar/eliminar admin **409 `ADMIN_REQUIRED`**; botones/selects deshabilitados. Mínimo de contraseña UI 8 vs backend 12 (U04). |
| **E19** | RBAC `user` | **DEFECTO (`ALTA` + `MEDIA`)** | `/team` por URL muestra error genérico (D04); pestaña Sistema oculta; sin «Ejecutar corrida» y POST Evals **403**; **«Eliminar» visible en comprobante ajeno**, DELETE **403**, diálogo abierto sin mensaje y **1 `pageerror`** (D05). |
| **E20** | 390×844 + cambios rápidos Claro/Oscuro y ES/EN | **OK** | 4 pantallas × 3 toggles de tema × 4 de idioma: 0 `console.error`, 0 `5xx`, sin desbordamiento horizontal relevante. |

---

## 5. Hallazgos priorizados (7 campos por hallazgo)

### `IMP4-T05-D01` — `ALTA` · «Volver a cargar» de un omitido/ilegible no carga nada

- **Clasificación:** fallo reproducible.
- **Pasos:** `Importar carpeta` con `mixed-folder` → `/import-review` → fila `imagen-borrosa.png` («Omitido») → **Volver a cargar** → elegir `boleta-sunat.png` válida.
- **Actual:** no se emite ningún `POST` de subida, no se crea documento y la fila cambia solo a «Con alertas» sin número, tipo ni miniatura; «Guardar lote» la ignora (`documentIdsCount` la excluye).
- **Esperado:** subir el archivo elegido como borrador y reflejarlo en la revisión, o deshabilitar la acción si no está implementada.
- **Evidencia:** `evidence/IMP4-T05-chaos-D15-recarga-falsa-omitido.png`; `IMP4-T05-chaos-results.json` (D15: `POST /documents` = 0, documentos 7→7).
- **Impacto:** el usuario cree que reemplazó un archivo ilegible y el lote se guarda sin él. Es una acción visible que miente.

### `IMP4-T05-D05` — `ALTA` · «Eliminar» visible en comprobante ajeno y fallo silencioso con 403

- **Clasificación:** fallo reproducible.
- **Pasos:** login `user` → abrir `documents/<id>` de un comprobante subido por `admin` → pulsar **Eliminar** → confirmar en el diálogo.
- **Actual:** el botón aparece (1 en el visor; `canDelete` se pasa a `ReceiptEditor` pero no se aplica en el modo lectura), el backend responde **403** y el diálogo **queda abierto sin mensaje**; se registra **1 `pageerror` `FORBIDDEN`** por promesa no capturada. El documento sigue existiendo.
- **Esperado:** ocultar «Eliminar» cuando `canDelete=false` (ya registrado como `OBS-IMP4-01`) y, si el backend rechaza, cerrar el diálogo y mostrar un error claro.
- **Evidencia:** `evidence/IMP4-T05-chaos-E19-borrado-ajeno-403.png`; `IMP4-T05-chaos-pageerrors.txt`.
- **Impacto:** acción prohibida ofrecida al usuario + callejón sin salida + excepción no controlada.

### `IMP4-T05-D02` — `MEDIA` · F5 en `/import-review` resucita filas eliminadas

- **Clasificación:** fallo reproducible.
- **Pasos:** lote mixto → eliminar `boleta-valida.png` (desaparece y se borra en BD) → **F5** en `/import-review`.
- **Actual:** la revisión se reconstruye desde `sessionStorage` con el resumen original: la fila eliminada **reaparece** (5 filas) apuntando a un documento inexistente; además se pierde el estado de la recarga simulada. Se generan 2 `404` de miniatura.
- **Esperado:** reconciliar la revisión con la BD tras una recarga (o invalidar el lote al cambiar la sesión de revisión).
- **Evidencia:** `evidence/IMP4-T05-chaos-D15-F5-resucita-eliminado.png`.
- **Impacto:** el usuario puede intentar confirmar documentos borrados; el resumen deja de ser fiable.

### `IMP4-T05-D10` — `MEDIA` · La primera vista de `/unreadable-review` muestra la imagen rota

- **Clasificación:** fallo reproducible (confirmado con sonda focalizada).
- **Pasos:** Biblioteca → subir `imagen-borrosa.png` → llegar a `/unreadable-review`.
- **Actual:** en la primera llegada el `<img class="unreadable-image">` queda en **2×2 px**, `naturalWidth=0`, y el navegador registra `net::ERR_FILE_NOT_FOUND` sobre el `blob:`. La alerta y el nombre del archivo sí se muestran. Tras pulsar **Volver a cargar**, la imagen se ve a **420×281**. Causa observada: el efecto de montaje consume la clave de un solo uso y revoca el `ObjectURL` antes de que el `<img>` lo cargue (doble invocación de efectos en modo desarrollo con `StrictMode`).
- **Esperado:** mostrar la imagen original desde la primera llegada, sin revocar el `ObjectURL` antes de su carga.
- **Evidencia:** `evidence/IMP4-T05-chaos-B6-primera-vista-rota.png` (primera vista) y `IMP4-T05-chaos-B6-unreadable-review.png` (tras recargar); diagnóstico en `temporary/chaos-qa/probe_b6.log` (no versionado).
- **Impacto:** incumple el requisito «imagen local original + alerta» de `IMP4-T02/T04`; el usuario no ve el documento que debe reemplazar.

### `IMP4-T05-D04` — `MEDIA` · Un `user` que abre `/team` por URL ve un error genérico

- **Clasificación:** fallo reproducible.
- **Pasos:** login `user` → navegar manualmente a `/team`.
- **Actual:** `GET api/v1/users` responde **403** y la vista muestra «No se pudo completar la operación / Inténtalo de nuevo en unos momentos», sin explicar el permiso ni redirigir.
- **Esperado:** redirigir a Inicio o mostrar la vista de equipo en solo lectura que el componente declara (`team.readonly.notice`), nunca un error de sistema.
- **Evidencia:** `evidence/IMP4-T05-chaos-E19-team-user-error.png`.
- **Impacto:** confusión y ruido de consola; el diseño de solo lectura es código muerto porque el endpoint es solo `admin`.

### `IMP4-T05-U01` — `MEDIA` · Errores de edición de montos sin mensaje por campo

- **Clasificación:** observación heurística (UX).
- **Pasos:** borrador → `Subtotal=abc`, `Total=-5` → **Guardar**.
- **Actual:** único aviso «No se pudo guardar el comprobante.»; no se resalta el campo ni se explica que el importe debe ser numérico y ≥ 0 (el backend responde 422 de validación Pydantic).
- **Esperado:** validación previa junto al campo y mensaje específico.
- **Evidencia:** `evidence/IMP4-T05-chaos-B7-validacion-generica.png`.
- **Impacto:** el humano que falla no sabe qué corregir; prueba y error.

### `IMP4-T05-U04` — `MEDIA` · Mínimo de contraseña inconsistente entre UI (8) y backend (12)

- **Clasificación:** fallo reproducible de consistencia UI/backend (UX).
- **Pasos:** Configuración → Personal → contraseña actual incorrecta + nueva de 8 caracteres → Cambiar contraseña.
- **Actual:** la UI acepta 8 y el backend responde **422** (`NewPassword` exige 12); el usuario solo ve «No se pudo cambiar la contraseña». Con 7 caracteres sí aparece «al menos 8».
- **Esperado:** un único mínimo (12) y mensaje real (longitud o contraseña actual incorrecta).
- **Evidencia:** `IMP4-T05-chaos-results.json` (E18).
- **Impacto:** mensaje engañoso y fricción garantizada con contraseñas de 8–11.

### `IMP4-T05-D03` — `BAJA` · Ítems vacíos se guardan como líneas «-»

- **Clasificación:** fallo reproducible.
- **Pasos:** borrador → **Añadir ítem** ×2 sin rellenar → Guardar.
- **Actual:** se persisten 2 filas con `description="-"` (sustitución de `toPatchPayload`), sin cantidad, unidad, precio ni total y sin alerta.
- **Esperado:** bloquear o descartar líneas sin descripción/importe antes de persistir.
- **Evidencia:** `IMP4-T05-chaos-results.json` (B7: 2 ítems «-»).
- **Impacto:** ensucia la ficha y los totales; el humano que falla deja basura permanente.

### `IMP4-T05-D06` — `BAJA` · `favicon.ico` 404 en cada carga sin sesión

- **Clasificación:** fallo reproducible (consola).
- **Pasos:** abrir las 8 rutas protegidas sin sesión (contexto nuevo).
- **Actual:** 2 `console.error` «Failed to load resource: 404» sobre `/favicon.ico`; la redirección y la ausencia de sidebar sí son correctas.
- **Esperado:** cero errores de consola (favicon declarado o ruta servida).
- **Evidencia:** `IMP4-T05-chaos-console.txt` (A1).
- **Impacto:** ruido que oculta errores reales y contradice el criterio A1.

### `IMP4-T05-D07` / `IMP4-T05-D09` — `BAJA` · Divergencia de sesión: borrar el bearer no cierra la sesión

- **Clasificación:** fallo reproducible de expectativa / decisión de diseño a documentar.
- **Pasos:** login `admin` → abrir Inicio → borrar `doclenz.session` de `localStorage` → navegar a Inicio y luego a Biblioteca → subir una boleta.
- **Actual:** dos manifestaciones del mismo estado: (a) la navegación sigue autenticada y no revalida; (b) la subida responde **201** y abre el visor porque la **cookie HttpOnly** sigue autenticando. No hay redirección ni revocación. F5 completo sí redirige a `/login` porque el gate lee el bearer ausente.
- **Esperado:** una única fuente de sesión coherente: si desaparece el token que la UI considera activo, cerrar sesión/redirigir; o eliminar el bearer y usar cookie como fuente única documentada.
- **Evidencia:** `IMP4-T05-chaos-results.json` (A3).
- **Impacto:** estado de sesión ambiguo; si se usa cookie-first, el bearer en `localStorage` es ruido y un riesgo de confusión.

### `IMP4-T05-D08` — `BAJA` · Importar carpeta no distingue la causa del fallo

- **Clasificación:** fallo reproducible (UX).
- **Pasos:** Importar carpeta con ruta inexistente, archivo, carpeta protegida del sistema y travesía fuera de la allowlist.
- **Actual:** los 4 casos muestran el mismo texto «No se pudo importar la carpeta. Inténtalo de nuevo.», aunque el backend devuelve **422 `FOLDER_NOT_FOUND`**, **422 `NOT_A_DIRECTORY`**, **403 `PROTECTED_PATH`** y **403 `PATH_OUTSIDE_ALLOWED_ROOT`**. No se filtra ninguna ruta del servidor (verificado).
- **Esperado:** traducir el código de error a un mensaje por causa; `reasonTranslationKey` ya existe pero no se usa para errores de petición.
- **Evidencia:** `evidence/IMP4-T05-chaos-D13-import-generico.png`.
- **Impacto:** «inténtalo de nuevo» no puede funcionar para una ruta inexistente o prohibida.

### `IMP4-T05-U05` — `BAJA` · Mensajes de rechazo imprecisos para archivos corruptos

- **Clasificación:** observación heurística (UX).
- **Pasos:** subir PDF de 0 bytes, PDF truncado y texto renombrado a `.pdf`.
- **Actual:** 0 bytes → «No se pudo completar la operación»; contenido inválido con extensión `.pdf` → «Solo se aceptan archivos PDF e imágenes» (aunque la extensión sí es PDF). La pasarela sí recibe su mensaje específico.
- **Esperado:** distinguir «archivo vacío/corrupto» de «formato no permitido» y de «no es comprobante».
- **Evidencia:** `IMP4-T05-chaos-results.json` (B5).
- **Impacto:** el usuario no sabe si cambiar el archivo, la extensión o el contenido.

### `IMP4-T05-U03` — `BAJA` · La consulta vacía se envía al backend

- **Clasificación:** observación heurística (UX).
- **Pasos:** Búsqueda → Consulta → pulsar **Preguntar** sin escribir pregunta.
- **Actual:** se ejecuta `POST api/v1/query` con `question=""` y se muestra una respuesta genérica (200).
- **Esperado:** deshabilitar el envío o pedir una pregunta.
- **Evidencia:** `IMP4-T05-chaos-results.json` (E17).
- **Impacto:** llamada inútil y respuesta sin valor.

---

## 6. Falsos positivos y observaciones no defectuosas (declarados)

| Ítem | Veredicto | Motivo |
|---|---|---|
| B5: primera aserción esperaba «Formato de archivo no permitido» | **Falso positivo del arnés** | La UI usa «Solo se aceptan archivos PDF e imágenes»; el rechazo es correcto y deja **0 filas**. Corregida la aserción; el mensaje impreciso queda como U05. |
| B6: aserción de alerta buscaba «ilegible/legible» | **Falso positivo del arnés** | El copy real «Este archivo no se pudo clasificar como comprobante…» es claro y correcto. |
| B6: `naturalWidth` en la segunda vista | **No es falso positivo; se aisló con sonda** | La primera vista sí está rota (2×2, `naturalWidth=0`); la segunda funciona (900×600). Se reporta D10, no una «imagen rota siempre». |
| D15: orden «válidos primero / omitidos al final» | **Falso positivo del arnés** | La última fila es `failed` (carta), no `skipped`; el orden real es `ok, ok, skipped, failed, failed` y es correcto. |
| B7: doble clic genera 2 PATCH | **Observación, no defecto** | Ambos reciben 422; no hay `500`, duplicación ni corrupción. No hay guarda anti-doble-submit, pero el efecto es inocuo. |
| D15: doble clic genera 2 `confirm-batch` | **Observación, no defecto** | El estado final es idempotente (confirmados), sin `500` ni duplicados. |
| Logs 401/403/404/415/422 en consola | **Ruido de red esperado** | Emitidos por Chromium para respuestas HTTP; no son excepciones de la aplicación. |
| `max-height` móvil / overflow | **OK** | Sin desbordamiento horizontal relevante en las 4 pantallas medidas. |

---

## 7. Cobertura no ejecutada y limitaciones reales

1. **Arrastrar 3 archivos** se simuló con el API del navegador (`DataTransfer` + `File`) disparando `dragenter/dragover/drop` reales sobre `DropZone`; no se automatizó el arrastre desde el Explorador de Windows (el efecto en la app es el mismo, sin mocks de red).
2. **Selector de archivos**: se usó el *file chooser* de Playwright; no se automatizó el diálogo nativo del sistema operativo.
3. **`abc` en cuota**: el input `type=number` impide teclearlo; se inyectó con el setter nativo + evento `input` para llegar a la validación de React. Se declara como técnica de entrada, no como mock.
4. **5.º usuario**: la UI deshabilita «Añadir usuario» al llegar a 4; el **409 `USER_LIMIT_REACHED`** se comprobó contra la API real (no se forzó la UI a enviarlo).
5. **Ruta protegida del sistema**: se probó `C:<sep>Windows` en este host Windows; si la carpeta no existiera, el backend devolvería `FOLDER_NOT_FOUND` en lugar de `PROTECTED_PATH`. Se observó `PROTECTED_PATH`.
6. **LLM real**: no se probó ningún proveedor externo (G-5); solo el camino `LLM_ENABLED=false` (422 `LLM_DISABLED`).
7. **Navegadores**: solo Chromium/Edge 158; no Safari/Firefox.
8. **Red lenta/timeouts**: no se simuló latencia ni caída de red (habría requerido `route`, prohibido).
9. **Evals admin**: ejecutar una corrida real de Evals como `admin` no forma parte de los 20 escenarios; solo se verificó el bloqueo de `user` (403) y la UI de solo lectura.
10. **%TEMP%**: 0 archivos creados por esta auditoría; los `e2e-*.txt` existentes en `%TEMP%` son previos (octubre/13-nov), ajenos a esta corrida.

---

## 8. Teardown e higiene verificados

- `stop_environment()` ejecutado en `finally`: **8000 = 0 listeners**, **5173 = 0 listeners**, **workdir eliminado** (`tests/.tmp/e2e-<uuid>`).
- **0 procesos** `uvicorn`/`vite`/`doclenz` propios en ejecución tras el cierre.
- **0 artefactos** de esta auditoría en `%TEMP%`; script, logs y descargas efímeras quedaron en `temporary/chaos-qa/`.
- **`check-hygiene.py` = `0 findings (P4 = 0)`** tras la última escritura de evidencia y del informe.
- **Sin cambios de producto:** no se editó `backend/`, `frontend/` ni `tests/` permanentes. `git status` solo muestra `STATE.md` (modificación previa del Architect), el task file y las evidencias nuevas; **sin commit ni push** (no corresponde al Tester).
- **Normalización P4 mínima divulgada:** para dejar la higiene en 0 se normalizaron en `IMP4-T05-chaos-task.md` dos rutas de ejemplo (`documents/…` sin barra inicial y `C:<sep>Windows`). **No cambia el alcance de la tarea**; el resto del archivo quedó intacto.

---

## 9. Evidencias

| Archivo | Contenido |
|---|---|
| `evidence/IMP4-T05-chaos-results.json` | 20 escenarios, checks, hallazgos, conteos y teardown (P4 = 0) |
| `evidence/IMP4-T05-chaos-console.txt` | 30 `console.error` con escenario y URL |
| `evidence/IMP4-T05-chaos-pageerrors.txt` | 1 `pageerror` (`FORBIDDEN`, E19) |
| `evidence/IMP4-T05-chaos-network.txt` | 4xx/5xx observados (5xx = 0) |
| `evidence/IMP4-T05-chaos-B5-rechazo-pdf-falso.png` | Rechazo de PDF falso con aviso |
| `evidence/IMP4-T05-chaos-B6-primera-vista-rota.png` | Imagen rota en la primera llegada a `/unreadable-review` |
| `evidence/IMP4-T05-chaos-B6-unreadable-review.png` | Imagen visible tras «Volver a cargar» |
| `evidence/IMP4-T05-chaos-B7-validacion-generica.png` | Aviso genérico al guardar montos inválidos |
| `evidence/IMP4-T05-chaos-D13-import-generico.png` | Aviso genérico de importación |
| `evidence/IMP4-T05-chaos-D15-recarga-falsa-omitido.png` | Fila ilegible marcada «Con alertas» sin documento |
| `evidence/IMP4-T05-chaos-D15-F5-resucita-eliminado.png` | Fila eliminada reaparecida tras F5 |
| `evidence/IMP4-T05-chaos-E19-team-user-error.png` | `user` en `/team` con error genérico |
| `evidence/IMP4-T05-chaos-E19-borrado-ajeno-403.png` | Diálogo de borrado abierto tras 403 |

---

## 10. Recomendación priorizada para `P-05b` (sin implementar aquí)

1. **P0 — D01:** implementar de verdad «Volver a cargar» en `/import-review` (subir el archivo elegido y reflejarlo) o retirar el botón de las filas omitidas/fallidas.
2. **P0 — D05:** aplicar `canDelete` en `ReceiptEditor` (ocultar «Eliminar») y capturar el 403 con mensaje + cierre del diálogo (`OBS-IMP4-01`).
3. **P1 — D10:** no revocar el `ObjectURL` de `/unreadable-review` antes de la carga; corregir el efecto de un solo uso.
4. **P1 — D02:** reconciliar `/import-review` con la BD al recargar (o invalidar el lote) y no resucitar documentos borrados.
5. **P1 — D04:** redirigir a Inicio o renderizar equipo en solo lectura para `user`.
6. **P2 — U01/U04:** validación por campo en montos; unificar mínimo de contraseña (12) y mensajes reales.
7. **P2 — D03/D08/U05/U03/D06/D07:** pulidos de datos y mensajes + favicon + decisión documentada de sesión (bearer vs cookie).

**Detención:** no se corrige nada en esta tarea; el informe queda para decisión del CTO y de Lino antes de `P-05b`.
