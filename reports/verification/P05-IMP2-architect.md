# P-05-IMP2 — Informe de verificación y entrega para la validación de Lino

- **Bloque:** `P-05-IMP2` (mejora tras la Ronda 2 exploratoria de Lino) · **Harness:** `OpenCode` (único, sin paralelismo)
- **Paquete:** `docs/sdd/packages/P-05-IMP2-sunat-parser-viewer.md` · **Fecha:** `2026-11-24`
- **Estado:** **`P-05-IMP2 COMPLETADO CONFORME / PASSED`** · **Pausa abierta: validación de Lino con comprobantes reales antes de P-05b**
- **Gates:** G-3/G-4 resueltos · G-5 no autorizado (0 llamadas LLM reales) · G-6 commits locales sin push · G-6b P4=0 · G-7 no autorizado · G-8 sin dependencias nuevas · **G-11 y G-12 NO ejecutados**

---

## 1. Resultado por tarea

| Tarea | Criterios | Veredicto | Aritmética verificada (sin duplicar) | Commit |
|---|---|---|---|---|
| `IMP2-T01` | CA-01..03 | `PASSED` | 16 ≥ 8, 85 ≥ 20, 11 ≥ 6; suite 522/3 en ambos órdenes | `6069af7` |
| `IMP2-T02` | CA-04/05 | `PASSED` | guardia 4/4 y `--check` 0; 16 ≥ 8 frontend, suite 158/158 | `979f6d1` |
| `IMP2-T03` | CA-06..09 | `PASSED` | 37 ≥ 36 escenarios E2E, 2/2 capturas, DoD en 0 | (commit de cierre) |

Todos los dictámenes los emitió un **Tester independiente** distinto por tarea, con re-collect `archivo::test` y reejecución. 100 % de datos sintéticos en código, pruebas, capturas y reportes; RUCs de fixture válidos módulo 11.

## 2. Verificación técnica consolidada

| Check | Resultado |
|---|---|
| Backend (orden canónico e invertido) | **522 passed, 3 skipped, 0 failed** en ambos |
| Frontend | **158/158** en 26 archivos |
| E2E Human-Like | **37/37** resultados reales, 0 muletas |
| ruff / mypy --strict | 0 / 0 (82 archivos) |
| tsc / eslint / pnpm build | 0 / 0 / OK |
| `export-contracts.py --check` y guardia SHA-256 | 0 drift / 4/4 |
| uv audit / pnpm audit | 0 / 0 |
| `check-hygiene.py` | **0 findings (P4=0)** tras cada escritura y en el cierre |
| Teardown | **0 listeners en 8000 y 5173**, 0 procesos propios, 0 nuevos en `%TEMP%` |

## 3. Entregables principales
1. **Reconstrucción visual `(y, x)`**: RapidOCR agrupa bboxes por tolerancia `0.6 × altura_mediana` y ordena por `x_min`; PyMuPDF usa `get_text("words")` con fallback OCR.
2. **RUC SUNAT corregido**: pesos `(5,4,3,2,7,6,5,4,3,2)`, regla `10→0 / 11→1`; `INVALID_RUC_CHECK_DIGIT` es solo warning. Series `([FB][A-Z0-9]{3}|E[B0-9][0-9]{2})-\d{1,8}`.
3. **Extractor de 4 layouts**: ticket térmico POS, OSE/efact, retail multicolumna (`BH37-12345`) y Factura A4 SUNAT SOL (`E001-1472`, 2 RUCs, crédito). Emisor/cliente separados, dirección multilínea, montos con `S/`, `S/.` y ruido `Si`, e ítems. Constancias de pasarela → `422 NOT_A_RECEIPT` sin guardar.
4. **`POST /api/v1/documents/{id}/reextract`** (admin y user) sin huérfanos.
5. **Visor limpio**: sin tarjeta heredada «Campos extraídos», «Datos del comprobante» en la columna derecha y botón «Re-extraer datos» con estados ES/EN. Capturas `imp-05-viewer-receipt-items-{light,dark}.png` renovadas.

## 4. Observaciones no bloqueantes para el CTO
- **OBS-01 (IMP2-T01)**: falta el alias `Total Descuentos` para `discount_amount` (funciona `TOTALES DESCUENTOS`); corrección TDD sugerida para P-05b.
- **INC-01 (IMP2-T03)**: espera del cartel efímero `.inline-confirm` en el arnés; se recomienda sondeo a la API real. No afecta CA-06.
- **INC-04**: contención SQLite ocasional ya documentada desde P-05-IMP; no se reprodujo en la reejecución del Tester.
- **OBS-02/OBS-03**: colisión de `conftest` al mezclar directorios (tooling) y `UserWarning` de operation ID duplicado preexistente.
- **Ninguna** se marcó como `RIESGO ACEPTADO` sin `G-10`.

## 5. Guía para tu validación con comprobantes reales

### 5.1 Arranque (comandos del README, sin Docker)
1. Desde la raíz del repositorio, copia `.env.example` a `.env` y pon un `DOCLENZ_AUTH_SECRET` aleatorio de 32+ caracteres.
2. En `backend/`: `uv sync`. En `frontend/`: `pnpm install`.
3. En `backend/` crea el primer administrador con el bootstrap (el comando exacto está en el README; usa `DOCLENZ_DB_URL=sqlite:///data/doclenz.db`). Tú eliges la contraseña; no hay credenciales demo.
4. Arranca la API (`backend/`, `uv run uvicorn app.main:app --host 127.0.0.1 --port 8000`) y la interfaz (`frontend/`, `pnpm dev --host 127.0.0.1 --port 5173`) en terminales distintas.
5. Crea el usuario desde la interfaz si quieres probar permisos. Máximo 4 cuentas activas.

### 5.2 Qué probar con tus comprobantes
- **Sube tus PDFs o fotos reales** de boletas y facturas. Comprueba en el visor que aparecen emisor, RUC **sin alerta de dígito verificador**, dirección fiscal, cliente con su DNI/RUC, moneda, forma de pago, subtotal, IGV, total e ítems, y que **no aparece** la tarjeta vacía «Campos extraídos».
- **Corrige cualquier campo** y guarda; recarga con F5 para verificar persistencia. Si un comprobante salió mal, pulsa **«Re-extraer datos»** y comprueba que vuelve a los valores extraídos (y que el cambio persiste tras F5).
- **Prueba una constancia de pasarela de pago**: debe rechazarse con un mensaje claro, sin guardar fila ni archivo. Solo se aceptan boletas y facturas SUNAT con serie.
- **Busca** por RUC, razón social, serie o producto; filtra por Boleta/Factura y abre una cita para verificar que lleva al visor en la página y fragmento correctos.
- **Importa una carpeta** mixta y revisa el resumen de importados/fallidos con motivos traducidos.
- **Cambia idioma y tema** desde el footer y recarga: debe recordarse. Mira a 1440×900 y a 390×844 de ancho.

### 5.3 Cómo reportar un hallazgo
Para cada incidencia anota: (1) pasos exactos, (2) qué esperabas y qué viste, (3) una captura, (4) errores de consola si los hay y (5) si pudiste repetirlo. Si algo bloquea el arranque, guarda el mensaje exacto y el comando que lo produjo. **No incluyas datos privados reales en el reporte**: usa capturas con la información ya visible en tu equipo y redacta los hallazgos de forma sintética.

### 5.4 Límites de la pausa
Durante esta validación no ejecutes la auditoría final, no borres `temporary/` y no publiques nada en remoto: son pasos de P-05b. Las llamadas a proveedores de IA reales siguen desactivadas.

---

**Retorno:** P-05-IMP2 queda terminado y verificado. El siguiente paso es tuyo: validar con tus comprobantes reales. Cuando termines, el CTO puede abrir P-05b (auditoría final de cierre, limpieza de `temporary/` y publicación).
