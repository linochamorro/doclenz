# IMP4-T05 — Auditoría QA exploratoria adversaria («humano que falla constantemente»)

- **Bloque:** `P-05-IMP4` (post-cierre) · **Tarea:** `IMP4-T05` · **Riesgo:** 2
- **Tipo:** auditoría exploratoria independiente (no implementación, no corrección)
- **Rol ejecutor:** `Tester` independiente, coordinado por `Architect`
- **Herramienta:** Playwright CLI real (Chromium/Edge real, sin mocks ni `page.route`) contra Uvicorn + Vite reales
- **Fecha:** `2026-11-27` · **HEAD base:** `e32d16a`
- **P4 = 0** (la ruta exacta del proyecto se pasa solo en el prompt en memoria; nada absoluto en disco)
- **Datos:** 100 % sintéticos · `LLM_ENABLED=false` · BD SQLite aislada

---

## 1. Paso 0 — Verificación obligatoria (OpenCode Harness)

Se confirma y declara explícitamente:

- **Contratos de rol:** `.agents/roles/{architect,developer,designer,tester,auditor}.md` existen y son legibles; el `Tester` aplica su propio contrato y mantiene independencia total.
- **Subagente independiente:** el harness invoca una sesión hija real (`Tester`) sin suplantarla; el `Architect` no ejecuta la batería ni emite el reporte de pruebas. La ruta exacta del proyecto se pasa solo en memoria (`P4 = 0` en archivos).
- **Skills:** `.agents/skills/{browser-qa,root-cause-diagnosis,security-audit,impeccable,performance-review,ui-ux-pro-max}` presentes y expuestas; se carga especialmente **`browser-qa`** para el protocolo de QA en navegador y Playwright CLI.
- **Resultado:** sin `NEEDS_CONTEXT`.

---

## 2. Objetivo

Someter a DocLenz a **20 escenarios de error humano constante** para medir resistencia real: validaciones, mensajes ES/EN, persistencia en BD, consola del navegador (`console.error`, `pageerror`) y respuestas HTTP `5xx`. No se corrige nada en esta corrida: se entrega un informe objetivo de qué resistió y qué falló, con pasos reproducibles.

---

## 3. Entorno real (cero muletas)

- Backend y frontend arrancados con los comandos del `README.md`; BD SQLite aislada bajo `tests/.tmp/` o `temporary/chaos-qa/` (nunca `%TEMP%`), `LLM_ENABLED=false`.
- Cuentas reales del seed aislado: `admin` y `user` (credenciales sintéticas del arnés; nunca reales).
- Playwright CLI con navegador real (canal `msedge`/Chromium), `continue-on-failure` entre escenarios independientes.
- Captura global por escenario de:
  - `console.error` y `pageerror` del navegador;
  - respuestas HTTP `5xx` del backend;
  - validaciones visibles, idioma ES/EN y efecto real en BD (vía API o consulta directa a la BD aislada).

---

## 4. Los 20 escenarios (todos obligatorios)

**A. Autenticación y navegación torpe**
1. Acceso directo sin sesión a `/library`, `/search`, `/evals`, `/settings`, `/team`, `/import-review`, `/unreadable-review`, `documents/no-existe-123` → redirección limpia a `/login`, sin vista fantasma ni errores de consola.
2. Login vacío, solo usuario, solo contraseña, espacios alrededor y 3 intentos con contraseña incorrecta → errores claros, sin crash.
3. Tras iniciar sesión, borrar el token del almacenamiento y navegar/actuar → limpieza de sesión y redirección a `/login`.

**B. Subida individual caótica**
4. Arrastrar 3 archivos a la vez sobre `DropZone` → advertencia visible de que solo se cargará 1, UI utilizable después.
5. Archivos inválidos/maliciosos sintéticos: `.txt`, `.md`, texto renombrado a `.pdf` (magic bytes falsos), PDF 0 bytes, PDF truncado, imagen 0 bytes y constancia de pasarela sin serie SUNAT → rechazo con aviso claro y **0 filas en BD**.
6. Imagen borrosa/ilegible → `/unreadable-review` con imagen local original + alerta; **Volver a cargar** primero con otra ilegible y luego con boleta válida → 0 filas por ilegibles, 1 borrador por la válida.
7. En borrador: F5, comprobar oculto en Inicio/Biblioteca/Búsqueda; añadir 2 ítems vacíos, montos `abc`/negativos, RUC `123`, fecha vacía y doble clic rápido en Guardar → validaciones, sin `500`, estado final real.
8. En borrador: Eliminar → Cancelar (no borra) → Eliminar → confirmar → `/library` y 0 huérfanos.

**C. Visor confirmado y edición torpe**
9. Documento confirmado: campos en solo lectura y Descargar original con bytes válidos.
10. Editar emisor/ítem y Cancelar → sin persistencia tras F5.
11. XSS/caracteres extremos en emisor y descripción → texto literal escapado, 0 ejecución XSS, 0 errores de consola.
12. `documents/id-inexistente-999` autenticado → estado de no encontrado, sin crash.

**D. Lote caótico**
13. Ruta vacía, inexistente, archivo (no carpeta), la carpeta Windows de la unidad del sistema (`C:<sep>Windows`, donde `<sep>` es el separador de ruta) y ruta con `..` fuera de allowlist → errores claros, sin filtrar rutas del servidor.
14. Carpeta vacía → manejo limpio en `/import-review`.
15. Carpeta mixta → Ver completo/volver, Eliminar 1 borrador, Volver a cargar el ilegible con boleta válida, F5 en `/import-review` y doble clic rápido en Guardar lote → idempotencia, 0 `500`, confirmados en Biblioteca.

**E. Búsqueda, Consulta, Configuración, Equipo, RBAC y Responsive**
16. Búsqueda hostil: vacía, `***???((()))`, `OR AND NOT`, `""`, `<script>`, rango invertido, sin coincidencias → 0 `500`, estado vacío limpio.
17. Consulta vacía y bloqueo de LLM externo sin consentimiento / con `LLM_ENABLED=false`.
18. Configuración/Equipo (`admin`): cuota `100`/`-5`/`abc`, contraseña actual errónea o nueva `< 8`, 5.º usuario activo (`409 USER_LIMIT_REACHED`), degradar/eliminar al único `admin` → todo bloqueado con avisos claros.
19. `user`: `/team` por URL, pestaña Sistema en `/settings`, ejecutar Evals y borrar comprobante ajeno (comportamiento del botón Eliminar + `403` del backend).
20. Viewport `390×844` + cambios rápidos Claro/Oscuro y ES/EN desde el footer en varias pantallas → 0 errores de consola y 0 `5xx`.

---

## 5. Entregables

- `reports/implementation/IMP4/IMP4-T05-chaos-tester.md` con:
  - tabla de los 20 escenarios (`OK` / `DEFECTO` / `MEJORA UX`),
  - conteo exacto de `console.error`, `pageerror` y HTTP `5xx`,
  - detalle reproducible por hallazgo (severidad, pasos, actual vs esperado, evidencia).
- Evidencias normalizadas (P4 = 0) en `reports/implementation/IMP4/evidence/IMP4-T05-chaos-*` (logs, JSON de resultados, capturas seleccionadas).
- Script efímero (si se usa) bajo `temporary/chaos-qa/`; BD/workdir efímero eliminado al final.
- Teardown verificado: 0 listeners en 8000/5173, 0 procesos propios; `check-hygiene.py = 0 findings (P4 = 0)`.
- Sin cambios de código, sin `tests/` editados, sin `git push`.

---

## 6. Límites

Prohibido editar `backend/`, `frontend/` o `tests/` permanentes; usar mocks/`page.route`/`context.route`; datos privados reales; escribir en `%TEMP%`; sobreescribir `reports/implementation/IMP/` o `IMP2/`; borrar `temporary/` (G-11); `git push` (G-12); instalar dependencias (G-8); Docker (G-7); APIs LLM reales (G-5).

---

## 7. Criterio de cierre

Informe consolidado entregado al CTO y a Lino con el estado real de los 20 escenarios y la lista priorizada de defectos/mejoras UX para decidir qué corregir antes de `P-05b`. **No se implementa ninguna corrección en esta tarea.**
