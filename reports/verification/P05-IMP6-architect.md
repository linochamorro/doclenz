# P-05-IMP6 — Cierre del bloque (Architect) y guía de validación para Lino

**Bloque:** `P-05-IMP6` — Navegación del visor, selector nativo de carpetas, búsqueda estructurada, filtros ordenados y exportación Excel.
**Paquete:** `docs/sdd/packages/P-05-IMP6-ux-search-folder-export.md` · **Tareas:** `IMP6-T01`..`IMP6-T03`.
**Harness:** OpenCode (`agentScope: "project"`) · **Fecha:** `2026-12-02` · **HEAD:** `9bf4c6a` · **P4 = 0**.
**Dictamen:** **`CONFORME / PASSED`** (`CA-01`..`CA-05`).

---

## 1. Resultado por criterio

| CA | Criterio | Veredicto | Evidencia |
|---|---|---|---|
| `CA-01` | «Volver a Biblioteca» en cabecera/pie del visor, sin destruir edición | **PASSED** | 5/5 checks en vivo; diálogo de cambios sin guardar |
| `CA-02` | Selector nativo de carpeta, conteos/límites/recursivo e `import-batch` draft | **PASSED** | 6/6 checks; 1/5 vs 4/2 niveles; 200/50/512; drafts ocultos hasta Guardar lote |
| `CA-03` | Búsqueda sobre datos estructurados y tarjetas limpias | **PASSED** | 5/5 checks; edición reflejada, `SafeHighlight`, sin OCR crudo |
| `CA-04` | Filtros en 3 filas + rango de montos + validaciones/solo-filtros | **PASSED** | 5/5 checks; sin «Fecha exacta»; `/search` inicial vacío |
| `CA-05` | Exportación `.xlsx` segura con `openpyxl` | **PASSED** | 8/8 checks; 2 hojas, orden, formatos, Formula Injection neutralizada |

**Gate E2E Human-Like:** **57/57 PASSED** (56 escenarios + capturas), sin muletas, 0 `pageerror`, 0 HTTP 5xx.
**Auditor:** `READY_WITH_CONCERNS` sin `CRITICAL`/`HIGH`; `A01` MEDIUM corregido, `A02/A03` LOW corregidos; `A04`–`A07` diferidos a `P-05b`.

---

## 2. Cambios entregados

1. **Visor:** botón `← Volver a Biblioteca` en cabecera y `Volver a Biblioteca` en la barra inferior; en edición abre diálogo «Cambios sin guardar» (Seguir editando / Salir sin guardar). ES/EN, 1440×900 y 360×800.
2. **Importar carpeta nativo:** `<input type="file" webkitdirectory multiple>` + `Seleccionar carpeta`; nombre de carpeta, conteo soportados/ignorados, avisos de vacío/cancelado/sin soportados, checkbox de subcarpetas alineado (1 nivel por defecto, hasta 5), límites 200/50 MB/512 MB. Backend `POST <API>/documents/import-batch` multipart con cookie/CSRF, `as_draft=true` y `ImportFolderSummary`; `import-folder` conservado.
3. **Búsqueda estructurada:** `SearchResult.receipt` con cabecera e ítems; el resumen estructurado participa de forma prioritaria y el snippet sale de campos limpios (OCR solo como extracto acotado si no hay campo). Ediciones de RUC/emisor/ítem/monto se reflejan.
4. **Filtros:** Fila 1 Tipo/Frase/Modo; Fila 2 Fecha desde+hasta; Fila 3 Monto mínimo+máximo; sin Fecha exacta en UI (`date_eq` sigue en API); validación de negativos/rangos invertidos; búsqueda solo con filtros y bloqueo de envío vacío.
5. **Excel:** `GET <API>/receipts/export.xlsx` con `openpyxl`, solo confirmed+Receipt, filtros, orden determinista, hojas `Comprobantes`/`Ítems`, estilos/formatos/freeze/autofiltro y sanitización de Formula Injection. Botones en `/library` y `/search`.

---

## 3. Calidad y DoD

- Backend: **667 passed / 3 skipped / 0 failed** en orden canónico e **invertido**.
- Frontend: **337/337** (40 archivos); `tsc`/`eslint`/`build` en 0.
- Contratos: 0 drift, guardia **4/4**, **34 `operationId` únicos**.
- `ruff` 0; `mypy --strict` 0 (86 archivos); `uv audit` 0 (74, `openpyxl` autorizado por el paquete); `pnpm audit` 0.
- Higiene `0 findings (P4 = 0)`; teardown 0 listeners 8000/5173; `IMP/`/`IMP2/` intactos (105 hashes); `temporary/` intacto; 0 push.
- **Commit local** de cierre sin remoto/push.

---

## 4. Guía corta de validación para Lino (§5)

Arranque desde la raíz (sin Docker):

```powershell
cd backend
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
# otra terminal
cd frontend
pnpm dev --host 127.0.0.1 --port 5173
```

1. **Visor:** abre un comprobante; `← Volver a Biblioteca` en cabecera y `Volver a Biblioteca` al final. Entra a editar, cambia un campo y pulsa volver: debe preguntar «Cambios sin guardar»; «Seguir editando» conserva el formulario.
2. **Importar carpeta:** pulsa `Seleccionar carpeta` y elige una carpeta real con PDF/imágenes. Verifica nombre, conteo soportados/ignorados, checkbox de subcarpetas (sin marcar = solo primer nivel; marcado = hasta 5), límites y que `/import-review` abra con los archivos; no deben aparecer en Biblioteca hasta «Guardar lote».
3. **Búsqueda:** busca un comprobante; la tarjeta debe mostrar tipo, serie-correlativo, emisor/RUC, fecha, moneda, subtotal/IGV/total e ítems resaltados, sin OCR crudo. Edita un emisor/RUC/ítem y vuelve a buscar: debe encontrar el valor nuevo.
4. **Filtros:** comprueba las 3 filas (Tipo/Frase/Modo; fechas juntas; montos juntos), sin «Fecha exacta». Prueba fecha invertida y monto negativo: aviso claro y sin búsqueda. Busca solo con «Factura» y texto vacío; debe devolver resultados. Al abrir `/search` no debe listar toda la biblioteca.
5. **Excel:** en Biblioteca y en Búsqueda pulsa `Exportar a Excel`; descarga `doclenz-comprobantes-YYYY-MM-DD.xlsx`, con hojas «Comprobantes» e «Ítems», orden y montos formateados. Si tienes un comprobante con un campo que empiece por `=`, verifica que Excel lo muestra como texto, no como fórmula.
6. **Responsive/i18n:** revisa 1440×900 y 360×800, Claro/Oscuro y ES/EN; sin overflow ni textos mezclados.

---

## 5. Pendientes no bloqueantes para `P-05b`

- `A04` exportación con «Frase exacta», `A05` límite de 50 MB todo-o-nada, `A06` constantes de profundidad/cupos duplicadas, `A07` offset de extracto OCR.
- Backfill de embeddings de documentos previos y limpieza de `tests/.tmp`/capturas viejas.
- `LICENSE` MIT, badge CI, erratas de `README.md`, `playwright` a `dev`, `F05-T05`, `G-11` y `G-12`.

---

## 6. Firma

- Architect: `architect` (OpenCode Harness, `agentScope: "project"`)
- Fecha: `2026-12-02`
- Datos 100 % sintéticos · Sin Docker · Sin LLM reales · Única dependencia nueva autorizada: `openpyxl` · Sin `%TEMP%` · `temporary/` intacto
