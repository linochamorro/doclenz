# IMP5-T01 — Cierre del Architect — Backend de remediación

- **Bloque:** `P-05-IMP5` · **Tarea:** `IMP5-T01` · **Riesgo:** 3
- **Rol:** Architect (coordinación, revisión directa y cierre; sin implementar producto ni sustituir al Tester)
- **HEAD:** `64d8645` (commits `d980426` + `64d8645`) · **Base:** `4f29683` · **Fecha:** `2026-11-28` · **P4 = 0**
- **Dictamen:** **`PASSED`** (`CA-01`, `CA-02`, `CA-03`)

---

## 1. Resultado

| CA | Criterio | Veredicto |
|---|---|---|
| `CA-01` | Auditor PRE/POST completos, sin bloqueantes ni `RIESGO ACEPTADO` sin `G-10` | **PASSED** (`IMP5-T01-auditor.md` §1–§9.1) |
| `CA-02` | `A06` embeddings reales en ingesta + `D07/D09` cookie `HttpOnly` única + `A07` cuota `admin`/`user` (≥ 10 pruebas) | **PASSED** (42 pruebas únicas) |
| `CA-03` | `A05` `chunk_index`, `M04`, `M09`, `M10`, `M11`, `B08` + `A05b` (≥ 10 pruebas) | **PASSED** (25 pruebas únicas) |

- Backend canónico: **626 passed, 3 skipped, 0 failed**.
- Backend invertido: **626 passed, 3 skipped, 0 failed** (los 3 skips son preexistentes: 2 symlinks Windows + 1 PostgreSQL CI).
- `ruff` 0 · `mypy --strict` 0 (84 archivos) · contratos `--check = 0` · guardia SHA-256 **4/4** · 32 `operationId` únicos y 0 duplicados.
- `check-hygiene = 0 findings (P4 = 0)`; teardown 0 listeners 8000/5173, 0 procesos, `temporary/` intacto, `IMP/`/`IMP2/` sin tocar, 0 push.

---

## 2. Implementación verificada

1. **`A06` embeddings en ingesta (Opción A):** helper único `search/embedding_index.py` con adaptador cacheado por proceso, `semantic_enabled`, batch, validación 384/finitud y fallback `Null`; indexa upload, lote, reextracción y patch. `OverflowError`, vectores inválidos o adaptador que lanza → `embedding_vector=None` sin rollback ni pérdida del archivo; upload vectoriza con `run_in_threadpool`.
2. **`D07/D09` cookie `HttpOnly` única (Opción B):** cookie `SameSite=Lax`, `path=/api/v1`, logout revoca `session_version` y limpia; `require_cookie_write_origin` en todas las escrituras autenticadas por cookie; Bearer conservado para API/CLI/pruebas.
3. **`A07` cuota:** `GET settings/quota` para `admin` y `user`, DTO estrecho, sin `storage_path`, aritmética entera 85/100 %, sin crear settings en `GET`.
4. **`A05`/`M11`:** `chunk_index` en `SearchResult`/`Citation`; `search`/`query` exigen `Receipt` + `confirmed`, excluyen el resumen como cita y conservan recall de cabecera editada resolviendo a un chunk real.
5. **`M04`/`M09`/`M10`/`B08`:** usuarios activos/inactivos, `confirm-batch` con `draft`+`Receipt`+propiedad+dedupe+`ignored_ids`, `operation_id` duplicado eliminado, MIME real y `Content-Disposition` saneado.
6. **`A05b` incidental:** chunks reextraídos usan `ocr_page.page_number`; prueba multipágina.

---

## 3. Protocolo de auditoría

- **Auditor PRE:** `READY_WITH_CONCERNS` con 4 bloqueantes (`C-01` contratos, `C-02` fixtures/Evals, `C-03` vector inválido, `C-06` `confirm-batch`), resueltos antes de implementar.
- **Auditor POST:** `READY_WITH_CONCERNS` con 4 MEDIUM nuevos (`N-01` `OverflowError`, `N-02` event loop, `N-03` recall de cabecera, `N-05` gate semántico en `query`) + 6 LOW.
- **Loop 2 (`64d8645`):** los 4 MEDIUM y los 6 LOW quedaron **RESUELTOS**; veredicto final sin bloqueantes.
- **Tester independiente:** CA-01/02/03 `PASSED` con 42 + 25 pruebas únicas, FastEmbed real sin skip y seguridad cookie/CSRF verificada.

---

## 4. Residuales declarados (sin `G-10`)

- Token en el cuerpo de login y sesión en `localStorage` → **`IMP5-T02`** (cookie única en frontend).
- Backfill de embeddings de documentos previos → **decisión CTO/Lino** (la BD local está vacía; no bloquea T01).
- Medición de latencia de ingesta, coste de cuota y doble instancia del modelo → **`IMP5-T04`**.
- Recall **semántico** de cabecera editada: el resumen no se vectoriza; el recall léxico está resuelto y documentado. `L2-01` (snippet de cabecera) se explicará en UI en **T02**.

---

## 5. Handoff

`IMP5-T02` parte de `64d8645`: contratos ya regenerados; debe verificar `--check = 0`/guardia, migrar el frontend a cookie única, corregir el visor (`A01`/`A02`/`A05`/`M01`/`M02`/`M06`/`B04`) y consumir la cuota real sin `403`.

- Architect: `architect` (OpenCode Harness) · `2026-11-28`
- Datos 100 % sintéticos · Sin Docker · Sin LLM reales · Sin dependencias nuevas · `temporary/` intacto
