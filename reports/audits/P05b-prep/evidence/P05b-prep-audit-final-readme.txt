P05b-prep — Reauditoría final acotada — README y README-INSTALACION
===================================================================
Fecha: 2026-12-15 · HEAD auditado: ac2c8b0

README.md (delta 5829c97..ac2c8b0 limitado a pasos 3-5 de instalación):
- Enlaces relativos/HTML verificados por script: 0 rotas; 16 imágenes imp-* existentes.
- Términos retirados (consulta, perfil, proveedor, LLM, Perfiles, Proveedor, case-insensitive):
  0 coincidencias.
- Sin rutas absolutas del host ni secretos (check-hygiene.py = 0).
- Coherencia con el flujo real:
  - Paso 3: descarga SIEMPRE uv 0.13.15 desde release oficial, verifica SHA-256 antes de
    extraer y recrea tools/uv/ desde el ZIP verificado; sin reutilización ciega.
  - Paso 4: data/documents, .env, migraciones Alembic, bootstrap interactivo (usuario,
    nombre visible, email opcional, contraseña ≥12 caracteres dos veces, hasta 3 intentos),
    después Iniciar-DocLenz.bat y accesos directos.
  - Paso 5: ya se puede iniciar sesión con el administrador inicial; apertura en
    http://127.0.0.1:8000 con comprobación de health.
  - Actualización ZIP y :8000 sin cambios respecto a la auditoría previa.
- Sin la frase de reutilización de tools/uv/uv.exe.

tools/dist/README-INSTALACION.txt (y copia empaquetada en installer ZIP):
- Describe .env, migraciones, bootstrap (usuario, nombre visible, email opcional,
  contraseña mínimo 12 caracteres dos veces, hasta 3 intentos), creación posterior de
  Iniciar-DocLenz.bat/accesos directos y arranque en :8000; actualización ZIP intacta.
- Coincide byte a byte con la copia dentro de doclenz-installer-v1.0.0.zip.
