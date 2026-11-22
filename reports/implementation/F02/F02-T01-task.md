# F02-T01 — Contrato de tarea: almacenamiento y cuota local

**Estado:** `PRE-FLIGHT PASSED; esperando Auditoría PRE de riesgo 3`  
**Fecha:** `2026-11-21`  
**Fase:** `F02 / P-02 — Harness 1 Backend, en paralelo con F04`  
**Riesgo:** `3`  
**Criterios:** `CA-01`, `CA-02`, `CA-03` de `P-02-ingestion-ocr-profiles.md`.

## Paso 0 — acceso real confirmado

- Architect releyó `AGENTS.md`, `STATE.md` (solo lectura), `.agents/roles/architect.md`, el paquete P-02, SDD aprobado, arquitectura `00`–`04`, ADR-001/ADR-002, `backend/app/ports/__init__.py` y `backend/app/adapters/db/models.py`. El primer intento con nombres abreviados `ADR-001.md`/`ADR-002.md` no encontró archivos; se corrigió buscando el catálogo y se leyeron los archivos canónicos `ADR-001-dual-storage-sqlite-and-pgvector.md` y `ADR-002-local-ocr-and-hybrid-search.md`. Sin escalamiento ni cambios a esos archivos.
- Probes independientes de subagentes: Developer, Tester y Auditor leyeron sus contratos locales `.agents/roles/{developer,tester,auditor}.md` desde la raíz del proyecto suministrada en memoria; los tres subagentes son invocables por separado.
- Cada prompt de probe incluyó la ruta exacta del proyecto en memoria y la instrucción de operar confinado allí. Esa ruta no se copia a reportes/archivos; P4 aplica a disco y se usa `<PROJECT_ROOT>` o rutas relativas.
- Los tres probes pudieron abrir los `SKILL.md` locales de `security-audit`, `root-cause-diagnosis` y `performance-review`. No se simuló su lectura.
- Evidencia de lectura revisada: `P-02` fija límites de 512 MB mínimo, alerta 85 %, reserva 2 GB, bloqueo 413, rutas anti-traversal, respaldos verificables, pruebas SQLite bajo `tests/.tmp/` y prohibición de tocar frontend, contratos F01, `STATE.md`, `docs/sdd/tasks.md` y `.git/` durante la ola paralela.
- Estado pre-task por lectura Git: rama `main`; existen cambios concurrentes del CTO en `AGENTS.md`, `STATE.md`, `docs/sdd/tasks.md` y paquetes P-02/P-04. Se dejan intactos. No hay cambios F02 visibles al iniciar T01.

## Alcance de CA-01

1. Implementar `LocalQuotaStorageAdapter` conforme a `StoragePort` congelado, con raíz configurable y destino canónico confinado; rechazar traversal, rutas absolutas externas, symlinks que escapen del directorio y destinos protegidos/no escribibles.
2. Exponer `GET /api/v1/settings/system`, `PATCH /api/v1/settings/system` y `POST /api/v1/settings/backup` mediante `settings_router`. Respetar auth/RBAC F01 y DTOs/campos de P-02; no editar `backend/app/main.py` ni OpenAPI global.
3. Preparar `backend/app/modules/ingestion/app_factory.py:create_f02_app()` para montar la aplicación F01 y añadir los routers F02 necesarios, empezando por settings. La factoría es la vía para pruebas HTTP con SQLite real sin alterar la app ni el guard de contratos F01; T02/T04 la extenderán.
4. Gestionar cuota mínima de 512 MiB, umbral de aviso 85 %, límite 100 %, reserva mínima de 2 GiB libres en el volumen destino, y métricas de almacenamiento actuales. Rechazar exceso de cuota o reserva con 413 y códigos `STORAGE_QUOTA_EXCEEDED` / `DISK_RESERVE_PROTECTED` según corresponda.
5. Configurar `storage_path` y `quota_mb` solo con usuario admin; validar escritura efectiva y que el cambio de raíz preserve acceso seguro a documentos existentes, evitando movimientos o borrados implícitos no definidos.
6. Crear respaldo consistente local de metadatos/perfiles y verificación de integridad de objetos presentes, con respuesta determinista y sin incluir secretos.
7. Crear `tests/unit/ingestion/test_hygiene_openapi_regression.py` con la regresión negativa F01 requerida: JSON Pointer OpenAPI válido permitido y ruta host sintética detectada también dentro del mismo contenido OpenAPI. No escribir rutas absolutas reales en evidencia.

## Evidencia TDD y criterios

- Capturar RED antes de implementación y preservar stdout normalizado a `<PROJECT_ROOT>`/rutas relativas; no escribir en `%TEMP%`.
- CA-02: `≥10` pruebas nuevas, `0` fallos, incluyendo `../`, rutas absolutas sintéticas, symlinks, destinos no escribibles cuando el sistema de pruebas lo permita, cuotas 512 MB/85 %/100 %, reserva 2 GiB, RBAC admin/user, y respaldo/integridad real con SQLite temporal aislado en `tests/.tmp/`.
- CA-03: Auditoría PRE antes de autorización de Developer y Auditoría POST tras verificación funcional. Dictámenes explícitos; sin `RIESGO ACEPTADO` ni ignorar hallazgos HIGH/CRITICAL.
- Tester verifica vía `create_f02_app()` con `TestClient` y SQLite real: endpoints, permisos, errores/códigos y regresión hygiene. Architect verifica que `test_contract_guard.py` de F01 sigue intacto y pasa.
- Reportes/evidencias solo en `reports/implementation/F02/**` y auditoría en `reports/audits/F02/`. No tocar `STATE.md`, `docs/sdd/tasks.md`, `frontend/**`, `backend/app/main.py`, `docs/architecture/openapi-v1.json`, `contracts-manifest.json` ni `.git/`.

## Dependencias, gates y límites

- `G-2 F02`, `G-4 SQLite` y `G-8 F02` confirmados por el paquete P-02. No se necesitan dependencias OCR para esta tarea; no instalar `fastembed` (F03).
- `G-5` APIs LLM y `G-7` Docker no autorizados; `G-6` escritura Git pausada durante paralelismo. No `git add`, commit ni push.
- El harness OpenCode modifica `frontend/` en paralelo; su contenido queda fuera de la inspección/escritura F02 salvo lectura necesaria para respetar DTOs congelados.
- T01 no se despachará a Developer hasta que Auditor entregue PRE sin bloqueantes.

## Resultado de auditoría PRE

`READY_WITH_CONCERNS`, sin bloqueantes. Developer queda autorizado a iniciar. El Auditor identificó controles de diseño corroborados (todavía no defectos reproducidos):

1. Confinar toda operación a la raíz canónica del storage; cubrir traversal, rutas absolutas/UNC, symlinks/junctions y TOCTOU en store/read/delete con claves generadas por servidor.
2. Cuota/reserva coherentes y seguras ante concurrencia; medir volumen del destino final, fallar cerrado ante errores de espacio, cubrir exactos 85 %/100 % y cuota bajo uso actual; liberar reserva y parciales al fallar escritura.
3. Backup consistente con SQLite WAL, publicado solo después de verificación, atómico, integridad SHA-256, sin `password_hash`, secretos ni rutas físicas; demostrar qué entidades incluye y no afirmar restauración no probada.
4. Autorizar settings mutantes y backup solo con `require_admin` backend; integrar vía `create_f02_app()` y preservar `main.py` y los contratos globales F01 durante F04.
5. En `tests/unit/ingestion/test_hygiene_openapi_regression.py`, persistir el caso positivo JSON Pointer y el negativo host-path sintético dentro del mismo contenido OpenAPI; usar la función pura y no escribir rutas reales.

Auditor revisará de nuevo tras el PASSED independiente de Tester. No se aceptó ningún riesgo ni se amplió un gate.

