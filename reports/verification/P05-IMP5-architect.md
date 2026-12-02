# P-05-IMP5 — Cierre del bloque de remediación integral (Architect) y guía de validación para Lino

**Bloque:** `P-05-IMP5` — Remediación integral de la auditoría `IMP4-T07` (7 ALTA + 13 MEDIA + 8 BAJA + 7 diferidos).
**Paquete:** `docs/sdd/packages/P-05-IMP5-full-audit-remediation.md` · **Tareas:** `IMP5-T01`..`IMP5-T04`.
**Harness:** OpenCode (`agentScope: "project"`) · **Fecha:** `2026-11-28` · **HEAD final:** `019f3bb` · **P4 = 0**.
**Dictamen del bloque:** **`CONFORME / PASSED`** (`CA-01`..`CA-10`).

---

## 1. Decisiones de Lino aplicadas

- **`T07-A06` Opción A:** embeddings reales en ingesta (`upload`, lote, `reextract`, `patch`) con `FastEmbed` CPU local, validación 384/finitud, fallback limpio a `NullEmbeddingAdapter` y sin pérdida de documento/archivo.
- **`D07/D09` Opción B:** **cookie `HttpOnly` única** en navegador (`credentials: include`/`withCredentials`), 0 `access_token` en `localStorage`, CSRF por `Origin`, logout con revocación. Bearer queda solo para API/CLI.

---

## 2. Estado de las tareas

| ID | Tarea | Veredicto |
|---|---|---|
| `IMP5-T01` | Backend: `A06`, `D07/D09`, `A07`, `A05`, `M04`/`M09`/`M10`/`M11`/`B08` + Auditor PRE/POST | `PASSED` (CA-01/02/03) |
| `IMP5-T02` | Contratos + Cookie en frontend + Visor + Cuota | `PASSED` (CA-04/05) |
| `IMP5-T03` | Lote, Biblioteca, Equipo, Settings, Evals/i18n, móvil, Perfiles y diferidos | `PASSED` (CA-06/07) |
| `IMP5-T04` | Gate E2E sin clics artificiales + `OBS-IMP4-02` + capturas + DoD | `PASSED` (CA-08/09/10) |

---

## 3. Criterios de aceptación

| CA | Criterio | Veredicto | Evidencia |
|---|---|---|---|
| `CA-01` | Auditor PRE/POST sin bloqueantes ni riesgo aceptado | **PASSED** | `reports/audits/IMP5/IMP5-T01-auditor.md` (§1–§9.1) |
| `CA-02` | `A06` embeddings + `D07/D09` cookie + `A07` cuota (≥10 backend) | **PASSED** | 42 pruebas únicas; FastEmbed real sin skip |
| `CA-03` | `A05` `chunk_index`, `M04`/`M09`/`M10`/`M11`, `B08`, `A05b` (≥10 backend) | **PASSED** | 25 pruebas únicas |
| `CA-04` | Contratos sin drift, guardia 4/4, 0 `operation_id` duplicado | **PASSED** | `export-contracts --check = 0`, 32 ids únicos |
| `CA-05` | Cookie única + Visor `A01/A02/A05/M01/M02/M06/B04` + cuota (≥12 frontend) | **PASSED** | 20 pruebas + 23 checks en vivo |
| `CA-06` | Lote/Biblioteca/Equipo/Settings/Evals/i18n (≥12 frontend) | **PASSED** | 29 pruebas + 26 checks en vivo |
| `CA-07` | Móvil 0 overflow, Perfiles/diferidos, suite/tsc/eslint/build 0 (≥8) | **PASSED** | 10 pruebas + 10 checks; 320/360/390 en 0 |
| `CA-08` | `OBS-IMP4-02` + Gate E2E real sin clics en «Imagen» 100 % PASSED | **PASSED** | **57/57** (56 escenarios + capturas) |
| `CA-09` | Capturas renovadas 1440×900 Claro/Oscuro | **PASSED** | 2 PNG del visor; 14 intactas |
| `CA-10` | DoD completo en 0, teardown 0, `temporary/` intacto, 0 push | **PASSED** | suites/estáticos/audits |

**Inventario `IMP4-T07` cerrado:** `A01..A07`, `M01..M13`, `B01..B08`, `D03`, `D06`, `D07/D09`, `D08`, `U03`, `U05` y `OBS-IMP4-02`. Los hallazgos nuevos del Auditor POST de T01 (`N-01`, `N-02`, `N-03`, `N-05` y lows) quedaron resueltos en el Loop 2.

---

## 4. Resultados técnicos finales

- **Backend:** **626 passed / 3 skipped / 0 failed** en orden canónico e **invertido**.
- **Frontend:** **296/296** en 38 archivos; `tsc`/`eslint`/`build` en 0.
- **Gate E2E:** **57/57 PASSED** (56 escenarios + capturas), 227 s, 0 muletas, 0 clics artificiales en «Imagen».
- **Contratos:** 0 drift, guardia SHA-256 **4/4**, 32 `operationId` únicos.
- **Estáticos:** `ruff` 0, `mypy --strict` 0 (84 archivos), `uv audit` 0/72, `pnpm audit` y `--prod` **0** (`cross-spawn@7.1.2`, advisory remediado).
- **Higiene/teardown:** `check-hygiene = 0` (P4 = 0), 0 listeners 8000/5173, 0 procesos, `temporary/` intacto, `IMP/`/`IMP2/` sin tocar (73 hashes idénticos), 0 push.
- **Evidencia E2E clave:** `A01` imagen auto-cargada sin clic (`naturalWidth 1190`); `A02` páginas 1/2 con SHA distinto; `A03` lote oculto hasta «Guardar lote»; `A04` `POST` antes de `DELETE`; `A05` cita `page=2&chunk=0`; `A06` léxica 0 / semántica 21 / híbrida 21; `A07` cuota real y `user` sin 403; `D07/D09` cookie única; `S04` login fallido con mensaje; `S55` 0 console.error de app / 0 pageerror / 0 5xx.

---

## 5. Guía de validación para Lino (§5)

**Objetivo:** validar manualmente el producto ya remediado antes de `P-05b`. Arranque desde la raíz del repositorio (sin Docker):

```powershell
# Backend
cd backend
uv run python -m app.modules.auth.bootstrap   # solo si aún no tienes usuario
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000

# Frontend (otra terminal)
cd frontend
pnpm install
pnpm dev --host 127.0.0.1 --port 5173
```

Abre `http://127.0.0.1:5173`. Usa datos sintéticos o tus propios comprobantes locales (100 % local).

### 5.1 Sesión y login
1. Inicia sesión con `admin`. Recarga (F5): la sesión debe mantenerse (cookie `HttpOnly`).
2. Cierra sesión y vuelve a entrar: debe redirigir a `/login` y limpiar la sesión.
3. Prueba una contraseña incorrecta: debe aparecer **«Usuario o contraseña incorrectos.»** sin que el formulario desaparezca.
4. Abre DevTools → Application → Local Storage: **no debe haber `access_token`**.

### 5.2 Visor (lo más importante)
5. Sube un PDF/imagen y abre el documento. **Sin pulsar «Imagen»**, la vista previa debe cargarse sola y mostrar la imagen (no «No se encontró el documento»).
6. Con un PDF de 2+ páginas, pulsa «Página 2»: la imagen debe cambiar (no repetir la página 1).
7. Pestaña «Imagen»: solo imagen + selector de página. Pestaña «Texto OCR»: texto/fragmentos + selector; no debe haber controles duplicados.
8. En «Texto OCR», desde una búsqueda, haz clic en una cita: debe abrir la página y el fragmento citados, con resaltado.
9. Edita el emisor y pulsa **Cancelar**: el modo lectura y F5 deben mostrar el valor guardado, no el descartado.
10. Navega de un documento a otro: no debe quedar la imagen, pestaña ni fragmento del anterior.

### 5.3 Lote y Biblioteca
11. «Importar carpeta» con 2–3 archivos: en `/import-review`, **sin pulsar «Guardar lote»**, ve a Inicio y Biblioteca: los documentos del lote **no** deben aparecer. Vuelve y pulsa «Guardar lote»: ahora sí.
12. En una fila correcta, pulsa «Volver a cargar» y elige otro archivo: debe reemplazarla (no borrar el documento sin subir nada).
13. Comprueba «Omitidos» y «Fallidos» por separado, el progreso y las miniaturas.
14. En Biblioteca, filtra Boletas/Facturas y cambia de página: el filtro debe aplicarse en servidor y resetear a página 1.

### 5.4 Cuota, Equipo y Settings
15. Como `user`, entra a Biblioteca: no debe haber errores 403 ni cuota falsa; debe mostrar la cuota real. Sube un archivo y verifica que la cuota sube.
16. En Equipo, con cuentas inactivas, el contador debe ser de **activas** y permitir alta si hay <4; contraseña <12 con mensaje específico.
17. En Settings → Sistema, crea un respaldo: debe mostrar `backup_id` e integridad, **sin `undefined`**. El estado LLM debe estar traducido.

### 5.5 Móvil, Evals y errores
18. Viewport 320–390 px: Inicio, Visor, Biblioteca, Equipo, Settings, Evals y Login sin scroll horizontal; el menú de usuario sigue accesible.
19. Evals: ejecuta una corrida; error de métricas debe distinguirse de «sin métricas» y haber feedback.
20. Prueba errores: `.txt`, PDF corrupto, imagen borrosa, ruta de importación inválida, consulta vacía. Mensajes claros por causa, sin 500 ni pérdida de datos.

### 5.6 Criterio de aceptación
- Si los 20 puntos se comportan como se describe, `P-05-IMP5` queda validado y se puede abrir `P-05b`.
- Si algo falla, anota pantalla y pasos; el CTO decidirá si es pulido menor o reapertura.

---

## 6. Pendientes para `P-05b` (no bloqueantes)

- Limpiar `tests/.tmp/` (790 directorios históricos) y las 14 capturas viejas `01-..07-*.png` sin uso.
- Backfill de embeddings de documentos anteriores (la BD local está vacía; no afecta a la validación).
- Medición/benchmark de latencia de ingesta y coste de cuota (hoy funcional, sin benchmark nuevo).
- `LICENSE` MIT, badge CI, erratas mínimas de `README.md` y `playwright` a `dev`.
- Re-auditar `pnpm audit`/`uv audit` y regenerar capturas si cambia el layout.

---

## 7. Firma

- Architect: `architect` (OpenCode Harness, `agentScope: "project"`)
- Fecha: `2026-11-28`
- Datos: 100 % sintéticos · Sin Docker · Sin LLM reales · Sin dependencias nuevas (solo parche de `cross-spawn` existente) · Sin `%TEMP%` · `temporary/` intacto
