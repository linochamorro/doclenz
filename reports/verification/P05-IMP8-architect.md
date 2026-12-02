# P-05-IMP8 — Cierre del bloque (Architect) y guía de validación para Lino

**Bloque:** `P-05-IMP8` — Accesos rápidos reales en Inicio, progreso vivo individual, campos completos en Visor y modal exclusivo de carpeta.
**Paquete:** `docs/sdd/packages/P-05-IMP8-ux-polish-shortcuts-editor.md` · **Tareas:** `IMP8-T01`, `IMP8-T02`.
**Harness:** OpenCode (`agentScope: "project"`) · **Fecha:** `2026-12-02` · **HEAD:** `7cd333a` · **P4 = 0**.
**Dictamen:** **`CONFORME / PASSED`** (`CA-01`..`CA-04`).

---

## 1. Resultado por criterio

| CA | Criterio | Veredicto | Evidencia |
|---|---|---|---|
| `CA-01` | Accesos rápidos reales en Inicio | **PASSED** | file chooser nativo + subida `draft` con progreso y visor; modal de carpeta desde Inicio con flujo completo; `/search?focus=query` con foco real |
| `CA-02` | Progreso vivo y sin texto duplicado | **PASSED** | 17 muestras `0→35→…→100`, una sola etiqueta, fases con nombre/porcentaje, `100` antes de navegar, `aria-label/valuenow` |
| `CA-03` | Campos largos completos en Visor/Editor | **PASSED** | `textarea rows=2`, lectura `pre-wrap`, textos 232/185/158 chars persistidos, ancho full/two-thirds, 0 overflow 1440/360, Claro/Oscuro, ES/EN |
| `CA-04` | Modal «Importar carpeta» exclusivo de carpetas | **PASSED** | sin «Seleccionar archivos» ni `import-files-input`; carpeta/nota/recursivo/resumen/límites/progreso/ruta manual; duplicados y regreso al lote intactos |

**Gate E2E Human-Like:** **64/64 PASSED**, sin muletas, 0 `pageerror`, 0 HTTP 5xx.
**Auditor:** `READY_WITH_CONCERNS`, **0 `CRITICAL` / 0 `HIGH` / 0 `MEDIUM`**; `A01`/`A02`/`A03`/`I01` corregidos en `7cd333a`, resto diferido a `P-05b` sin `G-10`.
**Tester independiente:** **CA-01..CA-04 PASSED** con navegador real y dictamen `CONFORME / PASSED`.

---

## 2. Cambios entregados

1. **Inicio con acciones reales:** `Subir comprobante` abre el selector nativo en el mismo clic y sube un borrador con progreso; `Importar carpeta` abre el mismo modal de Biblioteca sin navegar; `Buscar` va a `/search?focus=query` y enfoca el buscador. Mientras hay una carga, las acciones se deshabilitan entre sí.
2. **Progreso individual vivo:** un único medidor compartido (Inicio/Biblioteca) con `uploading` 0–35 %, `processing` 35–92 % con pulso y nombre saneado, y `completed` 100 % antes de navegar; sin la etiqueta duplicada anterior.
3. **Visor/editor sin recortes:** RUC compacto + razón social amplia; direcciones de emisor y cliente a ancho completo con `textarea rows=2` en edición y texto multilínea en lectura; nombre de cliente a ancho completo; descripción de ítems con textarea y ancho prioritario.
4. **Modal solo de carpetas:** se retiró «Seleccionar archivos» y su input; quedan `Seleccionar carpeta` con nota de permiso, recursivo, resumen DocLenz, límites 200/50 MB/512 MB, progreso real por archivo y ruta manual.
5. **Reutilización:** `useReceiptUpload` y `useFolderImportWorkflow` concentran la lógica compartida entre Inicio y Biblioteca, sin duplicar flujos ni contratos.

---

## 3. Calidad y DoD

- Backend: **693 passed / 3 skipped / 0 failed** en orden canónico e **invertido**.
- Frontend: **404/404** (50 archivos); `tsc`/`eslint`/`build` 0.
- `ruff` 0; `mypy --strict` 0 (87 archivos); contratos 0 drift y guardia **4/4** (35 `operationId`).
- `uv audit` 0 (74 paquetes); `pnpm audit` 0.
- Higiene `0 findings (P4 = 0)`; teardown 0 listeners 8000/5173; `IMP/`/`IMP2` intactos; `temporary/` intacto; `docs/images/` restaurado; **0 push**.

---

## 4. Guía corta de validación para Lino

> Detén cualquier servidor previo y arráncalo de nuevo si hace falta:

```powershell
cd backend
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
# otra terminal
cd frontend
pnpm dev --host 127.0.0.1 --port 5173
```

1. **Inicio → Subir comprobante:** pulsa el acceso rápido. Debe abrirse el explorador directamente. Elige un PDF o imagen: verás la barra avanzar con tres fases (`Subiendo…`, `Procesando OCR y extrayendo datos…` con nombre y porcentaje, `Completado`), sin texto repetido, y al terminar el visor del borrador.
2. **Inicio → Importar carpeta:** pulsa el acceso rápido; se abre el modal sin salir de Inicio. Comprueba que **solo** existe `Seleccionar carpeta` (sin «Seleccionar archivos»), la nota de confirmación del navegador, el checkbox de subcarpetas y los límites. Elige una carpeta con 2 comprobantes válidos y 1 `.txt`, importa y verifica el progreso por archivo y `/import-review`.
3. **Inicio → Buscar:** debe llevarte a Búsqueda con el cursor ya dentro del campo de texto.
4. **Campos largos en el visor:** abre un comprobante, pulsa `Editar` y comprueba que las direcciones de emisor y cliente son cajas de varias líneas y que la razón social/nombre ocupan el ancho. Escribe textos largos, guarda y vuelve a abrir: deben leerse completos, sin cortarse, también en móvil (360 px) y en modo Oscuro/English.
5. **Duplicados y lote:** importa una carpeta con un comprobante ya existente; en `/import-review` deben seguir apareciendo `Posible duplicado`, las tres decisiones y el bloqueo de `Guardar lote` hasta elegir; `Ver completo` debe volver a `Revisión de lote` manteniendo el borrador.

---

## 5. Pendientes no bloqueantes para `P-05b`

- `A04` fast path si el OCR responde antes del primer tick de 220 ms (nunca se muestra 100 antes de la respuesta).
- `A05` flake preexistente de `imp-t02-auth-ux`, `A06` instrumentación del arnés e INFO `I02`–`I07` (deuda/documentación, rama `"files"` sin UI, evidencias por defecto).
- Heredados de `IMP7`: `A03` (privacidad de borradores), `A04`, `A07`–`A10`.
- `LICENSE` MIT, badge CI, erratas de `README.md`, `playwright` a `dev`, `F05-T05`, `G-11` y `G-12`.

---

## 6. Firma

- Architect: `architect` (OpenCode Harness, `agentScope: "project"`)
- Fecha: `2026-12-02`
- Datos 100 % sintéticos · Sin Docker · Sin LLM reales · Sin `%TEMP%` · `temporary/` intacto · Sin `git push`
