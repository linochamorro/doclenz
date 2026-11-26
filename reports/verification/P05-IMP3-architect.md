# P05-IMP3 — Reporte de verificación del bloque (Architect) · DocLenz

- **Bloque:** `P-05-IMP3` (mejora: fix `IGV(18.00)`, notificaciones de topes de carga, página `/import-review`) · **Riesgo:** 2
- **Harness:** `Pi Harness` (único, 0 paralelismo) · **Fecha:** `2026-11-25`
- **Tareas:** `IMP3-T01` → `IMP3-T02` → `IMP3-T03` (todas cerradas, `PASSED`)
- **Veredicto del bloque:** `P-05-IMP3 COMPLETADO CONFORME / PASSED` → listo para validación de Lino antes de `P-05b`

---

## 1. Punto de partida (línea base)

Después de `P-05-IMP2` (IMP2-T01..T03 `PASSED`, 37/37 E2E reales, 522 backend + 158 frontend, guardia 4/4, higiene 0), Lino validó en `/library` y el visor y detectó 3 hallazgos que motivaron `P-05-IMP3`:
1. Extractor de IGV fallaba cuando el porcentaje entre paréntesis no incluía `%` (ej. `IGV(18.00): S/ 42.07`) — capturaba `18.00` como monto y generaba falso `TOTAL_MISMATCH`.
2. `OBS-01`: falta alias `TOTAL DESCUENTOS` como etiqueta de descuento.
3. `RF-02b`: no había notificaciones de tope de carga ni página de revisión post-lote (`/import-review`).

Línea base verificada: 23 commits limpios en `main` (hasta `300a7c7`), `check-hygiene = 0`, `temporary/` intacto, 0 push (G-12), 100 % datos sintéticos.

---

## 2. Resumen por tarea y criterios de aceptación

| Tarea | Veredicto | Criterios cubiertos | Commit |
|---|---|---|---|
| `IMP3-T01` Backend: fix `IGV(18.00)` + `OBS-01` + `imported_items` | `PASSED` | CA-01 (≥ 6 pruebas), CA-02 (≥ 4 pruebas nuevas) | `28acf8a` |
| `IMP3-T02` Contratos + topes UI + `/import-review` | `PASSED` | CA-03 (contratos, guardia 4/4), CA-04 (topes UI), CA-05 (página `/import-review`, ES/EN, WCAG AA) | `8aabce4` + `57e8bb9` |
| `IMP3-T03` Gate E2E Human-Like real + DoD | `PASSED` | CA-06 (39/39 escenarios, 100 %) | `26f7f59`, `6e1e6df`, `f960e01`, `6a7a5ca` |

### CA-01 — Fix `IGV(18.00)` + `OBS-01` (`PASSED`)
- `_amount_from_line()` en `backend/app/domain/receipts.py`: regex corregida para eliminar `(18.00)` / `(18)` sin símbolo `%` además de `(18%)` / `18%`.
- Caso exacto sintético verificado: `Gravada: S/ 233.73`, `IGV(18.00): S/ 42.07`, `TOTAL A PAGAR: S/ 275.80` → `subtotal = 233.73`, `tax_igv = 42.07`, `total_amount = 275.80`, 0 warnings `TOTAL_MISMATCH`.
- `IGV (18.00): 42.07` y `IGV(18%): S/ 42.07` siguen funcionando (no regresión).
- `OBS-01`: `r"^TOTAL\s+DESCUENTOS\b"` añadido a `_DISCOUNT_LABELS`.

### CA-02 — `imported_items` en `FolderImportResponse` (`PASSED`)
- Nuevo modelo `FolderImportSuccessItem` (`document_id`, `name`, `receipt_type`, `receipt_number`, `validation_warnings`).
- `FolderImportResponse.imported_items` añadido manteniendo `imported`, `total_found`, `imported_documents`, `skipped`, `failed` (retrocompatibilidad).
- `run_folder_import()` popula `imported_items` tras persistir cada documento (sin consultas extra).
- Suite backend: **497 passed / 3 skipped / 0 failed** en orden canónico e invertido.

### CA-03 — Contratos OpenAPI/TS sin drift (`PASSED`)
- `openapi-v1.json`, `schema.ts`, `contracts-manifest.json`, `v1-planned-types.ts` regenerados con `export-contracts.py`.
- `FolderImportResponse.imported_items` + `FolderImportSuccessItem` expuestos, retrocompatibles.
- `export-contracts.py --check = 0`; guardia SHA-256 `test_contract_guard.py = 4/4`.

### CA-04 — Notificaciones de topes en UI (`PASSED`)
- `DropZone`: tarjeta advierte "solo 1 documento por vez"; al soltar >1 archivo, aviso `role="alert"` y solo se procesa `files[0]`.
- `ImportFolderDialog`: límites del lote visibles (200 archivos, 50 MB/archivo, 512 MB total, 5 niveles).
- ≥ 5 pruebas frontend (6 ejecutadas), suite frontend **171 passed / 0 failed**.

### CA-05 — Página `/import-review` (`PASSED`)
- Ruta de 1 segmento `/import-review` (cumple P4 en `check-hygiene.py`).
- Al finalizar `importFolder`, se guarda el lote en `sessionStorage` y se navega automáticamente a `/import-review` (cerrando el modal).
- Por cada archivo:
  - Correcto → solo `Editar` (enlaza al visor `/documents/:id`).
  - Con alertas → `Aceptar` (autorizar) + `Editar` (corregir campos), mostrando qué alerta requiere revisión.
  - Ilegible / Fallido / Omitido → estado y motivo traducido claramente.
- Paridad ES/EN en `dictionaries.ts`, cero gradientes, WCAG AA Claro/Oscuro.
- ≥ 6 pruebas frontend (7 ejecutadas), suite frontend **171 passed / 0 failed**.

### CA-06 — Gate E2E Human-Like real (`PASSED`, 100 %)
- `tests/e2e/battery.py`: 39 escenarios (S00..S39, incluidos S37/S38/S39 nuevos), `continue-on-failure`, 0 muletas (sin `page.route`, sin `context.route`, sin mocks, sin overrides, sin credenciales demo), procesos reales Uvicorn+Vite.
- **39/39 PASSED** (incluidos S37 IGV(18.00), S38 advertencia multi-archivo + límites de lote, S39 página `/import-review`).
- Dos defectos detectados y corrigidos sin relajar aserciones: orden de pasos de S16/S39 y entrada `UNSUPPORTED_EXTENSION` faltante en `REASON_KEYS` de `importFolder.ts`.

---

## 3. Definition of Done (bloque completo) — todo en 0

| Ítem | Estado |
|---|---|
| Backend canónico e invertido | **537 passed / 3 skipped / 0 failed** |
| Frontend | **171 passed / 0 failed** |
| E2E Human-Like | **39 / 39 PASSED** (100 %) |
| `ruff check .` | 0 errores |
| `mypy --strict` (82 archivos) | 0 issues |
| `tsc --noEmit` | 0 errores |
| `eslint src` | 0 errores |
| `pnpm build` | Exitoso |
| `export-contracts.py --check` | 0 (sin drift) |
| Guardia SHA-256 `test_contract_guard.py` | 4/4 PASSED |
| `uv audit --project backend` | 0 vulnerabilidades (74 paquetes) |
| `pnpm audit` | 0 vulnerabilidades |
| `check-hygiene.py` (P4 = 0) | 0 findings tras cada escritura |
| Teardown: listeners 8000/5173 | 0 listeners |
| Teardown: archivos en `%TEMP%` | 0 |
| `temporary/` intacto (G-11) | Sí, no borrado |
| `git push` (G-12) | 0 push, sin remoto |
| Dependencias nuevas (G-8) | 0 nuevas |
| Docker (G-7) / APIs LLM reales (G-5) | No usado |
| Datos 100 % sintéticos | Sí |

---

## 4. Evidencias reproducibles

Todas bajo `reports/implementation/IMP3/` (rutas normalizadas a `<PROJECT_ROOT>` / `<VENV>`, nada en `%TEMP%`):

- `IMP3/IMP3-T01-{task,developer,tester,architect}.md` + `evidence/` (9 archivos).
- `IMP3/IMP3-T02-{task,developer,designer,tester,architect}.md` + `evidence/` (9 archivos).
- `IMP3/IMP3-T03-{task,developer,tester,architect}.md` + `evidence/` (resultados E2E finales, consola, capturas).
- `reports/verification/P05-IMP3-architect.md` (este reporte).

---

## 5. Guía de validación para Lino (§5) — pasos para validar antes de `P-05b`

Ejecutar en el entorno local (backend con `uv`, frontend con `pnpm`, seed aislado):

1. **Arranque:** `cd backend && uv run uvicorn ...` (puerto 8000) y `cd frontend && pnpm dev` (puerto 5173), según `README.md`.
2. **IGV(18.00):** subir comprobante sintético con `IGV(18.00): S/ 42.07`; verificar en el visor que `IGV = 42.07` y **no** aparece alerta `TOTAL_MISMATCH`. Verificar `subtotal = 233.73`, `total = 275.80`.
3. **OBS-01 (`TOTAL DESCUENTOS`):** subir comprobante con `TOTAL DESCUENTOS: S/ 10.00`; verificar `discount_amount = 10.00`.
4. **Topes en `DropZone`:** arrastrar varios archivos; verificar aviso visible "solo se cargará el primero" y que solo se procesa `files[0]`.
5. **Límites de lote:** abrir "Importar carpeta"; verificar visibles 200 archivos, 50 MB/archivo, 512 MB total, 5 niveles.
6. **Página `/import-review`:** importar carpeta mixta (limpio + alerta + ilegible + omitido); verificar navegación automática a `/import-review`:
   - correcto → solo botón `Editar`;
   - con alerta → `Aceptar` + `Editar` (probar ambos);
   - ilegible/fallido → estado y motivo traducido.
7. **Paridad ES/EN:** cambiar idioma en el footer y verificar que todos los textos anteriores se traducen.
8. **Calidad:** ejecutar `check-hygiene.py` (0 findings), `ruff`, `mypy --strict`, `tsc`, `eslint`, `pnpm build`, `export-contracts.py --check`, guardia 4/4.

---

## 6. Puesta a disposición y siguiente paso

- Todo el código y las pruebas están commitados localmente en `main` (commits `28acf8a` … `6a7a5ca`), **sin `git push`** (G-12 pendiente).
- `.pi/` (estado del harness) queda sin rastrear, como corresponde.
- **Detención obligatoria:** el bloque `P-05-IMP3` queda cerrado a la espera de **validación de Lino** antes de iniciar `P-05b` (`F05-T05` Auditoría final global, `G-11` borrado físico de `temporary/`, `G-12` publicación en GitHub `doclenz`).

Quedo a la espera de la validación de Lino para proceder a `P-05b`.

