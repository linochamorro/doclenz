# IMP20-T02 — Cierre del Architect — Frontend: borrado de respaldo y actualización del sistema

- **Bloque:** `P-05-IMP20` · **Tarea:** `IMP20-T02` · **Riesgo:** 2
- **Base:** `cae28c4` · **Commits:** `163fd3b` (T02), `3381cea` (Loop 2 L05)
- **Fecha:** `2026-12-14` · **P4 = 0** · **Dictamen:** **`PASSED`**

## Resultado
- **`CA-01`:** cada fila de `Respaldos disponibles` muestra «Descargar» y «Eliminar» (estilo destructivo, contraste 4.83:1 Claro / 6.18:1 Oscuro). «Eliminar» abre diálogo accesible (`role="dialog"`, `aria-modal`, `useFocusTrap`, Escape) con el `filename` exacto; confirmar invoca `DELETE /api/v1/settings/backups/{filename}`, refresca `backups` y el selector «Respaldo local», limpia `selectedBackup` si era el eliminado y muestra estado de éxito/error traducido. `user` no ve el botón ni accede a la sección; 360 sin overflow.
- **`CA-04`:** subsección «Actualización del sistema» solo `admin` (`data-testid="settings-update-section"`): versión actual, input `<input type="file" accept=".zip,application/zip">` (nunca ruta de texto), inspección previa con tarjeta (`vActual → vNueva`, nº archivos, tamaño, «Integridad SHA-256 verificada», avisos de misma versión/downgrade), confirmación explícita con aviso de respaldo preventivo y conservación de datos/usuarios/configuración, `applied` inmediato o `restarting` con polling controlado a `/api/v1/health` (2 s, máximo 45 intentos, cleanup al desmontar) y refetch de estado. Errores estables ES/EN sin `str(exc)` ni rutas. Todo ES/EN, Claro/Oscuro y 360 px.
- **Loop 2 (`L05`):** tras `restarting`, un health 200 no basta: solo se declara aplicado cuando el `current_version` reconsultado coincide con `restartTargetVersion`; si no, continúa el polling y agota con `restartTimeout`.
- **Docs:** `docs/architecture/04-api-and-component-contract.md` §22 actualizado (incluye L05 y suite loop2).

## TDD y calidad
- RED real → GREEN; **36 pruebas nuevas** (33 + 3 loop 2) y actualización de 9 suites existentes para el nuevo GET status.
- Frontend **745/745** (91 archivos); `tsc`/`eslint`/`build` 0; capturas Claro/Oscuro 1366×768/1440×900/360 con `impeccable` manual (engine 0.1.5 no disponible); higiene 0.

## Residuales (`P-05b`, sin `G-10`)
- `I01` INFO: `frontend/package.json` sigue en `0.1.0` frente a `VERSION=1.0.0` (fuera de los artefactos canónicos de CA-02).
- Revisión visual de capturas reales de producción en `:8000` cubierta por E2E; el resto de capturas del Designer usan API sintética interceptada sobre Vite.

- Architect: `architect` (OpenCode Harness) · `2026-12-14`
