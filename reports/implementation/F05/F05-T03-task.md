# F05-T03 — Benchmark medido y entrega para pruebas exploratorias

- **Fase:** `P-05a` · **Depende de:** `F05-T02` · **Rol:** Developer + Tester · **Riesgo:** 2
- **Criterios:** `CA-11`, `CA-12` · **Estado:** `PENDIENTE` · **Fecha:** `2026-11-22`

## 1. Objetivo
1. **Benchmark real medido** (sin extrapolar): tiempos, CPU y RAM en OCR (PDF digital y escaneado/imagen ES), búsqueda híbrida (frase exacta + filtros), importación por lote de carpeta (corpus sintético) y corrida de *Evals*. Registrar entorno medido (CPU núcleos, RAM, OS/versión, tamaños de corpus) y resultados en `reports/implementation/F05/evidence/F05-T03-benchmark.txt`, `docs/architecture/00-overview.md` y `README.md` (matriz mínima/recomendada).
2. **Guía de pruebas exploratorias** para Lino (`F05-T04`) en `reports/verification/F05a-architect.md`: arranque literal, credenciales del seed, flujo sugerido por módulo, qué observar y cómo reportar hallazgos; instrucciones breves y exactas.

## 2. DoD (CA-12)
`check-hygiene.py = 0 (P4=0)`; teardown completo (**0 listeners en 8000 y 5173**, 0 procesos propios, 0 archivos en `%TEMP%`); commits locales limpios en `main` **sin push**; `docs/sdd/tasks.md` y `STATE.md` actualizados; verificación final de ruff, mypy --strict, pytest (orden canónico e invertido), tsc, eslint, vitest, `pnpm build`, `export-contracts --check`, `uv audit`, `pnpm audit`.

## 3. Prohibiciones de cierre
**NO ejecutar `F05-T05` (Auditoría final global), NO borrar `temporary/` (G-11), NO git push/remoto (G-12).** Detenerse al cerrar T03 y retornar al CTO/Lino con `reports/verification/F05a-architect.md` para la pausa exploratoria `F05-T04`.
