# F04-T04 — Auditoría independiente de seguridad (CA-09)

- **Fase / tarea:** `F04` / `F04-T04` · **Riesgo:** 2 · **Rol:** Auditor independiente
- **Fecha:** `2026-11-21` · **Modo:** append-only · **P4 = 0** (ninguna ruta absoluta del host en este informe)
- **Superficie:** frontend React/TS (`frontend/src/**`), contrato F01 y gates vigentes
- **Conclusión:** **`NOT_READY`** — el gate de higiene (`check-hygiene.py`) está en **1 hallazgo** y, por tanto, `CA-10`/DoD no puede cerrarse en este instante. El hallazgo está en evidencia de **Harness 1 (F02)**, fuera del ámbito de escritura de `F04`. Los controles de `CA-09` sobre `frontend/` no presentan bloqueantes: **sin XSS, sin `CRITICAL`/`HIGH` en dependencias, cero gradientes, RBAC visual coherente y accesibilidad básica presente**, con tres mejoras menores y una observación de cobertura.

## 0. Resumen ejecutivo

| Ítem | Resultado |
|---|---|
| Hallazgos `CRITICAL` / `HIGH` | **0 / 0** |
| Hallazgos `MEDIUM` / `LOW` / `INFO` | **1 / 3 / 1** (5 en total) |
| `pnpm audit` (reejecutado) | **`No known vulnerabilities found`** — 0 hallazgos; sin `CRITICAL`/`HIGH`; **no** se etiquetó nada como «informativo» para eludir dictamen |
| `check-hygiene.py` (reejecutado) | **`FAIL`, 1 finding** (`host path`) en evidencia de F02 → **P4 ≠ 0** |
| `schema.ts` (reejecutado) | `git diff --exit-code = 0` — contrato F01 intacto |
| Cobertura Git | `HEAD` + índice + árbol de trabajo; **sin** refs/historial (G-6 pausado, solo lectura) |
| Bloqueante real | **SÍ** — el finding de higiene; debe ser derivado por Architect al responsable de F02, **no** corregido por este Auditor ni por el Designer de F04 |
| `RIESGO ACEPTADO` | **Ninguno declarado.** Sin ID `G-10`; todas las recomendaciones son `REMEDIATE` o `DEFER` |

---

## 1. Entrada, alcance y autoridad

**Fuentes leídas:** `AGENTS.md`, `STATE.md` (solo lectura), `.agents/roles/auditor.md`, `docs/sdd/packages/P-04-frontend-ui.md` (`CA-09`), `docs/sdd/spec.md` §4–5, `docs/architecture/05-ui-design-direction.md`, `docs/architecture/04-api-and-component-contract.md`, `reports/implementation/F04/F04-T04-task.md`, `reports/implementation/F04/F04-T04-designer.md`, `reports/implementation/F04/evidence/F04-T04-qa-browser.md`.

**Skills cargadas y aplicadas:** `security-audit` (+ `references/security-lenses.md`: lentes *identidad y sesión*, *autorización y aislamiento*, *entradas/salidas y archivos*, *secretos*, *dependencias y configuración*); `browser-qa` y `impeccable` leídas para declarar cobertura no ejecutada (sin motor instalado, sin navegador).

**Activos, actores, fronteras y datos:**
- **Activos protegidos:** sesión/token de acceso, contenido documental y fragmentos/CAMPOs renderizados, visibilidad de acciones administrativas, integridad del repositorio y del contrato congelado.
- **Actores:** `admin`, `user` (máx. 4 cuentas), visitante anónimo. **Frontera de confianza:** el backend (F01/F02/F03) es autoridad; la UI solo ejerce control visual.
- **Datos:** DTOs congelados de F01 (`schema.ts`) y tipos planificados (`v1-planned-types.ts`); sin datos privados reales ni credenciales en el entorno de auditoría.
- **Entorno/autorización:** `G-5` (LLM) y `G-7` (Docker) no autorizados → no se_llamaron APIs externas; `G-6` pausado en escritura → solo `git status`/`diff`/`rev-parse`; sin `%TEMP%`, sin Git de escritura, sin corrección de código.

---

## 2. Controles comprobados

### 2.1 XSS y renderizado seguro — **control presente, no ejecutado en navegador**
- `SafeHighlight.tsx` construye nodos React (`<mark>`/`<Fragment>`) y escapa regex con `escapeRegExp`; **no** hay HTML crudo. `CitationLink.tsx` compone `href` con `encodeURIComponent(documentId)` y valores numéricos para `page`/`chunk`; `title`, `snippet`, `answer`, `provider` y valores de campos se renderizan como **texto** en `ResultCard.tsx`, `QueryPanel.tsx`, `DocumentView.tsx`, `SearchView.tsx`.
- Escaneo estático sobre `frontend/src/**`: **0 coincidencias** de `dangerouslySetInnerHTML`, `innerHTML`, `outerHTML`, `javascript:`, `onerror=`/`onclick=`/`onload=`, `eval(`/`new Function`, `insertAdjacentHTML`, `document.write`. Sin concatenación de HTML.
- Evidencia de apoyo (no reejecutada por este Auditor): `tests/frontend/t03-safe-highlight.test.tsx` renderiza un payload hostil sintético y afirma que no aparece `<script>` ni atributos de evento y que el texto se conserva literalmente; el reporte del Designer registra la suite en verde (69/69). **Evidencia: `CORROBORATED`** (código + prueba persistente + reporte), **no `REPRODUCED`** por mí: no ejecuté `vitest`.
- Conclusión: no se identificó vector de XSS en la superficie auditada. Cobertura **`LIMITED`** (sin navegador real ni payload en DOM real).

### 2.2 Sesión, CSRF y Origin — **control presente**
- `client.ts` lee `doclenz.session` desde `storage.ts`, envía `Authorization: Bearer …` y **limpia la sesión en 401**; `hooks.ts` usa `writeSession`/`clearSession` coherentes. `LoginResponse` contiene solo `access_token`, `expires_in` y `token_type?`: **no** hay refresh token ni secreto adicional persistido. Sin `console.log` de tokens/contraseñas en los archivos revisados.
- No se desactivaron verificaciones: no hay `credentials: "include"`, `withCredentials`, `mode: "no-cors"` ni `verify=false`. El `fetch` usa el default `same-origin`, compatible con el contrato F01 (cookie `HttpOnly` + `SameSite=Lax` **o** Bearer). Al ser Bearer por cabecera, no se requiere token CSRF; la superación vía ancla se registra como observación `INFO-01`.
- Prueba persistente `tests/frontend/api-client.test.ts` cubre cabecera Bearer (token sintético de fixture, no valor real) y limpieza ante 401; **no reejecutada** por este Auditor. Cobertura **`LIMITED`**.

### 2.3 RBAC visual — **control presente**
- `rbac.ts` implementa `isAdmin`, `canDeleteDocument` (admin siempre; `user` solo si `uploaded_by === user.id`), `canEditProfiles`, `canRunEvals`, `canManageTeam`, `canManageSystem` y `canAddTeamMember` (tope 4). Uso confirmado en `DocumentView.tsx` (botón eliminar), `ProfilesView.tsx`, `EvalsView.tsx`, `TeamView.tsx`, `SettingsView.tsx` (pestaña Sistema) y `Sidebar.tsx` (ítems `adminOnly`). Anónimo (`null`) no otorga permisos.
- Se respeta que **el backend refuerza**; la UI es control visual, no autoridad. No se encontró ruta alternativa que muestre acciones admin a `user` en el código revisado. Cobertura **`LIMITED`** (estática; sin ejecución con roles reales).

### 2.4 Cero gradientes — **control presente (`REPRODUCED`)**
- `grep` sobre `frontend/src/**` para `linear-gradient|radial-gradient`: **0 coincidencias**. `styles.css` usa superficies planas y bordes de 1 px. `tests/frontend/no-gradients.test.ts` persiste la restricción (no reejecutado por mí). Cumple `CA-03`/Dirección A.

### 2.5 Accesibilidad básica — **control presente con dos mejoras menores**
- Skip-link (`App.tsx`, `.skip-link:focus`), `:focus-visible` con contorno de 2 px, `prefers-reduced-motion` global, `<html lang="es">`, `aria-current="page"`, `th scope="col"`, `role="status"/"alert"/"note"`, `role="tablist"/"tab"/"tabpanel"` con `aria-selected`/`aria-controls`/roving `tabIndex` y flechas/Home/End, diálogos con `role="alertdialog"`/`role="dialog"` + `aria-modal` + `aria-labelledby`.
- **Contraste recalculado por este Auditor** (WCAG 2.x, fórmula de luminancia sRGB): **21/21 pares >= 4.5:1**. Incluye `foreground/background` 17.06:1 y 17.09:1; `accent` sobre superficie 5.93:1 claro / 7.97:1 oscuro; `warning` 5.02:1; `success` 5.48:1; `destructive` 4.83:1 claro / 6.18:1 oscuro; `mark` 14.63:1 / 8.24:1. Evidencia: `reports/implementation/F04/evidence/F04-T04-auditor-contrast.txt`. **Evidencia: `REPRODUCED`** para el cálculo; **no** medido en navegador.

### 2.6 Dependencias — **control presente (`REPRODUCED`)**
- `pnpm audit` reejecutado desde `frontend/`: `No known vulnerabilities found`. **No hay hallazgos `CRITICAL`/`HIGH`**, por lo que no se requiere dictamen contextual de explotabilidad. No se usó la etiqueta «informativo» para minorar ningún hallazgo.

### 2.7 Higiene, P4 y contrato congelado
- `check-hygiene.py` reejecutado desde la raíz: **`FAIL`, 1 finding** → **P4 ≠ 0** (detalle en `AUD-F04-T04-01`).
- `git diff --exit-code -- frontend/src/shared/api/schema.ts`: **salida vacía, exit 0** → `schema.ts` sin modificar.
- **Cobertura Git:** se examinaron `HEAD` (abreviado `99de5fd…`), índice y árbol de trabajo (`git status --short`). **No** se escanearon refs ni historial: `G-6` está pausado en escritura y el acceso fue de solo lectura. No se hicieron `add`/`commit`/`push`.

---

## 3. Hallazgos

### `AUD-F04-T04-01` — Higiene pública rota por ruta absoluta del host en evidencia de F02
- **Severidad:** `MEDIUM` (bloquea gate de higiene/DoD; sin exposición de secretos). **Recomendación:** `RECOMENDACIÓN: REMEDIATE` (por el responsable de **F02**, derivado por Architect; **no** `G-10`).
- **Activo:** integridad del repositorio y política `G-6b`/`P4 = 0`.
- **Escenario:** al ejecutar `python tools/scripts/check-hygiene.py` desde la raíz, el detector marca una ruta absoluta del host dentro de un valor `WindowsPath(...)` en la línea 151 de `reports/implementation/F02/evidence/F02-T02-red-api-router.txt`. El archivo pertenece al **Harness 1 (F02)** y queda fuera del ámbito de escritura de `F04`.
- **Evidencia:** `REPRODUCED` (salida real: `FAIL: reports/implementation/F02/evidence/F02-T02-red-api-router.txt: host path` · `check-hygiene: 1 findings` · exit 1). No se reproduce el valor absoluto en este informe. Detalle curado en `reports/implementation/F04/evidence/F04-T04-auditor-checks.txt`.
- **Reproducción segura:** ejecutar solo el script de higiene desde la raíz del proyecto; no imprimir ni copiar la línea original.
- **Impacto:** `P4 ≠ 0` impide cerrar `CA-10`/DoD y contradice la regla de higiene pública vigente; `G-6b` abierto **no** exime del `P4 = 0`.
- **Probabilidad:** cierta (observada en la ejecución). **Confianza:** alta. **Cobertura:** `SUFFICIENT` para la detección (no se auditió el resto del archivo).
- **Resultado esperado:** sustituir la raíz del host por `<PROJECT_ROOT>` en esa evidencia (o regenerarla curada), reejecutar `check-hygiene.py` hasta `0 findings` y registrar la corrección en los reportes de F02. **Este Auditor no la corrige.**

### `AUD-F04-T04-02` — Token de sesión en `localStorage` (sin `HttpOnly`)
- **Severidad:** `LOW`. **Recomendación:** `DEFER` (revisar si el servicio sale de loopback; **no** es `RIESGO ACEPTADO`).
- **Activo:** sesión/token de acceso (`doclenz.session`).
- **Escenario:** `writeSession` guarda el `LoginResponse` completo en almacenamiento web (`storage.ts` con fallback en memoria); un XSS futuro de mismo origen podría leer `access_token`. No se encontró XSS actual (§2.1).
- **Evidencia:** `CORROBORATED` (lectura de `client.ts`/`storage.ts`/`schema.ts`), **no ejecutado** en navegador.
- **Reproducción segura:** inspección estática; no se extrajo ni imprimió token real.
- **Impacto:** secuestro de sesión **si** se introdujera un vector XSS; mitigado por no existir hoy y por ser aplicación local.
- **Probabilidad:** baja. **Confianza:** alta. **Cobertura:** `LIMITED`.
- **Resultado esperado:** mantener el Bearer permitido por el contrato F01; si se expone fuera de loopback, preferir cookie `HttpOnly` + `SameSite=Lax` con CSRF acorde. Control verificado: limpieza en 401 y ausencia de secretos en logs.

### `AUD-F04-T04-03` — Diálogos `aria-modal` sin *focus trap*
- **Severidad:** `LOW`. **Recomendación:** `RECOMENDACIÓN: REMEDIATE` (no bloqueante para `CA-09` básico).
- **Activo:** navegación por teclado y confinamiento de foco en `DocumentView.tsx` (*alertdialog* de borrado) y `SystemTab.tsx` (diálogo de respaldo).
- **Escenario:** ambos diálogos focalizan el contenedor y cierran con `Escape`, pero no atrapan `Tab`; el foco puede abandonar el modal hacia el fondo. El propio `F04-T04-qa-browser.md` lo declara como no implementado.
- **Evidencia:** `CORROBORATED` (código + declaración del Designer).
- **Reproducción segura:** revisión estática; sin navegador (no se ejecutó).
- **Impacto:** desorientación de usuarios de teclado/lector de pantalla;no expone datos ni autoriza acciones.
- **Probabilidad:** media para usuarios de teclado. **Confianza:** alta. **Cobertura:** `LIMITED`.
- **Resultado esperado:** atrapar `Tab`/`Shift+Tab` dentro del diálogo y devolver el foco al disparador al cerrar, conservando `aria-modal` y `Escape`.

### `AUD-F04-T04-04` — Enlaces del sidebar móvil cerrado siguen enfocables
- **Severidad:** `LOW`. **Recomendación:** `DEFER` (mejora de accesibilidad; sin gate E2E en `F04`).
- **Activo:** navegación por teclado en viewports < 768 px (`Sidebar.tsx` + `.sidebar`/`.sidebar-open` en `styles.css`).
- **Escenario:** el sidebar cerrado se oculta solo con `transform: translateX(-100%)`; no hay `hidden`, `inert`, `visibility:hidden` ni `aria-hidden`, por lo que sus `NavLink` permanecen en el orden de tabulación fuera de pantalla.
- **Evidencia:** `CORROBORATED` (código y CSS), no `REPRODUCED` en navegador.
- **Reproducción segura:** inspección estática de reglas CSS y del componente.
- **Impacto:** foco invisible para teclado en móvil; confusion de navegación. Sin impacto de seguridad.
- **Probabilidad:** media. **Confianza:** alta. **Cobertura:** `LIMITED`.
- **Resultado esperado:** marcar el sidebar cerrado como inerte/oculto para teclado o alternar `visibility` con el `transform`.

### `INFO-01` (severidad `INFO`) — Descarga por ancla sin cabecera Bearer explícita
- **Recomendación:** `DEFER` (verificar en el Gate E2E de `F05`; no es `RIESGO ACEPTADO`).
- **Activo:** flujo de descarga del visor (`DocumentView.tsx`, `endpoints.documentDownload`).
- **Escenario:** el enlace `<a href=… download>` navega con cookies del mismo origen pero **no** envía el `Authorization: Bearer` que `request()` sí añade. El contrato F01 admite autenticación por cookie `HttpOnly` + `SameSite=Lax`, por lo que el flujo puede funcionar; no se verificó contra backend real.
- **Evidencia:** `INDICATIVE` (lectura de código; sin navegador ni backend).
- **Reproducción segura:** inspección estática; sin llamadas reales.
- **Impacto:** posible 401 en descarga si el backend exige solo Bearer; **no** abre una ruta de autorización alternativa.
- **Probabilidad:** indeterminada. **Confianza:** media. **Cobertura:** `INSUFFICIENT`.
- **Resultado esperado:** confirmar en `F05` que la cookie same-origin autoriza la descarga; si no, sustituir el ancla por una petición autenticada con `request()` y `blob:`.

---

## 4. Cobertura no ejecutada (declaración explícita)

1. Navegador real, viewports 375/768/1024/1440 renderizados, capturas y consola/red reales: **no ejecutados** (sin gate E2E en `F04`).
2. Detectores axe/Lighthouse y motor `impeccable`: **no disponibles/no ejecutados** (sin descarga de binarios; sin autorización).
3. Lector de pantalla y orden real de foco en diálogos: **no ejecutados**.
4. `vitest`, `tsc`, `eslint`, `pnpm build`: **no reejecutados** por este Auditor; se citan como evidencia del Designer, no como ejecución propia.
5. Backend F02/F03 y rutas planificadas: **fuera de alcance**; no se verificó autorización en servidor (se asume que refuerza, según el contrato).
6. Llamadas LLM (`G-5`), Docker (`G-7`), escritura Git (`G-6`) y `%TEMP%`: **no ejecutados**.
7. Auditoría de refs/historial Git: **no ejecutada** (solo `HEAD` + índice + árbol; G-6 en solo lectura).

## 5. Derivaciones y conclusión

- **Derivar a Architect → responsable de F02:** `AUD-F04-T04-01` es el único bloqueante real. No debe ser tratado por el Designer de `F04` ni corregido por este Auditor; requiere regenerar la evidencia F02 curada y repetir `check-hygiene.py = 0` antes del cierre de fase.
- **Derivar a Designer de F04 (no bloqueantes):** `AUD-F04-T04-03` y `AUD-F04-T04-04` como mejoras de accesibilidad; `AUD-F04-T04-02` queda `DEFER` bajo contrato F01; `INFO-01` se verifica en `F05`.
- **Sin `G-10` ni `RIESGO ACEPTADO`:** ningún hallazgo fue aceptado por Lino en esta auditoría.
- **Conclusión final:** **`NOT_READY`** para el cierre/DoD de `F04` mientras `P4 ≠ 0`. Una vez resuelto `AUD-F04-T04-01` y repetidos los checks, el contenido de `CA-09` sobre `frontend/` quedaría **`READY_WITH_CONCERNS`** (tres `LOW` + un `INFO`, sin `CRITICAL`/`HIGH`).

---

**Firmado:** Auditor independiente de DocLenz, `F04-T04` · `2026-11-21` · Reporte append-only · Sin correcciones de código, sin dictamen `PASSED`/`NO-PASSED` (competencia de Tester).
