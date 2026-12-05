# IMP11-T03 — Contrato de tarea — Importar carpeta solo con «Seleccionar carpeta»

- **Bloque:** `P-05-IMP11` (ajuste solicitado por Lino tras la validación de `2026-12-04`)
- **Tarea:** `IMP11-T03` · **Riesgo:** 2 · **Base:** `54f0834`
- **Paquete de referencia:** `docs/sdd/packages/P-05-IMP11-pan-zoom-single-save-upload-date.md` (§ ampliación solicitada)

## 1. Requisito de Lino

En el diálogo **«Importar carpeta»** (`/library` y acceso rápido de Inicio) debe existir **solo** la opción «Seleccionar carpeta». La opción «Seleccionar archivos» y su nota («Evita la confirmación del navegador») se eliminan porque los archivos sueltos ya tienen su propia forma de carga (DropZone / carga individual).

## 2. Alcance

### Designer — `frontend/src/features/library/components/ImportFolderDialog.tsx` + `tests/frontend/`
1. Eliminar del diálogo: botón «Seleccionar archivos», su `<input data-testid="import-files-input">`, el hint `import-files-hint`, la nota de archivos sueltos y toda la lógica de origen `files` (estado `source`, `selectedFiles` de origen archivos, `handleFilesChange`). El único origen es la carpeta (`webkitdirectory`), con su nota de confirmación local, el checkbox de subcarpetas y la ruta manual.
2. El límite mostrado es siempre el de carpeta (`library.importFolder.limits.text`, con «5 niveles de subcarpetas»). El resumen de selección es siempre «Carpeta: …».
3. Mantener intactos: submit de carpeta (`onImportBatch` con los `File` de `webkitdirectory`), progreso real, ruta manual (`onImport`), Cancelar, foco inicial en «Seleccionar carpeta», `aria-describedby` y estados normal/carga/éxito/error.
4. Eliminar de `dictionaries.ts` las claves que queden sin uso (`selectFiles`, `filesHint`, `limits.textFiles`, `selection.labelFiles`, `selection.files`) en ES y EN, sin tocar claves compartidas. Ajustar CSS si el layout de dos columnas deja de aplicar (`.import-origin`), sin gradientes y manteniendo Claro/Oscuro y 360 px.
5. **TDD:** actualizar las pruebas existentes que exigían la opción retirada (`imp6-t02-ui`, `imp7-t02-ui`, `imp8-t01-import-dialog`, `imp8-t01-home-ui`, `imp9-t01-import-origins`) para exigir su ausencia y cubrir de verdad: solo un botón/input de carpeta, nota de confirmación, selección con 2 soportados + 1 ignorado, recursivo, límites con 5 niveles, ruta manual, cancelar sin peticiones y submit real. No debilitar aserciones; el archivo `imp9-t01-import-origins` pasa a documentar el origen único de carpeta.
6. `pnpm typecheck`, `pnpm lint`, `pnpm test`, `pnpm build` en 0 y `check-hygiene.py = 0`.

### Arnés E2E (tarea separada tras el handoff)
- Reescribir `S56` para el diálogo de carpeta único: exigir ausencia de «Seleccionar archivos»/`import-files-input`, validar carpeta (`webkitdirectory`, nota, límites, recursivo, ruta manual) y el submit real del lote (3 encontrados / 2 importados / 1 omitido, 2 POST), cancelación sin peticiones y limpieza. 72 nodos verdes.

## 3. Prohibiciones

- No tocar la carga individual/DropZone ni el backend.
- No modificar `STATE.md`, `docs/sdd/tasks.md` ni `docs/images/` desde subagentes; sin commit/push; sin `temporary/`; sin Docker ni datos reales; P4 = 0.

## 4. Entregables

- `reports/implementation/IMP11/IMP11-T03-designer.md` (TDD, a11y/i18n, responsive/temas, residuales) y evidencias `IMP11-T03-*`.
- `reports/implementation/IMP11/IMP11-T03-architect.md` al cierre, tras Auditor y Tester.

- Architect: `architect` (OpenCode Harness) · `2026-12-04`
