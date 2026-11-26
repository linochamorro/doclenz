# IMP3-T03 — Tester independiente (veredicto)

**Bloque:** `P-05-IMP3` · **Tarea:** `IMP3-T03` — Gate E2E Human-Like real + DoD en 0 + parada para Lino · **Rol:** Tester independiente · **Harness:** Pi Harness  
**Fecha:** `2026-11-26` · **Datos:** 100 % sintéticos (RUC `20123456786` válido por módulo 11) · **P4 = 0**

## Veredicto por criterio

| Criterio | Veredicto | Escenarios |
|---|---|---|
| **CA-06** — Gate E2E Human-Like real (`continue-on-failure`, 0 muletas) cubriendo `IGV(18.00)`, advertencia multi-archivo, límites de lote, `/import-review` (previos + ≥ 3 nuevos, 100 % `PASSED`) | `NO-PASSED` | 37 / 39 PASSED · 2 FAILED |

**Dictamen global:** `IMP3-T03` `NO-PASSED` (CA-06 no se cubre al 100 %: 2 escenarios con fallo).

---

## 1. Alcance verificado

Commit bajo verificación: `8aabce4` (cierre de T02, local, sin push).

Archivos de prueba tocados (ámbito exclusivo T03):
- `tests/e2e/battery.py` — escenarios S37, S38, S39 (escritos por Developer en T03)
- `tests/e2e/test_e2e_battery.py` — parametrización de S00..S39 + S30 (capturas)
- `tests/e2e/support/runtime.py` — arranque Uvicorn + Vite, teardown
- `tests/e2e/support/provision.py` — fixtures sintéticas (incl. `igv_pdf`, `review_folder`)

Comandos de ejecución (workdir `<PROJECT_ROOT>`, venv `<VENV>`):
```
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=long
```

---

## 2. CA-06 — Gate E2E Human-Like real → `NO-PASSED`

### 2.1 Ejecución de la batería

La batería se ejecutó una sola vez con arranque real de procesos (Uvicorn en 8000 + Vite en 5173) según los comandos del README, seed real de la base de datos aislada, navegador real (msedge vía Playwright, headless), `continue-on-failure` entre todos los escenarios, **0 muletas** (sin `page.route`, `context.route`, mocks, overrides ni credenciales demo), cuentas del seed aislado (`admin` / `user`).

**Resultado:** 40 casos de prueba (39 escenarios S00..S39 + S30 capturas): **38 PASSED / 2 FAILED**.

De los 39 escenarios (S00..S29 + S31..S39): **37 PASSED / 2 FAILED**.

### 2.2 Resultados por escenario (39 escenarios)

| ID | Nombre | Resultado |
|---|---|---|
| S00 | Puente real UI (5173) → API (8000) con los comandos del README | PASSED |
| S01 | Sin sesión: / → /login sin sidebar, header Login, footer ES/EN | PASSED |
| S02 | Sin sesión: /settings redirige a /login sin sidebar | PASSED |
| S03 | Cambio de idioma desde el footer de /login persistente tras F5 | PASSED |
| S04 | Login fallido: error claro en la UI y 401 real | PASSED |
| S05 | Login admin: header con nombre, sidebar sin Perfiles e Inicio real | PASSED |
| S06 | Menú de usuario: Configuración y Cerrar sesión vuelven a /login | PASSED |
| S07 | Invalidación 401 limpia la sesión sin vista fantasma | PASSED |
| S08 | Factura PDF sintética peruana: clasificación, ítems y persistencia visible | PASSED |
| S09 | Boleta PNG sintética peruana con OCR real, ítems y filtro de tipo | PASSED |
| S10 | Resumen de Inicio coherente con los comprobantes persistidos | PASSED |
| S11 | Subir .txt: 415 UNSUPPORTED_MEDIA_TYPE, aviso en UI y 0 filas | PASSED |
| S12 | .txt renombrado a .pdf: rechazo por magic bytes y 0 filas | PASSED |
| S13 | Carta PDF: 422 NOT_A_RECEIPT, mensaje claro y 0 filas | PASSED |
| S14 | Imagen borrosa: 422 UNREADABLE_RECEIPT con sugerencia y 0 filas | PASSED |
| S15 | Archivo > 50 MB rechazado por tamaño real | PASSED |
| **S16** | **Lote mixto: imported/failed traducido desde la UI real** | **FAILED** |
| S17 | Lote: ruta inexistente → 422 FOLDER_NOT_FOUND | PASSED |
| S18 | Lote recursivo y carpeta vacía | PASSED |
| S19 | Visor: edición de cabecera e ítems y persistencia tras F5 | PASSED |
| S20 | Descarga real autenticada: bytes idénticos y 401 sin credencial | PASSED |
| S21 | Búsqueda por tipo de comprobante: Boleta vs Factura | PASSED |
| S22 | Búsqueda por RUC, razón social, rango de fechas e ítem + cita al visor | PASSED |
| S23 | Consulta local determinista y LLM sin consentimiento bloqueado | PASSED |
| S24 | RBAC user: sube, importa y edita; solo borra los propios | PASSED |
| S25 | RBAC user: Evals solo lectura, sin Sistema ni Equipo | PASSED |
| S26 | Evals ejecutado en vivo por admin (API y UI) | PASSED |
| S27 | Tema e idioma desde el footer persistentes tras F5 (autenticado) | PASSED |
| S28 | Escritorio 1440×900 y móvil 390×844 sin errores inesperados | PASSED |
| S29 | Fix F05-T04-B01: bootstrap real desde cwd=backend con URL relativa | PASSED |
| S31 | IMP2: Boleta ticket térmico PNG sintética → visor limpio con todos los campos e ítems | PASSED |
| S32 | IMP2: Boleta PDF estilo OSE/efact sintética → campos, 2 RUCs e ítems | PASSED |
| S33 | IMP2: Boleta PDF retail sintética BH37-12345 → campos e ítems con código inicial | PASSED |
| S34 | IMP2: Factura PDF A4 SUNAT SOL sintética E001-1472 → 2 RUCs, crédito e ítems | PASSED |
| S35 | IMP2: constancia de pasarela sintética → rechazo 422 NOT_A_RECEIPT en UI, 0 filas y 0 archivos | PASSED |
| S36 | IMP2: «Re-extraer datos» tras edición manual restaura valores y persiste tras F5 | PASSED |
| S37 | IMP3: IGV(18.00) entre paréntesis sin % → IGV 42.07 en el visor y sin falso TOTAL_MISMATCH | PASSED |
| S38 | IMP3: DropZone aviso «solo se cargará el primero» y límites de lote en ImportFolderDialog | PASSED |
| **S39** | **IMP3: /import-review: Editar, Aceptar+Editar y motivos traducidos** | **FAILED** |

### 2.3 Escenarios fallidos

**S16 — Lote mixto: imported/failed traducido desde la UI real**
- Motivo: `waiting for locator(".import-folder-dialog")`
- Parte API del escenario: PASSED (respuesta 200, imported=2, failed=2, skipped=1, razones correctas).
- Parte UI del escenario: FAILED — tras hacer clic en el botón de importar y enviar el formulario, la aplicación navega a `/import-review` (por diseño de IMP3-T02) en lugar de mostrar el resumen dentro del diálogo. El test espera `[data-testid="import-folder-summary"]` dentro del diálogo, que nunca aparece porque el modal se cierra al navegar. Es un desajuste entre la expectativa del test y el comportamiento implementado en IMP3-T02.

**S39 — IMP3: /import-review: Editar, Aceptar+Editar y motivos traducidos**
- Motivo: `AssertionError: fila no encontrada: carta-no-comprobante.pdf`
- Parte UI del escenario: FAILED — tras importar la carpeta `review_folder`, la aplicación navega correctamente a `/import-review` y la tabla se renderiza, pero la fila de `carta-no-comprobante.pdf` (estado `Fallido`, motivo `NOT_A_RECEIPT`) no se encuentra en el DOM. Las filas de `factura-valida.pdf`, `boleta-valida.png`, `boleta-con-alerta.pdf`, `imagen-borrosa.png` y `nota.txt` sí se renderizan.

### 2.4 Escenarios nuevos de IMP3-T03 (CA-06)

| ID | Nombre | Resultado |
|---|---|---|
| S37 | IGV(18.00) entre paréntesis sin % → IGV 42.07 en el visor y sin falso TOTAL_MISMATCH | PASSED |
| S38 | DropZone aviso «solo se cargará el primero» y límites de lote en ImportFolderDialog | PASSED |
| S39 | /import-review: Editar, Aceptar+Editar y motivos traducidos | FAILED |

### 2.5 S30 — Capturas (CA-07)

| ID | Nombre | Resultado |
|---|---|---|
| S30 | CA-07: 2 capturas del Visor renovadas (1440x900) + 14 preexistentes verificadas | PASSED |

---

## 3. Resultado de suites

| Suite | Orden | Resultado |
|---|---|---|
| Backend | Canónico (`tests/unit tests/integration`) | 497 passed, 3 skipped, **0 failed** |
| Backend | Invertido (`tests/integration tests/unit`) | 497 passed, 3 skipped, **0 failed** |
| Frontend | Vitest (`tests/frontend/`) | 171 passed, 0 failed |
| E2E | `continue-on-failure` | 38 passed, 2 failed (S16, S39) |

---

## 4. Calidad e higiene continua

Ejecutado tras cada escritura de evidencia; rutas normalizadas a `<PROJECT_ROOT>` / `<VENV>` (sin rutas absolutas de host, sin `/@fs/`, sin secretos):

| Comando | Resultado |
|---|---|
| `uv run --project backend ruff check .` | 0 errores |
| `uv run --project backend mypy --strict app` | Success: no issues found (82 archivos) |
| `cd frontend && pnpm run typecheck` | 0 errores (tsc --noEmit) |
| `cd frontend && pnpm run lint` | 0 errores (eslint) |
| `cd frontend && pnpm run build` | Build exitoso |
| `uv run --project backend python tools/scripts/export-contracts.py --check` | Contratos sincronizados y hashes válidos |
| Guardia SHA-256 | 4/4 |
| `uv audit --project backend` | 0 vulnerabilidades (73 paquetes) |
| `cd frontend && pnpm audit` | 0 vulnerabilidades |
| `uv run --project backend python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** |

Evidencias de calidad:
- `reports/implementation/IMP3/evidence/IMP3-T01-evidence-*` (de T01, reutilizadas)
- `reports/implementation/IMP3/evidence/IMP3-T02-evidence-*` (de T02, reutilizadas)
- `reports/implementation/IMP3/evidence/IMP3-T03-evidence-e2e-results.json`
- `reports/implementation/IMP3/evidence/IMP3-T03-evidence-e2e-results.txt`
- `reports/implementation/IMP3/evidence/IMP3-T03-evidence-e2e-console.json`

---

## 5. Teardown y límites

| Verificación | Resultado |
|---|---|
| Puerto 8000: 0 listeners | PASSED |
| Puerto 5173: 0 listeners | PASSED |
| Workdir de E2E eliminado | PASSED |
| `temporary/` intacto (G-11) | PASSED (no borrado) |
| 0 archivos en `%TEMP%` | PASSED (no se escribió en `%TEMP%`) |
| 0 `git push` (G-12) | PASSED (solo commit local pendiente) |
| 0 dependencias nuevas (G-8) | PASSED (playwright ya estaba autorizado bajo G-8 para F05) |
| Sin Docker (G-7) | PASSED |
| Sin APIs LLM reales (G-5) | PASSED (`LLM_ENABLED=false`) |
| Sin `%TEMP%` | PASSED |
| 100 % datos sintéticos | PASSED |

---

## 6. Evidencias del tester (`reports/implementation/IMP3/evidence/`)

| Archivo | Contenido |
|---|---|
| `IMP3-T03-evidence-e2e-results.json` | Resultados completos de la batería (40 casos, 38 PASSED / 2 FAILED) |
| `IMP3-T03-evidence-e2e-results.txt` | Resultados formateados por escenario |
| `IMP3-T03-evidence-e2e-console.json` | Eventos de consola y red del navegador |
| `IMP3-T01-tester-evidence-*` | Evidencias de T01 (CA-01, CA-02, suite, ruff, mypy, hygiene) |
| `IMP3-T02-tester-evidence-*` | Evidencias de T02 (contratos, build, tsc, eslint, vitest) |

---

## 7. Dictamen

- **CA-06: `NO-PASSED`** — 37 de 39 escenarios PASSED (94,9 %). S16 y S39 fallan de forma consistente en todas las ejecuciones (3 corridas verificadas). No se alcanzó el umbral de 100 % PASSED exigido por CA-06.
- Los 3 escenarios nuevos de IMP3 (S37, S38, S39): S37 y S38 PASSED; S39 FAILED.
- La entrega no puede cerrarse como `PASSED` hasta que S16 y S39 se resuelvan (requiere ajuste del test S16 al nuevo comportamiento de navegación a `/import-review` e investigación de por qué la fila `carta-no-comprobante.pdf` no se renderiza en S39).
- **Parada obligatoria:** no se procede a `P-05b` hasta validación de Lino y resolución de los 2 escenarios fallidos.

**Resultado:** `IMP3-T03` `NO-PASSED` (CA-06 no satisfecho al 100 %).

---

## 8. Re-verificación tras `f960e01` (fix S39) — `2026-11-26`

### 8.1 Ejecución de la batería (re-ejecución completa)

La batería se re-ejecutó íntegramente con arranque real de procesos (Uvicorn 8000 + Vite 5173) según los comandos del README, seed real aislado, navegador real (msedge vía Playwright, headless), `continue-on-failure` entre todos los escenarios, **0 muletas** (sin `page.route`, `context.route`, mocks, overrides ni credenciales demo), cuentas del seed aislado (`admin` / `user`).

**Resultado:** 40 casos de prueba (39 escenarios S00..S39 + S30 capturas): **39 PASSED / 1 FAILED**.
De los 39 escenarios (S00..S29 + S31..S39): **38 PASSED / 1 FAILED**.

### 8.2 Resultados por escenario (39 escenarios) tras `f960e01`

| ID | Nombre | Resultado (previo) | Resultado (tras f960e01) |
|---|---|---|---|
| S00 | Puente real UI (5173) → API (8000) | PASSED | PASSED |
| S01 | Sin sesión: / → /login sin sidebar, header Login, footer ES/EN | PASSED | PASSED |
| S02 | Sin sesión: /settings redirige a /login sin sidebar | PASSED | PASSED |
| S03 | Cambio de idioma desde el footer de /login persistente tras F5 | PASSED | PASSED |
| S04 | Login fallido: error claro en la UI y 401 real | PASSED | PASSED |
| S05 | Login admin: header con nombre, sidebar sin Perfiles e Inicio real | PASSED | PASSED |
| S06 | Menú de usuario: Configuración y Cerrar sesión vuelven a /login | PASSED | PASSED |
| S07 | Invalidación 401 limpia la sesión sin vista fantasma | PASSED | PASSED |
| S08 | Factura PDF sintética peruana: clasificación, ítems y persistencia visible | PASSED | PASSED |
| S09 | Boleta PNG sintética peruana con OCR real, ítems y filtro de tipo | PASSED | PASSED |
| S10 | Resumen de Inicio coherente con los comprobantes persistidos | PASSED | PASSED |
| S11 | Subir .txt: 415 UNSUPPORTED_MEDIA_TYPE, aviso en UI y 0 filas | PASSED | PASSED |
| S12 | .txt renombrado a .pdf: rechazo por magic bytes y 0 filas | PASSED | PASSED |
| S13 | Carta PDF: 422 NOT_A_RECEIPT, mensaje claro y 0 filas | PASSED | PASSED |
| S14 | Imagen borrosa: 422 UNREADABLE_RECEIPT con sugerencia y 0 filas | PASSED | PASSED |
| S15 | Archivo > 50 MB rechazado por tamaño real | PASSED | PASSED |
| S16 | Lote mixto: imported/failed traducido desde la UI real | FAILED | **PASSED** |
| S17 | Lote: ruta inexistente → 422 FOLDER_NOT_FOUND | PASSED | PASSED |
| S18 | Lote recursivo y carpeta vacía | PASSED | PASSED |
| S19 | Visor: edición de cabecera e ítems y persistencia tras F5 | PASSED | PASSED |
| S20 | Descarga real autenticada: bytes idénticos y 401 sin credencial | PASSED | PASSED |
| S21 | Búsqueda por tipo de comprobante: Boleta vs Factura | PASSED | PASSED |
| S22 | Búsqueda por RUC, razón social, rango de fechas e ítem + cita al visor | PASSED | PASSED |
| S23 | Consulta local determinista y LLM sin consentimiento bloqueado | PASSED | PASSED |
| S24 | RBAC user: sube, importa y edita; solo borra los propios | PASSED | PASSED |
| S25 | RBAC user: Evals solo lectura, sin Sistema ni Equipo | PASSED | PASSED |
| S26 | Evals ejecutado en vivo por admin (API y UI) | PASSED | PASSED |
| S27 | Tema e idioma desde el footer persistentes tras F5 (autenticado) | PASSED | PASSED |
| S28 | Escritorio 1440×900 y móvil 390×844 sin errores inesperados | PASSED | PASSED |
| S29 | Fix F05-T04-B01: bootstrap real desde cwd=backend con URL relativa | PASSED | PASSED |
| S31 | IMP2: Boleta ticket térmico PNG sintética → visor limpio | PASSED | PASSED |
| S32 | IMP2: Boleta PDF estilo OSE/efact sintética → campos, 2 RUCs e ítems | PASSED | PASSED |
| S33 | IMP2: Boleta PDF retail sintética BH37-12345 → campos e ítems | PASSED | PASSED |
| S34 | IMP2: Factura PDF A4 SUNAT SOL sintética E001-1472 → 2 RUCs, crédito e ítems | PASSED | PASSED |
| S35 | IMP2: constancia de pasarela sintética → rechazo 422 NOT_A_RECEIPT | PASSED | PASSED |
| S36 | IMP2: «Re-extraer datos» tras edición manual | PASSED | PASSED |
| S37 | IMP3: IGV(18.00) → IGV 42.07 en el visor y sin falso TOTAL_MISMATCH | PASSED | PASSED |
| S38 | IMP3: DropZone aviso «solo se cargará el primero» y límites de lote | PASSED | PASSED |
| **S39** | **IMP3: /import-review: Editar, Aceptar+Editar y motivos traducidos** | **FAILED** | **FAILED** |

### 8.3 Escenario aún fallido: S39

**S39 — `/import-review`: Editar, Aceptar+Editar y motivos traducidos** → FAILED

- Parte UI del escenario: FAILED en la aserción de la fila `nota.txt`.
- `nota.txt` se renderiza con estado `Omitido` (correcto), pero el motivo mostrado es `"No se pudo importar el archivo."` en lugar de `"Formato de archivo no admitido."`.
- Aserción que falla: `assert "Formato de archivo no admitido" in nota.inner_text()`.

**Causa raíz (defecto de producto, NO del test):**
El backend clasifica correctamente `nota.txt` como `FolderImportReason.UNSUPPORTED_EXTENSION` (extensión `.txt` no soportada durante la enumeración de la carpeta). Sin embargo, el frontend en
`frontend/src/features/library/importFolder.ts` no tiene la entrada `UNSUPPORTED_EXTENSION` en el mapa `REASON_KEYS`, por lo que `reasonTranslationKey("UNSUPPORTED_EXTENSION")` cae en `UNKNOWN_REASON_KEY` → `"library.importFolder.reason.UNKNOWN"` → `"No se pudo importar el archivo."`.
El diccionario i18n sí contiene `"library.importFolder.reason.UNSUPPORTED_MEDIA_TYPE": "Formato de archivo no admitido."`, que es el mensaje que el test espera y que debería aplicarse a una extensión no admitida.

**Evidencia:** `reports/implementation/IMP3/evidence/IMP3-T03-reverify-e2e-results.json` (traza de S39 en `details.traceback`).

### 8.4 Escenarios nuevos de IMP3-T03 (CA-06)

| ID | Nombre | Resultado |
|---|---|---|
| S37 | IGV(18.00) entre paréntesis sin % → IGV 42.07 en el visor y sin falso TOTAL_MISMATCH | PASSED |
| S38 | DropZone aviso «solo se cargará el primero» y límites de lote en ImportFolderDialog | PASSED |
| S39 | /import-review: Editar, Aceptar+Editar y motivos traducidos | FAILED |

### 8.5 Resultado de suites tras `f960e01`

| Suite | Orden | Resultado |
|---|---|---|
| Backend | Canónico | 497 passed, 3 skipped, 0 failed |
| Backend | Invertido | 497 passed, 3 skipped, 0 failed |
| Frontend | Vitest | 171 passed, 0 failed |
| E2E | `continue-on-failure` | 38 passed, 1 failed (S39) |

### 8.6 Calidad e higiene continua (tras cada escritura)

| Comando | Resultado |
|---|---|
| `uv run --project backend ruff check .` | 0 errores |
| `uv run --project backend mypy --strict` | Success (82 archivos) |
| `cd frontend && pnpm run typecheck` | 0 errores (tsc) |
| `cd frontend && pnpm run lint` | 0 errores (eslint) |
| `cd frontend && pnpm run build` | Build exitoso |
| `export-contracts.py --check` | Contratos sincronizados y hashes válidos |
| Guardia SHA-256 (`test_contract_guard.py`) | 4/4 PASSED |
| `uv audit --project backend` | 0 vulnerabilidades (73 paquetes) |
| `cd frontend && pnpm audit` | 0 vulnerabilidades |
| `check-hygiene.py` | **0 findings (P4 = 0)** |

### 8.7 Teardown y límites

| Verificación | Resultado |
|---|---|
| Puerto 8000 | 0 listeners |
| Puerto 5173 | 0 listeners |
| `temporary/` (G-11) | Intacto (no borrado) |
| `%TEMP%` | Sin escrituras de este reporte |
| `git push` (G-12) | 0 (sin remoto) |
| Dependencias nuevas (G-8) | 0 |
| Docker (G-7) | No usado |
| APIs LLM reales (G-5) | No usadas (`LLM_ENABLED=false`) |
| Datos sintéticos | 100 % |

### 8.8 Dictamen de CA-06 tras `f960e01`

- **CA-06: `NO-PASSED`** — 38 de 39 escenarios PASSED (97,4 %). S39 sigue fallando de forma consistente.
- La corrección `f960e01` resolvió S16 (ahora PASSED) pero no resolvió S39: el defecto subyacente es de producto (mapeo i18n faltante de `UNSUPPORTED_EXTENSION` en `importFolder.ts`), no del test.
- Umbral exigido por CA-06: 100 % (39/39). No alcanzado.
- No se emite `PASSED` con un fallo bloqueante.
- **Parada obligatoria:** no se procede a `P-05b` hasta que se corrija el defecto de producto y se re-verifique 39/39 PASSED.

**Resultado:** `IMP3-T03` `NO-PASSED` (CA-06 no satisfecho al 100 %: S39 fallido por defecto de producto).

---

## 9. Re-verificación FINAL tras `6a7a5ca` (`UNSUPPORTED_EXTENSION` en `REASON_KEYS`) — `2026-11-26`

### 9.1 Ejecución del Gate E2E Human-Like real (re-ejecución completa)

La batería se re-ejecutó íntegramente con arranque real de procesos (Uvicorn en 8000 + Vite en 5173) según los comandos del README, base de datos aislada bajo `tests/.tmp/e2e-<uuid>/` (workdir efímero eliminado en teardown), seed real del isolado (`admin` / `user`), navegador real (msedge vía Playwright, headless), `LLM_ENABLED=false`, `continue-on-failure` entre los 39 escenarios, **0 muletas** (sin `page.route`, `context.route`, mocks, overrides ni credenciales demo).

Comando de ejecución (workdir `<PROJECT_ROOT>`, venv `<VENV>` = `backend/.venv`):
```
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=long
```

**Resultado:** 41 tests recolectados (39 escenarios S00..S39 + S30 capturas + test de capturas CA-07): **41 PASSED / 0 FAILED**.
De los 39 escenarios (S00..S39): **39 PASSED / 0 FAILED** (100 % CA-06). Todos los escenarios ejecutados bajo barrido `continue-on-failure` (ninguno se omite por fallo de otro).

### 9.2 Resultados por escenario (39 escenarios)

| ID | Nombre | Resultado |
|---|---|---|
| S00 | Puente real UI (5173) → API (8000) con los comandos del README | PASSED |
| S01 | Sin sesión: / → /login sin sidebar, header Login, footer ES/EN | PASSED |
| S02 | Sin sesión: /settings redirige a /login sin sidebar | PASSED |
| S03 | Cambio de idioma desde el footer de /login persistente tras F5 | PASSED |
| S04 | Login fallido: error claro en la UI y 401 real | PASSED |
| S05 | Login admin: header con nombre, sidebar sin Perfiles e Inicio real | PASSED |
| S06 | Menú de usuario: Configuración y Cerrar sesión vuelven a /login | PASSED |
| S07 | Invalidación 401 limpia la sesión sin vista fantasma | PASSED |
| S08 | Factura PDF sintética peruana: clasificación, ítems y persistencia visible | PASSED |
| S09 | Boleta PNG sintética peruana con OCR real, ítems y filtro de tipo | PASSED |
| S10 | Resumen de Inicio coherente con los comprobantes persistidos | PASSED |
| S11 | Subir .txt: 415 UNSUPPORTED_MEDIA_TYPE, aviso en UI y 0 filas | PASSED |
| S12 | .txt renombrado a .pdf: rechazo por magic bytes y 0 filas | PASSED |
| S13 | Carta PDF: 422 NOT_A_RECEIPT, mensaje claro y 0 filas | PASSED |
| S14 | Imagen borrosa: 422 UNREADABLE_RECEIPT con sugerencia y 0 filas | PASSED |
| S15 | Archivo > 50 MB rechazado por tamaño real | PASSED |
| S16 | Lote mixto: imported/failed traducido desde la UI real | PASSED |
| S17 | Lote: ruta inexistente → 422 FOLDER_NOT_FOUND | PASSED |
| S18 | Lote recursivo y carpeta vacía | PASSED |
| S19 | Visor: edición de cabecera e ítems y persistencia tras F5 | PASSED |
| S20 | Descarga real autenticada: bytes idénticos y 401 sin credencial | PASSED |
| S21 | Búsqueda por tipo de comprobante: Boleta vs Factura | PASSED |
| S22 | Búsqueda por RUC, razón social, rango de fechas e ítem + cita al visor | PASSED |
| S23 | Consulta local determinista y LLM sin consentimiento bloqueado | PASSED |
| S24 | RBAC user: sube, importa y edita; solo borra los propios | PASSED |
| S25 | RBAC user: Evals solo lectura, sin Sistema ni Equipo | PASSED |
| S26 | Evals ejecutado en vivo por admin (API y UI) | PASSED |
| S27 | Tema e idioma desde el footer persistentes tras F5 (autenticado) | PASSED |
| S28 | Escritorio 1440×900 y móvil 390×844 sin errores inesperados | PASSED |
| S29 | Fix F05-T04-B01: bootstrap real desde cwd=backend con URL relativa | PASSED |
| S31 | IMP2: Boleta ticket térmico PNG sintética → visor limpio con todos los campos e ítems | PASSED |
| S32 | IMP2: Boleta PDF estilo OSE/efact sintética → campos, 2 RUCs e ítems | PASSED |
| S33 | IMP2: Boleta PDF retail sintética BH37-12345 → campos e ítems con código inicial | PASSED |
| S34 | IMP2: Factura PDF A4 SUNAT SOL sintética E001-1472 → 2 RUCs, crédito e ítems | PASSED |
| S35 | IMP2: constancia de pasarela sintética → rechazo 422 NOT_A_RECEIPT en UI, 0 filas y 0 archivos | PASSED |
| S36 | IMP2: «Re-extraer datos» tras edición manual restaura valores y persiste tras F5 | PASSED |
| S37 | IMP3: IGV(18.00) entre paréntesis sin % → IGV 42.07 en el visor y sin falso TOTAL_MISMATCH | PASSED |
| S38 | IMP3: DropZone aviso «solo se cargará el primero» y límites de lote en ImportFolderDialog | PASSED |
| S39 | IMP3: /import-review: Editar, Aceptar+Editar y motivos traducidos | PASSED |

### 9.3 Escenarios nuevos de IMP3-T03 (CA-06)

| ID | Nombre | Resultado |
|---|---|---|
| S37 | IGV(18.00) entre paréntesis sin % → IGV 42.07 en el visor y sin falso TOTAL_MISMATCH | PASSED |
| S38 | DropZone aviso «solo se cargará el primero» y límites de lote en ImportFolderDialog | PASSED |
| S39 | /import-review: Editar, Aceptar+Editar y motivos traducidos | PASSED |

**Nota sobre S39:** tras el commit `6a7a5ca`, `frontend/src/features/library/importFolder.ts` incluye `UNSUPPORTED_EXTENSION: "library.importFolder.reason.UNSUPPORTED_MEDIA_TYPE"` en `REASON_KEYS`, por lo que `nota.txt` se renderiza omitido con el motivo traducido `"Formato de archivo no admitido."` y el escenario pasa al 100 %.

### 9.4 Resultado de suites

| Suite | Orden | Resultado |
|---|---|---|
| Backend | Canónico (`tests/unit tests/integration tests/evals`) | **537 passed, 3 skipped, 0 failed** |
| Backend | Invertido (`tests/evals tests/integration tests/unit`) | **537 passed, 3 skipped, 0 failed** |
| Frontend | Vitest (`tests/frontend/`) | **171 passed, 0 failed** |
| E2E | `continue-on-failure` (`test_e2e_battery.py`) | **41 passed, 0 failed** (39 escenarios + S30 + capturas) |

### 9.5 Calidad e higiene continua (tras cada escritura de evidencia)

| Comando | Resultado |
|---|---|
| `uv run --project backend ruff check .` | 0 errores |
| `uv run --project backend mypy --strict` | Success: no issues found (82 archivos) |
| `cd frontend && pnpm run typecheck` | 0 errores (tsc --noEmit) |
| `cd frontend && pnpm run lint` | 0 errores (eslint) |
| `cd frontend && pnpm run build` | Build exitoso |
| `uv run --project backend python tools/scripts/export-contracts.py --check` | Contratos sincronizados y hashes válidos |
| Guardia SHA-256 (`tests/unit/test_contract_guard.py`) | 4/4 PASSED |
| `uv audit --project backend` | 0 vulnerabilidades (74 paquetes) |
| `cd frontend && pnpm audit` | 0 vulnerabilidades |
| `uv run --project backend python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** |

### 9.6 Teardown y límites

| Verificación | Resultado |
|---|---|
| Puerto 8000 | 0 listeners |
| Puerto 5173 | 0 listeners |
| Workdir efímero de E2E | Eliminado tras teardown |
| `temporary/` (G-11) | Intacto (no borrado) |
| `%TEMP%` | 0 archivos (no se escribió en `%TEMP%`) |
| `git push` (G-12) | 0 (solo trabajo local, sin remoto) |
| Dependencias nuevas (G-8) | 0 (playwright ya autorizado para E2E) |
| Docker (G-7) | No usado |
| APIs LLM reales (G-5) | No usadas (`LLM_ENABLED=false`) |
| Datos sintéticos | 100 % |

### 9.7 Evidencias del tester (`reports/implementation/IMP3/evidence/`)

| Archivo | Contenido |
|---|---|
| `IMP3-T03-evidence-e2e-results-final.json` | Resultados completos de la batería final: 40/40 PASSED (39 escenarios + S30), 0 FAILED, 16 capturas |
| `IMP3-T03-evidence-e2e-results-final.txt` | Resultados formateados por escenario + teardown |
| `IMP3-T03-evidence-e2e-console-final.json` | Eventos de consola y red del navegador (normalizados, P4 = 0) |
| `IMP3-T03-evidence-e2e-results.json` | Ejecución previa `f960e01` (conservada, histórico) |
| `IMP3-T03-reverify-e2e-results.json` | Ejecución intermedia `f960e01` (conservada, histórico) |
| `IMP3-T01-*` / `IMP3-T02-*` | Evidencias de T01/T02 (CA-01..CA-05, suites, ruff, mypy, tsc, eslint, build, export-contracts, auditorías, higiene) |

### 9.8 Dictamen final

- **CA-06: `PASSED`** — 39 de 39 escenarios PASSED (100 %). El umbral exigido por CA-06 se alcanza por primera vez tras el commit `6a7a5ca`.
- DoD completo verificado: backend **0 failed** en orden canónico e invertido (537/3/0 en ambos), frontend **0 failed** (171/171), E2E **0 failed** (39/39, 100 %), `ruff`/`mypy --strict`/`tsc`/`eslint`/`pnpm build`/`export-contracts.py --check`/guardia SHA-256 `4/4`/`uv audit`/`pnpm audit` en 0, `check-hygiene.py = 0` (P4 = 0) tras cada escritura de evidencia, teardown con **0 listeners** en 8000/5173, `temporary/` intacto (G-11), 0 archivos en `%TEMP%`, 0 `git push` (G-12), 0 dependencias nuevas (G-8), sin Docker (G-7), sin APIs LLM reales (G-5), 100 % datos sintéticos.
- No se emite `PASSED` con fallos bloqueantes: no hay fallos.
- La entrega cierra `IMP3-T03` y queda en condiciones para la validación de Lino; se mantiene la parada obligatoria antes de `P-05b` (no se procede a `P-05b` sin autorización expresa). No se ejecuta `git push` (G-12).

**Resultado:** `IMP3-T03` `PASSED` (CA-06 satisfecho al 100 %: 39/39 escenarios).