# IMP-T04 — Designer: README actualizado (CA-11)

- **Bloque:** `P-05-IMP` / `IMP-T04` · **Rol:** Designer · **Fecha:** `2026-11-23`
- **Estado:** `ENTREGADO` · **Entregable:** `README.md` en español, voz natural de Lino
- **Evidencia:** `reports/implementation/IMP/evidence/IMP-T04-readme-review.txt`

## 1. Qué he hecho

He reescrito `README.md` para que describa el producto que realmente existe hoy: una herramienta local especializada en comprobantes de pago y compra del Perú (boletas de venta y facturas), y ya no un archivo documental multipropósito. He conservado los diez bloques canónicos y su orden, y he mantenido el tono directo y profesional en primera persona.

El resumen cuenta el flujo de forma corriente: subes un PDF o una imagen, o importas una carpeta; DocLenz distingue boleta de factura y extrae emisor con RUC, cliente, subtotal, IGV, total e ítems; tú corriges lo que haga falta en el visor y después buscas por RUC, razón social, serie o producto con citas que abren el comprobante en la página y el fragmento exactos. Funcionalidades, tabla de estructura e Inicio local se han ajustado a ese mismo alcance: solo PDF e imágenes de hasta 50 MB validados por firma, con rechazo claro y sin guardar de `.txt`, `.md` y archivos que no sean comprobantes; entrada dedicada sin menú lateral; cabecero con el nombre del usuario y su menú; pie de página con `Español / English`.

El arranque documenta el bootstrap exacto desde `backend/`, `uv run python -m app.modules.auth.bootstrap`, y explica que la plantilla trae `DOCLENZ_DB_URL=sqlite:///data/doclenz.db` y que esa ruta se resuelve desde la raíz del proyecto aunque se trabaje dentro de `backend/`. No hay credenciales de demostración: la contraseña la elige quien arranca. La mención al desarrollo asistido con IA (SDD + TDD y orquestación de agentes) sigue en el resumen, dicha con naturalidad y sin terminología de proceso interno.

## 2. Galería

He sustituido las catorce capturas anteriores por las dieciséis nuevas, agrupadas en dos `<details>` —tema claro y tema oscuro— con ocho entradas cada una: acceso, inicio y resumen, biblioteca de comprobantes, importar carpeta, visor con datos e ítems, búsqueda y citas, *Evals*, y configuración y equipo. He eliminado por completo los enlaces a capturas obsoletas y cualquier referencia a Perfiles.

## 3. Verificación documental

- **Tono:** búsqueda con límites de palabra y sin distinguir mayúsculas sobre todas las expresiones vedadas (autorización humana, `Gate`, `dictamen`, `BORRADOR`, `sin G-10`, `P-05`, `CA-` con dígito, `Tester`, `Architect`, `Auditor`, `aprobado por`, `G-11`, `G-12`): **0 coincidencias**.
- **Estructura:** confirmados los 10 bloques en el orden canónico; la portada `<picture>` ocupa la línea 1; badges y tablas en su sitio.
- **Imágenes:** 18 referencias (2 de portada + 16 de galería), **16 nombres únicos**, coincidencia **16/16** con el contrato de nombres y sufijos; 0 faltantes, 0 sobrantes, 0 capturas obsoletas.
- **Enlaces de documento:** 6/6 rutas relativas existen en el repositorio, incluida la referencia directa a `ADR-002`.
- **Comandos:** 19/19 cotejados con `.env.example`, `backend/pyproject.toml`, `frontend/package.json`, el código de `bootstrap.py`, el runbook y el arnés E2E. Las tres órdenes de arranque del README son las mismas que se lanzan contra los procesos reales.
- **Higiene:** `check-hygiene.py` devolvió 0 findings (P4 = 0) tras la escritura del README y de la evidencia.

El detalle de patrones, recuentos y fuentes está en el archivo de evidencia indicado arriba.

## 4. Límites

No he tocado `docs/images/**`: los dieciséis PNG los genera el Developer en paralelo, así que aquí solo he validado el contrato de nombres, no su existencia física ni su legibilidad. No he ejecutado la batería E2E ni los comandos: he comprobado su fidelidad documental contra las fuentes, no su funcionamiento en vivo. La tabla de hardware y las cifras de benchmark se conservan como mediciones reales preexistentes, sin valores nuevos ni recálculos en esta tarea. No he emitido veredicto de verificación: eso corresponde a la comprobación independiente. Tampoco he tocado código, contratos, estado, tareas, Git ni servicios externos.
