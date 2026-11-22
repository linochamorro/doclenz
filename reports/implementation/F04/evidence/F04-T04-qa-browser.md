# F04-T04 — QA accesible y visual (Designer, auto-QA estático)

- **Fecha:** `2026-11-21` · **Rol:** Designer · **P4 = 0**
- **Vistas bajo revisión:** `/evals` (`EvalsView`) y `/settings` (`SettingsView` + `PersonalTab` + `SystemTab`).
- **Skills aplicadas:** `browser-qa` (checklist de cobertura) e `impeccable` (modos `audit`/`harden` como guía de autoauditoría). Ninguna skill concede `PASSED`/`NO-PASSED`.

---

## 1. Entorno y alcance REAL de ejecución

**No se inició servidor ni navegador.** En `F04` no hay gate E2E autorizado (el Gate E2E Human-Like está previsto para `F05`), por lo que la cobertura de esta tarea es **estática y de jsdom**, no visual en navegador real.

| Ítem | Estado |
|---|---|
| Servidor (`pnpm dev`) | **NO ejecutado** |
| Navegador real (Chrome/Edge/Firefox) | **NO ejecutado** |
| Viewports 375 / 768 / 1024 / 1440 renderizados | **NO ejecutados** (solo revisión de reglas CSS y media queries) |
| Capturas de pantalla | **NO tomadas** |
| Detector `impeccable` engine | **NO disponible / NO instalado** (no se descargan binarios sin autorización) |
| axe / Lighthouse | **NO ejecutados** |
| Consola y red de navegador | **NO observadas**; sin errores en la suite jsdom |
| Pruebas Vitest + Testing Library (jsdom) | **SÍ ejecutadas**: 14 nuevas, 69 en la suite completa, 0 fallos |

---

## 2. Cobertura manual estática aplicable

### 2.1 Foco visible y navegación por teclado

- El shell conserva el *skip-link* `a11y.skip` hacia `#main-content` (`App.tsx`, sin cambios).
- `.link-button:focus-visible` y `.settings-tabs [role="tab"]:focus-visible` definen contorno de 2 px con `--color-primary`; no se eliminó `outline` global.
- Pestañas: `role="tablist"` con `aria-label`, `role="tab"`, `aria-selected`, `aria-controls`, `tabIndex` de roving (0 para la activa, -1 para la otra) y navegación `ArrowRight`/`ArrowLeft`/`Home`/`End` con movimiento de foco. **Verificado por prueba** en `t04-settings.test.tsx`.
- Diálogo de respaldo con `role="dialog"`, `aria-modal="true"` y `aria-labelledby`. **Verificado por prueba**: no hay llamada a `useBackup` antes de «Confirmar».

### 2.2 Semántica y estados ARIA

- Encabezados: `h1` de vista, `h2` de panel, `h3` de grupo de métricas/subsección.
- Tabla de historial de Evals con `<th scope="col">` para ID, Estado y Creada. **Verificado por prueba**.
- Listas de métricas con `<dl>/<dt>/<dd>`; grupos con `<section>` + `h3`. **Verificado por prueba**: los cuatro grupos y sus seis valores.
- `role="status"` para carga, vacío y resultados; `role="alert"` para errores y bloqueo de cuota; `role="note"` para avisos de solo lectura y de `G-5`.
- Cada control tiene `<label htmlFor>` o `aria-label`; los `select` de idioma/tema y los campos de contraseña están etiquetados. **Verificado por prueba**.

### 2.3 Contraste AA con tokens de la Dirección A

No se definieron colores nuevos: todas las reglas añadidas en `styles.css` usan los tokens semánticos aprobados (`--color-surface`, `--color-background`, `--color-foreground`, `--color-muted-foreground`, `--color-border`, `--color-accent`, `--color-primary`, `--color-success`, `--color-warning`, `--color-destructive`).

| Par texto / fondo | Token | Contraste documentado en la Dirección A |
|---|---|---|
| Texto principal sobre fondo | `foreground` / `background` | 17.06:1 claro · 17.09:1 oscuro |
| Texto secundario sobre superficie | `muted-foreground` / `surface` | 7.24:1 claro · 8.29:1 oscuro |
| Acento (títulos de métricas) sobre fondo | `accent` / `background` | ≥ 5.9:1 claro · ≥ 8:1 oscuro |
| Alerta 85 % sobre superficie | `warning` / `surface` | 5.02:1 claro · alto en oscuro |
| Éxito sobre superficie | `success` / `surface` | 5.48:1 claro · alto en oscuro |
| Destructivo sobre superficie | `destructive` / `surface` | ≈ 4.8:1 claro · alto en oscuro |

**Nota:** los ratios son los registrados en `docs/architecture/05-ui-design-direction.md` y se aplican por reutilización de tokens; **no se midió con un colorímetro en navegador** (cobertura no ejecutada, §1).

### 2.4 Reducir movimiento, gradientes y renderizado seguro

- `@media (prefers-reduced-motion: reduce)` global ya presente en `styles.css` (regla preexistente, no modificada); las reglas nuevas solo cambian color/borde, sin animaciones.
- `no-gradients.test.ts` en verde dentro de la suite completa: cero `linear-gradient`/`radial-gradient` en CSS/TSX.
- Sin `dangerouslySetInnerHTML` en las vistas nuevas: todos los valores (IDs de corrida, estados, fechas, métricas, rutas, mensajes) se renderizan como texto React.

### 2.5 Responsividad estática

- `.evals-layout` y `.settings-preferences` son de una columna por debajo de 768 px y de dos columnas desde 768 px; `.evals-metrics` pasa a dos columnas desde 768 px.
- Historial de Evals reutiliza `.table-scroll` (`overflow-x-auto`) para viewports estrechos como 375 px.
- `.settings-tabs` usa `flex-wrap`; `.dialog` tiene `max-width` y padding para pantallas pequeñas.
- Viewports 1024/1440 heredan el layout de dos columnas sin desbordamiento previsto. **No verificado visualmente** (§1).

### 2.6 Estados en las dos vistas nuevas

| Vista | Normal | Vacío | Carga | Error | Permisos |
|---|---|---|---|---|---|
| `/evals` | historial + 4 grupos de métricas | «Todavía no hay corridas.» | `role="status"` «Cargando…» | `role="alert"` genérico | `canRunEvals`: botón solo admin; aviso para `user` |
| `/settings` | pestañas y formularios | no aplica (settings siempre presente) | `role="status"` en pestaña Sistema | `role="alert"` en pestaña Sistema | `canManageSystem`: pestaña Sistema solo admin; aviso para `user` |

Los cinco estados de Evals y los de carga/error/permisos de Configuración están cubiertos por pruebas; el estado normal de Configuración se cubre en las pruebas de pestañas, cuota, preferencias y respaldo.

---

## 3. Hallazgos

No se detectaron hallazgos materiales en la revisión estática ni en los 14 casos automatizados. Se documentan dos limitaciones como riesgos de cobertura, no como defectos: (1) el contrato congelado `EvalsMetrics` expone `extraction_accuracy` pero no precisiones/recall separados, por lo que el grupo «Extracción» muestra un único valor etiquetado «Precisión / Recall»; (2) `SystemSettings` no expone bytes usados, de modo que `SystemTab` admite `usedMb` (por defecto 0) para calcular alerta 85 %/bloqueo 100 %, y `SettingsView` lo deja en 0 hasta que la capa de datos aporte el consumo real.

---

## 4. Cobertura NO ejecutada (declaración explícita)

1. Renderizado real en 375/768/1024/1440 px y comprobación visual de desbordamientos, solapamientos y *touch targets*.
2. Navegación real con lector de pantalla (NVDA/JAWS/VoiceOver) y verificación de orden de foco en el diálogo (sin *focus trap* implementado en esta tarea; el diálogo es `aria-modal` pero no atrapa foco).
3. Medición instrumental de contraste y auditoría axe/Lighthouse/impeccable engine.
4. Consola de navegador, peticiones de red y estados de error reales del backend.
5. Gate E2E Human-Like, compartido con `F05`.
6. Cualquier llamada a proveedores LLM (`G-5` sigue `NO AUTORIZADO`): el panel de LLM es solo lectura.

Esta declaración es evidencia de auto-QA del Designer; los dictámenes `PASSED`/`NO-PASSED` de `CA-09`/`CA-10` corresponden al Auditor y al Tester independientes.
