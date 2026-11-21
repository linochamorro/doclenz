# DocLenz — informe de levantamiento inicial

**Estado:** Intake completado — pendiente de consolidación CTO y aprobación de G-1  
**Fecha de entrevista:** 2026-11-21  
**Proyecto:** DocLenz (`doclenz`), portafolio T2  
**Harness:** Codex (T3 Code)

## 1. Propósito y punto de partida

DocLenz será una aplicación local multipropósito para almacenar, organizar, leer mediante OCR local, analizar y consultar documentos con resultados verificables. No se limita a un MVP de facturas: es un proyecto de portafolio abierto a distintos rubros y clases documentales. El modo local debe funcionar determinísticamente sin depender de LLM ni API paga. La arquitectura podrá ofrecer adaptadores LLM opcionales configurados mediante `.env`.

El stack propuesto por CTO —Python/FastAPI, PostgreSQL con pgvector y React/TypeScript— fue aceptado por Lino como punto de partida, sujeto a consolidación. No se ha iniciado Fase 0.

## 2. Decisiones de Lino

### Usuarios, documentos y permisos

- Instalación local para una cuenta/equipo: un `admin` y hasta tres `users` (máximo cuatro personas).
- Inicio de sesión desde el inicio.
- Los usuarios comparten los documentos ingresados; el administrador tiene acceso total.
- `user` tendrá permisos limitados. Lino pidió que, cuando el conjunto completo de funcionalidades esté definido, se le consulte qué accesos concretos tendrá. No congelar permisos antes de esa consulta.
- El usuario podrá subir documentos de tipos diversos y escoger qué representa cada documento (por ejemplo, factura, comprobante, recibo de servicios, recibo de alquiler, documento legal, historia, cita o apuntes). Debe poder crear perfiles/tipos documentales propios.

### Ingesta, extracción y reglas

- Admitir PDF, formatos de imagen en una cobertura amplia, `.txt` y `.md`. La lista exacta de formatos y conversiones compatibles requiere decisión técnica y criterios verificables en consolidación.
- Permitir que la persona complete y corrija todos los campos extraídos. La estructura de campos depende del tipo documental y debe admitir perfiles extensibles.
- Aplicar validaciones generales cuando corresponda: formatos de fecha y hora, nombres y tipo de documento de identidad.
- No aplicar validaciones específicas de factura o reglas de un rubro indiscriminadamente. Solo incorporar reglas específicas cuando correspondan al tipo elegido y estén configuradas/definidas para ese perfil.
- OCR local real. La extracción y el procesamiento base deben ser locales y deterministas; no se seleccionó motor OCR en esta entrevista.

### Búsqueda, respuestas, citas y evals

- Buscar por tipo de documento, fecha específica, rango de fechas y palabras/frases contenidas; ejemplo indicado: buscar “Suiza Labs”.
- Mostrar todas las opciones/resultados pertinentes para ayudar a la persona, no esconder coincidencias. La interpretación de “todas las opciones” se refiere a resultados recuperados; presentación de respuestas asistidas requiere consolidación CTO.
- Las respuestas/recuperaciones deben mostrar citas verificables que permitan encontrar el documento y el fragmento/página de origen.
- El panel/suite de evals debe medir OCR, extracción, relevancia de recuperación/búsqueda y exactitud de citas.
- El adaptador opcional debe contemplar Gemini, OpenAI y DeepSeek, y permitir que el usuario desactive LLM. El flujo local debe seguir siendo funcional sin conexión con proveedor. Uso de APIs, secretos, transmisión de documentos, consentimiento y costes quedan sujetos a G-5 y definición de privacidad antes de habilitar llamadas reales.

### Seguridad y experiencia

- Aplicación local compartida por el pequeño equipo, con autenticación.
- Documentos comunes para el equipo; acceso total del admin y permisos de user aún por definir con Lino tras cerrar funcionalidades.
- Estilo profesional y sobrio, paleta profesional, sin gradientes.
- Temas claro y oscuro; menú de configuración para estas y otras opciones que se definan.
- Interfaz en español e inglés.

### Stack, equipos y almacenamiento

- Stack base aceptado para evaluación/consolidación: Python + FastAPI, PostgreSQL + pgvector, React + TypeScript.
- No usar Docker por preferencia de Lino. Si el CTO determina que es plenamente necesario, debe presentar justificación y volver a consultar a Lino; G-7 sigue sin autorización.
- La laptop de Lino será el equipo donde se implemente y pruebe el proyecto. Los requisitos del producto no deben limitarse a sus especificaciones: CTO debe proponer requisitos mínimos y escenarios de equipo soportados, con pruebas y límites documentados.
- El usuario podrá configurar la ruta donde se guardan documentos y cuánto espacio asigna. El sistema debe validar un mínimo de espacio necesario para funcionar y un máximo que no afecte al sistema. Valores, reserva del sistema, estimación de consumo y política cuando se alcance cuota son decisiones técnicas pendientes de consolidación.
- Nombre solicitado para repositorio: `doclenz`. Lino quiere Git desde el inicio de la ejecución y exige preguntar el nombre antes de inicializarlo; el nombre ya fue proporcionado. No se ejecutaron operaciones Git durante intake. La publicación debe mencionar la asistencia de IA.
- G-6b está preconfirmado abierto: los archivos de agentes/IA y SDD/reportes pueden formar parte del repositorio público, manteniendo P4=0 y sin `.env` real, secretos, `.local/` o `temporary/`.

## 3. Supuestos descartados y asuntos no decididos

- Descartado: restringir el producto a facturas o limitar el alcance a un MVP de dos o tres rubros.
- Descartado: fijar una regla fiscal universal o aplicar reglas de un rubro a documentos de otro.
- Descartado: depender de LLM/API para operación base.
- No decidido: catálogo completo de formatos de imagen, motor OCR, campos iniciales por perfil, reglas específicas, taxonomías, formatos de fecha/localización, formato de respuesta y UX detallada de citas.
- No decidido: permisos detallados de `user`; debe preguntarse a Lino después de definir el conjunto de funcionalidades.
- No decidido: umbrales de hardware, espacio base/reserva/máximo, tamaño máximo por archivo, política de cuota llena y requisitos para GPU. CTO debe investigar/medir escenarios y reportar.
- No decidido: motor/migraciones/respaldo de base de datos, despliegue local, instalación/actualización, cifrado, recuperación de contraseña, sesiones y modelo de amenazas.
- No decidido: condiciones de uso de proveedores LLM, consentimiento por documento, datos enviados, costes, regiones y persistencia del proveedor; G-5 pendiente.
- Sin excepción a SDD+TDD autorizada.

## 4. Inventario de gates G-1 a G-12

| Gate | Estado tras entrevista | Registro / siguiente acción |
|---|---|---|
| G-1 — Alcance y SDD | PENDIENTE | CTO consolida estos borradores y Lino aprueba alcance/SDD expresamente. |
| G-2 — Apertura de fases | SOLO INTAKE AUTORIZADO | No iniciar Fase 0 hasta G-1 y despacho autorizado. |
| G-3 — `.env` y secretos | PENDIENTE | Solo `.env.example` versionable; definir gestión local segura antes de integrar proveedores. |
| G-4 — Base de datos | PENDIENTE | PostgreSQL + pgvector es propuesta base aceptada para consolidación, no gate operativo de instalación. |
| G-5 — Servicios externos/APIs | PENDIENTE | Gemini/OpenAI/DeepSeek como adaptadores opcionales deseados; requiere condiciones y autorización para llamadas/credenciales. Modo local no dependiente. |
| G-6 — Git/GitHub | AUTORIZACIÓN DE INTENCIÓN: Git desde el inicio de ejecución | Nombre de repositorio indicado: `doclenz`. No inicializado durante intake; CTO debe ejecutar dentro de fase autorizada y aplicar higiene. Publicación remota conforme al gate y política del proyecto. |
| G-6b — Archivos IA en remoto | ABIERTO (preconfirmado por Lino) | Se permite mostrar flujo asistido por IA; P4=0; excluir secretos, `.env` real, `.local/` y `temporary/`. Mencionar asistencia de IA en presentación del proyecto. |
| G-7 — Docker/herramientas pesadas | NO AUTORIZADO | Lino prefiere no usar Docker. Si CTO lo juzga plenamente necesario, debe justificarlo y consultar antes de proceder. |
| G-8 — Instalación de dependencias | NO AUTORIZADO durante intake / PENDIENTE para ejecución | Ninguna instalación realizada. Solicitar/confirmar según el flujo de fase antes de cualquier instalación. |
| G-9 — Excepción SDD+TDD | PENDIENTE, sin excepción | Mantener SDD+TDD por defecto; solo Lino puede autorizar excepción concreta. |
| G-10 — Aceptación de riesgo | PENDIENTE | No existe riesgo aceptado ni ID de decisión. |
| G-11 — Borrado de `temporary/` | PENDIENTE para cierre | No aplica en intake; ejecutar solo en Fase Final tras verificar producto y pruebas sin esos materiales. |
| G-12 — Publicación/entrega | PENDIENTE | Definir y autorizar en el gate correspondiente; intención de repositorio público se registra con G-6b. |

## 5. Riesgos iniciales para CTO

1. **Alcance multipropósito y extensibilidad:** evitar perfiles documentales rígidos o reglas específicas acopladas al núcleo. Definir modelo extensible, validación y experiencia de configuración sin asumir campos universales.
2. **Calidad de OCR local en escenarios variados:** calidad dependerá de resolución, idioma, orientación, calidad de escaneo, formatos y recursos de CPU/RAM. Definir corpus de evals y límites sin prometer precisión uniforme.
3. **Trazabilidad de resultados:** preservar vínculo entre texto extraído, documento original, páginas y fragmentos; probar que las citas llegan a evidencia verificable.
4. **Recursos y almacenamiento:** OCR e índices pueden consumir CPU, RAM, disco y tiempo. El límite configurable de espacio debe proteger capacidad operativa, manejar cuotas y no agotar el volumen/sistema.
5. **Privacidad de datos:** documentos pueden contener información personal, financiera, legal o de salud. Autenticación local, aislamiento de permisos, manejo de backups y cualquier envío opcional a LLM requieren un modelo de amenazas y consentimiento claro.
6. **Administración de equipo local:** hasta cuatro personas con cuenta compartida de documentos pero permisos de user aún abiertos. Definir ciclo de vida de cuentas/sesiones y autoridad admin antes de congelar contratos.
7. **Dependencia opcional de proveedores:** cambios de API, coste y políticas. Aislar proveedores por ports/adapters y asegurar modo desconectado determinista.
8. **Portabilidad Windows:** desarrollar/probar en laptop de Lino sin estrechar requisitos a ese equipo; documentar matriz mínima/recomendada y compatibilidad en otros equipos.
9. **Publicación del proceso de IA:** G-6b permite publicar archivos de agentes y trabajo asistido; higiene de rutas, secretos y datos de documentos es requisito continuo.

## 6. Relevo

Intake y entrevista completados. Se entregan borradores documentales únicamente. Lino debe confirmar que reflejan su visión; después se retorna al CTO para consolidar arquitectura y SDD y llevar el alcance a aprobación G-1. P4 debe permanecer en cero. No se inició Fase 0, no se escribió código ni pruebas, no se instalaron dependencias, no se ejecutó Docker ni Git, no se usaron servicios externos y no se invocaron proveedores LLM.
