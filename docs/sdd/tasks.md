# DocLenz — Roadmap operativo de tareas

**Estado:** `APROBADO POR LINO (G-1 — 2026-11-21) · F00..F04, P-05a, P-05-IMP y P-05-IMP2 (IMP2-T01..T03) COMPLETADAS CONFORME · PAUSA EN VALIDACIÓN DE LINO CON COMPROBANTES REALES · P-05b PENDIENTE`  
**Actualizado:** 2026-11-24  
**Regla:** este es el único roadmap operativo del proyecto. Las tareas se despachan por fase mediante paquetes `docs/sdd/packages/P-xx.md` previa autorización de Lino (`G-2`). Estrategia de paralelización: máximo **2 harnesses simultáneos** (`F02 Backend || F04 Frontend`, y luego `F03 Backend` tras cerrar `F02` para cero colisión de lockfiles o código).

---

## Fase 0 (`F00` / `P-00`) — Entorno, Git, herramientas base e higiene

**Riesgo:** 2 · **Gates requeridos:** `G-1`, `G-2`, `G-3`, `G-4` (SQLite local), `G-6` (`doclenz`), `G-6b` (abierto), `G-8` (dependencias). **Docker (`G-7`): NO autorizado.**

| ID | Tarea | Responsable | Riesgo | Estado |
|---|---|---|:---:|---|
| `F00-T01` | Inicializar repositorio Git local (`doclenz`), `.gitignore` estricto (`.env*` real, `.local/`, `.venv/`, `node_modules/`, `data/`, `temporary/`) y `.env.example` documentado | Developer | 2 | `PASSED (CA-01/CA-02, 2026-11-21)` |
| `F00-T02` | Configurar entorno Python 3.12 aislado con `uv` (`backend/pyproject.toml`) y frontend Vite + React + TypeScript + Tailwind (`frontend/package.json` con `pnpm`), verificando `typecheck` (`mypy`/`pyright` + `tsc`) y `lint` (`ruff` + `eslint`) en 0 | Developer | 2 | `PASSED (CA-03/CA-04, 2026-11-21)` |
| `F00-T03` | Implementar script estándar `tools/scripts/check-hygiene.py` (`check:hygiene`: P4 = 0 con `\` y `/`, `/@fs/`, secretos, archivos prohibidos en Git) + esqueleto de CI GitHub Actions (SQLite + servicio `pgvector/pgvector:pg16`) | Developer + Auditor | 2 | `PASSED (CA-05/06 Tester, CA-07 Auditor READY; 2026-11-21)` |
| `F00-T04` | Registrar línea base reproducible de entorno/hardware local y validar que el arranque base de backend (`/api/v1/health`) y frontend responden limpiamente con teardown en 0 | Developer + Tester | 1 | `PASSED (CA-08/09, 2026-11-21)` |

---

## Fase 1 (`F01` / `P-01`) — Fundamentos críticos, persistencia dual, auth/RBAC y contratos congelados

**Riesgo:** 3 (Auditor obligatorio antes y después) · **Precondición:** `F00` en `PASSED`.

| ID | Tarea | Responsable | Riesgo | Estado |
|---|---|---|:---:|---|
| `F01-T01` | Commit local inicial F00 + dominio puro TDD: perfiles extensibles, validaciones aisladas, cuota (512 MB/85 %/2 GB/50 MB) y RBAC (máx. 4; user borra solo propios) | Developer | 2 | `PASSED (CA-01/02, 2026-11-21)` |
| `F01-T02` | Capa de persistencia dual (`ADR-001`): modelos SQLAlchemy 2.0, migraciones Alembic, adaptador `SQLite + FTS5 + vector local` operativo por defecto y adaptador `PostgreSQL + pgvector` + `seed` reproducible | Developer | 3 | `PASSED (CA-03/04, 2026-11-21; Auditor READY_WITH_CONCERNS, runtime PostgreSQL pendiente de CI)` |
| `F01-T03` | Autenticación local, sesiones seguras, gestión de cuentas (`1 admin + máx. 3 users`) y middlewares RBAC con pruebas negativas de autorización | Developer + Auditor | 3 | `PASSED (CA-05/06, 2026-11-21; Auditor READY_WITH_CONCERNS: rate limit recomendado antes de acceso no-loopback)` |
| `F01-T04` | Congelar contratos REST v1 (`/api/v1/...`), puertos Python (`OcrPort`, `EmbeddingPort`, `HybridSearchPort`, `StoragePort`, `LlmProviderPort`), generación de tipos TypeScript para frontend y prueba de guardia de hash de contrato | Developer + Auditor | 3 | `PASSED (CA-07/08/09, 2026-11-21; Tester PASSED; Auditor POST READY_WITH_CONCERNS sin bloqueantes)` |

---

## Fases intermedias desacopladas (hasta 2 harnesses en paralelo tras `F01` en `PASSED`)

> **Orden sin colisión de lockfiles ni duplicación:** `Harness 1` ejecuta `F02` (`backend/`) en paralelo con `Harness 2` ejecutando `F04` (`frontend/`). Al cerrar `F02`, `Harness 1` ejecuta `F03` (`backend/`) mientras `Harness 2` concluye `F04` (si aún sigue en curso).

### Fase 2 (`F02` / `P-02`) — Ingesta multimodal (50 MB), OCR local, perfiles y almacenamiento (Harness 1 — Backend)

**Riesgo:** 3 (Auditor obligatorio) · **Ámbito exclusivo:** `backend/app/modules/{ingestion,profiles}/`, `backend/app/adapters/{ocr,storage}/`, `tests/{unit,integration}/ingestion/`.

| ID | Tarea | Responsable | Riesgo | Estado |
|---|---|---|:---:|---|
| `F02-T01` | Almacenamiento local confinado: configuración de ruta, protección anti-path-traversal, cálculo de espacio libre real, alerta 85 %, bloqueo 100 % y respaldo/verificación de integridad | Developer + Auditor | 3 | `PASSED (CA-01..03, 2026-11-22; Auditor PRE/POST)` |
| `F02-T02` | Ingesta multimodal hasta 50 MB: validación por *magic bytes*, soporte `.pdf`, `.txt`, `.md` y gama amplia de imágenes, límites contra PDF/image bombs y descarga segura del original | Developer + Auditor | 3 | `PASSED (CA-04..06, 2026-11-22; Auditor PRE/POST)` |
| `F02-T03` | Motor OCR local real (`RapidOCR` ONNX CPU + `PyMuPDF` para PDFs digitales): extracción por página, segmentación en fragmentos con coordenadas/offsets y trazabilidad | Developer | 2 | `PASSED (CA-07/08, 2026-11-22; PP-OCRv6_rec_small ES/EN offline; Auditor READY_WITH_CONCERNS)` |
| `F02-T04` | CRUD de perfiles documentales (5 iniciales + creación ilimitada), motor de extracción/validación condicional por perfil y edición/corrección completa de campos con auditoría de cambios | Developer | 2 | `PASSED (CA-09/10, 2026-11-22; 215/215 backend + 3 skips)` |

### Fase 3 (`F03` / `P-03`) — Búsqueda híbrida, citas verificables, *Evals* y adaptadores LLM opcionales (Harness 1 — Backend tras `F02`)

**Riesgo:** 2 (Auditor en privacidad LLM y grounding) · **Ámbito exclusivo:** `backend/app/modules/{search,evals}/`, `backend/app/adapters/{embeddings,llm}/`, `tests/{unit,integration,evals}/`.

| ID | Tarea | Responsable | Riesgo | Estado |
|---|---|---|:---:|---|
| `F03-T01` | Indexación y búsqueda híbrida RRF 100 % local: léxica exacta/BM25 + embeddings locales CPU (`fastembed` con fallback solo-léxico), filtros por perfil/fecha/rango y paginación exhaustiva de resultados | Developer | 2 | `PASSED (CA-01/02/03, 2026-11-22; 19+17 pruebas; commit fa1d6e1)` |
| `F03-T02` | Motor de citas verificables y consulta extractiva determinista local: trazabilidad exacta `[documento, página, fragmento]` y verificación de grounding | Developer | 2 | `PASSED (CA-04/05, 2026-11-22; 17+7 pruebas; commit e201ad7)` |
| `F03-T03` | Suite y API del panel de *Evals*: corpus sintético multipropósito y métricas reproducibles de OCR (CER/WER), extracción, recuperación (`Recall@K`, `MRR`) y exactitud de citas | Developer | 2 | `PASSED (CA-06/07, 2026-11-22; 21+10 pruebas; commit 4bb0052)` |
| `F03-T04` | Adaptadores opcionales `LlmProviderPort` (Gemini, OpenAI, DeepSeek + `disabled`), política estricta de envío solo-fragmentos, consentimiento explícito y pruebas de contrato sin llamadas pagas (`G-5`) | Developer + Auditor | 2 | `PASSED (CA-08/09/10, 2026-11-22; 26 ≥ 12; Auditor READY_WITH_CONCERNS sin bloqueantes; DoD 332/3 skipped/0)` |

### Fase 4 (`F04` / `P-04`) — Frontend React/TS, dirección visual sobria, ES/EN y Claro/Oscuro (Harness 2 — Frontend, en paralelo con `F02`/`F03`)

**Riesgo:** 2 · **Ámbito exclusivo:** `frontend/`, `tests/frontend/`.

| ID | Tarea | Responsable | Riesgo | Estado |
|---|---|---|:---:|---|
| `F04-T01` | Descubrimiento visual y aprobación de dirección con Lino (2–3 propuestas renderizadas sobrias sin gradientes, tokens Claro/Oscuro, sistema i18n `ES`/`EN` y shell de navegación) | Designer | 2 | `PASSED (CA-01..03, 2026-11-21; Dirección A Mesa de trabajo Navy aprobada)` |
| `F04-T02` | Vistas de autenticación, gestión de equipo (máx. 4) y biblioteca/subida de documentos (hasta 50 MB, barra de cuota, visor con páginas/citas y edición completa de campos) | Designer + Developer | 2 | `PASSED (CA-04/05, 2026-11-21)` |
| `F04-T03` | Vistas de perfiles documentales/reglas (solo edición `admin`), búsqueda híbrida exhaustiva con resaltado de citas y consulta local/LLM opcional con consentimiento y toggle inmediato | Designer | 2 | `PASSED (CA-06/07, 2026-11-21; 1 loop resuelto)` |
| `F04-T04` | Panel visual de *Evals*, menú de configuración (personal vs. sistema/almacenamiento/LLM), QA de accesibilidad/teclado/contraste y pruebas de componentes en `tests/frontend/` | Designer + Auditor | 2 | `PASSED (CA-08..10, 2026-11-22; 69/69 frontend, Auditor READY_WITH_CONCERNS, higiene 0)` |

---

## Fase Final (`F05` / `P-05`) — Integración global, Gate E2E Human-Like, auditoría y entrega

**Riesgo:** 3 (Auditor obligatorio) · **Precondición:** `F02`, `F03` y `F04` en `PASSED`.

| ID | Tarea | Responsable | Riesgo | Estado |
|---|---|---|:---:|---|
| `F05-T00` | **Ingesta por lote desde carpeta local (`RF-02b`, solicitado por Lino `2026-11-22`):** endpoint `POST /api/v1/documents/import-folder` (validación segura de ruta/symlinks/cuota/50 MB/magic bytes, OCR + indexación híbrida + resumen `imported`/`skipped`/`failed`) + vista/modal «Importar carpeta» en Biblioteca (`frontend/`) + Auditoría de seguridad de rutas | Developer + Designer + Auditor | 3 | `PASSED (CA-01..04, 2026-11-22; 32 backend + 10 frontend; Auditor PRE/POST 10/10; commits 36ef6b5)` |
| `F05-T01` | Integración completa `backend/` + `frontend/` (montaje unificado en `main.py`, regeneración única de `openapi-v1.json` + `schema.ts` + guardia SHA-256), pruebas de integración dual (`SQLite` local + verificación de compatibilidad `PostgreSQL + pgvector` en CI) | Developer + Tester | 3 | `PASSED (CA-05/06/07, 2026-11-22; 367 backend + 92 frontend; guardia 4/4; INFO-01 en vivo 9/9; commit 9e4d3bf)` |
| `F05-T02` | Gate E2E Human-Like (cero muletas, barrido `continue-on-failure` con Playwright CLI): arranque literal según `README.md`, seed real, archivos realistas, RBAC (`user` borra solo propios), cuotas, ES/EN y Claro/Oscuro + capturas reales `docs/images/` | Tester | 3 | `PASSED (CA-08/09/10, 2026-11-22; 43/43 escenarios reales sin muletas; 14/14 capturas; commit cd1a780)` |
| `F05-T03` | Benchmark medido de rendimiento/recursos y documentación final de matriz mínima/recomendada de hardware | Tester / Developer | 2 | `PASSED (CA-11/12, 2026-11-22; 11 mediciones/59 repeticiones; DoD en 0; cierre en F05a-architect.md)` |
| `F05-T04` | Pausa de pruebas exploratorias de Lino (Ronda 1 completada `2026-11-23`: detectó `F05-T04-B01` y motivó bloque de mejora `P-05-IMP`) | Lino + equipo | 2 | `COMPLETADA RONDA 1 → P-05-IMP` |
| `IMP-T01` | **Backend (`P-05-IMP`):** fix `F05-T04-B01` (`bootstrap`/`alembic` desde `backend/`), migración `receipts` + `receipt_items` (SQLite + PG), restricción PDF/imágenes (rechazar `.txt`/`.md`), clasificador/extractor Boleta/Factura SUNAT Perú, rechazo diferenciado `NOT_A_RECEIPT` / `UNREADABLE_RECEIPT`, lote `RF-02b`, búsqueda, `PATCH /api/v1/documents/{id}/receipt`, `GET /api/v1/receipts/summary` y Evals de comprobantes | Developer + Auditor | 3 | `PASSED (CA-01..04, 2026-11-23; 13/45/20; Auditor PRE/POST 9/9; commit fdfbe40)` |
| `IMP-T02` | **Contratos + Frontend Auth/Shell (`P-05-IMP`):** regenerar OpenAPI/TS + guardia SHA-256; fix `AuthProvider` (`401`), `/login` dedicada sin sidebar, header `[👤 Login]` / `[👤 Nombre]` + menú/logout, `Footer` global con `Español / English`, retirar `/profiles`, Inicio con resumen real de comprobantes | Developer + Designer | 2 | `PASSED (CA-05 20/20, CA-06 20 ≥ 14; 9 corridas sin fallos; commit a13cff9)` |
| `IMP-T03` | **Frontend Comprobantes (`P-05-IMP`):** Biblioteca de boletas/facturas + subida sin perfil manual + modal Importar carpeta con mensajes claros (`NOT_A_RECEIPT`/`UNREADABLE_RECEIPT`), Visor con ficha estructurada + tabla editable de ítems, Búsqueda/Consulta/Evals adaptados, WCAG AA Claro/Oscuro y ES/EN | Designer + Developer | 2 | `PASSED (CA-07 22 ≥ 14, CA-08 5; suite 142/142; commit eabaf9f)` |
| `IMP-T04` | **E2E Human-Like intenso + Capturas + README (`P-05-IMP`):** batería E2E real cubriendo Login/header/footer/boletas/facturas/rechazos/ítems/lote/RBAC, nuevas capturas Claro/Oscuro (`docs/images/`), actualizar `README.md` (voz natural de Lino) y benchmark + pausa exploratoria Ronda 2 de Lino | Tester + Developer | 3 | `PASSED (CA-09..14, 2026-11-23; 31 ≥ 25 escenarios, 16/16 capturas, DoD 0; cierre en P05-IMP-architect.md)` |
| `IMP2-T01` | **Backend (`P-05-IMP2`):** reconstrucción visual `(y, x)` en `LocalOcrAdapter` (RapidOCR `bbox` + PyMuPDF), fix RUC SUNAT `(5,4,3,2,7,6,5,4,3,2)`, series alfanuméricas `1..8` dígitos, extractor multi-formato Boleta/Factura (térmico POS, OSE, retail, A4 SOL con 2 RUCs), rechazo de constancias de pasarela (`NOT_A_RECEIPT`), `POST /api/v1/documents/{id}/reextract` y corpus sintético/*Evals* | Developer | 2 | `PASSED (CA-01..03, 2026-11-24; 16/85/11; suite 522/3 en ambos órdenes; commit 6069af7)` |
| `IMP2-T02` | **Contratos + Visor limpio (`P-05-IMP2`):** regenerar OpenAPI/TS + guardia SHA-256; retirar tarjeta vacía legacy «Campos extraídos» en comprobantes, colocar «Datos del comprobante» en columna derecha + botón «Re-extraer datos» | Designer + Developer | 2 | `PASSED (CA-04 guardia 4/4, CA-05 16 ≥ 8; suite 158/158; commit 979f6d1)` |
| `IMP2-T03` | **Gate E2E + Capturas Visor + DoD (`P-05-IMP2`):** escenarios E2E reales para los 4 layouts SUNAT sintéticos + rechazo de pasarela + «Re-extraer datos», renovar capturas `imp-05-viewer-receipt-items-{light,dark}.png`, DoD en 0 y pausa para validación de Lino | Tester + Developer | 2 | `PASSED (CA-06..09, 2026-11-24; 37 ≥ 36 escenarios, 2/2 capturas, DoD 0; cierre en P05-IMP2-architect.md)` |
| `IMP3-T01` | **Backend (`P-05-IMP3`):** fix `IGV(18.00)` en `_amount_from_line()` (`receipts.py`) + `OBS-01` (`TOTAL DESCUENTOS`) + `imported_items` con `validation_warnings` en `FolderImportResponse` | Developer | 2 | `PASSED (CA-01/CA-02, 2026-11-25)` |
| `IMP3-T02` | **Contratos + Frontend (`P-05-IMP3`):** regenerar OpenAPI/TS + guardia SHA-256; notificaciones de tope en `DropZone` e `ImportFolderDialog`; página `/import-review` con estado por archivo (`Editar` en OK, `Aceptar`/`Editar` en alertas, motivo en ilegibles/fallidos) | Designer + Developer | 2 | `PASSED (CA-03/CA-04/CA-05, 2026-11-25)` |
| `IMP3-T03` | **Gate E2E + DoD (`P-05-IMP3`):** escenarios E2E reales para `IGV(18.00)`, advertencia multi-archivo, límites de lote y `/import-review`, DoD en 0 y pausa para validación de Lino | Tester + Developer | 2 | `PASSED (CA-06, 39/39 escenarios E2E, 2026-11-25)` |
| `IMP4-T01` | **Backend (`P-05-IMP4`):** migración dual `documents.review_status` (`draft`/`confirmed`), aislamiento de borradores, `POST /api/v1/documents/confirm-batch`, `GET /api/v1/documents/{id}/preview` (imagen/PDF y miniatura) + Auditor PRE/POST | Developer + Auditor | 3 | `PASSED (CA-01/CA-02/CA-03, 2026-11-26)` |
| `IMP4-T02` | **Contratos + Frontend Subida/Visor (`P-05-IMP4`):** regenerar OpenAPI/TS + guardia 4/4; barra de progreso y botón limpio en `DropZone`; flujo `draft` (sin *Descargar original*, *Añadir ítem* remarcado, *Eliminar*/*Guardar*), vista de ilegible con imagen local + *Volver a cargar*, y Visor confirmado en solo lectura con imagen/PDF real + pestaña `Imagen | Texto OCR` + *Editar*/*Eliminar* (redirige a `/library`) | Designer + Developer | 2 | `PASSED (CA-04/CA-05/CA-06, 2026-11-26)` |
| `IMP4-T03` | **Frontend Lote (`P-05-IMP4`):** retirar selector Perfil en `ImportFolderDialog` + barra de progreso; `/import-review` ordenado con resumen, miniaturas, *Ver completo*, *Volver a cargar*, *Eliminar* y *Guardar lote* | Designer + Developer | 2 | `PASSED (CA-07, 2026-11-26)` |
| `IMP4-T04` | **Gate E2E + Capturas + DoD (`P-05-IMP4`):** escenarios E2E reales del flujo UX completo (borrador/confirmado, ilegible, visor visual, lote con miniaturas), renovación de capturas afectadas, DoD en 0 y pausa para Lino | Tester + Developer | 2 | `PASSED (CA-08/CA-09, 2026-11-27; E2E 44/44 sobre HEAD 6e9b034; 42 escenarios + S30 + capturas, 0 failed; fixes solo en tests/e2e/battery.py: page.fill en S19/S36 y lectura modo lectura/edición + selector S24; DoD 18/18 en 0; higiene 0, teardown 0, 0 push; detenido para validación de Lino antes de P-05b)` |
| `IMP4-T05` | **Auditoría QA adversaria (`P-05-IMP4`, post-cierre):** 20 escenarios de «humano que falla constantemente» con Playwright CLI real, consola/pageerror/5xx y verificación en BD; informe priorizado de defectos y mejoras UX | Tester + Architect | 2 | `COMPLETADA (2026-11-27; 20/20 escenarios: 10 OK, 7 DEFECTO, 3 MEJORA UX; 0 HTTP 5xx; 2 ALTA → Opción A autorizada; `reports/verification/P05-IMP4-chaos-architect.md`)` |
| `IMP4-T05-fix` | **Correcciones priorizadas de la auditoría (`P-05-IMP4`):** D01 recarga real de lote, D02 reconciliación tras F5, D05 RBAC de Eliminar + 403 controlado, D10 imagen en primera vista de ilegible, D04 `/team` solo lectura, U01 validación por campo de montos y U04 mínimo de contraseña 12 | Developer + Designer + Tester | 2 | `PASSED (2026-11-28; 7/7 FIX PASSED, 14 OK y 0 regresiones; E2E 44/44 sobre HEAD 41a542e; frontend 238/238, backend 556+556; DoD en 0; diferidos D03/D06/D07/D08/U03/U05 a P-05b)` |
| `IMP4-T06` | **Consistencia Inicio ↔ Biblioteca + borrado tolerante (`P-05-IMP4`):** `list_documents` exige `Receipt` (0/0 con Inicio), `DELETE` devuelve `204` si el archivo físico falta (cascada sin huérfanos) y saneamiento respaldado de `data/doclenz.db` | Developer + Tester | 2 | `PASSED (2026-11-28; CA-01..CA-04, 2 pruebas TDD nuevas, backend 558+558, frontend 238/238, E2E 44/44 sobre HEAD a0d756e, higiene 0 y teardown 0; 0 push)` |
| `IMP4-T07` | **Auditoría integral de solo lectura (`P-05-IMP4`, pre-`P-05b`):** `Tester` en vivo con Playwright CLI (58 escenarios, escritorio/móvil, Claro/Oscuro, ES/EN) + `Auditor` estático de frontend/backend; confirmación de H-BASE-01/02/03 e inventario priorizado | Tester + Auditor + Architect | 3 | `COMPLETADA — NO CONFORME (2026-11-28; 0 CRÍTICA/7 ALTA/13 MEDIA/8 BAJA + 7 diferidos; 0 HTTP 5xx y 0 pageerror; requiere bloque correctivo antes de P-05b)` |
| `IMP5-T01` | **Backend (`P-05-IMP5`):** embeddings reales en ingesta (`A06` Opción A), Cookie `HttpOnly` única (`D07/D09` Opción B), endpoint de cuota para `admin`/`user` (`A07`), `chunk_index` en citas (`A05`), consistencia (`M04`/`M09`/`M10`/`M11`/`B08`) + Auditor PRE/POST | Developer + Auditor | 3 | `PASSED (2026-11-28; CA-01/CA-02/CA-03, Auditor PRE/POST + Loop 2 sin bloqueantes, 42+25 pruebas backend, 626+626 suite, contratos 0 drift y guardia 4/4, higiene 0; HEAD 64d8645)` |
| `IMP5-T02` | **Contratos + Auth Cookie + Visor + Cuota (`P-05-IMP5`):** regenerar OpenAPI/TS + guardia 4/4 (0 warnings); auth Cookie `HttpOnly` única sin `localStorage`; auto-carga de imagen (`A01`), `?page=` multipágina (`A02`/`B04`), separación `Imagen \| Texto OCR` (`M01`), salto de cita `?page&chunk` (`A05`), Cancelar reseteando (`M02`), reset entre documentos (`M06`) y cuota real sin `403` (`A07`) | Designer + Developer | 2 | `PASSED (2026-11-28; CA-04/CA-05, 258/258 frontend, 20 pruebas nuevas + 23 checks en vivo, contratos 0 drift/guardia 4/4, higiene 0; HEAD 550bc3c)` |
| `IMP5-T03` | **Frontend Lote, Biblioteca, Equipo, Settings, Móvil y Diferidos (`P-05-IMP5`):** lote `as_draft=true` (`A03`), *Volver a cargar* reemplazando fila (`A04`), rollback/errores (`M08`), Omitidos/progreso/miniaturas (`B01`/`B02`/`B06`), filtro Biblioteca en servidor (`M07`), Equipo (`M04`/`B03`), Settings (`M03`/`B05`), Evals/i18n (`M12`/`M13`), 0 overflow móvil (`M05`), limpieza Perfiles (`B07`/`B08`) y diferidos (`D03`/`D06`/`D08`/`U03`/`U05`) | Designer + Developer | 2 | `PASSED (2026-11-28; CA-06/CA-07, 294/294 frontend, 39 pruebas T03, 36 checks en vivo, móvil 320/360/390 en 0, contratos 0 drift/guardia 4/4, higiene 0; HEAD 2a5ba02)` |
| `IMP5-T04` | **Gate E2E real sin clics artificiales + `OBS-IMP4-02` + Capturas + DoD (`P-05-IMP5`):** parametrizar evidencias en `run_battery.py`, verificar todos los fixes críticos en E2E real (100 % PASSED), renovar capturas afectadas, DoD en 0 y pausa para validación de Lino antes de `P-05b` | Developer + Tester | 2 | `PASSED (2026-11-28; CA-08/CA-09/CA-10, Gate 57/57, 56 escenarios + capturas, S04 y advisory cross-spawn remediados, backend 626+626, frontend 296/296, contratos 0 drift/guardia 4/4, audits 0, higiene 0, IMP/IMP2 intactos; HEAD 019f3bb)` |
| `IMP6-T01` | **Backend (`P-05-IMP6`):** `import-batch` multipart con cookie/CSRF y `as_draft`, búsqueda estructurada (`SearchResult.receipt`, snippet limpio), `amount_min/max`, exportación `.xlsx` con `openpyxl` + Formula Injection y contratos | Developer | 3 | `PASSED (2026-12-01; 35 pruebas nuevas, 661+661 backend, openpyxl/uv audit 0, contratos 4/4; HEAD ea1ffa2)` |
| `IMP6-T02` | **Frontend (`P-05-IMP6`):** visor «Volver a Biblioteca», selector nativo de carpeta con conteos/límites/recursivo, tarjetas de búsqueda estructuradas, filtros ordenados con montos y exportación Excel en Biblioteca/Búsqueda | Designer + Developer | 2 | `PASSED (2026-12-01; 27 pruebas UI + 14 API, 337/337 frontend, typecheck/lint/build 0, higiene 0; HEAD bc2d5e6)` |
| `IMP6-T03` | **Auditoría + Gate E2E + cierre (`P-05-IMP6`):** Auditor de import-batch, Formula Injection, contratos y a11y; Tester con Playwright real CA-01..CA-05 + regresión 57/57; DoD y parada para Lino | Auditor + Tester | 2 | `PASSED (2026-12-02; CA-01..CA-05 en vivo, Auditor READY_WITH_CONCERNS sin CRITICAL/HIGH, E2E 57/57, backend 667+667, frontend 337/337, audits 0, higiene 0; HEAD 9bf4c6a)` |
| `F05-T05` | Auditoría final de seguridad, dependencias (`CRITICAL`/`HIGH`), higiene `check:hygiene = 0`, P4 = 0, historial Git y `G-6b` (`P-05b`) | Auditor | 3 | `PENDIENTE` |
| `F05-T06` | Borrado físico verificado de `temporary/` (`G-11`), reejecución de build + `tests/`, `README.md` final + `LICENSE` MIT + badge CI y publicación en GitHub `doclenz` (`G-12`) (`P-05b`) | Architect + Tester | 3 | `PENDIENTE` |
