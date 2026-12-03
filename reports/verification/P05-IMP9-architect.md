# P-05-IMP9 — Cierre del correctivo (Architect) y guía de validación para Lino

**Bloque:** `P-05-IMP9` — Sesión de trabajo de 8 h, recuperación de la ruta interrumpida y «Seleccionar archivos» de vuelta.
**Origen:** reporte de Lino (`2026-12-02`): cierre de sesión durante un lote largo y aviso de confirmación de Chrome al importar.
**Harness:** OpenCode · **HEAD:** `605ab24` · **P4 = 0** · **0 push**.
**Dictamen:** **`CONFORME / PASSED`**.

---

## 1. Qué pasaba realmente

1. **Cierre de sesión:** el token y la cookie duraban **15 minutos fijos** y no se renovaban. Un lote de medicamentos con OCR supera ese tiempo; al llegar el primer `401`, la app cerraba sesión. Además, el login volvía siempre a **Inicio**, no a `/import-review`, así que el lote parecía perdido (los borradores sí quedaban en la base, pero sin contexto visible).
2. **Aviso de Chrome:** el mensaje «¿Estás seguro de que deseas enviar todos los archivos de …?» es el **diálogo de seguridad nativo del navegador** para `webkitdirectory`, no un error de DocLenz. Al dejar el modal solo-carpeta en `IMP8`, aparecía en cada lote.

---

## 2. Correcciones entregadas

- **Sesión de 8 horas (jornada):** `expires_in`, `exp` del JWT y `Max-Age` de la cookie son 28 800 s. Se mantienen `HttpOnly`, `SameSite=Lax`, `Secure` en HTTPS, `sv` y CSRF.
- **Recuperación del contexto:** al expirar, `/login` recuerda la ruta de origen (`pathname + search`); tras entrar vuelve a `/import-review` y el lote se restaura desde `sessionStorage`. `safeInternalPath` bloquea rutas externas, `//`, barras invertidas y caracteres de control.
- **«Seleccionar archivos» de vuelta:** junto a «Seleccionar carpeta», con `multiple` y `accept` de PDF/imágenes. Los archivos sueltos **no** disparan el aviso de carpeta; la carpeta lo mantiene con su nota explicativa y una pista indica que «Seleccionar archivos» evita esa confirmación.
- **Cobertura real:** `S56` sube archivos sueltos de verdad (3 encontrados → 2 importados/1 omitido); `S63` simula la expiración, comprueba el `401` y el retorno al lote con los mismos documentos.

---

## 3. Calidad y DoD

- Gate E2E **65/65**; backend **694+694**; frontend **421/421**.
- `ruff`, `mypy --strict`, `tsc`, `eslint`, `build`, contratos 0 drift/guardia 4/4, `uv audit`/`pnpm audit`: **0**.
- Higiene **0 (P4 = 0)**; 0 listeners; `temporary/`, `IMP/`, `IMP2/` y `docs/images/` intactos.

---

## 4. Guía corta de validación

1. **Carga de archivos sueltos (sin aviso de carpeta):** en Biblioteca o Inicio abre `Importar carpeta`; usa **`Seleccionar archivos`** y elige varios PDF/imágenes. No debe aparecer el aviso de Chrome; verás el resumen (soportados/ignorados) y al importar llegarás a `/import-review` con el progreso por archivo.
2. **Carga de carpeta:** usa `Seleccionar carpeta`; Chrome mostrará su confirmación (es normal). Pulsa `Subir` y continúa; se mantienen recursivo, resumen, límites y progreso.
3. **Sesión:** inicia sesión y comprueba que ya no te expulsa a los 15 minutos. Si alguna vez expira, al volver a entrar regresarás a la pantalla donde estabas (`/import-review` incluido) y el lote se restaurará.
4. **Regresión:** duplicados, «Cargar nuevamente/Reemplazar anterior/Eliminar del lote», `Guardar lote` y «Volver a Revisión de lote» siguen funcionando.

---

## 5. Residuales (diferidos a `P-05b`, sin `G-10`)

- Título del modal sigue siendo «Importar carpeta» (la descripción ya menciona ambos orígenes); renombrado neutro pendiente.
- Sin *idle timeout* adicional: la sesión dura 8 h desde el login y no se renueva con la actividad.
- Regla opcional de `/login` en `safeInternalPath`, margen fijo de `S56` y cobertura limitada del instante exacto de expiración.

---

## 6. Firma

- Architect: `architect` (OpenCode Harness) · `2026-12-02`
- Datos sintéticos · Sin Docker · Sin LLM reales · `temporary/` intacto · Sin `git push`
