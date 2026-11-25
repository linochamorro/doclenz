# IMP2-T02 — Contratos regenerados + Visor limpio + botón «Re-extraer datos»

- **Bloque:** `P-05-IMP2` · **Depende de:** `IMP2-T01` · **Rol:** Designer + Developer · **Riesgo:** 2
- **Criterios:** `CA-04` (contratos), `CA-05` (≥8 pruebas frontend) · **Estado:** `PENDIENTE` · **Fecha:** `2026-11-24`

## 1. Objetivo
1. Regenerar `openapi-v1.json`, `frontend/src/shared/api/schema.ts` y `contracts-manifest.json` tras `POST /api/v1/documents/{id}/reextract`; `export-contracts.py --check = 0` y guardia SHA-256 4/4.
2. **Visor limpio** en `frontend/src/features/viewer/{DocumentView,ReceiptEditor}.tsx`: cuando `receipt !== null`, ocultar por completo la tarjeta heredada vacía «Campos extraídos» (`viewer-fields`) y colocar `ReceiptEditor` («Datos del comprobante») directamente en la columna derecha del `.viewer-grid`, junto al panel de páginas/texto OCR; responsive 390×844 y 1440×900, 0 gradientes, WCAG AA Claro/Oscuro.
3. Botón **«Re-extraer datos» / «Re-extract data»** conectado a `useReextractReceipt(id)` (POST reextract), con estados normal/cargando (`aria-busy`)/confirmación/error traducidos ES/EN. Sincronizar campos, ítems y alertas cuando llegan del backend o tras re-extraer (sin quedar en blanco por `useEffect` desactualizado).
4. Pruebas frontend TDD: no aparece «Campos extraídos» en comprobantes; «Datos del comprobante» aparece con todos los campos e ítems poblados; «Re-extraer datos» invoca el endpoint y refresca el formulario.

## 2. Verificación
Tester con re-collect `archivo::test` para **CA-05 ≥ 8**, suite frontend 0 fallos, guardia 4/4 y `--check` 0. Sin aserciones de ausencia como `PASSED`.

## 3. Límites
Sin datos reales (100 % sintéticos), Docker (G-7), LLM reales (G-5), dependencias nuevas (G-8), push (G-12), `%TEMP%`, rutas de host, gradientes ni commits sin reportes. No iniciar IMP2-T03.
