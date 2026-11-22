# F04-T03 — Perfiles/reglas, búsqueda híbrida y consulta local/LLM opcional

- **Fase:** `F04` · **Depende de:** `F04-T02` · **Rol:** Designer · **Riesgo:** 2
- **Criterios:** `CA-06`, `CA-07` · **Estado:** `PENDIENTE`
- **Fecha:** `2026-11-21` · **P4 = 0`

## 1. Objetivo

1. **Perfiles documentales y reglas**: listado `GET /api/v1/profiles*`, alta/edición/borrado solo `admin` (`POST/PATCH/DELETE`); para `user` todos los controles de edición deshabilitados y aviso i18n «Solo administración». Campo tipados del RF-04 (`text`, `date`, `time`, `number`, `currency`, `identity_doc`, `boolean`, `enum`) y reglas específicas por perfil, sin contaminar otros perfiles en la UI.
2. **Búsqueda híbrida exhaustiva**: `POST /api/v1/search` con `{query, profile_id?, date_eq?, date_from?, date_to?, mode, page, page_size}`. Filtros visibles: perfil, fecha exacta, rango, frase exacta (comillas); modos `hybrid`/`lexical`/`semantic`. Mostrar **todas** las coincidencias paginadas (total, página, tamaño), tipo de coincidencia y puntaje. Sin top-3 encubierto.
3. **Citas verificables y resaltado seguro**: cada resultado muestra `[documento, página, fragmento]` como enlace al visor (ruta con `documentId` + `page` + `chunk`). El fragmento se resalta construyendo **nodos React `<mark>`**, nunca HTML crudo; sin `dangerouslySetInnerHTML` sin sanitización estricta.
4. **Consulta local determinista + LLM opcional**: `POST /api/v1/query` con `mode: 'local_extractive' | 'llm_assisted'` y `external_llm_consent: boolean`. Por defecto **modo local**. Si el servicio indica LLM disponible (`GET /api/v1/health` → `llm_enabled`), mostrar aviso explícito de privacidad: «Se enviarán solo los fragmentos recuperados de esta consulta a <proveedor>». Requerir **confirmación explícita** antes de enviar y ofrecer **botón inmediato «Volver a modo local»** que desactiva el consentimiento al instante. **`G-5` sigue NO autorizado**: no se realizan llamadas LLM reales; el flujo se prueba con adaptadores deterministas/mockeados y el botón permanece inerte salvo autorización.

## 2. TDD y evidencia

`>= 8 pruebas` (CA-06) y `>= 5` (CA-07) en `tests/frontend/`, con RED→GREEN→REFACTOR real y salidas en `reports/implementation/F04/evidence/F04-T03-*.txt`. Cubrir: bloqueo de edición para `user`, filtros combinables, paginación completa, navegación por cita, resaltado seguro con contenido hostil (`<script>`, `onerror`, entidades), consentimiento explícito y toggle inmediato a local.

## 3. Límites

Iguales a `F04-T02`. Sin llamadas LLM reales, sin secretos en reportes, sin rutas absolutas. Reporte `F04-T03-designer.md`; Tester independiente dictamina.
