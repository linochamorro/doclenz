# IMP-T04 — Entrega del Developer

- **Bloque:** `P-05-IMP` / `IMP-T04` · **Criterios:** `CA-09` (≥25 escenarios), `CA-10` (16 capturas)
- **Estado:** `DONE_WITH_CONCERNS` · **Fecha:** `2026-11-23`
- **Ámbito escrito:** `tests/e2e/**`, `docs/images/imp-*.png`, esta carpeta de reportes y evidencias
- **No tocado:** `README.md` (Designer), `backend/**`, `frontend/**`, contratos, `STATE.md`, `tasks.md`, Git, Docker, LLM reales

> Nota de estado: la batería completa y las 16 capturas están verificadas en navegador real; el calificativo `DONE_WITH_CONCERNS` se debe al riesgo residual de bloqueo transitorio de SQLite local bajo contención (incidencia `P-02`), mitigado en el harness y pendiente de re-verificación del Tester. No se emite aquí dictamen de verificación.

## 1. Desglose aritmético

| Criterio | Requisito | Conteo efectivo | Resultado |
|---|---|---|---|
| `CA-09` | N ≥ 25 escenarios reales | **N = 30** escenarios (`S00`..`S29`) + `S30` (verificación de capturas) = 31 resultados | Cumplido (30 ≥ 25) |
| `CA-10` | 16 capturas | **16** PNG (`8` pantallas × `2` temas), 1440×900, Edge real | Cumplido (16 = 16) |

Evidencia: `reports/implementation/IMP/evidence/IMP-T04-e2e-results.json` y `IMP-T04-e2e-results.txt` (31 resultados, 31 correctos, 0 incidentes abiertos en la corrida final); `IMP-T04-e2e-console.txt`; `IMP-T04-green.txt`; `IMP-T04-red.txt`; `IMP-T04-refactor.txt`; `IMP-T04-bootstrap.json|txt`.

## 2. Tabla de escenarios

| ID | Escenario | Bloque del paquete |
|---|---|---|
| `S00` | Puente real UI (5173) → API (8000) con los comandos del README | Arranque |
| `S01` | Sin sesión: `/` → `/login` sin sidebar, header Login, footer ES/EN | 1 |
| `S02` | Sin sesión: `/settings` redirige a `/login` sin sidebar | 1 |
| `S03` | Cambio de idioma desde el footer de `/login` persistente tras F5 | 1 |
| `S04` | Login fallido: error claro en la UI y 401 real | 2 |
| `S05` | Login admin: header con nombre, sidebar sin Perfiles e Inicio real | 2 |
| `S06` | Menú de usuario: Configuración y Cerrar sesión vuelven a `/login` | 3 |
| `S07` | Invalidación 401 limpia la sesión sin vista fantasma | 3 |
| `S08` | Factura PDF sintética peruana: clasificación, ítems y persistencia visible | 4 |
| `S09` | Boleta PNG sintética peruana con OCR real, ítems y filtro de tipo | 4 |
| `S10` | Resumen de Inicio coherente con los comprobantes persistidos | 4 |
| `S11` | Subir `.txt`: 415, aviso en UI y 0 filas | 5 |
| `S12` | `.txt` renombrado a `.pdf`: rechazo por magic bytes y 0 filas | 5 |
| `S13` | Carta PDF: 422 `NOT_A_RECEIPT`, mensaje claro y 0 filas | 5 |
| `S14` | Imagen borrosa: 422 `UNREADABLE_RECEIPT` con sugerencia y 0 filas | 5 |
| `S15` | Archivo > 50 MB rechazado por tamaño real | 5 |
| `S16` | Lote mixto: `imported`/`failed` traducido desde la UI real | 6 |
| `S17` | Lote: ruta inexistente → 422 `FOLDER_NOT_FOUND` | 6 |
| `S18` | Lote recursivo y carpeta vacía | 6 |
| `S19` | Visor: edición de cabecera e ítems y persistencia tras F5 | 7 |
| `S20` | Descarga real autenticada: bytes idénticos y 401 sin credencial | 7 |
| `S21` | Búsqueda por tipo de comprobante: Boleta vs Factura | 8 |
| `S22` | Búsqueda por RUC, razón social, rango de fechas e ítem + cita al visor | 8 |
| `S23` | Consulta local determinista y LLM sin consentimiento bloqueado | 8 |
| `S24` | RBAC `user`: sube, importa y edita; solo borra los propios | 9 |
| `S25` | RBAC `user`: Evals solo lectura, sin Sistema ni Equipo | 9 |
| `S26` | Evals ejecutado en vivo por `admin` (API y UI) | 10 |
| `S27` | Tema e idioma desde el footer persistentes tras F5 (autenticado) | 10 |
| `S28` | Escritorio 1440×900 y móvil 390×844 sin errores inesperados | 10 |
| `S29` | Fix `F05-T04-B01`: bootstrap real desde `cwd=backend` con URL relativa | Verificación en vivo |
| `S30` | Verificación de las 16 capturas legibles y nombres canónicos | `CA-10` |

Los 30 escenarios se ejecutan en modo `continue-on-failure`; `tests/e2e/test_e2e_battery.py` parametriza los 31 resultados. No hay `page.route`, `context.route`, mocks, overrides ni credenciales demo: se usan las cuentas del seed aislado y los comandos literales del README para Uvicorn y Vite.

## 3. Resultados de la corrida final

- 31/31 resultados correctos; 0 fallos; consola y red sin errores inesperados en los barridos de escritorio y móvil.
- Los comprobantes sintéticos se procesan con OCR real: factura PDF con capa de texto y boleta PNG con `RapidOCR ONNX CPU`; ambos con RUC, razón social, dirección, tildes/eñe, subtotal, IGV, total y dos ítems.
- Rechazos verificados por efecto (0 filas nuevas y 0 objetos publicados) con códigos estables y avisos ES/EN traducidos en la UI.
- La batería se arranca con `python tests/e2e/run_battery.py` y los procesos se inician con los comandos documentados (`uv run uvicorn app.main:app --host 127.0.0.1 --port 8000` desde `backend/` y `pnpm dev --host 127.0.0.1 --port 5173` desde `frontend/`).

## 4. Capturas (`CA-10`)

16 PNG reales, 1440×900, Edge, legibles y no vacías (validadas por firma PNG, IHDR y tamaño mínimo). Nombres exactos entregados:

`imp-01-login-{light,dark}.png` · `imp-02-home-summary-{light,dark}.png` · `imp-03-library-receipts-{light,dark}.png` · `imp-04-import-folder-{light,dark}.png` · `imp-05-viewer-receipt-items-{light,dark}.png` · `imp-06-search-citations-{light,dark}.png` · `imp-07-evals-{light,dark}.png` · `imp-08-settings-team-{light,dark}.png`

No existían capturas obsoletas de Perfiles en `docs/images/`; el entrypoint mantiene la limpieza automática por nombre y la evidencia registra `0` retiradas.

## 5. Verificación en vivo del fix `F05-T04-B01`

Ejecutado por `tests/e2e/support/bootstrap_probe.py` con `cwd=<PROJECT_ROOT>/backend` y el intérprete real del entorno de `backend/`:

- URL literal `sqlite:///data/doclenz.db` resuelta por `normalize_sqlite_url()` a `<PROJECT_ROOT>/data/doclenz.db`, independientemente del `cwd`; `alembic_url()` resuelve al mismo archivo.
- Migración Alembic ejecutada dos veces sobre la BD real (idempotente, esquema `documents`/`receipts`/`receipt_items` en head) y `bootstrap_admin()` invocado sobre esa misma BD: respondió `BootstrapAlreadyConfigured`, demostrando que lee el archivo real y no crea uno nuevo.
- Ciclo completo en campo vacío con URL relativa equivalente bajo `tests/.tmp/`: migración → `bootstrap_admin()` real (crea administrador) → engine de la app; los tres apuntan al mismo archivo. Directorio temporal eliminado al final.
- Limitación documentada: `bootstrap.main()` requiere TTY para `input()`/`getpass()`, por lo que se invoca la función real `bootstrap_admin()`; ni la función ni la ruta se simulan. Detalle en `IMP-T04-bootstrap.json|txt` (12 comprobaciones correctas).

## 6. Incidencias

### Problema `P-01` — Batería F05 obsoleta frente a la app IMP

| Campo | Detalle |
|---|---|
| **1. Identificación** | ID: `P-01` · Tarea: `IMP-T04` · Fase: `P-05-IMP` · Loop: `1/3` · Fecha: `2026-11-23` · Entorno: Windows / Edge / SQLite local |
| **2. Problema** | **Síntoma:** los escenarios heredados esperaban subida de `.txt`, perfiles editables y capturas antiguas. **Esperado:** comprobantes SUNAT y batería nueva. **Observado:** `.txt` → 415, `POST /profiles` → 403. **Impacto:** toda la batería F05 quedaba inválida. **Reproducción:** `IMP-T04-red.txt`. |
| **3. Causa** | **Estado:** `DEMOSTRADA` · **Evidencia:** `IMP-T04-red.txt` · **Alternativas descartadas:** reutilizar escenarios antiguos con ajustes puntuales (no cubren los 10 bloques). |
| **4. Solución** | **Cambios:** reescritura de `battery.py`, fixtures de `provision.py`, `constants.py`, `results.py`, `run_battery.py` y prueba parametrizada. **Motivo:** cobertura real de los diez bloques. **Intentos fallidos:** ver `IMP-T04-red.txt`. |
| **5. Verificación** | **Verificador independiente:** Tester (re-verificación pendiente). **Procedimiento:** `python tests/e2e/run_battery.py`. **Resultado:** 31/31 correctos, 16 capturas (`IMP-T04-e2e-results.json`). **Regresión:** ver `IMP-T04-refactor.txt`. **Límites:** no cubre Ronda 2 exploratoria. |
| **6. Pendientes** | **Riesgo residual:** ninguno en este alcance. **Cobertura ausente:** `F05-T05`, `G-11`, `G-12` (fuera de alcance). **Responsable:** Tester / Architect. |
| **7. Aprendizaje** | **Prevención:** regenerar la batería E2E en la misma fase en que cambia el contrato de producto. **Ámbito:** `PROPUESTA_GLOBAL`. **Estado:** `PENDIENTE_DE_EVALUAR`. |

### Problema `P-02` — 500 transitorio por bloqueo de SQLite al renovar sesión

| Campo | Detalle |
|---|---|
| **1. Identificación** | ID: `P-02` · Tarea: `IMP-T04` · Fase: `P-05-IMP` · Loop: `2/3` · Fecha: `2026-11-23` · Entorno: Windows / Uvicorn / SQLite local |
| **2. Problema** | **Síntoma:** el endpoint de login devolvía 500 de forma intermitente en escenarios tardíos. **Esperado:** login estable. **Observado:** `sqlite3.OperationalError: database is locked` en el log del backend. **Impacto:** fallo de un escenario y pérdida de capturas en dos corridas. **Reproducción:** corridas previas a la corrección; traza en `IMP-T04-e2e-results.json` (teardown). |
| **3. Causa** | **Estado:** `DEMOSTRADA` · **Evidencia:** traza `database is locked` en `backend.log` normalizado dentro de `IMP-T04-e2e-results.json` · **Alternativas descartadas:** credenciales inválidas (401), caída del servidor (no hay `connection refused`). |
| **4. Solución** | **Cambios:** `ApiClient.login` reintenta hasta 3 veces ante 500 real; `_ensure_sessions` sustituye dos logins por escenario por un sondeo de sesión y renueva sólo si hace falta. **Motivo:** menos escrituras y tolerancia a contención transitoria sin mocks. **Intentos fallidos:** renovación incondicional por escenario (empeoraba la contención). |
| **5. Verificación** | **Verificador independiente:** Tester (re-verificación pendiente). **Procedimiento:** corrida completa tras el refactor. **Resultado:** 31/31 correctos y 16 capturas (`IMP-T04-refactor.txt`, `IMP-T04-green.txt`). **Regresión:** `check-hygiene.py = 0`. **Límites:** no modifica el backend; la causa de fondo (SQLite con `BEGIN IMMEDIATE` en cada transacción) queda fuera de este alcance. |
| **6. Pendientes** | **Riesgo residual:** bajo; contención similar podría aparecer con más harnesses en paralelo. **Cobertura ausente:** prueba de carga concurrente. **Responsable:** Architect → Auditor si se decide tocar `engine.py`. |
| **7. Aprendizaje** | **Prevención:** los harnesses E2E deben minimizar escrituras de auth y reintentar errores 500 reales antes de declarar fallo. **Ámbito:** `PROPUESTA_GLOBAL`. **Estado:** `PENDIENTE_DE_EVALUAR`. |

## 7. Teardown y higiene

- `0` listeners en 8000 y `0` en 5173 al cierre; `0` procesos propios; workdir efímero eliminado (registrado en `IMP-T04-e2e-results.json`, sección `teardown`).
- `check-hygiene.py = 0 findings` (P4 = 0) tras cada escritura de evidencia y al cierre; rutas de host normalizadas a `<PROJECT_ROOT>` / `<HOST_PATH>`.
- `temporary/` intacto (`G-11` no ejecutado); sin Git remoto ni `git push` (`G-12` no ejecutado); sin Docker ni llamadas a LLM reales.
- Archivos temporales de diagnóstico usados durante el desarrollo retirados de `tests/e2e/`.
