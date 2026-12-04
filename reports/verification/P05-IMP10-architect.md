# P-05-IMP10 — Cierre del bloque (Architect) y guía de validación para Lino

**Bloque:** `P-05-IMP10` — Zoom en visor, estado «Editado» en lote, progreso de Re-extraer, fix de emisor SUNAT y selección múltiple en Biblioteca/Búsqueda.
**Paquete:** `docs/sdd/packages/P-05-IMP10-viewer-zoom-edited-badge-reextract.md` · **Tareas:** `IMP10-T01`..`IMP10-T03`.
**Harness:** OpenCode · **Fecha:** `2026-12-03` · **HEAD:** `0a51aad` · **P4 = 0**.
**Dictamen:** **`CONFORME / PASSED`** (`CA-01`..`CA-05`).

---

## 1. Resultado por criterio

| CA | Criterio | Veredicto |
|---|---|---|
| `CA-01` | Zoom `-`/`+`/`100 %` en el visor | **PASSED** |
| `CA-02` | Badge «Editado» + guardar en lote / guardar y confirmar | **PASSED** |
| `CA-03` | Progreso vivo en «Re-extraer datos» | **PASSED** |
| `CA-04` | Razón social del emisor completa (sin logo/eslogan) | **PASSED** |
| `CA-05` | Selección múltiple + borrado/ver en conjunto | **PASSED** |

**Gate E2E:** **71/71 PASSED**, 0 `pageerror`, 0 HTTP 5xx.
**Auditor:** `READY_WITH_CONCERNS`, 0 CRITICAL/HIGH; `A01`–`A03` remediados, resto diferido a `P-05b` sin `G-10`.
**Tester independiente:** CA-01..CA-05 PASSED con navegador real.

---

## 2. Cambios entregados

1. **Zoom del visor:** barra compacta con `-` (25 %, mín 50), indicador, `+` (25 %, máx 300) y `Restablecer`; la imagen escala con scroll interno sin romper la columna de datos; reset a 100 al cambiar documento o página.
2. **«Editado» y confirmación individual:** badge y contador en `/import-review`; desde `Ver completo`, `Guardar en el lote` mantiene el borrador y marca `Editado`; `Guardar y confirmar` confirma, lo retira del lote y vuelve a `/library` si era el último.
3. **Re-extraer con progreso:** barra 10→92→100, texto vivo con porcentaje, botón deshabilitado y confirmación estable tras el refetch.
4. **Parser de emisor:** prioriza la razón social situada justo sobre el `RUC:` (con sufijo societario o la candidata válida más cercana), evitando logos de dos líneas, eslóganes y direcciones sin prefijo.
5. **Selección múltiple:** checkboxes y maestro en Biblioteca (con RBAC deshabilitado y confirmación) y en Búsqueda (cola «Ver seleccionados» sin perder la búsqueda, borrado solo de propios); `POST` a `documents/bulk-delete` con `deleted/forbidden/not_found` y `SearchResult.can_delete`.

---

## 3. Calidad y DoD

- Backend **718+718**; frontend **469/469**; Gate **71/71**.
- `ruff`, `mypy --strict`, `tsc`, `eslint`, `build`, contratos 0 drift/guardia 4/4 (36 `operationId`), `uv audit`/`pnpm audit`: **0**.
- Higiene **0 (P4 = 0)**; teardown 0 listeners; `temporary/`, `IMP/`, `IMP2/` y `docs/images/` intactos; **0 push**.

---

## 4. Guía corta de validación

1. **Zoom:** abre un comprobante, pestaña Imagen. Prueba `+` hasta 300 % (scroll dentro del visor, sin mover la ficha), `-` hasta 50 % y `Restablecer`; cambia de página o documento y comprueba que vuelve a 100 %.
2. **Editado y confirmar:** importa un lote, entra a `Ver completo`, edita y pulsa `Guardar en el lote`; vuelve al lote y verás `Editado` y `Editados: 1`. Repite y usa `Guardar y confirmar`: debe confirmarse, desaparecer del lote y llevarte a Biblioteca si era el último.
3. **Re-extraer:** pulsa `Re-extraer datos`; la barra debe avanzar, el botón quedar deshabilitado y al terminar mostrarse `Datos re-extraídos.` sin desaparecer.
4. **Emisor:** sube un comprobante con logo/eslogan sobre la razón social; el nombre debe ser la razón social completa, no el logo.
5. **Selección:** en Biblioteca marca varios y usa `Eliminar seleccionados` (diálogo con conteo) o `Limpiar selección`; en Búsqueda marca resultados, usa `Ver seleccionados` (cola anterior/siguiente) y elimina solo los propios. Prueba 360 px y modo Oscuro/English.

---

## 5. Pendientes no bloqueantes para `P-05b`

- `A04` `can_delete` opcional fail-open; `A05` resumen del lote; `A06` maestro/`indeterminate`; `A07` pluralización; `A09` formato/clave sin uso.
- `A02` barrido de archivos huérfanos si el proceso cae entre commit y borrado; verificación PostgreSQL del endpoint en CI.
- Heredados de IMP7/IMP8/IMP9 y `F05-T05`, limpieza de `tests/.tmp`, `LICENSE` MIT, badge CI y `README.md`, `playwright` a `dev`, `G-11` y `G-12`.

---

## 6. Firma

- Architect: `architect` (OpenCode Harness) · `2026-12-03`
- Datos sintéticos · Sin Docker · Sin LLM reales · `temporary/` intacto · Sin `git push`
