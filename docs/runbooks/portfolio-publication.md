# Runbook — Publicación de portafolio (`doclenz`) y `Gate G-6b`

**Vigente:** 2026-11-21  
**Repositorio objetivo:** `doclenz` (`G-6` intención aprobada desde inicio de ejecución; `G-6b` **ABIERTO** preconfirmado por Lino; publicación remota sujeta a `G-12`).

## 1. Matriz de inclusión / exclusión en GitHub (`G-6b` abierto)

| Categoría | Rutas | Regla en GitHub |
|---|---|---|
| **1. Producto, pruebas y CI** | `backend/`, `frontend/`, `tests/`, `tools/scripts/`, `.github/workflows/`, `.env.example`, `README.md`, `LICENSE`, `docs/architecture/`, `docs/decisions/`, `docs/runbooks/`, `docs/images/` | **Se incluye siempre** |
| **2. Proceso asistido con IA (`G-6b` abierto)** | `AGENTS.md`, `STATE.md`, `.agents/`, `docs/sdd/`, `reports/` | **Se incluye** (autorizado por Lino para demostrar ingeniería asistida por IA; exige **P4 = 0** continuo) |
| **3. Secretos, datos locales y temporales** | `.env`, `.env.local`, `.venv/`, `node_modules/`, `data/`, `*.db`, `*.sqlite*`, `.local/`, **`temporary/`** | **PROHIBIDO SIEMPRE** |

## 2. Checklist obligatorio previo a publicación (`G-11` y `G-12`)

1. Aceptación humana de Lino tras pruebas exploratorias (precedidas por Gate E2E Human-Like sin muletas).
2. Auditoría final cerrada: 0 hallazgos críticos/altos abiertos, dictamen de explotabilidad de Auditor sobre todo `CRITICAL`/`HIGH` de `pip-audit` y `pnpm audit`, cero `RIESGO ACEPTADO` sin ID `G-10`, alcance Git explícito (`HEAD` + historial).
3. `check:hygiene` en `0` (`0` rutas absolutas de host `\` o `/`, `0` `/@fs/`, `0` secretos reales).
4. **Borrado físico verificado de `temporary/`** bajo `G-11` (`Test-Path = False` en disco, no basta `.gitignore`) con reejecución posterior de build y `tests/`.
5. `README.md` alineado al estándar oficial de portafolio (portada visual en línea 1, badges CI/stack/licencia, mención transparente a la asistencia de IA, tabla de estructura fiel, arranque local literal sin Docker, matriz de hardware mínimo/recomendado, galería Claro/Oscuro y enlaces a arquitectura/ADRs).
6. CI verde en GitHub Actions verificando tanto `SQLite` como `PostgreSQL + pgvector`.
