# IMP13-T02 — Cierre del Architect — Cards, LLM fuera, respaldo UI, export único y «Atrás»

- **Bloque:** `P-05-IMP13` · **Tarea:** `IMP13-T02` · **Riesgo:** 2
- **Base:** `f780c9c` · **Commits:** `7caa1b4` y loop `10f07cb` · **Fecha:** `2026-12-06` · **P4 = 0**
- **Dictamen:** **`PASSED`**

## Resultado
- **CA-01 cards del Visor:** 5 sub-cards (`Cabecera`, `Emisor`, `Cliente`, `Montos`, `Ítems`) y 20 celdas etiqueta+valor/campo con borde y fondo tintado en lectura y edición; contraste 6.92:1 Claro / 7.63:1 Oscuro (etiqueta); 0 overflow 1440×900 y 360×800; capturas Claro/Oscuro.
- **CA-02:** panel «Proveedor LLM» y sus 8 claves eliminados; adaptadores backend intactos bajo `G-5`.
- **CA-03 UI:** ubicación `<storage>/.backups/`, lista real con fecha/tamaño, creación con confirmación y refresco, descarga por fila; sección «Recuperación» solo `admin` con origen local o `.zip`, confirmación explícita (respaldo preventivo), estados de progreso/éxito/error y traducción de códigos.
- **CA-04:** un único `Exportar a Excel` junto a «Resultados», deshabilitado con 0 (aviso) y habilitado con ≥1 exportando solo los seleccionados; sin botón duplicado en la barra.
- **CA-05:** `BackButton` universal con historial real y fallbacks válidos; `searchState` persiste query/filtros/página y se rehidrata solo al volver de un documento; `CitationLink` SPA; regreso al lote conservado.
- **TDD:** frontend **577/577**; `typecheck`/`lint`/`build` 0.

## Loop 1 (Gate `H-01`/`H-02`)
- **H-01:** la cita navegaba con recarga completa y «← Atrás» caía a `/library`. Fix: `CitationLink` con React Router (sin recarga, `onOpen` solo en clic primario) y fallback `/search` en el visor cuando hay restauración pendiente.
- **H-02:** fallback de Biblioteca a `/home` (ruta inexistente) → `/`. Revisadas todas las rutas de `BackButton`.
- **Evidencia:** RED/GREEN propio y `S80` del Gate restaurado exactamente (query/filtros/página 2/tarjetas).

## Residuales (`P-05b`)
- `N01` LOW: `409 RESTORE_BUSY` se muestra como fallo de integridad; mapear por código.
- `I01` borde decorativo de paneles <3:1; `I04` variables nuevas fuera de `.env.example`; claves i18n heredadas sin uso.

- Architect: `architect` (OpenCode Harness) · `2026-12-06`
