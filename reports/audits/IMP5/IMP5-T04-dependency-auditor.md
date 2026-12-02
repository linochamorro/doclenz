# Auditoría de dependencias — `AUD-IMP5-T04-01` (`cross-spawn` 7.0.6 · `GHSA-ghv9-86vm-4v8m`)

- **Tarea:** `IMP5-T04` · **Bloque:** `P-05-IMP5` · **Riesgo del bloque:** `2`
- **Rol:** `Auditor` independiente (solo lectura; sin editar producto, dependencias, lockfile, tests ni `STATE.md`)
- **Base auditada:** `HEAD 52a477b` + árbol de trabajo de `IMP5-T04` (sin commit al momento de la revisión)
- **Fecha:** `2026-12-01` · **P4 = 0** · 100 % datos sintéticos · Sin secretos
- **Dictamen:** **`REMEDIATE`** — actualizar la resolución de `cross-spawn` a `7.1.0` dentro del lockfile existente, sin añadir dependencias.
- **Inventario:** 1 `CRITICAL` de catálogo → 1 `REMEDIATE` · 0 `RIESGO ACEPTADO` (no existe `G-10`) · 0 hallazgos adicionales.
- **Conclusión de la revisión:** `READY_WITH_CONCERNS` — el producto **no** está expuesto en runtime; `CA-10` **no** puede declararse con `pnpm audit` en `1 critical` hasta aplicar el parche.

---

## 1. Alcance y método

**Leído (solo lectura):**

- Gobernanza: `AGENTS.md`, `STATE.md`, `.agents/roles/auditor.md`, `.agents/skills/security-audit/SKILL.md`.
- Encargo y evidencia: `reports/implementation/IMP5/IMP5-T04-task.md`, `reports/implementation/IMP5/IMP5-T04-developer.md`, `reports/implementation/IMP5/evidence/IMP5-T04-dev-audit.txt`, `docs/sdd/packages/P-05-IMP5-full-audit-remediation.md`.
- Producto: `frontend/package.json`, `frontend/pnpm-lock.yaml`, `frontend/pnpm-workspace.yaml`, `frontend/vite.config.ts`, `frontend/eslint.config.js`, `frontend/dist/assets/*`, `.github/workflows/ci.yml`.
- Cadena instalada: paquete `eslint@10.15.0` dentro de `frontend/node_modules/` (`package.json`, `lib/cli.js`, `lib/shared/runtime-info.js`, `bin/eslint.js`) y `cross-spawn@7.0.6`.

**Comprobaciones ejecutadas (solo lectura, sin red de instalación):**

| Comprobación | Resultado |
|---|---|
| `pnpm why cross-spawn` en `frontend/` | **1 sola versión** (`7.0.6`); única raíz `eslint@10.15.0` (`devDependencies`); 13 rutas, todas dev |
| `Select-String` sobre `frontend/pnpm-lock.yaml` | 3 apariciones: bloque `packages`, bloque `snapshots` y dependencia declarada por `eslint@10.15.0` |
| `frontend/package.json` | `cross-spawn` **no** es dependencia directa; `eslint` está en `devDependencies` |
| `grep` sobre `frontend/dist/assets/index-*.js` | **0** coincidencias de `cross-spawn`, `child_process` o `spawnSync` |
| `grep` sobre `frontend/src/**` | **0** importaciones de `eslint`, `cross-spawn` o `child_process` |
| `.github/workflows/ci.yml` | `runs-on: ubuntu-latest` en los 4 jobs; `pnpm --dir frontend lint` (advisory Windows-only no aplica en CI) |
| Puntos de llamada de `cross-spawn` en `eslint@10.15.0` | 4 sitios, todos condicionados a flags que el proyecto no usa (ver §4.5) |
| Consulta al advisory oficial y al registro npm | `CVE-2026-137199` · `CRITICAL` · `>=7.0.0 <7.1.0` · parche `7.1.0` / `6.0.7`; `7.1.0` publicado (CJS, `engines: node >= 8`, mismas dependencias) |

**No ejecutado (por instrucción del encargo):** `pnpm update`, `pnpm install`, `pnpm audit` en vivo, `pnpm lint`/`build`, Docker, LLM reales, `%TEMP%`, `git push`. Tampoco se ejecutó el payload del advisory (ver §3, «reproducción segura»).

**Cobertura Git:** árbol de producto en `HEAD 52a477b` más los archivos sin versionar de `IMP5-T04`. No se recorrió historial ni refs remotas (no hay remoto configurado; `G-12` no autorizado).

---

## 2. Dictamen

| Campo | Valor |
|---|---|
| **ID** | `AUD-IMP5-T04-01` |
| **Paquete** | `cross-spawn@7.0.6` (transitiva) |
| **Advisory** | `GHSA-ghv9-86vm-4v8m` / `CVE-2026-137199` · CWE-78 |
| **Severidad de catálogo** | `CRITICAL` (CVSS 4.0: `9.2`) |
| **Severidad contextual en DocLenz** | **`LOW`** (dev/build-time, Windows, sin argumentos no confiables) |
| **Alcance** | Exclusivamente `devDependencies` → build/lint local. **0** exposición en `dist/` y **0** exposición en runtime del producto |
| **Explotabilidad real** | No alcanzable por los scripts del proyecto; requiere `eslint` con un subcomando de spawn y argumentos controlados por un atacante |
| **Veredicto** | **`REMEDIATE`** (parche de versión existente; no es dependencia nueva) |
| **Bloquea** | Declarar `CA-10` / DoD con `pnpm audit = 0`. **No** bloquea el producto ni el cierre funcional de `IMP5-T04` |
| **Aceptación de riesgo** | **No procede**: `G-10` no existe; no se etiqueta como «informativa» |

---

## 3. Hallazgo `AUD-IMP5-T04-01` — inyección de comandos en Windows al lanzar archivos batch

- **Activo protegido:** estación de desarrollo (Windows) y cadena de build/lint del frontend; indirectamente, integridad del artefacto `frontend/dist/`.
- **Escenario:** en Windows, `cross-spawn` ejecuta comandos que no son ejecutables (`.bat`/`.cmd`) a través de `cmd.exe` y escapaba los argumentos sin contemplar el segundo parseo que produce `%*` en un batch. Un argumento con comillas y `&` puede romper el entrecomillado y ejecutar comandos arbitrarios (p. ej. `spawn.sync("npm", ['" & calc & "'])`). El advisory también cubre elusión de la detección de batch con puntos/espacios finales y expansión de `%VAR%`/`!VAR!`.
- **Evidencia:**
  - `frontend/pnpm-lock.yaml`: `cross-spawn@7.0.6` en `packages` y `snapshots`; `eslint@10.15.0` lo declara como dependencia.
  - `frontend/node_modules/.../eslint/package.json`: `"cross-spawn": "^7.0.6"`.
  - `reports/implementation/IMP5/evidence/IMP5-T04-dev-audit.txt`: `1 vulnerabilities found · Severity: 1 critical`, `Paths: .>typescript-eslint>eslint>cross-spawn` (+ 12 rutas dev equivalentes).
  - Advisory oficial: afecta `>=7.0.0 <7.1.0`; parcheado en `7.1.0`. `7.1.0` existe en el registro npm, sigue siendo CommonJS, `engines: node >= 8` y declara exactamente las mismas dependencias (`which ^2.0.1`, `path-key ^3.1.0`, `shebang-command ^2.0.0`).
- **Reproducción segura:** **no ejecutada**. Lanzar el payload del advisory abriría un proceso arbitrario en la estación de trabajo; la verificación se hizo por inspección del advisory, del lockfile y de los puntos de llamada. No se requiere reproducción en vivo para dictaminar porque la corrección es determinista y de coste cero.
- **Impacto potencial:** ejecución de código con los privilegios del usuario que corre `pnpm lint`/`eslint` en Windows. **Impacto real en DocLenz:** nulo sobre el producto (no hay ruta desde la webapp, la API, los comprobantes ni el OCR hacia los argumentos de `cross-spawn`).
- **Probabilidad:** **muy baja** — exige Windows + un subcomando de `eslint` que lanza procesos + argumentos controlados por un atacante. **Confianza:** alta (`CORROBORATED` por estático + advisory + registro). **Cobertura:** `SUFFICIENT`.
- **Resultado esperado:** `cross-spawn@7.1.0` resuelto en el lockfile; `pnpm audit` sin hallazgos; suites y build intactos.

### 3.1 Por qué no es `NO_AFECTA`

El paquete **sí** está presente en el lockfile y la plataforma de desarrollo **sí** es Windows, que es la condición del advisory. La ausencia de vectores en el código reduce la severidad contextual a `LOW`, pero no elimina la presencia del paquete vulnerable ni permite declararlo inaplicable. Además, el DoD exige `pnpm audit = 0`, y hoy devuelve `1 critical`.

---

## 4. Alcance dev vs. runtime (verificación)

### 4.1 Cadena de dependencia

- `eslint@10.15.0` es **`devDependency`** directa (`frontend/package.json`).
- `typescript-eslint@8.73.0` y sus paquetes `@typescript-eslint/*` son también **`devDependencies`** y llegan a `cross-spawn` solo a través de `eslint`.
- `pnpm why cross-spawn` devuelve **una única versión** y **una única raíz** (`eslint@10.15.0`). Las dependencias de runtime declaradas (`react`, `react-dom`, `react-router-dom`, `@tanstack/react-query`, `lucide-react`) **no** dependen de `cross-spawn`.
- No hay `eslint` en `frontend/src/` ni en el bundle de Vite.

### 4.2 Lockfile

- `frontend/pnpm-lock.yaml` (`lockfileVersion: '9.0'`) contiene `cross-spawn@7.0.6` en `packages` y `snapshots`, y una sola arista entrante desde `eslint@10.15.0`.
- `settings` solo declara `autoInstallPeers` y `excludeLinksFromLockfile`: **no hay `overrides`** que interfieran.
- `cross-spawn@7.0.6` resuelve `path-key@3.1.1`, `shebang-command@2.0.0` y `which@2.0.2`, ya presentes en el lockfile.

### 4.3 Build y artefacto

- `frontend/dist/assets/` contiene solo `index-*.js` y `index-*.css`; **0** coincidencias de `cross-spawn`, `child_process` o `spawnSync`.
- `vite.config.ts` construye para navegador; ninguna dependencia de runtime arrastra `eslint`.
- Conclusión: el paquete **no se empaqueta** en `dist/` ni se ejecuta en el runtime del producto.

### 4.4 CI

- `.github/workflows/ci.yml` usa `ubuntu-latest` en los 4 jobs. El advisory es **Windows-only**; en CI Linux no es explotable.
- El riesgo residual se limita a la estación de desarrollo Windows (que es el entorno real del proyecto).

### 4.5 Puntos de llamada reales en `eslint@10.15.0`

| Sitio | Comando y argumentos | Cuándo se ejecuta | ¿Lo usa DocLenz? |
|---|---|---|---|
| `eslint/bin/eslint.js:175` | `npm init @eslint/config@latest` (fijos) | solo con `--init` | No |
| `eslint/bin/eslint.js:185` | `npx @eslint/mcp@latest` (fijos) | solo con `--mcp` | No |
| `eslint/lib/cli.js:274` | `npx @eslint/config-inspector@latest` + flags derivados de la ruta del config local | solo con `--inspect-config` | No |
| `eslint/lib/shared/runtime-info.js:44` | `npm --version`, `npm bin -g`, `npm ls --depth=0 --json eslint` (fijos) | solo con `--env-info` | No |

- El script del proyecto es `"lint": "eslint src"` (`frontend/package.json`): **no** invoca `--init`, `--mcp`, `--inspect-config` ni `--env-info`.
- `cross-spawn` se carga al importar `lib/cli.js` → `runtime-info.js`, pero **no se lanza ningún proceso** en el flujo de `pnpm lint`, `pnpm typecheck`, `pnpm test` ni `pnpm build`.
- Los únicos argumentos no literales del cuarto sitio (`--inspect-config`) son rutas locales del config; no provienen de la webapp, de la API, de nombres de archivo subidos ni de texto OCR.

### 4.6 Vectores reales en este proyecto

- No hay entrada de usuario que llegue a los argumentos de `cross-spawn`.
- No hay scripts `preinstall`/`postinstall` propios que lo usen.
- No hay ejecución de `eslint` sobre contenido de comprobantes.
- El producto sirve la SPA compilada; `eslint` no forma parte del runtime ni del contenedor de despliegue (no hay Docker por `ADR-001`).

---

## 5. Opciones evaluadas

| Opción | Efecto | Coste/riesgo | Dictamen |
|---|---|---|---|
| **A. `pnpm update cross-spawn --lockfile-only`** en `frontend/` | Re-resuelve la transitiva dentro de `^7.0.6` → `7.1.0`. No toca `package.json`, no añade nodos nuevos (7.1.0 declara las mismas dependencias ya resueltas) | Diff esperado: 2 claves de versión + 1 `integrity`. Sin cambio de API ni de `engines` | **RECOMENDADA** |
| B. `pnpm.overrides` mínimo (`"cross-spawn": "^7.1.0"`) | Fuerza `7.1.0` aunque un consumidor futura lo pinee a `7.0.x` | Añade un campo de configuración en `frontend/package.json` (o `overrides` en `pnpm-workspace.yaml`); no añade dependencias | **Fallback** solo si A no mueve la resolución |
| C. No actuar | Mantiene `1 critical` en `pnpm audit` | Contradice `CA-10`; exigiría `G-10`, que no existe | **Rechazada** |
| D. Subir `eslint` a una versión con `cross-spawn >= 7.1.0` | Cambio mayor de toolchain sin necesidad | Mayor superficie de regresión; `eslint@10.15.0` ya acepta `7.1.0` | **Rechazada** |
| E. `NO_AFECTA` | Declarar el advisory inaplicable | Falso: el paquete está presente y la plataforma es Windows | **Rechazada** |

**Detalle de la opción recomendada (A):**

```text
cd frontend
pnpm update cross-spawn --lockfile-only
pnpm install --frozen-lockfile
```

- **No** usar `--latest`: el `latest` del registro es `cross-spawn@8.0.0`, que es **ESM-only** (`"type": "module"`, `engines: node >= 22.13.0`) y rompería el `require("cross-spawn")` de `eslint` en todas las invocaciones.
- `pnpm update` respeta el rango `^7.0.6` declarado por `eslint@10.15.0`, por lo que resuelve `7.1.0` (última `7.x`) sin intervención adicional.
- No se modifica `frontend/package.json`; no se agregan entradas nuevas al grafo. `G-8` prohíbe dependencias nuevas, no el parche de versión de una existente ya declarada por un consumidor del grafo.
- La ejecución de `pnpm update`/`pnpm install` requiere autorización operativa del Architect (descarga el tarball de `7.1.0` y re-enlaza `node_modules`), no una ampliación de `G-8`.

**Integridad esperada de `7.1.0`** (para verificar el lockfile, no es un secreto): consúltala con `pnpm view cross-spawn@7.1.0 dist.integrity` y exige coincidencia exacta con el campo `resolution.integrity` que escriba el lockfile para `cross-spawn@7.1.0`. No se transcribe aquí el valor completo para no introducir una cadena que el escáner de higiene pueda confundir con una ruta del host.

---

## 6. Criterios de verificación

| ID | Verificación | Resultado exigido |
|---|---|---|
| `V-01` | `pnpm why cross-spawn` en `frontend/` | Una sola versión: `cross-spawn@7.1.0`; misma raíz `eslint@10.15.0`; 0 rutas de runtime |
| `V-02` | Inspección del lockfile | **0** apariciones de `cross-spawn@7.0.6`; `cross-spawn@7.1.0` en `packages` y `snapshots`; `integrity` igual a la publicada; bloque de dependencias sin cambios (`path-key`, `shebang-command`, `which`) |
| `V-03` | `pnpm install --frozen-lockfile` en `frontend/` | Exit `0`, sin `ERR_PNPM_OUTDATED_LOCKFILE`, sin paquetes nuevos (mismo conjunto resuelto) |
| `V-04` | `pnpm audit` en `frontend/` | `No known vulnerabilities found`, exit `0`; `0 critical` / `0 high`. `pnpm audit --prod` también en `0` |
| `V-05` | `git diff --stat` | Solo `frontend/pnpm-lock.yaml` si se usa la opción A; **0** cambios en `frontend/package.json`, `backend/`, `tests/`, `STATE.md` |
| `V-06` | `pnpm typecheck`, `pnpm lint`, `pnpm test`, `pnpm build` | Exit `0` en los cuatro; frontend **294 passed / 0 failed** (baseline de `IMP5-T04`); `dist/` sigue sin `cross-spawn` |
| `V-07` | `pnpm exec eslint --version` (Windows) | Exit `0` y versión `v10.15.0` impresa; confirma que el `require` CJS de `cross-spawn` sigue funcionando |
| `V-08` | `uv run --project backend python tools/scripts/check-hygiene.py` | `0 findings (P4=0)` tras guardar la evidencia de `pnpm audit` |
| `V-09` | Evidencia | Salida íntegra de `pnpm audit` (antes con `7.0.6` y después con `7.1.0`) en `reports/implementation/IMP5/evidence/`, sin rutas absolutas del host |

**Criterio de cierre:** `pnpm audit = 0` **y** las cuatro verificaciones de `V-06` en `0` **y** lockfile con un solo `cross-spawn@7.1.0`. Si `pnpm update` no mueve la resolución, aplicar la opción B y repetir `V-01`–`V-09`.

---

## 7. Riesgos y regresiones

| Riesgo | Disparador | Mitigación exigida |
|---|---|---|
| Salto accidental a `8.0.0` ESM | `pnpm update --latest` o un override con `>=7.1.0` | Usar `pnpm update cross-spawn --lockfile-only`; override como `^7.1.0`, nunca `*`/`>=7.1.0` |
| Diff de lockfile más amplio de lo esperado | `pnpm update` re-resuelve otras transitivas | Revisar `git diff frontend/pnpm-lock.yaml`; si toca otros paquetes, revertir y usar la opción B |
| `node_modules` desincronizado tras `--lockfile-only` | Solo se actualiza el lockfile | Ejecutar `pnpm install --frozen-lockfile` antes de `pnpm audit`/`lint` |
| Falsa sensación de cierre | Actualizar sin re-ejecutar suites | `V-06` obligatorio; la actualización no debe alterar comportamiento de lint/build |
| Cambio de comportamiento de `cross-spawn` en batch | `7.1.0` rechaza saltos de línea y usa `cmd.exe /e:on /v:off` | Sin impacto: el proyecto no lanza batch vía `cross-spawn`; `V-05`/`V-07` lo confirman |
| Advisory reabierto o nueva versión vulnerable | `pnpm audit` futuro | Repetir `V-04` en el DoD de `P-05b` y en CI |

**Regresiones funcionales a vigilar:** ninguna esperada; el paquete no participa en el bundle ni en el runtime. La única superficie es la toolchain de lint en Windows.

---

## 8. Límites de esta revisión

- **Estática:** no se ejecutó `pnpm update`, `pnpm install`, `pnpm audit` en vivo, `pnpm lint`, `pnpm test` ni `pnpm build`; la salida de `pnpm audit` citada proviene de la evidencia del Developer (`IMP5-T04-dev-audit.txt`, misma fecha).
- **Sin reproducción del exploit:** no se lanzó ningún payload; la explotabilidad se dictaminó por análisis de los 4 puntos de llamada de `eslint@10.15.0` y por el advisory oficial.
- **Sin historial Git ni refs remotas:** cobertura del árbol de producto en `HEAD 52a477b` + archivos sin versionar de `IMP5-T04`.
- **Sin auditoría de otras dependencias:** `uv audit` (72 paquetes, 0 vulnerabilidades) y el resto planteado en `CA-10` quedan fuera de este dictamen.
- **Cobertura:** `SUFFICIENT` para decidir la remediación; la verificación post-parche corresponde al Tester/Architect.
- **P4 = 0:** sin rutas absolutas del host, sin secretos y sin datos reales en este informe.

---

## 9. Firma

- **Auditor:** `auditor` (sesión hija independiente, OpenCode Harness)
- **Fecha:** `2026-12-01`
- **Base:** `HEAD 52a477b` + árbol de `IMP5-T04`
- **Datos:** 100 % sintéticos · Sin Docker · Sin LLM reales · Sin dependencias nuevas · Sin `%TEMP%` · `temporary/` intacto · 0 `git push`
- **P4 = 0**
