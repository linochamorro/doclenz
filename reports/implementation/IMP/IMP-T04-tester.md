# IMP-T04 — Dictamen del Tester independiente

- **Bloque:** `P-05-IMP` / `IMP-T04` (cierre del bloque) · **Criterios:** `CA-09`..`CA-14`
- **Fecha:** `2026-11-23` · **Rol:** Tester independiente (único emisor de `PASSED` / `NO-PASSED`)
- **DICTAMEN FINAL: `PASSED`**
- **Desglose exigido:** `31` resultados E2E reales (`30` escenarios `S00`..`S29` + `S30`) **≥ 25** · `16/16` capturas nuevas Claro/Oscuro · `0` fallos · `0` muletas · `0` rutas de host (P4) · `0` listeners en `8000`/`5173`

---

## 1. Método de verificación e independencia

No se editó código (`backend/`, `frontend/`), pruebas permanentes (`tests/`), reportes ajenos ni documentación de estado. Únicamente se han escrito este reporte y las evidencias `IMP-T04-tester-*.txt`.

La batería se **reejecutó dos veces** por su entrypoint documentado (`python tests/e2e/run_battery.py`) y una tercera vez a través del wrapper permanente (`pytest tests/e2e`, 32 pruebas). Antes y después de cada corrida se preservaron byte-a-byte los 25 archivos del Developer (9 evidencias + 16 PNG) mediante SHA-256: **25 restaurados / 0 divergencias**. El probe de bootstrap se ejecutó además de forma directa desde `backend/`.

Toda salida guardada se normalizó a `<PROJECT_ROOT>` / `<VENV>` / `<HOST_PATH>` antes de escribirse. `check-hygiene.py` dio **0 findings (P4 = 0)** tras cada escritura de evidencia y en el cierre.

## 2. `CA-09` — Gate E2E Human-Like intenso: `PASSED`

**Aritmética re-collectada:** `counts.total = 31`, `passed = 31`, `failed = 0`, `screenshots = 16` en la corrida del Tester; idéntico en la corrida previa del Developer. `31 ≥ 25`. El wrapper permanente confirma `32 passed` (31 parametrizaciones + `test_e2e_screenshots`). Evidencia: `IMP-T04-tester-rerun.txt`, `IMP-T04-tester-e2e-pytest.txt`.

**Cero muletas (revisión estática + ejecución):** no hay `page.route`, `context.route`, `route.fulfill`, mocks, `override` de rate-limit ni credenciales demo en `tests/e2e/**`. Las cuentas son las del seed aislado (`admin`/`user`, contraseñas sintéticas del arnés, sin credenciales reales); la app se arranca con los comandos literales del README (`uv run uvicorn app.main:app --host 127.0.0.1 --port 8000` desde `backend/`, `pnpm dev --host 127.0.0.1 --port 5173` desde `frontend/`). Los archivos son reales: PDF digital con capa de texto, PNG con OCR `RapidOCR ONNX CPU`, carta, imagen borrosa, `.txt`, `.txt` renombrado y PDF de 50 000 100 bytes. Las variables de entorno del arnés solo apuntan a la BD/cuota/raíz de importación aisladas y dejan `LLM_ENABLED=false` (default real).

**Los diez bloques del paquete §3 IMP-T04, con efecto real verificado:**

| # | Bloque | Escenarios | Efecto comprobado en la corrida del Tester |
|---|---|---|---|
| 1 | Sin sesión, footer e idioma | S01, S02, S03 | `/` y `/settings` → `/login`; `sidebar=0`, header `Login`, footer `Español / English`; `lang=en` tras F5 y restauración a `es` |
| 2 | Login fallido y correcto | S04, S05 | `401` real + error visible en UI; header `Administrator`, navegación sin `Perfiles`, resumen real consultado |
| 3 | Menú de usuario, logout y 401 | S06, S07 | Configuración alcanzada; logout → `/login` con header `Login`; token inválido limpiado sin vista fantasma (`sidebar=0`) |
| 4 | Factura PDF y boleta PNG | S08, S09, S10 | Factura `F001-00012345` con 2 ítems y RUC `20123456786`; boleta `B002-00000077` con OCR real y 2 ítems; resumen `2 = 1 boleta + 1 factura`, moneda PEN |
| 5 | Errores humanos | S11–S15 | `.txt` → `415` + aviso UI, filas `2→2`; falso PDF → `415` por magic bytes, filas `2`; carta → `422 NOT_A_RECEIPT` con 0 filas y mensaje ES/EN; borrosa → `422 UNREADABLE_RECEIPT` con sugerencia y 0 filas; 50 000 100 bytes → `413 FILE_TOO_LARGE` |
| 6 | Lote mixto | S16–S18 | `imported=2`, `skipped=1`, `failed=2`, motivos `NOT_A_RECEIPT`/`UNREADABLE_RECEIPT` y contadores traducidos en la UI; ruta inexistente → `422 FOLDER_NOT_FOUND`; recursivo `1→2`, carpeta vacía `0` |
| 7 | Visor y descarga | S19, S20 | Edición de emisor e ítem con `is_manually_edited=true` persistida tras F5 y verificada por API; descarga de bytes idénticos (3 525 B), `attachment` y `401` anónimo |
| 8 | Búsqueda, citas y consulta | S21–S23 | Filtro boleta `8` vs factura `0`; búsqueda por RUC `18`, razón social `10`, ítem `10` y rango `10`, con cita que abre el visor; consulta `local_extractive` con 10 citas y `LLM_DISABLED` bloqueado |
| 9 | RBAC de `user` | S24, S25 | Sube `201`, importa 2, edita `200`, borra propio `204` y ajeno `403`; sin pestaña Equipo/Sistema, Evals solo lectura (`403` al ejecutar) |
| 10 | Evals, tema/idioma, responsive | S26–S28 | Run admin `completed` con 6 métricas en UI; `en+dark` y `es+light` persistentes tras F5; escritorio `1440×900` y móvil `390×844` con delta de consola/red inesperada `0/0` |

**Verificación en vivo `F05-T04-B01` (S29):** probe ejecutado desde `<PROJECT_ROOT>/backend` con `sqlite:///data/doclenz.db`; 12/12 comprobaciones correctas, `ok=true`, `issues=[]`, `returncode=0`. Migración ejecutada dos veces (idempotente), `bootstrap_admin()` sobre la BD real devuelve `BootstrapAlreadyConfigured` (no crea otro archivo) y el ciclo aislado confirma que migración, bootstrap y app apuntan al **mismo** archivo. La limitación de TTY de `bootstrap.main()` está documentada sin simular función ni ruta. Evidencia: `IMP-T04-tester-bootstrap.txt`, `IMP-T04-tester-rerun.txt`.

**Nota sobre eventos de red:** en la corrida del Tester solo aparecen estados esperados de pruebas negativas (`401`, `415`, `422`) y un `404` de recurso del navegador; **no apareció ningún `500`**. En la evidencia original del Developer sí había dos `500` transitorios (`/api/v1/search`, `/api/v1/profiles`), que no se reprodujeron en dos reejecuciones completas (ver §7).

## 3. `CA-10` — Capturas: `PASSED`

`16/16` PNG nuevos, `1440×900`, navegador real (Edge/Playwright), firma PNG + IHDR válidos y tamaño ≥ 2 500 bytes; nombres exactos `imp-01-login` … `imp-08-settings-team` con sufijos `-light`/`-dark`. `0` capturas obsoletas de Perfiles en disco y `0` referencias a ellas. El README referencia 18 veces esos 16 nombres (2 de portada + 16 de galería) con **0 enlaces rotos**. Evidencia: `IMP-T04-tester-ca10-ca11.txt` y `IMP-T04-tester-rerun.txt` (las 16 se regeneraron en vivo en cada corrida).

## 4. `CA-11` — README: `PASSED`

Voz natural en primera persona, 10 bloques canónicos presentes en orden (portada `<picture>`, badges, resumen, Funcionalidades, Tecnología y estructura, Inicio local, Comandos del proyecto, Imágenes, Hardware, Documentación/Licencia). **0 frases vedadas** de gobierno interno con delimitadores de palabra (`Gate`, `dictamen`, `BORRADOR`, `sin G-10`, `P-05`, `CA-`+dígito, `Tester`, `Architect`, `Auditor`, `aprobado por`, `G-11`, `G-12`, autorización humana). Alcance real comprobado: boletas de venta y facturas del Perú, PDF/imágenes de hasta 50 MB validados por firma, rechazo sin guardar de `.txt`/`.md`/no-comprobantes, RUC, razón social, serie, ítems y citas. 7/7 enlaces de documentación relativos existen; comandos y rutas cotejados con `.env.example`, `bootstrap.py`, `main.py`, `package.json`, `pyproject.toml` y los scripts de tooling. Evidencia: `IMP-T04-tester-ca10-ca11.txt`.

*Observación no bloqueante:* el README dice «boletas de venta y facturas del Perú» sin escribir el acrónimo `SUNAT`; el alcance descrito es el equivalente y la omisión favorece el tono humano exigido, por lo que no es defecto de `CA-11`.

## 5. `CA-12` — Suite completa y DoD de tooling: `PASSED`

| Verificación | Resultado |
|---|---|
| Backend orden canónico (`unit→integration→evals`) | **412 passed / 3 skipped / 0 failed** (EXIT=0) |
| Backend orden invertido (`evals→integration→unit`) | **412 passed / 3 skipped / 0 failed** (EXIT=0) |
| Frontend `pnpm test` | **24 archivos / 142 pruebas passed / 0 failed** |
| `ruff check .` | All checks passed (EXIT=0) |
| `mypy --strict` | 82 archivos, 0 issues (EXIT=0) |
| `tsc --noEmit`, `eslint src`, `pnpm build` | 0 errores; 2241 módulos, build generado (EXIT=0) |
| `export-contracts.py --check` | Contratos sincronizados y hashes válidos, 0 drift (EXIT=0) |
| Guardia SHA-256 (`test_contract_guard.py`) | 4 passed (EXIT=0) |
| `uv audit`, `pnpm audit` | 0 vulnerabilidades (72 paquetes / frontend) |
| E2E permanente (`pytest tests/e2e`) | 32 passed (EXIT=0) |

Evidencia: `IMP-T04-tester-ca12.txt`, `IMP-T04-tester-e2e-pytest.txt`. Los 3 skips son los mismos en ambos órdenes (PostgreSQL real, omitido por diseño local).

## 6. `CA-13` / `CA-14` — Higiene, teardown y gates: `PASSED`

- `check-hygiene.py = 0 findings (P4 = 0)` tras cada escritura de evidencia y en el cierre; **0 rutas del host** en dumps, stack traces ni reportes propios.
- **Teardown verificado:** `0` listeners en `8000`, `0` en `5173`, `0` procesos propios (sin uvicorn/vite/navegador propios), workdir E2E eliminado, `0` archivos escritos en `%TEMP%`.
- `temporary/` intacto: **G-11 no ejecutado**. Sin remoto ni `git push`: **G-12 no ejecutado**; `git log` permanece en `eabaf9f` y el árbol sigue con los cambios sin commitear propios de IMP-T04. **F05-T05 no ejecutado**. Sin Docker, sin LLMs reales, sin secretos.
- El estado exacto de puertos al cierre de esta verificación: **puerto 8000: 0 listeners · puerto 5173: 0 listeners**.

## 7. Evaluación de la incidencia `P-02` del Developer (contención transitoria de SQLite)

**Dictamen: seguimiento NO BLOQUEANTE; no impacta `CA-09` ni `CA-12`.**

- La causa es real y está demostrada (`sqlite3.OperationalError: database is locked` bajo `BEGIN IMMEDIATE` con varias escrituras de sesión), pero la mitigación del arnés (3 reintentos ante 500 real en `ApiClient.login` y sondeo de sesión en lugar de doble login por escenario) es transparente al producto: **no mocks, no overrides, no credenciales sustituidas**.
- En las dos reejecuciones del Tester (batería directa y wrapper de 32 pruebas) **no se registró ningún 500**; solo los estados negativos esperados. `31/31` y `32/32` con efectos reales, y las suites backend/frontend en 0 fallos.
- Por tanto no hay aserción de ausencia encubierta: el riesgo residual es de concurrencia/load, no un fallo funcional de este bloque. Se recomienda registrar seguimiento para la Ronda 2 / `P-05b`: si se decide tocar `backend/app/adapters/db/engine.py` para reducir la contención, debe pasar por Auditor; hasta entonces no procede declarar `RIESGO ACEPTADO` ni invocar `G-10`.

## 8. Evidencias producidas por este Tester

- `IMP-T04-tester-rerun.txt` — reejecución 31/31 + 16 capturas + consola/red + teardown + bootstrap 12 checks.
- `IMP-T04-tester-e2e-pytest.txt` — wrapper permanente 32 passed.
- `IMP-T04-tester-ca10-ca11.txt` — verificación de capturas y README.
- `IMP-T04-tester-ca12.txt` — suites y gates en orden canónico e invertido.
- `IMP-T04-tester-bootstrap.txt` — verificación en vivo del fix `F05-T04-B01`.

## 9. Dictamen final

**`PASSED`** — `CA-09` (31 ≥ 25 escenarios reales, 0 muletas), `CA-10` (16/16 capturas), `CA-11` (README en voz de Lino, 0 frases vedadas), `CA-12` (backend canónico e invertido 412/412, frontend 142/142, todos los gates en 0), `CA-13` (higiene 0/P4=0) y `CA-14` (teardown 0, G-11/G-12/F05-T05 no ejecutados). Sin fallos, regresiones, muletas ni aritmética no verificada. Retorno al Architect para el cierre del bloque y la detención formal ante la Ronda 2 de Lino.
