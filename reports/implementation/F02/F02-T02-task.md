# F02-T02 — Preparación de tarea: ingesta multimodal y borrado seguro

**Estado:** PRE en revisión independiente; no autorizar Developer hasta cerrar auditoría PRE.  
**Fecha:** 2026-11-21  
**Fase/tarea:** F02 / F02-T02  
**Riesgo:** 3  
**Dependencia:** F02-T01 PASSED.

## Acceso y ámbito

Subagentes deben operar confinados a `<PROJECT_ROOT>` (`projects/portfolio/doclenz` relativo al workspace root) y normalizar toda ruta guardada a `<PROJECT_ROOT>` o ruta relativa (P4=0). La verificación previa F02 confirmó acceso operativo a contratos Developer, Tester y Auditor, y a security-audit, root-cause-diagnosis y performance-review. F02-T02 escribe solo en `backend/app/adapters/storage/**`, `backend/app/modules/ingestion/**`, `tests/unit/ingestion/**`, `tests/integration/ingestion/**` y reportes F02; no edita contratos globales congelados, `main.py`, frontend, `STATE.md`, tareas SDD ni Git.

## Requisitos exactos

1. Implementar `POST /api/v1/documents` con streaming multipart, límite real de 50 MB, sin lectura ilimitada a memoria. Rechazar exceso con `413 FILE_TOO_LARGE` antes de almacenar completo.
2. Detectar tipo por magic bytes para PDF, PNG, JPEG, WebP, BMP, TIFF, GIF (primer frame), TXT y Markdown; devolver `415 UNSUPPORTED_MEDIA_TYPE` para extensiones o contenidos no soportados/falsificados. `.heic/.heif` solo si el wheel Windows compatible ya está autorizado e instalado sin compilación/advisories; no ampliar dependencias sin necesidad.
3. Aplicar protecciones configuradas contra PDF/image bombs: límites explícitos y testeables de páginas, píxeles, dimensiones y recursos; rechazar de forma determinista y limpiar staging/contadores ante cualquier error. La ruta exitosa deja original seguro descargable.
4. Mantener respuestas/códigos del paquete P-02: `413 STORAGE_QUOTA_EXCEEDED`, `413 DISK_RESERVE_PROTECTED`, `422` por campos inválidos y `201 DocumentDetail` al aceptar. Reusar el storage/cuota T01 sin bypass ni duplicación de límites.
5. `GET /api/v1/documents/{id}/download` autoriza usuarios autenticados y transmite el original desde clave interna segura, con `Content-Disposition: attachment` saneado y sin exponer ruta física.
6. `DELETE /api/v1/documents/{id}` permite admin borrar cualquiera; user solo el documento propio (`403` en ajeno). El borrado elimina realmente el objeto y libera cuota; metadatos y staging deben quedar coherentes incluso ante errores parciales.
7. Integrar routers solo mediante `create_f02_app()` manteniendo `main.py`, OpenAPI/manifest F01 y frontend inalterados.

## Criterios para Tester y Auditor

- **CA-04:** ≥12 pruebas nuevas, 0 fallos: streaming y límites (incluidos 50 MB y >50 MB), firmas reales y falsificadas, entradas malformadas/bombs, descarga segura, borrado físico, RBAC admin/user, errores de cuota/reserva y limpieza de staging.
- **CA-05:** Auditor PRE y POST riesgo 3; revisión de manejo de archivos hostiles, autorización, path traversal, cabeceras y `uv audit`; no descartar vulnerabilidades HIGH/CRITICAL como informativas.
- **CA-06:** Tester ejecuta suite previa F00/F01 + F02 y `test_contract_guard.py` sin regresión; pruebas HTTP via `create_f02_app()` con SQLite aislada en `tests/.tmp/`, y teardown de los artefactos de esta tarea.

## Estado operativo relevante

F02-T01 está PASSED con Auditor `READY_WITH_CONCERNS` no bloqueante y se limpiaron sus temporales propios; solo quedan tres directorios históricos F01 en `tests/.tmp/`. Una comprobación posterior de higiene detectó temporalmente un hallazgo en `frontend/src/features/settings/components/PersonalTab.tsx`, propiedad del harness F04 concurrente; no se modifica desde F02. La higiene final de Tester para T01 había sido 0; Architect revalidará el árbol al cierre de T02.

G-2 F02, G-4 SQLite y G-8 F02 autorizados por el paquete. G-5 APIs LLM, G-6 escritura Git durante paralelismo, G-7 Docker y fastembed siguen no autorizados. Sin `%TEMP%`.

