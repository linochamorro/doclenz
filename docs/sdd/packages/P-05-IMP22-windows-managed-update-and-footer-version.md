# Paquete `P-05-IMP22` — Fix real del reinicio gestionado de actualizaciones en Windows + versión del sistema en el Footer global

**Proyecto:** DocLenz (`projects/portfolio/doclenz/`)  
**Fecha:** `2026-12-16` · **Base:** `HEAD 01050b0` (`P-05-IMP21` aprobado por CTO)  
**Origen:** Prueba real de Lino intentando actualizar `v1.0.0 → v1.0.1` en el disco `C:` (carpeta `DocLenz`) (falló el reinicio gestionado en Windows y la versión siguió en `1.0.0`) + solicitud de mostrar siempre la versión del sistema en el Footer de todas las páginas.  
**Harness ejecutor:** OpenCode Harness (`architect` orquestando `developer`, `designer`, `auditor` y `tester` independientes).

---

## 1. Diagnóstico de causa raíz (Windows `managed_restart`)

1. **`backend/app/modules/settings/updater.py` (`running_under_uvicorn` + `schedule_process_shutdown`):**
   - `Iniciar-DocLenz.bat` arranca `python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000` con `Start-Process -WindowStyle Minimized`.
   - `schedule_process_shutdown()` se ejecuta en un thread secundario (`BackgroundTasks`) llamando a `signal.raise_signal(signal.SIGINT)`. En Windows sin consola activa / desde hilo secundario, `SIGINT` no garantiza el cierre del proceso `uvicorn`, dejando el servidor viejo vivo indefinidamente.
2. **`tools/dist/apply-update.ps1`:**
   - Espera pasivamente hasta 180 s a que `$ServerPid` termine solo; mientras tanto, el frontend agota su ventana de reconexión y reporta error.
   - Si algo falla en el `catch`, hace rollback y sale con `exit 1` **sin relanzar** el servidor, obligando a reiniciar manualmente.
   - Al relanzar `Iniciar-DocLenz.bat`, abre otra pestaña del navegador cuando el usuario ya está en la app esperando reconexión.
3. **Brecha de cobertura detectada:** las pruebas anteriores validaban `managed=False` (en proceso), pero nunca ejercitaron el ciclo completo `managed=True` con un proceso `uvicorn` real + `apply-update.ps1` real en Windows.

---

## 2. Objetivo y criterios de aceptación (`CA-01`..`CA-03`)

| CA | Requisito | Resultado verificable |
|---|---|---|
| `CA-01` | Reinicio y aplicación real de actualizaciones ZIP en Windows (`managed=True`) | Al confirmar «Aplicar actualización» en un servidor `uvicorn` real con `DOCLENZ_MANAGED_RESTART=1`: el servidor responde `200 {"status":"restarting"}`, se detiene de forma fiable en Windows (`<= 3 s`), `apply-update.ps1` aplica el payload verificado (con fallback controlado `Stop-Process` si `$ServerPid` perteneciera al `.venv` y no saliera en 10 s), ejecuta `uv sync` solo si cambió `uv.lock` (usando `--frozen` / sin fallar por lock), ejecuta `alembic upgrade head`, relanza `Iniciar-DocLenz.bat --no-browser` (también en rollback si falla), y la UI reconecta automáticamente confirmando la nueva versión sin intervención manual. |
| `CA-02` | Versión del sistema visible en el Footer de **todas** las páginas | `GET /api/v1/health` incluye `version: str` (leída de `read_app_version(...)` / `VERSION`, público para que `/login` también la muestre sin sesión). `Footer.tsx` muestra siempre la versión (ej. `DocLenz v1.0.1`) junto al selector de idioma ES/EN, en `/login` y en todas las rutas autenticadas, Claro/Oscuro y 360 px sin overflow. |
| `CA-03` | Prueba real end-to-end de actualización Windows (`managed=True`) + paquetes listos para Lino | Prueba automatizada en Windows que arranca un proceso `uvicorn` real en una copia aislada (puerto libre efímero, `DOCLENZ_MANAGED_RESTART=1`), dispara `POST /api/v1/settings/update/apply` con un ZIP `v1.0.2`, verifica que el PID original muere, `apply-update.ps1` actualiza y relanza el servidor, y `GET /api/v1/health` devuelve `version == "1.0.2"` con `.env`, BD, usuarios y documentos intactos. Además se generan en `dist-releases/` (no versionado): `doclenz-installer-v1.0.1.zip` y `doclenz-update-v1.0.2.zip` (paquete de prueba de actualización para que Lino valide `v1.0.1 → v1.0.2` en vivo en el disco `C:` (carpeta `DocLenz`)). |

---

## 3. Especificación técnica detallada

### `CA-01` — Fix real del cierre y relanzamiento en Windows
- **`backend/app/modules/settings/updater.py`:**
  - `running_under_uvicorn()` debe detectar de forma fiable ejecución real bajo `uvicorn` (comprobar `"uvicorn.server" in sys.modules` y que no estemos en `pytest`, independientemente de si se invocó como `uvicorn` o `python -m uvicorn`).
  - `schedule_process_shutdown(delay: float = 0.75)`:
    - Esperar `delay` segundos para asegurar que la respuesta HTTP `200 restarting` salió por el socket.
    - Cerrar ordenadamente intentando `signal.raise_signal(signal.SIGINT)` y, tras un breve margen (ej. `1.5 s` en un thread daemon), forzar la salida limpia del proceso con `os._exit(0)` si el servidor sigue vivo en Windows.
- **`tools/dist/apply-update.ps1`:**
  - Aceptar parámetros opcionales `-Port 8000` (por defecto `8000`) y `-NoBrowser` (por defecto `$true` al relanzar).
  - Fase de espera de cierre del servidor:
    - Esperar hasta `12 s` a que `$ServerPid` termine solo.
    - Si tras `12 s` sigue vivo, comprobar que el proceso con `$ServerPid` es realmente un `python.exe` dentro de `<AppRoot>\backend\.venv\` (seguridad: nunca matar un PID reciclado ajeno) y terminar con `Stop-Process -Id $ServerPid -Force`, esperando hasta `5 s` a que desaparezca.
  - Al copiar archivos y ejecutar `uv sync` (cuando cambia `uv.lock`):
    - Usar `& $uvExe sync --project (Join-Path $root 'backend') --no-dev --frozen` con `UV_PYTHON_INSTALL_DIR` y `UV_CACHE_DIR` locales; si `uv.exe` no está en `tools\uv`, fallback a `uv` en PATH.
  - En el `catch` (rollback):
    - Revertir archivos modificados/nuevos, marcar `.update-status.json` como `failed`, registrar el paso y tipo de excepción en `.update-staging/<job>/update-error.log` (sin secretos ni rutas sensibles), y **relanzar `Iniciar-DocLenz.bat --no-browser`** para que la app no quede caída.
  - En éxito:
    - Limpiar `.update-staging/<job>`, marcar `applied` y relanzar `Iniciar-DocLenz.bat --no-browser` (pasando `-Port` si corresponde).
- **`tools/dist/Iniciar-DocLenz.bat`:**
  - Aceptar argumento opcional `--no-browser` (para que cuando lo relance `apply-update.ps1` no abra una segunda pestaña del navegador).
  - Aceptar puerto configurable vía variable `DOCLENZ_PORT` (por defecto `8000`) para que la prueba automatizada pueda usar un puerto efímero sin chocar con `8000`.
- **`frontend/src/features/settings/components/SystemTab.tsx`:**
  - Asegurar que el polling de reconexión tras `status === "restarting"` dé margen suficiente (ej. hasta `90 s`, cada `1.5 s`) y tolere `fetch` rechazado mientras el servidor se reinicia sin marcar error prematuro antes de que el nuevo servidor suba.

### `CA-02` — Versión siempre visible en el Footer
- **Backend (`backend/app/main.py`):**
  - Añadir `version: str` a `HealthPayload` (`GET /api/v1/health`), devolviendo la versión activa (`read_app_version(...)` / `APP_VERSION`).
  - Regenerar `contracts/openapi.json` y tipos TS (`0` drift, guardia `4/4`).
- **Frontend (`frontend/src/features/shell/Footer.tsx` + `styles.css` + `dictionaries.ts`):**
  - Consultar/mostrar la versión del sistema (ej. `DocLenz v1.0.1`) en el `Footer` global (usando `/api/v1/health`, con fallback limpio a la versión de build si `/health` aún carga, y refrescándose al reconectar tras una actualización).
  - Diseño equilibrado en `Footer.tsx`: versión discreta y legible a un lado y selector `Español | English` al otro (o centrados con buen espaciado), respetando que `/login` siga cabiendo en 1 pantalla sin scroll vertical (`1366×768`, `1440×900`) y sin overflow en `360 px` en Claro/Oscuro.

### `CA-03` — Test real `managed=True` en Windows + paquetes de prueba `v1.0.1` / `v1.0.2`
- Añadir prueba de integración/E2E real que ejecute un servidor `uvicorn` real con `DOCLENZ_MANAGED_RESTART=1` sobre una copia temporal aislada (puerto libre), aplique un `.zip` `1.0.2` por HTTP real, y verifique el ciclo completo: apagado del PID viejo → ejecución real de `apply-update.ps1` → arranque del servidor nuevo → `GET /api/v1/health` devuelve `"version": "1.0.2"`, datos/BD/`.env` intactos, `update-error.log` ausente.
- Generar en `dist-releases/` (no versionado):
  - `doclenz-installer-v1.0.1.zip` (instalador actualizado con el fix de Windows + Footer con versión).
  - `doclenz-update-v1.0.2.zip` (paquete de prueba de actualización `1.0.2` para que Lino valide en vivo `v1.0.1 → v1.0.2` sobre su instalación limpia en el disco `C:` (carpeta `DocLenz`)).

---

## 4. Plan de tareas (`IMP22-T01`..`IMP22-T03`)

1. **`IMP22-T01` (Developer — Fix Windows updater + `health.version` + Contratos):**
   - Corregir `updater.py`, `apply-update.ps1`, `Iniciar-DocLenz.bat` (`--no-browser` y `DOCLENZ_PORT`) y `main.py` (`HealthPayload.version`).
   - Regenerar OpenAPI/TS (`0` drift, guardia `4/4`).
   - TDD + prueba real `managed=True` en Windows con proceso `uvicorn` real y `apply-update.ps1` real.
2. **`IMP22-T02` (Designer + Developer — Footer con versión + polling de reconexión):**
   - Actualizar `Footer.tsx` + estilos (sin romper 1 pantalla en `/login` ni 360 px) y revisar polling de reconexión en `SystemTab.tsx`.
3. **`IMP22-T03` (Auditor + Tester independientes + Gate E2E + Paquetes `v1.0.1`/`v1.0.2` + Cierre):**
   - Auditoría independiente (`reports/audits/IMP22/IMP22-auditor.md`): seguridad de `Stop-Process` (solo PID de `.venv`), `--no-browser`, `os._exit(0)`, `health.version` y paquetes.
   - Tester independiente con Playwright CLI real + prueba real `managed=True` + Gate E2E Human-Like 100 % `PASSED`.
   - Generar `dist-releases/doclenz-installer-v1.0.1.zip` y `dist-releases/doclenz-update-v1.0.2.zip` (no versionados), `check-hygiene.py = 0 (P4 = 0)`, `0` listeners, `temporary/` ausente, `0` `git push`.
   - Cierre con guía corta para Lino en `reports/verification/P05-IMP22-architect.md`.

---

## 5. Restricciones y gates obligatorios

- **`temporary/` permanece ausente (`Test-Path temporary == False`).**
- **`G-12` CERRADO:** prohibido configurar remoto o ejecutar `git push`.
- **Sin Docker (`G-7`), sin APIs LLM reales (`G-5`), 100 % datos sintéticos.**
- **`check-hygiene.py = 0 (P4 = 0)`**, `0` listeners al cierre, `dist-releases/` no versionado.
