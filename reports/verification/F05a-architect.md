# P-05a — Informe de verificación y entrega para pruebas exploratorias

- **Bloque:** `P-05a` (Fase Final, Bloque 1: `F05-T00`..`F05-T03`) · **Harness:** `OpenCode`
- **Paquete:** `docs/sdd/packages/P-05a-integration-batch-e2e.md` · **Fecha:** `2026-11-22`
- **Estado:** **`P-05a COMPLETADO CONFORME / PASSED`** · **Pausa abierta: `F05-T04` (pruebas exploratorias de Lino)**
- **Gates:** G-2 resuelto · G-3/G-4 locales · G-6 commits locales sin push · G-6b P4=0 · G-8 Playwright acotado sin instalar · G-5 y G-7 no autorizados y respetados · **G-11 y G-12 NO ejecutados**

---

## 1. Resultado por tarea

| Tarea | Criterios | Veredicto | Aritmética verificada | Commit |
|---|---|---|---|---|
| `F05-T00` | CA-01..04 | `PASSED` | 32 backend ≥14, 10 frontend ≥6, Auditor PRE/POST 10/10, suites en ambos órdenes 365/3 | `36ef6b5` |
| `F05-T01` | CA-05..07 | `PASSED` | 20 rutas v1, guardia 4/4, descarga real 9/9, a11y 5 ≥4, 367 backend + 92 frontend | `9e4d3bf` |
| `F05-T02` | CA-08..10 | `PASSED` | 43/43 escenarios E2E reales ≥20, 14/14 capturas, README 10/10 bloques | `cd1a780` |
| `F05-T03` | CA-11/12 | `PASSED` | 11 mediciones / 59 repeticiones recalculadas, DoD en 0 | (commit de cierre) |

Todos los dictámenes los emitió un **Tester independiente** distinto por tarea, con re-collect, reejecución y desglose numérico. Auditor PRE y POST completos en `F05-T00` (riesgo 3), sin bloqueantes.

## 2. Verificación técnica consolidada

| Check | Resultado |
|---|---|
| Backend (orden canónico e invertido) | **368 passed, 3 skipped, 0 failed** en ambos |
| Frontend | **95/95** en 20 archivos |
| E2E Human-Like | **43/43** escenarios reales, 0 muletas, capturas 14/14 |
| ruff / mypy --strict | 0 / 0 (74 archivos) |
| tsc / eslint / pnpm build | 0 / 0 / OK |
| `export-contracts.py --check` y guardia SHA-256 | 0 drift / 4/4 |
| uv audit / pnpm audit | 0 / 0 |
| `check-hygiene.py` | **0 findings (P4=0)**, ejecutado tras cada escritura |
| Teardown | **0 listeners en 8000 y 5173**, 0 procesos propios, 0 archivos en `%TEMP%` |

## 3. Entregables principales
1. **RF-02b**: importación por lote desde carpeta para `admin` y `user`, con allowlist de rutas, anti-symlinks, *magic bytes*/50 MB, cuota/reserva, `continue-on-error` y resumen `imported`/`skipped`/`failed`.
2. **Integración total**: una sola app con la API v1 completa, contratos regenerados y guardia verde, descarga autenticada en vivo y a11y de F04 resuelta.
3. **README.md** en voz de Lino, con 10 bloques, 14 capturas reales Claro/Oscuro y comandos probados.
4. **Batería E2E** de 43 escenarios que cubre todos los módulos y errores humanos frecuentes, sin `page.route`, mocks ni overrides.
5. **Benchmark medido** en Windows 11 / Ryzen 5 3500U (4C/8T) / 10.154 MB RAM: OCR digital 4,7 ms, imagen ES 1,20 s, escaneado 3 págs 3,54 s, 100 págs 128,2–158,6 s (referencia E2E); búsqueda 0,54–8,9 ms; lote 210/329 ms; Evals 4,81 s y pico 106,74 MiB.

## 4. Observaciones no bloqueantes para el CTO
- `frontend/vite.config.ts` (proxy dev del prefijo de API al puerto 8000): ajuste táctico dentro de `frontend/`, necesario para la conexión real; no estaba enumerado explícitamente en el área P-05a. Sin otro harness activo, sin colisión.
- `POST-01`: el presupuesto de lote es cooperativo por archivo y no corta una inferencia OCR en curso; `DEFER` con topes verificados y caso intensivo ejecutado. `POST-02`: 8 códigos `reason` sin clave i18n con fallback seguro.
- Rango de fechas invertido y Operation ID duplicado preexistente: `LOW/INFO` con seguimiento.
- **Ninguna** se marcó como `RIESGO ACEPTADO` sin `G-10`.

## 5. Guía para tus pruebas exploratorias (`F05-T04`)

### 5.1 Arranque (idéntico al README, sin Docker)
1. Desde la raíz del repositorio: copia `.env.example` a `.env` y pon un `DOCLENZ_AUTH_SECRET` aleatorio de 32+ caracteres.
2. En `backend/`: `uv sync`. En `frontend/`: `pnpm install`.
3. En `backend/`: `uv run python -m app.modules.auth.bootstrap`. Te pedirá usuario, nombre, email opcional y contraseña (12+ caracteres). **Tú eliges esa contraseña**; no hay credenciales demo.
4. Arranca la API en una terminal (`backend/`, `uv run uvicorn app.main:app --host 127.0.0.1 --port 8000`) y la interfaz en otra (`frontend/`, `pnpm dev --host 127.0.0.1 --port 5173`). Abre la interfaz en el navegador.
5. Crea el usuario desde la propia interfaz (gestión de equipo, solo administrador). Máximo 4 cuentas en total.

### 5.2 Recorrido sugerido y qué observar
- **Cuentas y permisos:** prueba una contraseña mal, recarga con F5, entra con el usuario a una URL de administración y comprueba que no puede gestionar perfiles ni personas. Intenta borrar al único administrador.
- **Biblioteca y subida:** sube un PDF digital, un PNG con español con tildes y `ñ` (por ejemplo «Suiza Labs: atención, niño y factura»), un PDF escaneado, un `.txt` y un `.md`; descarga el original. Prueba un archivo de más de 50 MB y un `.txt` renombrado a `.pdf`.
- **Importar carpeta:** desde Biblioteca abre «Importar carpeta»; prueba una ruta que no existe, un archivo en lugar de carpeta, una carpeta vacía y una carpeta mixta con archivos buenos y malos (revisa el resumen importados/omitidos/fallidos y la casilla recursiva).
- **Búsqueda y citas:** busca la frase exacta `"Suiza Labs"`, combina perfil y fechas, busca algo que no exista y haz clic en una cita: debe abrir el visor en la página y el fragmento correctos.
- **Consulta:** la respuesta por defecto es local y determinista. Prueba a pedir el modo con proveedor externo **sin** confirmar el consentimiento: debe bloquearse; vuelve al modo local al instante.
- **Borrado:** con el usuario, comprueba que no aparece el botón de borrar en documentos del administrador (y que la API responde 403) y que sí puede borrar los suyos. Con el administrador, borra uno del usuario.
- **Perfiles y campos:** crea un perfil, corrige campos y recarga con F5 para ver que persisten; intenta borrar un perfil en uso.
- **Evals:** con el usuario solo puedes leer; con el administrador ejecuta una corrida real.
- **Interfaz:** cambia entre español e inglés y entre claro y oscuro, recarga y comprueba que se recuerda. Mira a 1440×900 y a 390×844 de ancho.

### 5.3 Cómo reportar un hallazgo
Para cada incidencia, anota: (1) qué hiciste paso a paso, (2) qué esperabas y qué viste, (3) una captura, (4) cualquier error de la consola del navegador y (5) si pudiste repetirlo. Si algo bloquea el arranque, quédate con el mensaje exacto y el comando que lo produjo.

### 5.4 Límites de la pausa
Durante `F05-T04` no ejecutes el cierre global, no borres `temporary/` y no publiques nada en remoto: esos pasos son del bloque siguiente. Las llamadas a proveedores de IA reales siguen desactivadas.

---

**Retorno:** P-05a queda terminada y verificada. El siguiente paso es tuyo: pruebas exploratorias manuales (`F05-T04`). Cuando las termines, el CTO puede abrir `P-05b` (auditoría final global, borrado de `temporary/` y publicación).
