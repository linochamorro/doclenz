# P-05-IMP20 — Cierre del bloque (Architect) y guía de validación para Lino

**Bloque:** `P-05-IMP20` — Eliminar respaldos, modo producción local en `:8000` + versión canónica, generador de paquetes e instalador Windows independiente, y actualización ZIP desde Configuración → Sistema.
**Paquete:** `docs/sdd/packages/P-05-IMP20-backup-delete-installer-ui-updater.md` · **Tareas:** `IMP20-T01`..`IMP20-T03`.
**Harness:** OpenCode · **Fecha:** `2026-12-14` · **HEAD:** `54994d9` (producto `3381cea`) · **P4 = 0**.
**Dictamen:** **`CONFORME / PASSED`** (`CA-01`..`CA-04`).

---

## 1. Resultado por criterio

| CA | Criterio | Veredicto |
|---|---|---|
| `CA-01` | Eliminar respaldo disponible (admin, confirmación, refresco) | **PASSED** |
| `CA-02` | Modo producción local en `127.0.0.1:8000` + versión `1.0.0` | **PASSED** |
| `CA-03` | `build-release.py` + instalador Windows independiente | **PASSED** |
| `CA-04` | Actualización vía `.zip` en Configuración → Sistema (admin) | **PASSED** |

**Gate E2E:** **107/107 escenarios** (108 nodos pytest), 0 `pageerror`, 0 HTTP 5xx, 0 muletas; prueba dedicada de producción/actualización **3/3 PASSED**.
**Auditor:** **READY_WITH_CONCERNS — 0 CRITICAL / 0 HIGH / 0 MEDIUM** (`M01` y `L01/L03/L04/L05/I02` corregidos; `L02` LOW a `P-05b`).
**Tester independiente:** `CONFORME` sobre `3381cea`.

---

## 2. Cambios entregados

1. **Respaldos:** cada respaldo local tiene botón «Eliminar» junto a «Descargar». Pide confirmación mostrando el nombre exacto, borra el `.zip`, actualiza la lista y el selector de «Respaldo local» y limpia la selección si era el eliminado. Solo `admin`; nunca permite borrar `.pre-restore-*` ni nombres fuera del patrón.
2. **Modo producción local:** DocLenz puede ejecutarse solo en `http://127.0.0.1:8000` sirviendo la interfaz compilada y la API en el mismo puerto. La versión canónica está en `VERSION` (`1.0.0`).
3. **Paquetes e instalador:** `tools/scripts/build-release.py` genera en `dist-releases/` (no versionado) el ZIP de actualización y el ZIP del instalador; ambos excluyen `data/`, `.env`, `.backups/`, pruebas, reportes, agentes y `temporary/`, e incluyen `manifest.json` con SHA-256 real. El instalador (`Instalar-DocLenz.bat`) abre un selector de carpeta, instala `uv`/Python 3.12 en la carpeta elegida si faltan, crea `.env` con secreto aleatorio, ejecuta migraciones y crea accesos directos «DocLenz».
4. **Actualización del sistema:** en Configuración → Sistema, solo `admin`, se ve la versión actual, se elige un `.zip`, se muestra una tarjeta con `vActual → vNueva` e «Integridad SHA-256 verificada», y se aplica tras confirmar que se crea un respaldo preventivo y se conservan comprobantes, usuarios y configuración. Ante un ZIP manipulado, con `data/`/`.env`, manifiesto incoherente o vacío se rechaza sin tocar nada. Si hay reinicio gestionado, la UI espera a que el servidor vuelva **y** confirme la versión nueva.

---

## 3. Calidad y DoD

- Backend **1076+1076** (+5 skipped: 3 preexistentes + 2 symlinks locales); frontend **745/745** (91 archivos); Gate **107/107**.
- `ruff`, `mypy --strict` (99), `tsc`, `eslint`, `build`, `uv lock --check`, `uv audit`: **0**.
- Contratos **0 drift / guardia 4/4 / 48 `operationId`**.
- `pnpm audit`: **1 LOW** (`minimatch`, dev) → `P-05b`.
- Higiene **0 (P4 = 0)**; teardown 0 listeners; `temporary/` **intacto** (50); `docs/images/`, `IMP/`, `IMP2/` intactos; sin `dist-releases/` versionado; **0 push**.

---

## 4. Guía corta de validación

1. **Eliminar respaldo:** entra como `admin` a Configuración → Sistema → Respaldos disponibles. Pulsa «Eliminar» en uno; comprueba que el diálogo muestra el nombre exacto, que «Cancelar» no borra y que al confirmar desaparece tanto de la lista como del selector «Respaldo local». Como `user` no debe existir el botón.
2. **Modo producción (`:8000`):** ejecuta el build del frontend (`pnpm --dir frontend build`) y arranca `uvicorn app.main:app --host 127.0.0.1 --port 8000` desde `backend/`. Abre `http://127.0.0.1:8000` (no 5173), entra a `/login` y navega a `/library`: todo debe cargar desde 8000 sin errores de consola y mostrar «Versión actual: v1.0.0».
3. **Generar paquetes:** `uv run --project backend python tools/scripts/build-release.py` (compila frontend) o `--skip-build`. Revisa `dist-releases/doclenz-update-v1.0.0.zip` y `doclenz-installer-v1.0.0.zip`; no se versionan.
4. **Actualizar desde ZIP:** para probar una versión nueva sin tocar tu instalación real, genera un ZIP con `--version 1.0.1 --skip-build` y aplícalo solo en una instalación/entorno de prueba (o copia aislada). En Configuración → Sistema → Actualización del sistema selecciona el `.zip`, verifica la tarjeta (`v1.0.0 → v1.0.1`, SHA-256 verificada), pulsa «Aplicar actualización», lee la confirmación y comprueba que al terminar la versión mostrada es `v1.0.1`. Prueba también que un ZIP dañado o con `data/`/`.env` se rechaza.
5. **Instalador en Windows limpio:** descomprime `doclenz-installer-v1.0.0.zip` y ejecuta `Instalar-DocLenz.bat`; elige una carpeta (por defecto bajo `%LOCALAPPDATA%\DocLenz`), espera la instalación y abre el acceso directo «DocLenz» del Escritorio. La primera vez descarga `uv` y Python 3.12 (requiere internet).

---

## 5. Pendientes no bloqueantes para `P-05b`

- `L02` LOW: la descarga automática de `uv` usa `latest` sin versión fija ni checksum verificado; endurecer antes de distribuir el instalador.
- `I01` INFO: `frontend/package.json` sigue en `0.1.0`; `I03` INFO: nomenclatura de banderas estáticas en el JSON del Tester.
- Tests de symlink omitidos en Windows sin permisos (2 skips); las junctions reales sí se probaron. Se ejecutarán en CI Linux.
- `pnpm audit` LOW dev y residuales heredados de IMP7–IMP19 + `F05-T05/T06` (`G-11`/`G-12`).

---

## 6. Firma

- Architect: `architect` (OpenCode Harness) · `2026-12-14`
- Datos sintéticos · Sin Docker · Sin LLM reales · `temporary/` intacto · Sin `git push`
