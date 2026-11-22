# F05-T02 — README en voz de Lino + Gate E2E Human-Like INTENSO

- **Fase:** `P-05a` · **Depende de:** `F05-T01` · **Rol:** Developer + Designer + Tester · **Riesgo:** 3
- **Criterios:** `CA-08`, `CA-09`, `CA-10` · **Estado:** `PENDIENTE` · **Fecha:** `2026-11-22`

## 1. README.md (CA-08)
Seguir la plantilla `readme-github.md`: portada en `docs/images/` en **línea 1**, badges, título y resumen, Funcionalidades, Tecnología y estructura en tabla, Inicio local **sin Docker** con comandos exactos probados, Comandos del proyecto, Imágenes agrupadas Claro/Oscuro con `<details>`, Hardware mínimo/recomendado medido, Documentación y Licencia MIT.
**Tono:** natural, directo y profesional, **en voz de Lino**. PROHIBIDAS frases robóticas: «queda pendiente de autorización de humano», «Gate G-xx», «dictamen de Tester», «estado BORRADOR», «sin G-10». Mencionar el desarrollo asistido con IA (SDD + TDD, orquestación multi-agente) de forma natural y propia del autor.

## 2. Gate E2E Human-Like INTENSO (CA-09)
- Arranque literal con los comandos del README y cuentas reales del `seed` (`admin` y `user`), sin Docker, **sin `page.route`/`context.route`**, sin overrides de rate-limit ni muletas.
- **≥20 escenarios reales** en navegador, en modo `continue-on-failure`, cubriendo todos los módulos y errores humanos frecuentes:
  - Auth/equipo: contraseña errónea, usuario inactivo, F5 con sesión, tope 4 (5.º → 409), auto-eliminación del único admin bloqueada, URL de administración accedida por `user` bloqueada.
  - Ingesta individual: formulario vacío/sin perfil, >50 MB, `.txt` renombrado a `.pdf`/`.png` rechazado por *magic bytes*, nombres con tildes/ñ/espacios, PDF digital, PNG español «Suiza Labs: atención, niño y factura», PDF escaneado, `.txt`, `.md` y descarga real.
  - Lote carpeta: ruta inexistente, archivo en vez de carpeta, ruta crítica del SO, carpeta vacía, carpeta mixta (`imported`/`skipped`/`failed`, `continue-on-error`) y `recursive=true`.
  - RBAC borrado: `user` no borra documento de `admin` (botón oculto + API 403), `user` borra el propio (204 y libera cuota), `admin` borra el de `user` (204).
  - Perfiles/campos: crear perfil (`admin`), borrar perfil en uso (409), campos inválidos → error claro → corrección → persistencia tras F5.
  - Búsqueda/citas/consulta: frase `"Suiza Labs"`, término inexistente, rango invertido, clic en cita → visor en página/fragmento exacto, consulta local determinista, LLM sin consentimiento bloqueado y retorno inmediato a local.
  - Cuotas: <512 MB rechazada, alerta 85 %, bloqueo 100 %, recuperación tras borrar.
  - Evals/UX: `user` solo lectura vs `admin` ejecuta; ES↔EN y Claro↔Oscuro persistentes tras F5; escritorio 1440×900 y móvil 390×844 con 0 errores inesperados de consola/red.
- Corregir con TDD real cualquier defecto encontrado y re-verificar con Tester independiente.
- Evidencia Playwright completa en `reports/implementation/F05/evidence/`. Sin `%TEMP%`, rutas de host en volcados ni secretos.

## 3. Capturas reales (CA-10)
Generar `docs/images/*.png` reales Claro y Oscuro durante la corrida: portada, biblioteca + importación de carpeta, visor/citas, búsqueda, Evals y configuración; verificar legibilidad y enlaces correctos en README.

## 4. Seguimientos del Auditor F05-T00 (incorporar a la batería E2E)
- **POST-01 (`LOW`/`DEFER`)**: el timeout de lote de 600 s es cooperativo por archivo y **no corta una inferencia OCR en curso**. Incluir **un caso intensivo** en la batería E2E (PDF escaneado multipágina grande dentro de los topes ya verificados: 100 páginas, 40 M px, 50 MB, 200 archivos, 512 MiB) y documentar el residual en la evidencia. No exigir corte duro: tocaría `OcrPort`/F02 o un trabajador con `kill`, fuera del alcance de F05-T00.
- **POST-02 (`INFO`/`DEFER`)**: 8 códigos `reason` del enum no tienen clave i18n y 2 claves de la UI no son emitidas por el backend; el fallback `UNKNOWN` es seguro. Verificar en E2E que ningún resumen filtre rutas ni textos de excepción.

## 5. Límites
Playwright 1.63 y Edge/Chrome locales ya disponibles (G-8 acotado, sin instalar). Sin Docker, LLM reales, push ni muletas. No iniciar T03.
