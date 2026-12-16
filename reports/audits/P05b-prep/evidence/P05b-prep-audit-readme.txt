P05b-prep — Auditoría F05-T05 pre-release — LICENSE y README v1.0.0
===================================================================
Fecha: 2026-12-15 · HEAD auditado: 5829c97

LICENSE:
- Archivo en raíz, MIT estándar completo, Copyright (c) 2026 Lino Chamorro.

README.md:
- Enlaces relativos/HTML verificados por script: 33 referencias revisadas, 0 rotas.
- Imágenes referenciadas: 16 únicas docs/images/imp-01..imp-08 claro/oscuro, todas existen.
- 0 referencias a los 14 PNG obsoletos.
- Búsqueda case-insensitive de términos retirados (consulta, perfil, proveedor, LLM, Perfiles,
  Proveedor): 0 coincidencias.
- Sin rutas absolutas del host ni secretos (check-hygiene = 0).
- VERSION = 1.0.0 y frontend/package.json version = 1.0.0.

Exactitud técnica contrastada contra el producto:
- Producción local en :8000: backend/app/main.py sirve frontend/dist (o DOCLENZ_FRONTEND_DIST)
  con fallback SPA y conserva /api/v1; /api/v1/health existe.
- Instalador: destino por defecto %LOCALAPPDATA%\DocLenz, validaciones de carpeta, payload
  manifiesto+SHA-256, uv 0.13.15 verificado, Python 3.12 local, uv sync --no-dev, data/documents,
  .env con DOCLENZ_AUTH_SECRET aleatorio de 32 bytes, alembic, Iniciar-DocLenz.bat y accesos directos.
- Actualización ZIP: menú Configuración > Sistema > Actualización del sistema, admin, respaldo
  preventivo y rollback (updater.py/routes.py ya verificados en IMP20).
- Generar-Release.bat y build-release.py: versión por defecto VERSION, build frontend salvo
  --skip-build, whitelist, y ZIP instalador con 4 entradas exactas.
- Comandos del proyecto verificados: mypy --strict, ruff check, typecheck, lint, tests, build,
  uv audit, pnpm audit, export-contracts.py --check y check-hygiene.py existen y funcionan.
- CI: .github/workflows/ci.yml con 4 jobs (check-hygiene, sqlite, pgvector, frontend).
- Contraseña bootstrap mínimo 12 caracteres; límites de lote 200 archivos / 50 MB archivo /
  512 MB lote / 5 niveles; 1 admin + hasta 3 usuarios activos.
- Puerto local 127.0.0.1:8000 y sin Docker/GPU coinciden con la configuración del producto.
