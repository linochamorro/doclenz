# P-05-IMP4 — Cierre del bloque (Architect) y guía de validación para Lino

**Bloque:** `P-05-IMP4` — Renovación UX de carga, flujo Borrador/Confirmado, Visor visual con imagen/PDF y Revisión de lote.
**Paquete:** `docs/sdd/packages/P-05-IMP4-ux-draft-preview-batch.md` · **Tareas:** `IMP4-T01`..`IMP4-T04`.
**Harness:** OpenCode (`agentScope: "project"`) · **Fecha:** `2026-11-27` · **HEAD final:** `6e9b034` · **P4 = 0**.

**Dictamen del bloque: `CONFORME / PASSED`.**

---

## 1. Estado de las tareas del bloque

| ID | Tarea | Veredicto | Reporte verificable |
|---|---|---|---|
| `IMP4-T01` | Backend: migración dual `review_status`, aislamiento de borradores, `/preview`, `confirm-batch` + Auditor PRE/POST | `PASSED (CA-01/02/03)` | `reports/implementation/IMP4/IMP4-T01-architect.md` |
| `IMP4-T02` | Contratos + barra de progreso + `DropZone` + Visor lectura/edición con imagen | `PASSED (CA-04/05/06)` | `reports/implementation/IMP4/IMP4-T02-architect.md` |
| `IMP4-T03` | ImportFolderDialog sin Perfil + `/import-review` + Guardar lote | `PASSED (CA-07)` | `reports/implementation/IMP4/IMP4-T03-architect.md` |
| `IMP4-T04` | Gate E2E Human-Like real + capturas + DoD + parada para Lino | `PASSED (CA-08/09)` | `reports/implementation/IMP4/IMP4-T04-architect.md` |

**Resultado del bloque:** 4/4 tareas `PASSED`; 9/9 criterios `CA-01..CA-09` cumplidos. `P-05-IMP4` queda listo para revisión del CTO y validación de Lino antes de `P-05b`.

---

## 2. Evidencia de `IMP4-T04` (Gate E2E, Tester independiente)

- Ejecución: `uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short` (procesos reales Uvicorn 8000 + Vite 5173, SQLite aislado en `tests/.tmp`, seed sintético `admin`/`user`, Chromium real, `continue-on-failure`, 0 muletas: sin `page.route`, `context.route`, mocks, overrides ni credenciales demo).
- Evidencia normalizada: `reports/implementation/IMP4/evidence/IMP4-T04-e2e-opencode-final-6e9b034.txt` (P4 = 0).
- Conteo aritmético: `42 escenarios + 1 (S30) + 1 (test_e2e_screenshots) = 44 nodos` → **44 PASSED / 0 FAILED / 0 skipped**.
- Efecto real verificado: S19 y S36 persisten la edición en la API, muestran el valor en modo lectura tras F5 y lo recuperan al reactivar edición; S36 restaura los valores extraídos con «Re-extraer datos». S24 conserva el `403` de API al intentar borrar un comprobante ajeno y el `204` al borrar el propio.
- Capturas CA-07: 2/2 renovadas (`imp-05-viewer-receipt-items-light.png` y `-dark.png`, 1440×900, legibles); 14 preexistentes verificadas; 16 totales.
- Dictamen independiente: `reports/implementation/IMP4/IMP4-T04-tester.md §20` → **CA-08 = PASSED · CA-09 = PASSED**.

**Historial de corrección (solo arnés, 0 cambios de producto):**

| Commit | Corrección | Resultado |
|---|---|---|
| `c4f406e` | S19/S36: `page.fill` en lugar de `page.evaluate` (value tracker de React); S24: selector `.receipt-editor .form-actions` en documento propio | 42/44 |
| `6e9b034` | S19/S36: tras F5 validar `inner_text()` en modo lectura, pulsar «Editar», esperar `input#receipt-issuer_name`; S36 activa edición antes de re-extraer | **44/44** |

Diferencial de producto entre ambos commits: vacío (`git diff c4f406e 6e9b034 -- backend frontend docs/sdd tools`). Ninguna aserción relajada.

---

## 3. Calidad global del bloque (CA-09)

| Control | Resultado |
|---|---|
| Backend orden canónico | 556 passed, 3 skipped, 0 failed |
| Backend orden invertido | 556 passed, 3 skipped, 0 failed |
| Frontend Vitest | 223/223, 30 archivos, 0 failed |
| `tsc --noEmit` / `eslint src` / `pnpm build` | 0 / 0 / 0 errores |
| `ruff check .` / `mypy --strict` | 0 / 0 (82 archivos) |
| `export-contracts.py --check` | 0 drift |
| Guardia SHA-256 | 4/4 passed |
| `uv audit` / `pnpm audit` | 0 / 0 vulnerabilidades |
| `check-hygiene.py` | 0 findings (P4 = 0) tras cada escritura |
| Teardown | 0 listeners en 8000/5173; 0 procesos Uvicorn/Vite; 0 artefactos propios en `%TEMP%` |
| Integridad histórica | `IMP2/evidence` (26 archivos) e `IMP/evidence` (47 archivos) restaurados; diff y status vacíos |
| Git | commits locales en `main`; 0 `git push`; sin remotos (G-12) |

---

## 4. Límites respetados (G-5 a G-12)

- Sin `git push` ni remoto (G-12). Solo commits locales en `main`.
- `temporary/` intacto (no borrado; G-11). El borrado físico sigue pendiente de `P-05b` con autorización de Lino.
- Sin APIs LLM reales (G-5), sin Docker (G-7), sin dependencias nuevas (G-8), sin escritura en `%TEMP%`.
- 100 % datos sintéticos en pruebas, capturas y reportes; 0 datos privados.
- Tester no editó código de producto ni pruebas permanentes; Architect no suplantó su dictamen.

---

## 5. Guía de validación para Lino (§5)

**Objetivo:** validar con tus propios ojos el flujo UX renovado antes de abrir `P-05b`. El producto ya está en verde técnico; esta pausa es la validación humana acordada.

### 5.1 Arranque (sin Docker, desde la raíz del repositorio)

```powershell
# 1) Backend (si aún no tienes usuario, ejecuta antes el bootstrap)
cd backend
uv run python -m app.modules.auth.bootstrap
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000

# 2) Frontend (en otra terminal)
cd frontend
pnpm install
pnpm dev --host 127.0.0.1 --port 5173
```

Abre `http://127.0.0.1:5173` e inicia sesión con `admin`. Crea un usuario `user` desde **Equipo** si quieres probar permisos. Usa únicamente comprobantes sintéticos o tus propios archivos locales (no se suben a Internet).

### 5.2 Qué validar, en orden

1. **Subida individual → borrador.** Suelta un PDF o imagen. Debes ver la barra de progreso y abrir el visor en modo **borrador**: sin *Descargar original*, con *Añadir ítem* remarcado, *Eliminar* y *Guardar*. Comprueba que el borrador **no** aparece en Inicio, Biblioteca ni Búsqueda hasta pulsar *Guardar*.
2. **Guardar → confirmado.** Pulsa *Guardar*. El documento debe aparecer en Biblioteca y, al reabrirlo, mostrarse en **modo lectura** con la imagen/PDF real a la izquierda (pestañas `Imagen | Texto OCR`), *Descargar original*, *Editar* y *Eliminar*. *Eliminar* debe pedir confirmación, borrar y volver a `/library`.
3. **Edición y persistencia.** Pulsa *Editar*, cambia emisor y un ítem, guarda y recarga con F5. Los valores deben mantenerse; al reabrir, el visor vuelve a modo lectura. Prueba también *Re-extraer datos* tras una edición manual: debe restaurar los valores extraídos originales.
4. **Archivo ilegible.** Sube una imagen borrosa o un PDF sin texto. Debes ver una alerta clara con la imagen local y el botón *Volver a cargar*; el documento **no** debe quedar guardado en la base (0 filas nuevas).
5. **Carga por lote.** Usa *Importar carpeta* (ya sin selector de Perfil, con barra de progreso) apuntando a una carpeta con 2–3 comprobantes. Debe abrir `/import-review` ordenado, con miniaturas y acciones *Ver completo*, *Volver a cargar*, *Eliminar* y *Guardar lote*. Al guardar el lote, todos deben quedar confirmados en Biblioteca.
6. **Permisos `user`.** Entra con el usuario `user`: puede subir, importar y editar; solo puede eliminar sus propios comprobantes (el intento sobre uno ajeno debe rechazarse).
7. **Tema e idioma.** Revisa Claro/Oscuro y `Español / English` (selector en el footer global) en las pantallas anteriores; sin gradientes y con contraste legible.

### 5.3 Criterio de aceptación

- Si los 7 puntos se comportan como se describe → `P-05-IMP4` queda validado y se puede abrir `P-05b`.
- Si algo no coincide, anótalo con pantalla y pasos; el CTO decidirá si es un pulido menor para `P-05b` o un defecto que reabra `IMP4-T04`.

### 5.4 Observaciones no bloqueantes para `P-05b`

- **OBS-IMP4-01:** en el visor de un comprobante ajeno, `ReceiptEditor` recibe `canDelete=false` pero aún monta el botón *Eliminar*; el backend lo rechaza con `403` (verificado por API en S24). Conviene ocultar la acción cuando `canDelete` sea `false` (ajuste visual menor).
- **OBS-IMP4-02:** el arnés E2E escribe evidencias en `IMP2/evidence/` por una ruta heredada; el Tester las respalda y restaura, pero conviene parametrizar la ruta a `IMP4/evidence/` en `P-05b`.

---

## 6. Siguiente paso

- **Revisión CTO** de este informe y de `reports/implementation/IMP4/IMP4-T04-architect.md`.
- **Validación de Lino** con la guía §5.
- Tras ambas: abrir **`P-05b`** (`F05-T05` auditoría final global + historial Git, pulidos menores, `LICENSE` MIT/badge CI, `G-11` borrado físico de `temporary/` y `G-12` publicación en GitHub `doclenz`), previa autorización expresa.

---

## 7. Firma

- Architect: `architect` (OpenCode Harness, `agentScope: "project"`)
- Fecha: `2026-11-27`
- Datos: 100 % sintéticos · Sin Docker · Sin LLM reales · Sin dependencias nuevas · Sin `%TEMP%` · `temporary/` intacto
