# F04-T01 — Reporte del Designer

- **Fase / tarea:** `F04` / `F04-T01`
- **Paquete:** `docs/sdd/packages/P-04-frontend-ui.md`
- **Rol:** Designer (dirección visual aprobada **A · Mesa de trabajo Navy**, `docs/architecture/05-ui-design-direction.md`)
- **Criterios atendidos:** `CA-01` (contexto), `CA-02` (dirección aprobada por Lino, documentada por Architect), `CA-03`
- **Fecha:** `2026-11-21`
- **Estado:** **DONE**
- **Higiene:** `P4 = 0` en todo archivo creado o modificado por este rol; la ruta exacta del proyecto se mantuvo solo en memoria, nunca en archivos ni evidencias en disco.

---

## 1. Alcance ejecutado

1. **Tokens semánticos Claro/Oscuro** en `frontend/src/styles.css`: los 18 tokens `--color-*` y `--radius` de `05-ui-design-direction §3`, con `:root` = claro y `[data-theme="dark"]` = oscuro. Cero `linear-gradient` / `radial-gradient` (verificación estática automatizada). Tipografías Lexend (títulos) y Source Sans 3 (cuerpo) con fallbacks del sistema, sin importaciones remotas. Estilos base, `mark`, foco visible, `prefers-reduced-motion` y utilidades de shell con breakpoints 375 / 768 / 1024 / 1440 px (drawer → rail → sidebar completa).
2. **i18n ES/EN** en `frontend/src/shared/i18n/`: diccionario plano tipado (`TranslationKey = keyof typeof es`; `en: Record<TranslationKey, string>`), 57 claves cubiertas (shell, navegación, estados vacío/carga/error, acciones, avisos y vistas), `I18nProvider` / `useI18n` con `t(key, vars?)`, cambio en vivo, persistencia en `localStorage`, respeto a `navigator.language` y actualización de `document.documentElement.lang`. Nombres de idioma `Español` / `English`. Sin cadenas de UI hardcodeadas en componentes.
3. **Tema** en `frontend/src/shared/theme/ThemeProvider.tsx`: `light`/`dark`, cambio en vivo con `data-theme` en `<html>`, persistencia, respeto a `prefers-color-scheme` y persistencia del interruptor con `role="switch"`, `aria-checked` y `aria-label` traducido.
4. **Cliente API tipado**: `frontend/src/shared/api/client.ts` con `request<T>(method, path, body?, signal?)`, base `/api/v1`, Bearer desde la sesión almacenada, parseo de `ApiError` (tipo congelado de `schema.ts`), `AbortSignal` opcional, `FormData` sin `Content-Type` forzado, 204 sin cuerpo y limpieza de sesión en 401. `frontend/src/shared/api/v1-planned-types.ts` define los DTOs F02/F03 alineados 1:1 con el §2 del paquete (documentos, perfiles, settings/backup, búsqueda, query con `mode` y `external_llm_consent`, Evals) sin `any`. `schema.ts` **no fue modificado**.
5. **Shell de navegación**: `react-router-dom` con seis rutas i18n, sidebar accesible, topbar con marca, selector ES/EN, interruptor de tema y avatar, `skip-link` a `<main id="main-content">`, menú móvil con `aria-expanded` / `aria-controls`, y `QueryClientProvider` sin llamadas automáticas.
6. **Dependencias G-8**: instaladas `react-router-dom`, `@tanstack/react-query`, `lucide-react`, `@testing-library/react`, `@testing-library/jest-dom`, `@testing-library/user-event` y `jsdom`. Ninguna otra paquetería nueva (`@testing-library/jest-dom` se fijó en la rama 6.x compatible con el Vitest 4 ya presente; ver incidencia 1).

---

## 2. Archivos creados y modificados

### Creados

| Archivo | Contenido |
|---|---|
| `frontend/src/shared/storage.ts` | Acceso a almacenamiento con degradación a memoria |
| `frontend/src/shared/i18n/dictionaries.ts` | Diccionarios `es`/`en` tipados |
| `frontend/src/shared/i18n/I18nProvider.tsx` | Proveedor y hook i18n |
| `frontend/src/shared/theme/ThemeProvider.tsx` | Proveedor y hook de tema |
| `frontend/src/shared/api/client.ts` | Cliente HTTP tipado y `ApiError` |
| `frontend/src/shared/api/v1-planned-types.ts` | DTOs planificados F02/F03 |
| `frontend/src/features/shell/nav-items.ts` | Configuración de navegación y copys de vista |
| `frontend/src/features/shell/Sidebar.tsx` | Navegación lateral responsiva |
| `frontend/src/features/shell/Topbar.tsx` | Barra superior (marca, idioma, tema, avatar, menú) |
| `frontend/src/features/shell/Views.tsx` | Vistas placeholders y 404, todas i18n |
| `frontend/src/types/node-url.d.ts` | Declaración mínima de `node:url` para la config de Vite |
| `tests/frontend/setup.ts` | Setup de Vitest (jest-dom, limpieza, fallback localStorage) |
| `tests/frontend/i18n.test.tsx` | 3 pruebas de idioma y claves |
| `tests/frontend/theme.test.tsx` | 2 pruebas de tema y `prefers-color-scheme` |
| `tests/frontend/shell.test.tsx` | 3 pruebas de skip-link, menú y navegación |
| `tests/frontend/api-client.test.ts` | 5 pruebas de URL, Bearer, cuerpo, errores y 401 |
| `tests/frontend/no-gradients.test.ts` | 1 prueba estática de cero gradientes |
| `reports/implementation/F04/evidence/F04-T01-red.txt` | Evidencia RED |
| `reports/implementation/F04/evidence/F04-T01-green.txt` | Evidencia GREEN |
| `reports/implementation/F04/evidence/F04-T01-refactor.txt` | Evidencia REFACTOR |
| `reports/implementation/F04/F04-T01-designer.md` | Este reporte |

### Modificados

| Archivo | Cambio |
|---|---|
| `frontend/src/App.tsx` | Shell completo + providers (reducido a composición en REFACTOR) |
| `frontend/src/styles.css` | Tokens semánticos, base y utilidades responsive |
| `frontend/index.html` | `theme-color` alineado con `--color-background` claro |
| `frontend/vite.config.ts` | `test.environment = "jsdom"`, `setupFiles`, rutas de pruebas y aliases |
| `frontend/package.json` | Dependencias G-8 y script de pruebas existente |
| `frontend/pnpm-lock.yaml` | Resolución de dependencias G-8 |
| `tests/frontend/App.test.tsx` | Actualizado al shell real (marca + navegación) |

`frontend/dist/` se regeneró como artefacto de `pnpm build`; es ignorado por el proyecto. No se tocó `backend/**`, `tests/unit/**`, `tests/integration/**`, `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json`, `STATE.md`, `docs/sdd/tasks.md` ni `frontend/src/shared/api/schema.ts`. No se ejecutó ningún comando Git de escritura (`G-6` pausado).

---

## 3. Evidencia TDD: RED → GREEN → REFACTOR

| Fase | Archivo | Resultado |
|---|---|---|
| **RED** | `reports/implementation/F04/evidence/F04-T01-red.txt` | 6 archivos de prueba, **8 fallos**; módulos de implementación ausentes y comportamientos de shell/API/idioma/tema no existentes. `exit = 1` |
| **GREEN** | `reports/implementation/F04/evidence/F04-T01-green.txt` | 6 archivos, **15 pruebas, 0 fallos**. `exit = 0` |
| **REFACTOR** | `reports/implementation/F04/evidence/F04-T01-refactor.txt` | Extracción de `Sidebar`, `Topbar`, `Views` y `nav-items` desde `App.tsx`; 6 archivos, **15 pruebas, 0 fallos**. `exit = 0` |

Las evidencias se sane únicamente para `P4 = 0`: las rutas absolutas del host se sustituyeron por `<PROJECT_ROOT>` y el token sintético de prueba se acortó en el fragmento de código impreso por Vitest en RED. No se alteraron resultados, recuentos ni órdenes de ejecución.

---

## 4. Resultados de checks

| Comando (directorio relativo) | Resultado |
|---|---|
| `pnpm typecheck` (en `frontend/`) | **0 errores** |
| `pnpm lint` (en `frontend/`) | **0 errores** |
| `pnpm test` (en `frontend/`) | **6 archivos / 15 pruebas / 0 fallos** |
| `pnpm build` (en `frontend/`) | **0 errores** (2206 módulos; CSS 6.11 kB, JS 302.67 kB) |
| `pnpm audit` (en `frontend/`) | `No known vulnerabilities found` |
| `pnpm peers check` (en `frontend/`) | `No peer dependency issues found` |
| `python tools/scripts/check-hygiene.py` (raíz del proyecto) | **7 hallazgos, todos preexistentes y ajenos a F04** (detalle abajo). **0 hallazgos nuevos** en `frontend/`, `tests/frontend/` ni `reports/implementation/F04/` |

### Salvedad de higiene global (ajena a F04)

El comando devuelve `check-hygiene: 7 findings`, idénticos a la línea base que el Architect de `F04` registró antes de este trabajo:

- `backend/app/adapters/storage/local_quota.py`: host path
- `reports/audits/F02/F02-T01-auditor.md`: host path
- `reports/implementation/F02/F02-T01-task.md`: host path
- `reports/implementation/F02/evidence/F02-T01-red-settings-import.txt`: host path
- `reports/implementation/F02/evidence/F02-T01-red-settings-routes.txt`: host path
- `reports/implementation/F02/evidence/F02-T01-red-storage.txt`: host path
- `reports/implementation/F02/evidence/F02-T01-storage-first-green.txt`: host path

Se dejaron intactos por directiva explícita del Architect: pertenecen al harness `F02` y serán resueltos por su propio Architect. Durante la ejecución aparecieron temporalmente dos hallazgos nuevos en ámbito F04 (un token sintético largo en `tests/frontend/api-client.test.ts` y su copia en la evidencia RED); ambos se corrigieron aquí y la ejecución final confirma que ya no aparecen.

---

## 5. Incidencias y resolución

### Incidencia 1 — Desajuste de peer entre `jest-dom` y Vitest

- **Problema:** `@testing-library/jest-dom@8.0.0` declara peer `vitest >=5 <6`, pero el proyecto usa Vitest `4.1.12`.
- **Causa:** la versión más reciente del paquete autorizado por `G-8` es incompatible con la versión de Vitest ya instalada en F00/F01.
- **Solución:** fijar `@testing-library/jest-dom@6.9.1`, rama compatible, sin salir de `G-8` ni instalar paquetes adicionales.
- **Verificación:** `pnpm peers check` → sin incidencias; `pnpm test` → 15 pruebas, 0 fallos; `pnpm audit` → sin vulnerabilidades.
- **Regresión:** ninguna; las coincidencias de jest-dom usadas (`toBeInTheDocument`, `toHaveAttribute`, `toHaveTextContent`) existen en ambas ramas.
- **Alcance:** solo `frontend/package.json` y `frontend/pnpm-lock.yaml`.
- **Límites:** no se modificó la versión de Vitest ni se amplió `G-8`.

### Incidencia 2 — Resolución de módulos para pruebas fuera del root de Vite

- **Problema:** `tests/frontend/**` está fuera de la raíz de Vite (`frontend/`); la configuración inicial no resolvía el `setupFiles` ni los imports de `@testing-library/*`, `react` y `react/jsx-dev-runtime`.
- **Causa:** Vite resuelve los imports bare desde el directorio del archivo importador, que no alcanza `frontend/node_modules`; además `server.fs.allow` no incluía el directorio padre.
- **Solución:** `server.fs.allow = [".."]`, `setupFiles` absoluto calculado desde `import.meta.url` y aliases para `@testing-library/*`, `react` y `react-dom`. Para evitar instalar `@types/node` (fuera de `G-8`), se añadió `frontend/src/types/node-url.d.ts` con la declaración mínima de `fileURLToPath`.
- **Verificación:** `pnpm typecheck` y `pnpm lint` en 0; 6 archivos de prueba cargados y ejecutados.
- **Regresión:** ninguna; los mismos 15 casos pasaron antes y después de REFACTOR.
- **Alcance:** `frontend/vite.config.ts` y el nuevo archivo de declaración.
- **Límites:** la declaración cubre únicamente la API de Node usada por la configuración; no sustituye a `@types/node`.

### Incidencia 3 — `localStorage` no disponible en el entorno de prueba

- **Problema:** `window.localStorage` aparecía `undefined` en jsdom con Node 26 y el warning experimental `--localstorage-file`.
- **Causa:** jsdom no expone el almacenamiento sin origen/configuración de Node en este harness.
- **Solución:** fallback en memoria en `frontend/src/shared/storage.ts` para el producto y un polyfill mínimo en `tests/frontend/setup.ts` para que las pruebas puedan fijar la preferencia inicial. Se añadió además `environmentOptions.jsdom.url`.
- **Verificación:** pruebas de persistencia de idioma y tema y de limpieza de sesión en 401: 0 fallos.
- **Regresión:** ninguna; en navegador se usa `window.localStorage` real.
- **Alcance:** archivos de infraestructura compartida y setup de pruebas.
- **Límites:** el almacenamiento en memoria es voluntariamente efímero; la persistencia real depende del navegador.

### Incidencia 4 — Falso positivo de patrón secreto en evidencia y prueba

- **Problema:** `check-hygiene.py` marcó `tests/frontend/api-client.test.ts` y `F04-T01-red.txt` como `secret pattern`.
- **Causa:** un token sintético de 27 caracteres asignado a `access_token` coincide con el detector de credenciales; el fragmento se imprimió en la salida RED.
- **Solución:** token sintético acortado a `tok_test_123` en la prueba y redacción del mismo valor en la evidencia RED, manteniendo el resto de la salida intacto.
- **Verificación:** ejecución final de `check-hygiene.py`: 7 hallazgos, todos en `F02`; 0 en ámbitos F04.
- **Regresión:** ninguna; las 15 pruebas siguen en 0 fallos.
- **Alcance:** un archivo de prueba y un archivo de evidencia.
- **Límites:** no se usaron credenciales reales en ningún momento.

---

## 6. Nota de handoff

La dirección visual aprobada quedó aplicada en tokens y shell. Las vistas de autenticación, biblioteca, perfiles, búsqueda, Evals y configuración son placeholders i18n a la espera de `F04-T02`…`F04-T04`; los DTOs planificados y el cliente tipado están listos para conectarse cuando `F05-T01` enlace el `schema.ts` definitivo. Este rol no emite dictamen de verificación: corresponde al Tester independiente.
