# ADR-001: Persistencia y búsqueda híbrida dual (SQLite local sin Docker + PostgreSQL/`pgvector` en servidor/CI)

**Fecha:** 2026-11-21  
**Estado:** `APROBADO POR LINO (G-1 — 2026-11-21)`

## Contexto

DocLenz es una aplicación local para equipos de 1 a 4 personas donde el usuario final no debe verse obligado a instalar Docker Desktop ni administrar servidores de base de datos. En Windows sin Docker (`G-7` no autorizado), `pgvector` no ofrece binarios oficiales precompilados (`.dll`), obligando a compilar con Visual Studio C++ Build Tools o depender de binarios comunitarios frágiles. Al mismo tiempo, como proyecto de portafolio senior, demostrar soporte real de `PostgreSQL + pgvector` bajo una arquitectura hexagonal (*Ports & Adapters*) aporta gran valor técnico.

## Decisión

Adoptar **persistencia y búsqueda híbrida dual** detrás de puertos comunes (`DocumentRepositoryPort` y `HybridSearchPort`) sobre SQLAlchemy 2.0 + Alembic:

1. **Adaptador por defecto en local (`DOCLENZ_DB_BACKEND=sqlite`):** `SQLite 3` (WAL mode) + tabla virtual `FTS5` para búsqueda léxica exacta/BM25 + índice vectorial local (`sqlite-vec` o almacenamiento float32 con similitud coseno NumPy vectorizada). Funciona 100 % nativo sin Docker ni servicios externos.
2. **Adaptador de servidor y CI (`DOCLENZ_DB_BACKEND=postgres`):** `PostgreSQL 16` + `tsvector/GIN` + extensión `pgvector`. Validado automáticamente en GitHub Actions Linux contra el servicio oficial `pgvector/pgvector:pg16`, sin consumir RAM local ni requerir Docker en la máquina de desarrollo.

## Alternativas descartadas

- **Obligar Docker Desktop:** mala experiencia para usuarios finales no técnicos y consumo excesivo de RAM en equipos de 8–10 GB.
- **PostgreSQL portable + `.dll` comunitario de `pgvector` en Windows:** dependencia frágil no oficial acoplada a compilaciones exactas de PostgreSQL.
- **Solo SQLite sin adaptador PostgreSQL:** pierde escalabilidad opcional a servidor y demostración de `pgvector` en portafolio.

## Consecuencias

- **Positivas:** instalación y arranque sin fricción en Windows/macOS/Linux, respaldos triviales en local, `G-7` permanece innecesario y el CI garantiza compatibilidad real con `PostgreSQL + pgvector`.
- **Compromisos:** mantener migraciones Alembic y pruebas de contrato compartidas para ambos adaptadores (`tests/integration/`).
