# P-05-IMP7 — Cierre del bloque (Architect) y guía de validación para Lino

**Bloque:** `P-05-IMP7` — Lote con selección múltiple, progreso real, duplicados y regreso a Revisión de lote.
**Paquete:** `docs/sdd/packages/P-05-IMP7-batch-ux-progress-duplicates.md` · **Tareas:** `IMP7-T01`..`IMP7-T03`.
**Harness:** OpenCode (`agentScope: "project"`) · **Fecha:** `2026-12-02` · **HEAD:** `9fbccaa` · **P4 = 0**.
**Dictamen:** **`CONFORME / PASSED`** (`CA-01`..`CA-04`).

---

## 1. Resultado por criterio

| CA | Criterio | Veredicto | Evidencia |
|---|---|---|---|
| `CA-01` | Modal con «Seleccionar archivos» y «Seleccionar carpeta» + resumen previo | **PASSED** | 2 inputs reales, nota de permiso, resumen 2/1, límites, subcarpetas solo con carpeta, ruta manual |
| `CA-02` | Progreso real archivo por archivo `0 % → 100 %` | **PASSED** | `value/max/aria-valuenow`, texto vivo, 3 POST secuenciales, 100 % en el `pushState`, fallo intermedio tolerado |
| `CA-03` | Duplicados por `tipo + serie + correlativo` con 3 decisiones | **PASSED** | badge/detalle, `Guardar lote` bloqueado, `replace_pairs` (403 RBAC / 422 integridad), intra-lote, eliminar solo el borrador |
| `CA-04` | Regreso a Revisión de lote sin perder el lote | **PASSED** | `?from=import-review`, etiquetas, `Guardar` mantiene `draft`, eliminar vuelve, diálogo de cambios sin guardar |

**Gate E2E Human-Like:** **61/61 PASSED**, sin muletas, 0 `pageerror`, 0 HTTP 5xx.
**Auditor:** `READY_WITH_CONCERNS`, **0 `CRITICAL` / 0 `HIGH`**; `A01`/`A02`/`A05`/`A06`/`A11` corregidos, resto diferido a `P-05b` sin `G-10`.
**Tester independiente:** **52/52** aserciones en vivo en 3/3 corridas; dictamen `CONFORME / PASSED`.

---

## 2. Cambios entregados

1. **Modal Opción A:** dos orígenes (`Seleccionar archivos` con `multiple accept` y `Seleccionar carpeta` con `webkitdirectory` + nota de permiso), resumen DocLenz con origen, soportados/ignorados y límites 200/50 MB/512 MB; subcarpetas solo cuando aplica; ruta manual conservada.
2. **Progreso real:** importación secuencial de un archivo por petición (`as_draft=true`, cookie/CSRF), `<progress value/max/aria-valuenow>` y texto `Procesando X de N (P %): nombre`; el 100 % se pinta antes de abrir `/import-review`; un fallo no aborta el lote.
3. **Duplicados:** `POST /api/v1/documents/check-duplicates` normaliza `(tipo, serie, correlativo)` y devuelve coincidencias confirmadas (`can_replace` según RBAC) e intra-lote; en `/import-review` aparecen `Posible duplicado` y las acciones `Cargar nuevamente`, `Reemplazar anterior` y `Eliminar del lote`; `Guardar lote` se bloquea hasta decidir y envía `replace_pairs`. El backend revalida que el par sea un duplicado real y borra el anterior de forma segura.
4. **Regreso al lote:** `Ver completo` abre `?from=import-review`; cabecera y pie vuelven a `Revisión de lote`; `Guardar` conserva `review_status='draft'` (nuevo `keep_draft` en el PATCH, retrocompatible) y regresa; `Eliminar` retira solo ese borrador; las ediciones y duplicados se reconcilian al volver.
5. **Contratos:** `openapi-v1.json`, `contracts-manifest.json` y `schema.ts` regenerados: 35 operaciones, 0 drift, guardia 4/4, `operationId` únicos.

---

## 3. Calidad y DoD

- Backend: **693 passed / 3 skipped / 0 failed** en orden canónico e **invertido**.
- Frontend: **373/373** (45 archivos); `tsc`/`eslint`/`build` 0.
- `ruff` 0; `mypy --strict` 0 (87 archivos); contratos 0 drift y guardia **4/4**.
- `uv audit` 0 (74 paquetes); `pnpm audit` 0.
- Higiene `0 findings (P4 = 0)`; teardown 0 listeners 8000/5173; `IMP/`/`IMP2/` intactos (105 archivos); `temporary/` intacto; `docs/images/` restaurado a HEAD; **0 push**.

---

## 4. Guía corta de validación para Lino

> Los servidores de desarrollo que estaban abiertos se detuvieron para liberar los puertos del Gate. Reinícialos así:

```powershell
cd backend
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
# otra terminal
cd frontend
pnpm dev --host 127.0.0.1 --port 5173
```

1. **Importar archivos sueltos (CA-01):** en Biblioteca pulsa `Importar carpeta`; prueba `Seleccionar archivos` con 2 PDF/imágenes válidos y 1 `.txt`. Debes ver «Archivos seleccionados», 2 soportados/1 ignorado, los límites y ningún aviso de «no es una carpeta». Con `Seleccionar carpeta` aparece la nota de confirmación del navegador y el checkbox de subcarpetas.
2. **Progreso real (CA-02):** importa 3 archivos (incluye uno ilegible). La barra debe avanzar de 0 % a 100 % y el texto nombrar el archivo actual; al terminar abre `/import-review` con el resumen cuadrado (importados + omitidos + fallidos = encontrados). Si un archivo falla, el resto continúa.
3. **Duplicados (CA-03):** importa de nuevo un comprobante que ya esté en Biblioteca (misma serie-correlativo). Verás `Posible duplicado`, el detalle del existente y las tres acciones. `Guardar lote` queda bloqueado hasta elegir. Prueba:
   - `Cargar nuevamente`: conserva el anterior y confirma el nuevo.
   - `Reemplazar anterior`: borra el anterior y confirma el nuevo (como `user`, debe estar deshabilitado si el existente es de otro).
   - `Eliminar del lote`: quita solo el borrador.
   Con dos archivos iguales en el mismo lote, la segunda fila no permite reservar el mismo confirmado.
4. **Regreso al lote (CA-04):** en `/import-review` pulsa `Ver completo`; la cabecera y el pie deben decir `Volver a Revisión de lote`. Edita el emisor y pulsa `Guardar`: vuelve al lote, el dato está actualizado y el documento **sigue en borrador** (no aparece aún en Biblioteca). `Eliminar` retira solo ese borrador y vuelve. Si vuelves con cambios sin guardar, aparece «Cambios sin guardar».
5. **Responsive/i18n:** revisa 1440×900 y 360×800, Claro/Oscuro y ES/EN; sin overflow ni textos mezclados.

---

## 5. Pendientes no bloqueantes para `P-05b`

- `A03` (MEDIUM preexistente): decidir si los borradores deben ser privados en `GET`/`PATCH` de documentos.
- `A04` (fail-open de `check-duplicates`), `A07`/`A08` (archivos/borradores huérfanos), `A09`/`A10` (instrumentación E2E y normalización SQL) y `L2-I01/I02`.
- Verificación PostgreSQL/pgvector del nuevo endpoint y del reemplazo en CI Linux.
- `LICENSE` MIT, badge CI, erratas de `README.md`, `playwright` a `dev`, `F05-T05`, `G-11` y `G-12`.

---

## 6. Firma

- Architect: `architect` (OpenCode Harness, `agentScope: "project"`)
- Fecha: `2026-12-02`
- Datos 100 % sintéticos · Sin Docker · Sin LLM reales · Sin `%TEMP%` · `temporary/` intacto · Sin `git push`
