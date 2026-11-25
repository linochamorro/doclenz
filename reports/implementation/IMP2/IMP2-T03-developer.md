# IMP2-T03 — Developer: Gate E2E Human-Like final y capturas del Visor

- **Bloque / tarea:** `P-05-IMP2` / `IMP2-T03` · **Riesgo:** 2 · **Estado:** `DONE` · **Fecha:** `2026-11-24`.
- **Criterios atendidos:** `CA-06` (Gate E2E real) y `CA-07` (capturas renovadas del Visor).
- **Ámbito de escritura respetado:** `tests/e2e/**`, las dos imágenes `docs/images/imp-05-viewer-receipt-items-{light,dark}.png`, este reporte y `reports/implementation/IMP2/evidence/IMP2-T03-*`. Ningún otro archivo fue modificado.
- **Higiene:** `check-hygiene.py = 0 findings (P4 = 0)` tras cada escritura de código, evidencia y reporte.
- **Datos:** 100 % sintéticos; RUCs ficticios válidos módulo 11; 0 archivos reales, 0 secretos, 0 rutas de host en disco.

---

## 1. Ejecución real

La batería se arranca con `python tests/e2e/run_battery.py`, que lanza literalmente los comandos del README: `uv run uvicorn app.main:app --host 127.0.0.1 --port 8000` desde `backend/` y `pnpm dev --host 127.0.0.1 --port 5173` desde `frontend/`, contra una base SQLite aislada creada por el seed con las cuentas sintéticas del arnés. Sin Docker (`G-7`), sin LLM reales (`G-5`), sin dependencias nuevas (`G-8`), sin `page.route`/`context.route`, mocks ni overrides. Navegador Edge local vía Playwright, `continue-on-failure`.

**Fixtures:** los cuatro layouts SUNAT y el negativo de pasarela se toman del corpus sintético canónico de Evals (`app.modules.evals.dataset`, el mismo que consume `tests/evals/synthetic_receipts.py`) y se materializan en el directorio aislado del corrido mediante `render_layout_pdf` / `SYNTHETIC_BINARY_FIXTURES`. El ticket térmico se renderiza con la misma constante `THERMAL_POS` a resolución de ticket (el PNG canónico de Evals solo garantiza 12 caracteres alfanuméricos bajo OCR; véase INC-02) y se genera además su variante canónica para trazabilidad.

## 2. Desglose aritmético

| Criterio | Cálculo | Resultado |
|---|---|---|
| `CA-06` | 31 escenarios previos (`S00`–`S30`) + 6 nuevos (`S31`–`S36`) = **37** | `37 ≥ 36` y `6 ≥ 6` nuevos · **37/37 completados, 0 fallos** |
| `CA-07` | 2 capturas renovadas del Visor (Claro + Oscuro) | **2/2**, 1440×900, legibles · 14 capturas preexistentes verificadas sin reescritura |

## 3. Tabla de escenarios

Los 31 previos se ejecutaron íntegramente sin cambios de comportamiento. Los seis nuevos son `S31`–`S36`.

| ID | Escenario | Resultado |
|---|---|---|
| S00 | Puente real UI (5173) → API (8000) con los comandos del README | OK |
| S01 | Sin sesión: `/` → `/login` sin sidebar, header Login, footer ES/EN | OK |
| S02 | Sin sesión: `/settings` redirige a `/login` sin sidebar | OK |
| S03 | Cambio de idioma desde el footer de `/login` persistente tras F5 | OK |
| S04 | Login fallido: error claro en la UI y 401 real | OK |
| S05 | Login admin: header con nombre, sidebar sin Perfiles e Inicio real | OK |
| S06 | Menú de usuario: Configuración y Cerrar sesión vuelven a `/login` | OK |
| S07 | Invalidación 401 limpia la sesión sin vista fantasma | OK |
| S08 | Factura PDF sintética peruana: clasificación, ítems y persistencia visible | OK |
| S09 | Boleta PNG sintética peruana con OCR real, ítems y filtro de tipo | OK |
| S10 | Resumen de Inicio coherente con los comprobantes persistidos | OK |
| S11 | Subir `.txt`: 415, aviso en UI y 0 filas | OK |
| S12 | `.txt` renombrado a `.pdf`: rechazo por magic bytes y 0 filas | OK |
| S13 | Carta PDF: 422 `NOT_A_RECEIPT`, mensaje claro y 0 filas | OK |
| S14 | Imagen borrosa: 422 `UNREADABLE_RECEIPT` con sugerencia y 0 filas | OK |
| S15 | Archivo > 50 MB rechazado por tamaño real | OK |
| S16 | Lote mixto: importados/fallidos traducidos desde la UI real | OK |
| S17 | Lote: ruta inexistente → 422 `FOLDER_NOT_FOUND` | OK |
| S18 | Lote recursivo y carpeta vacía | OK |
| S19 | Visor: edición de cabecera e ítems y persistencia tras F5 | OK |
| S20 | Descarga real autenticada: bytes idénticos y 401 sin credencial | OK |
| S21 | Búsqueda por tipo de comprobante: Boleta vs Factura | OK |
| S22 | Búsqueda por RUC, razón social, rango e ítem + cita al visor | OK |
| S23 | Consulta local determinista y LLM sin consentimiento bloqueado | OK |
| S24 | RBAC user: sube, importa y edita; solo borra los propios | OK |
| S25 | RBAC user: Evals solo lectura, sin Sistema ni Equipo | OK |
| S26 | Evals ejecutado en vivo por admin (API y UI) | OK |
| S27 | Tema e idioma desde el footer persistentes tras F5 | OK |
| S28 | Escritorio 1440×900 y móvil 390×844 sin errores inesperados | OK |
| S29 | Bootstrap real desde cwd=`backend/` con URL relativa | OK |
| **S31** | **Boleta ticket térmico PNG sintética** `B049-00000123`: emisor, RUC sin falsa alerta, dirección multilínea, cliente DNI, subtotal 11.44, IGV 2.06, total 13.50, 2 ítems (uno multilínea), sin tarjeta legacy y con «Datos del comprobante» en la columna derecha | OK |
| **S32** | **Boleta PDF OSE/efact sintética** `E001-00000042`: emisor, RUC válido, dirección, cliente con segundo RUC `20987654326` y dirección, USD, crédito/vencimiento, 175.00/31.50/206.50, 2 ítems columnares | OK |
| **S33** | **Boleta PDF retail sintética** `BH37-12345`: emisor, RUC válido, dirección, cliente con RUC, serie alfanumérica corta, 39.00/7.02/46.02, 2 ítems con código inicial | OK |
| **S34** | **Factura PDF A4 SUNAT SOL sintética** `E001-1472`: dos RUCs distintos (emisor `20123456786`, cliente `20987654326`) sin falsa alerta, dirección de emisor y cliente, crédito y vencimiento `2026-09-14`, 1100.00/198.00/1298.00, 2 ítems con acentos | OK |
| **S35** | **Constancia de pasarela sintética**: rechazo `422 NOT_A_RECEIPT` en API y mensaje traducido en la UI; 15 filas antes y después, 15 archivos antes y después | OK |
| **S36** | **«Re-extraer datos» tras editar a mano** en `E001-1472`: el valor editado persiste, la re-extracción restaura el valor original, `is_manually_edited` pasa de `true` a `false` y el valor restaurado persiste tras F5 | OK |
| S30 | CA-07: 2 capturas del Visor renovadas (1440×900) y 14 preexistentes verificadas | OK |

## 4. Resultados y evidencia

| Fase | Resultado | Evidencia |
|---|---|---|
| `RED` (escenarios escritos, fixtures aún ausentes) | 30/37 completados · 7 fallos: `S31`–`S35` por `KeyError` de fixture, `S36` dependiente de `S34`, más la espera efímera de `S19` | `evidence/IMP2-T03-red.txt` |
| `GREEN` (fixtures y esperas por efecto) | **37/37 · 0 fallos** | `evidence/IMP2-T03-green.txt`, `IMP2-T03-e2e-results.{json,txt}` |
| `REFACTOR` / `VERIFY` | batería 37/37; envoltorio permanente `38 passed in 158.09s` (37 escenarios + `test_e2e_screenshots`) | `evidence/IMP2-T03-refactor.txt` |
| Consola/red | 6 eventos de consola y 5 de red, todos de los escenarios negativos intencionados (401/415/422/404); 0 errores inesperados | `evidence/IMP2-T03-e2e-console.{txt,json}` |
| Higiene | `0 findings` tras cada escritura | `check-hygiene.py` |

Las rutas de los volcados están normalizadas a `<PROJECT_ROOT>` / `<HOST_PATH>` (`P4 = 0`). Ninguna aserción de ausencia sostiene por sí sola un resultado: los cuatro layouts se validan por campos e ítems efectivamente poblados, y la tarjeta legacy se comprueba como refuerzo explícito del encargo.

## 5. Capturas (`CA-07`)

| Archivo | Modo | Dimensiones | Bytes | Verificación |
|---|---|---|---:|---|
| `docs/images/imp-05-viewer-receipt-items-light.png` | renovada | 1440×900 | 101 705 | PNG válido, legible, visor limpio |
| `docs/images/imp-05-viewer-receipt-items-dark.png` | renovada | 1440×900 | 101 980 | PNG válido, legible, visor limpio |

Ambas muestran la factura sintética `E001-1472` con «Datos del comprobante» directamente en la columna derecha junto a «Páginas/Fragmentos», campos auto-completados, botón «Re-extraer datos» y **sin** la tarjeta vacía «Campos extraídos». Las 14 imágenes restantes solo se leyeron para verificar existencia, firma PNG y legibilidad; no se reescribieron. La tabla de ítems de esas mismas capturas queda demostrada en vivo por `S31`–`S34` y `S36` (2 filas por comprobante); en el viewport de 900 px queda por debajo del pliegue.

## 6. Incidencias (7 campos)

### INC-01
1. **ID:** `INC-01`.
2. **Severidad:** `LOW` (robustez del arnés, no defecto funcional de producto).
3. **Descripción:** en el corrido `RED`, `S19` agotó 30 s esperando `.receipt-editor .inline-confirm`; el cartel de guardado es efímero porque el visor se remonta al cambiar `receiptSyncKey` tras la invalidación de React Query.
4. **Causa raíz:** el estado local `saved` de `ReceiptEditor` se reinicia al remontar; la espera del arnés observaba un estado transitorio en lugar del efecto persistido.
5. **Solución:** sustituir esa espera por `_wait_for_receipt_field()`, que sondea la API real hasta que el campo queda persistido; aplicado a `S19` y `S36`.
6. **Verificación:** `RED` documenta el fallo; `GREEN` y `REFACTOR` dan 37/37 con `S19` y `S36` completados y persistencia F5 comprobada. Sin cambios en `frontend/**`.
7. **Alcance:** `tests/e2e/battery.py` — **modificado**; `frontend/src/features/viewer/**` — **no modificado**.

### INC-02
1. **ID:** `INC-02`.
2. **Severidad:** `INFO`.
3. **Descripción:** el PNG térmico canónico de `tests/evals/synthetic_receipts.py` solo garantiza 12 caracteres alfanuméricos leídos por OCR (según su propia prueba), insuficiente para demostrar emisor, dirección, cliente e ítems en pantalla.
4. **Causa raíz:** el generador canónico usa la fuente por defecto a 14 px y ascii-iza el texto (`ñ` → `?`), con lo que `Señor(es):` no activa la zona de cliente.
5. **Solución:** renderizar la misma constante `THERMAL_POS` a resolución de ticket con fuente TrueType y ruido tenue en el margen, y generar además la variante canónica (`thermal_canonical_png`) para trazabilidad.
6. **Verificación:** `S31` leyó emisor, RUC, dirección, DNI, montos y 2 ítems con OCR real; 0 alertas de RUC.
7. **Alcance:** `tests/e2e/support/provision.py` — **modificado**; `tests/evals/synthetic_receipts.py` y `backend/**` — **no modificados**.

### INC-03
1. **ID:** `INC-03`.
2. **Severidad:** `INFO` (tooling).
3. **Descripción:** `pytest` está en el venv de `backend/` y Playwright en el intérprete del sistema, por lo que el envoltorio `test_e2e_battery.py` no puede importarse con un único intérprete sin ayuda.
4. **Causa raíz:** separación de entornos Python 3.12 / 3.14 del equipo; no es un defecto de producto ni una dependencia faltante del repositorio.
5. **Solución:** se usó un shim temporal con los paquetes puros `playwright`/`pyee` en `tests/.tmp`, eliminado al final; la batería se ejecutó también por su entrypoint directo.
6. **Verificación:** `38 passed` en el envoltorio y `37/37` en el entrypoint; `tests/.tmp` sin entradas nuevas del shim; 0 instalaciones (`G-8` intacto).
7. **Alcance:** entorno de ejecución únicamente; **ningún archivo de manifiesto, lockfile ni dependencia modificado**.

### INC-04
1. **ID:** `INC-04`.
2. **Severidad:** `INFO` (preexistente, no bloqueante).
3. **Descripción:** el volcado `backend.log` del corrido `RED` mostró un `database is locked` transitorio de SQLite en una petición de búsqueda.
4. **Causa raíz:** contención de escrituras locales ya registrada como seguimiento no bloqueante en fases anteriores; sin pérdida de estado.
5. **Solución:** no se aplica en este alcance; los reintentos reales del arnés absorben la contención sin mocks.
6. **Verificación:** corridos `GREEN` y `REFACTOR` con 37/37 y sin errores de consola/red inesperados.
7. **Alcance:** `backend/**` — **no modificado**.

## 7. Teardown y límites

- **Puertos:** 8000 → 0 listeners; 5173 → 0 listeners (comprobado tras el último corrido).
- **Workdirs efímeros:** el directorio aislado de cada corrido fue eliminado (`workdir removed: yes`); el shim de tooling se retiró. `tests/.tmp` conserva entradas preexistentes de fases anteriores, fuera de este alcance de escritura.
- **Imágenes:** solo se reescribieron las dos capturas autorizadas; las otras 14 se leyeron sin modificar.
- **`temporary/` intacto (`G-11`)** · **0 `git push` y 0 remoto (`G-12`)** · **0 Docker (`G-7`)** · **0 LLM reales (`G-5`)** · **0 dependencias nuevas (`G-8`)** · **0 `%TEMP%`** · **0 rutas de host en disco (`P4 = 0`)**.
- **Sin reportes ajenos ni `STATE.md`/`tasks.md` editados.** No se emite dictamen de veredicto: corresponde al Tester independiente.
