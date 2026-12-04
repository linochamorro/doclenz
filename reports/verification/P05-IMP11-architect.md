# P-05-IMP11 — Cierre del bloque (Architect) y guía de validación para Lino

**Bloque:** `P-05-IMP11` — Arrastre de imagen con zoom, botón único «Guardar» en lote y fecha de carga visible en UI/Excel.
**Paquete:** `docs/sdd/packages/P-05-IMP11-pan-zoom-single-save-upload-date.md` · **Tareas:** `IMP11-T01`..`IMP11-T02`.
**Harness:** OpenCode · **Fecha:** `2026-12-04` · **HEAD:** `33eef84` (producto `bcd85f8`) · **P4 = 0**.
**Dictamen:** **`CONFORME / PASSED`** (`CA-01`..`CA-03`).

---

## 1. Resultado por criterio

| CA | Criterio | Veredicto |
|---|---|---|
| `CA-01` | Arrastrar la imagen ampliada con el ratón (zoom > 100 %) | **PASSED** |
| `CA-02` | Botón único «Guardar» en «Ver completo» del lote + «Guardar lote» | **PASSED** |
| `CA-03` | Fecha de carga (`created_at`) en Visor, Biblioteca y Excel | **PASSED** |

**Gate E2E:** **72/72 PASSED**, 0 `pageerror`, 0 HTTP 5xx.
**Auditor:** `READY_WITH_CONCERNS`, 0 CRITICAL/HIGH; `A01` (zona horaria) remediado, resto LOW/INFO diferido a `P-05b` sin `G-10`.
**Tester independiente:** CA-01..CA-03 PASSED con navegador real.

---

## 2. Cambios entregados

1. **Arrastrar la imagen ampliada:** con zoom > 100 % el cursor pasa a `grab` (y `grabbing` al arrastrar) y mantener el clic izquierdo mueve la imagen en cualquier dirección con scroll interno, sin selección accidental ni arrastre nativo. A 100 % o menos el cursor vuelve a normal y no se intercepta nada.
2. **Un solo «Guardar» en el lote:** desde `?from=import-review` hay un único botón `Guardar`/`Save` que conserva el borrador, lo marca `Editado` y vuelve a `/import-review`; allí `Guardar lote` confirma todos los comprobantes de una vez y el lote queda vacío. En carga individual, `Guardar` sigue confirmando en Biblioteca.
3. **Fecha de carga:** se muestra la fecha y hora de subida en el visor («Cargado el …»), en Biblioteca («Fecha de carga», separada de «Fecha de emisión») y como columna nueva en el Excel. Se muestra en **hora local** de forma coherente en las tres vistas.

---

## 3. Calidad y DoD

- Backend **726+726** (+3 skipped); frontend **495/495**; Gate **72/72**.
- `ruff`, `mypy --strict`, `tsc`, `eslint`, `build`: **0**; contratos 0 drift/guardia 4/4 (36 `operationId`); `uv audit`/`pnpm audit`: **0**.
- Higiene **0 (P4 = 0)**; teardown 0 listeners; `temporary/`, `IMP/`, `IMP2/` y `docs/images/` intactos; **0 push**.

---

## 4. Guía corta de validación

1. **Arrastrar con zoom:** abre un comprobante, pestaña Imagen. Pulsa `+` hasta 200 % o más; el cursor debe ser una mano. Mantén el clic izquierdo y arrastra: la imagen se mueve en esa dirección (vertical y horizontal). Suelta y vuelve a 100 %: el cursor es normal y el clic no arrastra.
2. **Guardar en el lote:** importa una carpeta con 2 o más comprobantes, entra a `Ver completo`, edita uno y pulsa el único `Guardar`. Debe volver a Revisión de lote con `Editado` y `Editados: 1`. Pulsa `Guardar lote`: todos pasan a Biblioteca y, si vuelves a `/import-review`, el lote está vacío.
3. **Carga individual:** sube un solo archivo, edita y pulsa `Guardar`: debe confirmarse y aparecer en Biblioteca (sin pasar por el lote).
4. **Fecha de carga:** en el visor verás «Cargado el AAAA-MM-DD HH:MM» con tu hora local; en Biblioteca, la columna «Fecha de carga» junto a «Fecha de emisión». Exporta el Excel y comprueba la columna «Fecha de carga» (última de la hoja «Comprobantes»).
5. **Responsive y temas:** repite la fecha de carga y el arrastre a 360 px y en modo Oscuro/English.

---

## 5. Pendientes no bloqueantes para `P-05b`

- `A02` LOW: la limpieza del lote usa los ids enviados y no `ignored_ids` de `confirm-batch`.
- `A03` LOW: la decisión de duplicados se pierde al volver del visor (comportamiento preexistente, más visible con el botón único).
- `A04`–`A08` INFO: rama `save("confirmed")` sin consumidor, espacios finales, nombre de evidencia S29, relabel `library.table.date` y robustez de `sessionStorage`.
- Flake de contención SQLite (`S43` 500 en un primer intento, no reproducido) y verificación PostgreSQL en CI.
- Heredados de IMP7–IMP10, `F05-T05`, limpieza de `tests/.tmp` y capturas viejas, `LICENSE` MIT, badge CI y `README.md`, `playwright` a `dev`, `G-11` y `G-12`.

---

## 6. Firma

- Architect: `architect` (OpenCode Harness) · `2026-12-04`
- Datos sintéticos · Sin Docker · Sin LLM reales · `temporary/` intacto · Sin `git push`
