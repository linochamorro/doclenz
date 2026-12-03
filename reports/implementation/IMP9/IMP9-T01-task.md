# IMP9-T01 — Corrección: sesión de 8 h y restauración de «Seleccionar archivos»

- **Bloque:** `P-05-IMP9` (correctivo solicitado por Lino, 2026-12-02) · **Riesgo:** 2
- **Base:** `70acfec` (`P-05-IMP8` cerrado) · **P4 = 0** · Sin `git push` · Sin borrar `temporary/`.

## Causas raíz confirmadas
1. **Cierre de sesión durante un lote:** `TOKEN_TTL_SECONDS = 15 * 60` fijo, cookie `max_age` de 15 min y **ningún refresco**. Un lote con OCR supera ese tiempo; el primer `401` dispara `onUnauthorized` y `RequireAuth` lleva a `/login`. Además, el login siempre vuelve a `/`, perdiendo el contexto de `/import-review` (aunque los borradores sigan en BD y el resumen en `sessionStorage`).
2. **Aviso del navegador al importar:** el diálogo «¿Estás seguro de que deseas enviar todos los archivos de …?» es el aviso nativo de Chrome para `webkitdirectory`. Al dejar solo «Seleccionar carpeta» en `IMP8`, el aviso aparece en cada lote. Lino pidió **restaurar «Seleccionar archivos»** (selección múltiple sin ese aviso) manteniendo también la carpeta.

## Cambios requeridos
### A. Sesión de 8 horas (Developer)
- Backend `backend/app/modules/auth/routes.py`: `TOKEN_TTL_SECONDS = 8 * 60 * 60` (28 800 s); cookie `max_age` y `expires_in` alineados.
- Frontend `RequireAuth`/`LoginRoute` (`App.tsx`): al expirar, guardar la ruta de origen (`pathname + search`) en el estado de navegación y, tras un login correcto, volver a ella (p. ej. `/import-review`); una visita directa a `/login` sigue yendo a `/`.
- Pruebas: backend `expires_in == 28800` y `Set-Cookie` con `Max-Age=28800`; frontend de redirección de vuelta (con y sin estado).
- No cambiar el resto de la seguridad (HttpOnly, SameSite=Lax, `sv`, CSRF).

### B. «Seleccionar archivos» de vuelta (Designer)
- `ImportFolderDialog.tsx`: restaurar el botón `Seleccionar archivos` y `<input type="file" multiple accept=".pdf,.png,.jpg,.jpeg,.webp" data-testid="import-files-input" />` junto a `Seleccionar carpeta`; resumen por origen (`files`/`folder`), checkbox de subcarpetas solo con carpeta, límites y ruta manual. Mantener la nota de confirmación del navegador bajo la carpeta y añadir una pista breve de que «Seleccionar archivos» evita ese aviso.
- i18n ES/EN: `library.importFolder.selectFiles` y textos de resumen de archivos; no romper claves existentes.
- Actualizar pruebas `imp8-t01-import-dialog`/`imp8-t01-home-ui` y añadir cobertura del origen archivos (sin error «no es carpeta»).
- Conservar `data-testid` del Gate (`import-folder-input`, `import-progress`, `import-duplicate-*`, `import-save-blocked`).

### C. E2E (Developer)
- `S56`: verificar de nuevo ambos orígenes (archivos múltiple sin aviso de carpeta y carpeta `webkitdirectory` con nota), resúmenes y límites.
- Nuevo escenario de sesión: `POST /api/v1/auth/login` → `expires_in=28800` y cookie; simular expiración borrando cookies, abrir `/import-review` (o un lote) → login → **volver a la ruta de origen** y recuperar el resumen de `sessionStorage`.
- Gate completo 100 %; sin bajar cobertura de progreso, duplicados ni regreso al lote.

## Entregables
- Reportes `reports/implementation/IMP9/IMP9-T01-{developer,designer}.md`, evidencias `IMP9-T01-*`.
- Commits locales ordenados, sin push.

- Architect: `architect` (OpenCode Harness) · `2026-12-02`
