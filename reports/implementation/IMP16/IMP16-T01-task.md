# IMP16-T01 — Frontend: Login 2 columnas, duplicados individuales, ruta «Cambiar» y fix bulk-edit

- **Bloque:** `P-05-IMP16` · **Tarea:** `IMP16-T01` · **Riesgo:** 2
- **Base:** `2955c04` · **Fecha:** `2026-12-09` · **P4 = 0**
- **G-11 ESTRICTO:** NO tocar ni borrar `temporary/` (ni `Remove-Item` sobre él).
- **Skill:** `.agents/skills/impeccable/` para el Login y el acabado.

## CA-01 Login en 2 columnas (`LoginView.tsx` + `styles.css` + i18n)
- Escritorio ≥960 px: dos columnas equilibradas centradas. Izquierda: `<img src="/login-hero.png">` (o `.webp`) con **fallback automático** a una ilustración SVG sobria Navy/Slate si falta/falla (nunca imagen rota; `naturalWidth>0` para la imagen real), titular de impacto y resumen de 3 puntos ES/EN (textos del paquete). Derecha: tarjeta «Iniciar sesión» actual intacta (validación/a11y).
- 360×800: una columna, sin overflow. Claro/Oscuro, sin gradientes, contraste AA.

## CA-02 Duplicados en carga individual (`DocumentView.tsx` + `ReceiptEditor.tsx` + i18n)
- Para `review_status==="draft"` y **sin** `?from=import-review`, consultar `useCheckDuplicates` con `[document.id]` al cargar, al editar `receipt_type/series/correlative` y tras `Re-extraer datos` (reutiliza hooks existentes).
- Si hay match confirmado: bloque «Posible duplicado» con datos del existente (tipo/número/emisor/fecha/total) y **solo** `Conservar ambos` y `Reemplazar anterior` (deshabilitado con motivo si `can_replace=false`); `Eliminar` sigue disponible para descartar el borrador.
- `Guardar` bloqueado mientras hay duplicado sin decisión (aviso claro). `Conservar ambos`: guardado normal que confirma el nuevo. `Reemplazar anterior`: PATCH del borrador con `keep_draft=true` y luego `confirm-batch` con `replace_pairs=[{document_id, replace_document_id}]` en un flujo seguro (si falla, el borrador editado permanece); refresca e indica resultado.
- Mantener intacto el flujo del lote (`?from=import-review`) y el editor actual.

## CA-03 Ruta de almacenamiento solo con «Cambiar» (`SystemTab.tsx` + i18n)
- Campo `#settings-storage-path` `readOnly`/`disabled` con estilo de solo lectura; botón **`Cambiar`/`Change`** al costado.
- `Cambiar` invoca `usePickFolder` (`POST system/pick-folder`): `supported:false` → aviso claro headless y no habilita escritura; elegida una carpeta distinta → diálogo de confirmación con ruta actual y nueva, botones **`Cancelar`** y **`Confirmar cambio`**; confirmar → `PATCH settings/system` y refresco/confirmación; error visible.
- No mostrar la ruta completa en logs; la UI sí muestra la ruta configurada (es su función). Mantener cuota y resto de ajustes.

## CA-04 Fix «Editar en lote» (`SearchView.tsx` + `BulkEditDialog.tsx`)
- Congelar `bulkDocumentIds` al abrir el modal; `handleBulkApply` usa ese snapshot (nunca `selectedIds` vacío).
- Error y resultado mutuamente excluyentes (`setBulkResult(null)` al error, `setBulkError(false)` al éxito; render condicional).
- Tras éxito: refresco de `/search`, confirmación con resumen y evitar reenvío con `[]` (deshabilitar `Aplicar` hasta cambiar un campo o cerrar; botón `Cerrar` limpio). Nunca mostrar error y éxito a la vez.

## TDD y verificación
- RED→GREEN en `tests/frontend/` para los 4 CAs (layout/hero fallback, detección/decisión/bloqueo/reemplazo, ruta readOnly+Cambiar+confirmación, snapshot bulk y exclusividad error/éxito). Actualizar pruebas existentes sin debilitar.
- `pnpm typecheck/lint/test/build` 0; `check-hygiene.py = 0`; capturas Claro/Oscuro 1440/360 del Login.
- Reporte `reports/implementation/IMP16/IMP16-T01-designer.md` + evidencias `IMP16-T01-*`. Sin commit/push.

## Prohibiciones
`backend/` (salvo necesidad justificada), contratos, `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, **`temporary/`**; commit/push; datos reales; rutas de host. No te autoapruebes.

- Architect: `architect` · `2026-12-09`
