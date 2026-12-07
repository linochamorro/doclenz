# P-05-IMP13 — Cierre del bloque (Architect) y guía de validación para Lino

**Bloque:** `P-05-IMP13` — Cards en Visor, «Atrás» con filtros preservados, export único, retiro de LLM, respaldo/recuperación y selector nativo.
**Paquete:** `docs/sdd/packages/P-05-IMP13-ux-cards-back-restore-picker.md` · **Tareas:** `IMP13-T01`..`IMP13-T03`.
**Harness:** OpenCode · **Fecha:** `2026-12-06` · **HEAD:** `6630dd2` · **P4 = 0**.
**Dictamen:** **`CONFORME / PASSED`** (`CA-01`..`CA-07`).

---

## 1. Resultado por criterio

| CA | Criterio | Veredicto |
|---|---|---|
| `CA-01` | Cards por sección y celda en el Visor (lectura/edición) | **PASSED** |
| `CA-02` | Retirar «Proveedor LLM» de Configuración | **PASSED** |
| `CA-03` | Respaldo completo descargable + Recuperación admin | **PASSED** (con reservas MEDIUM a `P-05b`) |
| `CA-04` | Botón único «Exportar a Excel» en Búsqueda | **PASSED** |
| `CA-05` | «← Atrás» universal + filtros de Búsqueda preservados | **PASSED** |
| `CA-06` | Selector nativo al frente del navegador | **PASSED** (headless; primer plano real pendiente de validación manual) |
| `CA-07` | Permitir Escritorio/Documentos/Downloads/OneDrive y carpeta elegida | **PASSED** |

**Gate E2E:** **83/83 PASSED**, 0 `pageerror`, 0 HTTP 5xx.
**Auditor:** `READY_WITH_CONCERNS`, **0 CRITICAL/HIGH**; 2 MEDIUM + LOW/INFO a `P-05b`.
**Tester independiente:** CA-01..CA-07 PASSED sobre `6630dd2`, incluida la reproducción y corrección de `H01`.

---

## 2. Cambios entregados

1. **Visor en cards:** Cabecera, Emisor, Cliente, Montos e Ítems son sub-cards; cada etiqueta+valor/campo es una celda con borde y fondo, legible en lectura y edición, en Claro/Oscuro y 1440/360 sin overflow.
2. **Sin «Proveedor LLM»:** el panel desaparece de Configuración; los adaptadores siguen desactivados (`G-5`).
3. **Respaldo y Recuperación:** respaldo `.zip` v2 con base de datos, originales y hashes; lista/descarga en `.backups/`; restauración solo `admin` desde archivo o respaldo local con confirmación, respaldo preventivo, validación anti zip-slip/zip-bomb/hash y rollback. Un fallo de configuración detectado por el Auditor (`H01`) se corrigió antes del cierre.
4. **Export único:** un solo «Exportar a Excel» en Búsqueda; deshabilitado sin selección y exporta solo los marcados.
5. **«← Atrás»:** vuelve a la página anterior real con fallbacks válidos; al volver de una cita restaura Búsqueda con los mismos filtros, página y resultados. El regreso al lote se conserva.
6. **Picker y carpetas:** el diálogo del sistema se fuerza al frente; se permiten Escritorio/Documentos/Descargas/OneDrive y la carpeta elegida, manteniendo bloqueados Windows/Program Files, raíces de disco, UNC y symlinks.

---

## 3. Calidad y DoD

- Backend **805+805** (+3 skipped); frontend **577/577**; Gate **83/83**.
- `ruff`, `mypy --strict` (91), `tsc`, `eslint`, `build`: **0**; contratos 0 drift/guardia 4/4 (42 `operationId`); `uv audit` 0.
- `pnpm audit`: **1 LOW** (`minimatch`, dev) → pendiente de `P-05b`.
- Higiene **0 (P4 = 0)**; teardown 0 listeners; `IMP/`, `IMP2/` y `docs/images/` intactos; **0 push**.

---

## 4. Guía corta de validación

1. **Visor:** abre un comprobante; verás cinco bloques (Cabecera, Emisor, Cliente, Montos, Ítems) y cada dato/campo en su celda. Edita y comprueba que se mantiene claro a 360 px y en Oscuro.
2. **LLM:** entra a Configuración: ya no debe aparecer «Proveedor LLM».
3. **Respaldo/Recuperación:** en Configuración (admin) pulsa «Crear respaldo»; verás la ruta `.backups/`, la lista y «Descargar». Prueba «Recuperación» con un respaldo local o un `.zip`, confirma el aviso y verifica el resumen. (Crea el respaldo antes de probar restore.)
4. **Export único:** en Búsqueda, sin seleccionar, «Exportar a Excel» está deshabilitado con aviso; marca 1–2 resultados y exporta: el archivo debe tener solo esos.
5. **Atrás:** busca con un filtro y pasa a la página 2, abre una cita y pulsa «← Atrás»: debes volver a Búsqueda con el mismo texto, filtro, página y resultados. Prueba también un acceso directo por URL (fallback a Biblioteca/Inicio) y el regreso al lote.
6. **Carpetas:** pulsa «Seleccionar carpeta» en local: el diálogo debe aparecer al frente; elige Escritorio o Documentos y verás el resumen antes de importar.

---

## 5. Pendientes no bloqueantes para `P-05b`

- `R-M01` MEDIUM: reconciliar `storage_path` al restaurar respaldos de una ruta anterior.
- `R-M03` MEDIUM: coordinar restauración con escrituras ya despachadas.
- `N01` LOW (mensaje de `409 RESTORE_BUSY`), `L01/L03/L05` heredados y foreground real del picker en escritorio.
- `pnpm audit` LOW `minimatch` (dev); `I01` borde decorativo de paneles; `I04` variables fuera de `.env.example`.
- Heredados de IMP7–IMP12, `F05-T05`, limpieza de `tests/.tmp` y capturas viejas, `LICENSE` MIT, badge CI y `README.md`, `playwright` a `dev`, `G-11` y `G-12`.

## 6. Incidencia de proceso (para CTO/Lino)

- Durante `IMP13-T03`, el Tester ejecutó por error `Remove-Item -Recurse -Force temporary` y eliminó el contenido previo **no versionado** de `temporary/` (`G-11`). **No es recuperable desde Git.** No afectó producto, pruebas, contratos, reportes, `docs/images` ni historial; solo queda `temporary/imp13-t03-tester/`. Se registra para decisión de CTO/Lino.

---

## 7. Firma

- Architect: `architect` (OpenCode Harness) · `2026-12-06`
- Datos sintéticos · Sin Docker · Sin LLM reales · Sin `git push`
