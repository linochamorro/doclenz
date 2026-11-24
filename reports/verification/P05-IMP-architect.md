# P-05-IMP — Informe de verificación y entrega para la Ronda 2

- **Bloque:** `P-05-IMP` (mejora tras la Ronda 1 exploratoria de Lino) · **Harness:** `OpenCode` (único, sin paralelismo)
- **Paquete:** `docs/sdd/packages/P-05-IMP-receipts-auth-ux.md` · **Fecha:** `2026-11-23`
- **Estado:** **`P-05-IMP COMPLETADO CONFORME / PASSED`** · **Pausa abierta: Ronda 2 de pruebas exploratorias de Lino**
- **Gates:** G-3/G-4 resueltos · G-5 no autorizado (0 llamadas LLM reales) · G-6 commits locales sin push · G-6b P4=0 · G-7 no autorizado · G-8 sin dependencias nuevas · **G-11 y G-12 NO ejecutados**

---

## 1. Resultado por tarea

| Tarea | Criterios | Veredicto | Aritmética verificada (sin duplicar) | Commit |
|---|---|---|---|---|
| `IMP-T01` | CA-01..04 | `PASSED` | 13 ≥ 6, 45 ≥ 20, 20; suite 412/3 en ambos órdenes | `fdfbe40` |
| `IMP-T02` | CA-05/06 | `PASSED` | 20/20 contratos; 20 ≥ 14 frontend; 9/9 corridas sin fallos | `a13cff9` |
| `IMP-T03` | CA-07/08 | `PASSED` | 22 ≥ 14 (15 UI + 7 API), 5; suite 142/142 | `eabaf9f` |
| `IMP-T04` | CA-09..14 | `PASSED` | 31 ≥ 25 escenarios E2E; 16/16 capturas; DoD en 0 | (commit de cierre) |

Todos los dictámenes los emitió un **Tester independiente** distinto por tarea, con re-collect `archivo::test`, reejecución y desglose numérico. Auditor PRE y POST con addendum de cierre en `IMP-T01` (riesgo 3), sin bloqueantes.

## 2. Verificación técnica consolidada

| Check | Resultado |
|---|---|
| Backend (orden canónico e invertido) | **412 passed, 3 skipped, 0 failed** en ambos |
| Frontend | **142/142** en 24 archivos |
| E2E Human-Like | **31/31** resultados reales, 0 muletas, 16/16 capturas |
| ruff / mypy --strict | 0 / 0 (backend) |
| tsc / eslint / pnpm build | 0 / 0 / OK |
| `export-contracts.py --check` y guardia SHA-256 | 0 drift / 4/4 |
| uv audit / pnpm audit | 0 / 0 |
| `check-hygiene.py` | **0 findings (P4=0)** tras cada escritura y en el cierre |
| Teardown | **0 listeners en 8000 y 5173**, 0 procesos propios, 0 archivos en `%TEMP%` |

## 3. Entregables principales
1. **Fix `F05-T04-B01`**: helper SQLite compartido por engine, bootstrap y Alembic; verificado en vivo desde `backend/` con `sqlite:///data/doclenz.db` (12/12): migración, bootstrap y app apuntan al mismo archivo.
2. **Comprobantes SUNAT**: solo PDF/imágenes por *magic bytes* (texto → 415), clasificación automática boleta/factura, rechazo sin persistir de `NOT_A_RECEIPT` y `UNREADABLE_RECEIPT` (0 filas y 0 objetos), tablas `receipts`/`receipt_items`, cabecera/emisor/cliente/montos/ítems, `PATCH .../receipt`, `GET /api/v1/receipts/summary`, búsqueda y Evals adaptados.
3. **Auth/UX**: `/login` sin sidebar, sin vista fantasma ante 401, header con `[👤 Login]`/nombre + menú, Footer con ES/EN, `/profiles` retirado e Inicio con resumen real.
4. **Interfaz de comprobantes**: biblioteca con filtros y badges, importación traducida, visor con ficha editable y tabla de ítems, 0 gradientes y WCAG AA Claro/Oscuro.
5. **E2E y documentación**: 31 escenarios reales, 16 capturas renovadas y `README.md` en voz natural de Lino.

## 4. Observaciones no bloqueantes para el CTO
- **POST-02**: el dígito verificador RUC es una señal/warning no bloqueante y la prueba es autorreferencial; sin impacto funcional.
- **P-02**: contención transitoria de SQLite en renovación de sesión, mitigada en el arnés con reintentos reales (sin mocks ni overrides). No apareció en las reejecuciones del Tester; si se decide tocar `engine.py` en P-05b, debe pasar por Auditor.
- **PRE-10**: binding a loopback sin exposición remota, `DEFER` sin `G-10`.
- **Ninguna** se marcó como `RIESGO ACEPTADO` sin `G-10`.

## 5. Guía para tu Ronda 2 de pruebas exploratorias

### 5.1 Arranque (comandos del README, sin Docker)
1. Desde la raíz del repositorio, copia `.env.example` a `.env` y pon un `DOCLENZ_AUTH_SECRET` aleatorio de 32+ caracteres.
2. En `backend/`: `uv sync`. En `frontend/`: `pnpm install`.
3. En `backend/` crea el primer administrador con el bootstrap (usa `DOCLENZ_DB_URL=sqlite:///data/doclenz.db`): el comando exacto está en el README. **Tú eliges la contraseña** (12+ caracteres); no hay credenciales demo. Este paso valida en vivo el fix del arranque: la BD queda en la raíz del proyecto, no dentro de `backend/`.
4. Arranca la API en una terminal (`backend/`, `uv run uvicorn app.main:app --host 127.0.0.1 --port 8000`) y la interfaz en otra (`frontend/`, `pnpm dev --host 127.0.0.1 --port 5173`). Abre la interfaz en el navegador.
5. Crea el usuario desde la propia interfaz (gestión de equipo, solo administrador). Máximo 4 cuentas activas.

### 5.2 Recorrido sugerido y qué observar
- **Login y navegación:** entra sin sesión a `/` y a `/settings`: deben llevar a `/login`, sin menú lateral, con `[👤 Login]` arriba y `Español / English` abajo. Cambia idioma desde el login y recarga. Entra como administrador: el header debe mostrar tu nombre, el menú debe dar acceso a Configuración y Cerrar sesión, y no debe aparecer `Perfiles`. El Inicio debe mostrar totales de comprobantes reales, no un texto de ejemplo.
- **Comprobantes válidos:** sube una factura PDF y una boleta en PNG (puedes usar las sintéticas de `tests/evals/`). Comprueba que DocLenz decide el tipo solo, que aparecen emisor/RUC, cliente, subtotal, IGV, total y los ítems, y que el Inicio y la Biblioteca se actualizan.
- **Errores humanos:** sube un `.txt` (debe rechazarse), un `.txt` renombrado a `.pdf` (rechazo por firma), una carta o historia clínica (rechazo claro, sin guardar) y una imagen casi en blanco (rechazo sugiriendo más calidad). Comprueba que no queda ningún archivo huérfano.
- **Importación por carpeta:** desde Biblioteca, importa una carpeta mixta y revisa que el resumen distinga importados y fallidos con motivos traducidos.
- **Edición y persistencia:** en el visor, corrige campos de la cabecera y edita/añade/elimina filas de ítems; guarda, recarga con F5 y comprueba que todo persiste. Prueba también la descarga del original.
- **Búsqueda y citas:** busca por RUC, razón social, serie o texto de un ítem; filtra por Boleta o Factura; haz clic en una cita y comprueba que abre el visor en la página y fragmento correctos.
- **Roles y Evals:** con la cuenta `user`, comprueba que puedes subir e importar, editar datos e ítems, borrar solo tus propios comprobantes y leer Evals, pero no entrar en Sistema ni Equipo. Con `admin`, ejecuta una corrida real de Evals.
- **Interfaz:** cambia Claro/Oscuro y ES/EN desde el footer, recarga y verifica que se recuerda. Mira a 1440×900 y a 390×844 de ancho.

### 5.3 Cómo reportar un hallazgo
Para cada incidencia anota: (1) pasos exactos, (2) qué esperabas y qué viste, (3) una captura, (4) errores de la consola del navegador y (5) si pudiste repetirlo. Si algo bloquea el arranque, guarda el mensaje exacto y el comando que lo produjo.

### 5.4 Límites de la pausa
Durante la Ronda 2 no ejecutes la auditoría final, no borres `temporary/` y no publiques nada en remoto: esos pasos son de `P-05b`. Las llamadas a proveedores de IA reales siguen desactivadas.

---

**Retorno:** P-05-IMP queda terminado y verificado. El siguiente paso es tuyo: la Ronda 2 de pruebas exploratorias. Cuando la termines, el CTO puede abrir `P-05b` (auditoría final de cierre, borrado de `temporary/` y publicación).
