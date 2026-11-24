# DocLenz — Dirección visual aprobada (`05-ui-design-direction`)

- **Estado:** `APROBADA POR LINO — 2026-11-21` (elección de la Dirección A entre tres propuestas presentadas en `F04-T01`).
- **Fuente visual aprobada:** **A · Mesa de trabajo Navy**.
- **Paquete:** `docs/sdd/packages/P-04-frontend-ui.md` · **Fase:** `F04`.
- **Evidencia de elección:** `reports/implementation/F04/F04-T01-task.md` y `reports/implementation/F04/evidence/F04-T01-visual-directions.html`.

---

## 1. Principios rectores

1. **Profesional y sobria.** Interfaz de herramienta de trabajo, no de *marketing*. Se descartó el patrón *Feature-Rich Showcase* devuelto por el catálogo.
2. **Cero gradientes.** Prohibidos `linear-gradient` y `radial-gradient` en CSS, TSX, tokens y componentes. Sin sombras decorativas; se usan bordes de 1 px y superficies planas.
3. **Accesibilidad WCAG AA.** Todo par texto/fondo `>= 4.5:1` (verificado por cálculo propio, no asumido del catálogo); foco visible, navegación por teclado, ARIA en formularios/tablas/diálogos y `prefers-reduced-motion`.
4. **Dos temas simétricos:** `light` y `dark` sobre variables CSS semánticas; cambio en vivo sin recarga.
5. **Dos idiomas completos:** `es` y `en` con diccionario tipado; sin cadenas hardcodeadas en componentes.
6. **Estados obligatorios en toda vista:** normal, vacío (accionable), carga y error, más control visual de permisos (`admin` vs `user`).

## 2. Tipografía

| Uso | Familia | Fallback |
|---|---|---|
| Títulos y jerarquía | **Lexend** (300–700) | `system-ui, sans-serif` |
| Cuerpo, tablas y formularios | **Source Sans 3** (300–700) | `system-ui, sans-serif` |
| Citas y fragmentos mono | `ui-monospace, SFMono-Regular, monospace` | — |

Lexend fue diseñada para legibilidad; Source Sans 3 complementa con excelente legibilidad en densidad documental (criterio `Corporate Trust` del catálogo `ui-ux-pro-max`, verificado contra el requisito AA del proyecto). No se usan familias serif en esta dirección.

## 3. Tokens semánticos (Claro / Oscuro)

| Token | Claro | Oscuro | Uso |
|---|---|---|---|
| `--color-background` | `#F8FAFC` | `#0B1220` | Fondo de aplicación |
| `--color-foreground` | `#0F172A` | `#F1F5F9` | Texto principal (17.06:1 / 17.09:1) |
| `--color-surface` | `#FFFFFF` | `#111C2E` | Tarjetas, paneles, barras |
| `--color-surface-foreground` | `#0F172A` | `#F1F5F9` | Texto sobre superficie |
| `--color-muted` | `#E8ECF1` | `#1A2940` | Relleno secundario, filas activas |
| `--color-muted-foreground` | `#475569` | `#A8B6C8` | Texto secundario (7.24:1 / 8.29:1) |
| `--color-border` | `#E2E8F0` | `#253449` | Bordes y divisores |
| `--color-primary` | `#0F172A` | `#38BDF8` | Botón principal, foco |
| `--color-primary-foreground` | `#FFFFFF` | `#08111F` | Texto sobre principal (17.85:1 / 8.83:1) |
| `--color-accent` | `#0369A1` | `#38BDF8` | Enlaces, resaltado de citas |
| `--color-accent-foreground` | `#FFFFFF` | `#08111F` | Texto sobre acento (5.93:1 / 8.83:1) |
| `--color-accent-soft` | `#DBEAFE` | `#0C4A6E` | Fondo de `mark` en fragmentos |
| `--color-accent-soft-foreground` | `#0F172A` | `#E0F2FE` | Texto resaltado |
| `--color-destructive` | `#DC2626` | `#F87171` | Eliminar / errores |
| `--color-destructive-foreground` | `#FFFFFF` | `#1A0505` | Texto sobre destructivo |
| `--color-warning` | `#B45309` | `#FBBF24` | Alerta de cuota 85 % (5.02:1 en claro) |
| `--color-success` | `#047857` | `#34D399` | Estados correctos (5.48:1 en claro) |
| `--radius` | `8px` | `8px` | Radius consistente de superficies |

**Correcciones al catálogo:** los acentos devueltos `#D97706` (3.19:1) y `#059669` (3.77:1) no alcanzaban AA para texto normal; se sustituyeron por `#B45309` y `#047857`. Registrado en `F04-T01-task.md §2.2`.

## 4. Composición y layout (actualizado `P-05-IMP` — `2026-11-23`)

- **Vista sin sesión (`/login`):** pantalla limpia y centrada **sin barra lateral**, conservando el **Topbar** (marca `DL` + DocLenz, interruptor de tema y botón `[👤 Login]`) y el **Footer** global (selector `Español / English`).
- **Barra lateral izquierda (solo con sesión activa, ~224 px en escritorio, plegable/drawer en móvil):** Inicio, Biblioteca, Búsqueda, Evals, Configuración y Equipo (solo `admin`). **Se retira `Perfiles`.** Elemento activo con fondo `--color-muted` y texto `--color-foreground`.
- **Barra superior (`Topbar`):** marca `DL` + «DocLenz», interruptor de tema Claro/Oscuro y bloque de usuario en la esquina superior derecha con ícono de usuario (`[👤 Login]` cuando no hay sesión; `[👤 Nombre del usuario]` con menú desplegable de rol, Configuración y Cerrar sesión cuando está logueado).
- **Pie de página global (`Footer`):** barra sobria inferior presente en toda la aplicación (incluido `/login`) que aloja el selector de idioma **`Español / English`**.
- **Área principal:** encabezado con título Lexend + subtítulo, acción primaria y contenido específico de la vista. Tablas con `overflow-x-auto` en estrecho.
- **Densidad media-alta**, ritmo vertical 8 px, transiciones 150–200 ms solo de color/opacidad. Sin motion decorativo ni gradientes.
- Viewports objetivo: `375`, `768`, `1024`, `1440` px.

## 5. Aplicación a pantallas representativas

| Vista | Tratamiento en esta dirección |
|---|---|
| Login (`/login`) | Superficie centrada limpia sin menú lateral, marca, formulario de acceso, header con `[👤 Login]` y footer con `Español / English` |
| Inicio (`/`) | Resumen real de comprobantes (conteo de boletas/facturas, totales por moneda, últimos comprobantes y accesos rápidos a subir/importar/buscar) |
| Biblioteca (`/library`) | Tabla/listado de comprobantes con badge `Factura` / `Boleta`, serie-número, emisor + RUC, fecha, moneda + total, filtro rápido por tipo, subida directa (PDF/imagen sin selector de perfil), «Importar carpeta» y barra de cuota (marca en 85 %) |
| Visor / edición (`/documents/:id`) | Panel de páginas/citas + ficha estructurada editable de cabecera (tipo, serie-número, fechas, moneda, emisor RUC/nombre/dirección, cliente, subtotal/IGV/total, alertas) y **tabla editable de ítems**; botón eliminar solo según RBAC |
| Búsqueda (`/search`) | Barra de consulta, filtros (Boleta/Factura, fecha exacta, rango, frase exacta), resultados con `mark` de acento suave y chip de cita `[comprobante, página, fragmento]` + panel de consulta local/LLM opcional |
| Evals (`/evals`) | Métricas de comprobantes (OCR, clasificación/extracción, recuperación, citas), botón «Ejecutar» solo `admin` |
| Configuración (`/settings`) | Pestañas Personal vs Sistema (ruta/cuota, LLM, respaldo) |
| Equipo (`/team`) | Gestión de hasta 4 usuarios (solo `admin`) |

## 6. Restricciones de seguridad y renderizado

- Renderizado seguro de Markdown y fragmentos resaltados: **sin `dangerouslySetInnerHTML` sin sanitización estricta**; resaltado por nodos React (`<mark>`) y citas como texto, nunca HTML crudo del documento.
- Aviso explícito y consentimiento antes de cualquier modo LLM opcional (`G-5` sigue sin autorizar); toggle inmediato a modo local.
- Sin rutas absolutas del host en código, documentos ni reportes (`P4 = 0`); usar `<PROJECT_ROOT>` o rutas relativas.
- Sin Docker (`G-7`), sin APIs LLM reales (`G-5`), sin escritura Git durante el paralelismo (`G-6`).

## 7. Direcciones no adoptadas (registro de decisión)

- **B · Archivo Teal:** carácter de biblioteca con títulos Crimson Pro y fichas con notas al pie. Descartada: menor densidad para corrección de campos y mayor riesgo de contraste en serif.
- **C · Consola Blue:** master-detail de alta densidad con rail de iconos. Descartada: menor *discoverability* para el usuario ocasional de un equipo de 4 personas.

Ninguna de las dos se implementa; sus tokens quedan únicamente como evidencia comparativa en `F04-T01-visual-directions.html`.
