# IMP12-T02 — Cierre del Architect — Impeccable, picker, export/edición en lote y score

- **Bloque:** `P-05-IMP12` · **Tarea:** `IMP12-T02` · **Riesgo:** 2
- **Base:** `e1bfcd3` · **Commits:** `faad639` (Pase A) y `6e709b9` (Pase B) · **Fecha:** `2026-12-05` · **P4 = 0**
- **Dictamen:** **`PASSED`**

## Pase A
- **CA-01 impeccable:** `engine-probe` no disponible → procedimiento manual (`audit`/`harden`/`polish` + `craft-floor`). Tokens de control/foco/tinte; bordes de botones e inputs con contraste **4.76:1** Claro y **3.59:1** Oscuro (mínimos), hover/foco 5.93–7.97:1; «Límites del lote» tintado + borde + acento 4 px; jerarquía/superficies en todas las vistas; 0 gradientes, 0 overflow 1440×900/360×800; 18 capturas.
- **CA-03:** «Revisar»/«Review»; «Aceptar y guardar todo el lote» arriba (`import-accept-all-top`) y abajo (`import-accept-all-bottom`) con el mismo handler y bloqueo; «← Volver a Biblioteca» remarcado en lote y visor (cabecera/pie).
- **CA-06:** «Puntuación» fuera de `ResultCard`/`CitationLink`; `score` intacto en DTO/Evals.
- **TDD:** 18 failed → GREEN; frontend **517/517**.

## Pase B
- **CA-02:** hooks `usePickFolder`/`useFolderPreview`; picker primero, preview sin rutas (ref interna) y fallback transparente a `webkitdirectory`; cancelar no cambia nada; recursivo recalcula preview.
- **CA-04:** `document_ids` en export y botones «Exportar seleccionados a Excel» en Biblioteca/Búsqueda con estado de descarga.
- **CA-05:** modal `BulkEditDialog` accesible con conteo, aviso RBAC, precarga del primero, 9 campos con checkbox, envío solo de marcados, resultado `updated/forbidden/not_found` y refresco de búsqueda.
- **TDD:** 21 failed → GREEN; frontend **539/539**; `typecheck`/`lint`/`build` 0; higiene 0.

## Residuales (`P-05b`, sin `G-10`)
- `L01` aplicar un campo marcado vacío puede limpiar datos sin confirmación; `L03` segundo «Aplicar» tras éxito puede enviar ids vacíos; `I01` borde decorativo de paneles <3:1 (el bloque «Límites» cumple tinte+borde+acento); `I04` variables nuevas fuera de `.env.example`; `I06` claves i18n sin uso.

- Architect: `architect` (OpenCode Harness) · `2026-12-05`
