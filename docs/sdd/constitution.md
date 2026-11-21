# DocLenz — Constitución del producto

**Estado:** `APROBADO POR LINO (G-1 — 2026-11-21)`  
**Fecha de consolidación:** 2026-11-21  
**Fuente de levantamiento:** [20261120-intake-report.md](../../reports/intake/20261120-intake-report.md) (confirmado por Lino el 2026-11-21)

## Principios invariantes

1. **Local primero y determinista:** ingesta, OCR local real, extracción estructurada, organización por perfiles, búsqueda híbrida con citas y *evals* deben funcionar 100 % en local sin depender de ningún LLM ni API paga.
2. **Cero obligación de Docker para el usuario final (`ADR-001`):** el modo operativo por defecto corre nativo en local sobre `SQLite + FTS5 + índice vectorial local` sin Docker ni servicios pesados. El soporte para `PostgreSQL + pgvector` vive detrás de *Ports & Adapters* para entornos servidor y verificación continua en CI Linux.
3. **Evidencia y citas verificables:** todo resultado de búsqueda o respuesta asistida debe incluir citas trazables a documento, página y fragmento exacto. Queda prohibido inventar respuestas o presentar texto generado sin fuente verificable.
4. **Multipropósito y extensible por diseño:** el núcleo no se acopla a facturas ni a una única industria. Los perfiles documentales, campos y reglas son configurables por la persona; las validaciones específicas se aplican únicamente al perfil donde estén definidas.
5. **Extracción siempre corregible:** cualquier campo extraído automáticamente puede revisarse, completarse y corregirse por la persona sin perder trazabilidad del texto OCR/digital de origen.
6. **Seguridad y privacidad por diseño:** instalación local compartida (máximo 1 `admin` + 3 `users`) con autenticación obligatoria desde el inicio, control de acceso por rol (`user` solo elimina documentos propios) y validación estricta de archivos (hasta 50 MB con verificación de *magic bytes*).
7. **Adaptadores LLM estrictamente opcionales (`ADR-003`):** Gemini, OpenAI y DeepSeek operan detrás de un puerto único, desactivados por defecto (`LLM_ENABLED=false`), con envío restringido exclusivamente a fragmentos recuperados bajo confirmación visible y toggle inmediato a modo local.
8. **Calidad medible y SDD + TDD obligatorio:** se miden OCR, extracción, relevancia de recuperación y exactitud de citas mediante suite/panel de *evals*. Toda funcionalidad sigue SDD + TDD en `tests/` permanentes; solo Lino puede autorizar una excepción (`G-9`).
9. **Diseño profesional sobrio y configurable:** interfaz sin gradientes, clara y funcional, con temas claro/oscuro e idiomas español/inglés (`ES`/`EN`).
10. **Higiene pública P4 = 0 (`G-6b` abierto):** este repositorio publicará documentación SDD, roles y reportes para mostrar ingeniería asistida por IA. Se exige `P4 = 0` (cero rutas absolutas del host, cero `/@fs/`, cero secretos reales, cero `.env` real, `.local/` o `temporary/`).

## Autoridad y límites

- Lino aprueba `Gate G-1` (este SDD consolidado), la apertura de cada fase (`G-2`), gates operativos (`G-3` a `G-12`) y cualquier cambio material de alcance o contrato congelado.
- La existencia de esta constitución consolidada no autoriza por sí sola Fase 0, instalaciones, operaciones Git, Docker ni llamadas externas hasta la aprobación formal de Lino.
