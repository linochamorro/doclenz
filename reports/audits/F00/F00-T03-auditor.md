# F00-T03 — Dictamen de Auditor

**Conclusión:** `NOT_READY`  
**Fecha:** `2026-11-21`  
**Riesgo revisado:** `2`  
**Cobertura:** configuración Git/env, scanner de higiene, workflow CI y auditoría de dependencias backend/frontend.

## Alcance y método

- Leídos AGENTS, STATE, paquete P-00, task de T03, contrato Auditor, skill `security-audit` y lentes aplicables.
- Inspeccionados `tools/scripts/check-hygiene.py`, `tests/unit/test_check_hygiene.py`, `.gitignore`, `.env.example` y `.github/workflows/ci.yml`; no se leyó `.env`.
- Reejecutados `uv audit --project backend --locked` y `pnpm --dir frontend audit --json`; ver evidencia normalizada en `reports/implementation/F00/evidence/F00-T03-auditor-review.txt`.
- Parseado el workflow con el `js-yaml` ya instalado en el workspace; se verificaron los jobs SQLite/pgvector y el servicio `pgvector/pgvector:pg16`. No hubo validador semántico GitHub Actions disponible.
- `check-hygiene.py` sobre el repositorio actual devuelve cero hallazgos. El estado Git aún no tiene commit; la revisión del índice cubre rutas que estén en el índice.

## Hallazgos

### AUD-F00-T03-01 — pytest vulnerable en el grupo de desarrollo

- **Severidad / evidencia / confianza:** `MEDIUM` · `CORROBORATED` · `HIGH`.
- **Activo:** entorno de desarrollo y ejecución de pruebas en CI Linux.
- **Escenario:** un usuario local en un host Unix compartido podría interferir con el directorio temporal que pytest usa, causando denegación de servicio o posiblemente elevación de privilegios.
- **Evidencia:** `backend/pyproject.toml` limita pytest a `<9.0`; `backend/uv.lock` resuelve `8.4.2`. `uv audit` devolvió dos IDs que se deduplican como un único problema: `GHSA-6w46-j5rx-g56g` / `PYSEC-2026-1845`, ambos para CVE-2025-71176. GitHub clasifica el advisory como `Moderate`, CVSS 6.8, afectado `<9.0.3` y corregido en `9.0.3` ([advisory oficial](https://github.com/advisories/GHSA-6w46-j5rx-g56g), [release 9.0.3](https://github.com/pytest-dev/pytest/releases/tag/9.0.3)).
- **Reproducción segura:** auditoría de lock sin instalar ni ejecutar explotación: `uv audit --project backend --locked --output-format text` → dos registros para el mismo CVE, fix `9.0.3`.
- **Impacto:** pytest es dependencia de desarrollo/pruebas, no dependencia de runtime de la aplicación. El advisory aplica al manejo de directorios temporales Unix; el riesgo local Windows descrito para el entorno de Lino no reproduce esa condición, pero el workflow usa un runner Ubuntu. El runner CI es efímero, lo que reduce exposición; no elimina el hallazgo.
- **Probabilidad:** `LOW` en el runner efímero y `LOW–MEDIUM` en un host Unix compartido; el ataque requiere presencia local.
- **Cobertura:** `SUFFICIENT` para confirmar versión y advisory; no se ejecutó explotación.
- **Resultado esperado:** usar pytest `>=9.0.3` con límite superior compatible, regenerar `uv.lock`, repetir `uv audit` sin este advisory y reejecutar pruebas en el entorno soportado.
- **Recomendación:** `REMEDIATE`. No se acepta riesgo; no existe aprobación G-10.

### AUD-F00-T03-02 — `.tmp` queda fuera del escaneo y no está prohibido en el índice

- **Severidad / evidencia / confianza:** `MEDIUM` · `REPRODUCED` · `HIGH`.
- **Activo:** higiene pública y artefactos de diagnóstico/tooling.
- **Escenario:** un archivo temporal bajo una carpeta `.tmp` podría contener una ruta del host o un valor sensible; el scanner omite todo `.tmp`, pero `.gitignore` no la excluye y `is_forbidden_git_path()` tampoco la marca como prohibida.
- **Evidencia:** `SKIP_DIRS` incluye `.tmp`; `.gitignore` carece de patrón `.tmp/`; la comprobación directa `is_forbidden_git_path('backend/.tmp/cache.txt')` devuelve `False`. Como consecuencia, si se añade al índice, el escaneo no la bloquea.
- **Reproducción segura:** inspección estática y función pura sobre un nombre sintético; no se creó ni se indexó ningún archivo.
- **Impacto:** puede escapar del control P4/secreto y llegar a un commit accidental, pese al mensaje de “cero hallazgos”.
- **Probabilidad:** `MEDIUM` mientras tooling cree cachés o logs locales con ese nombre.
- **Cobertura:** `SUFFICIENT` para reproducir el hueco de política; no se modificó el índice.
- **Resultado esperado:** ignorar `.tmp/` en Git y añadir `.tmp` al conjunto de rutas prohibidas del índice con una prueba positiva; alternativamente, dejar de excluirlo del escaneo de contenido y asegurar limpieza.
- **Recomendación:** `REMEDIATE`.

### AUD-F00-T03-03 — detección POSIX limitada a raíces enumeradas

- **Severidad / evidencia / confianza:** `MEDIUM` · `REPRODUCED` · `HIGH`.
- **Activo:** requisito P4 y reportes/código publicados.
- **Escenario:** una ruta absoluta POSIX ubicada bajo una raíz distinta de las enumeradas en `_POSIX_PATH` no activa el detector.
- **Evidencia:** el patrón solo enumera `Users`, `home`, `tmp`, `private`, `root`, `mnt`, `workspace(s)`, `runner`, `Volumes`, `System`, `etc`, `var` y `opt`. Una prueba sintética construida bajo una raíz POSIX no enumerada devolvió `host path = False`.
- **Reproducción segura:** llamada pura al detector con una ruta sintética; el valor no se escribió en archivos ni se imprimió.
- **Impacto:** una ruta host válida en otra distribución, contenedor o mount puede permanecer en un archivo compartible; el escaneo real `0` no demuestra que esa clase esté cubierta.
- **Probabilidad:** `MEDIUM` en entornos con raíces/mounts no convencionales.
- **Cobertura:** `LIMITED`; las pruebas cubren un subconjunto de raíces conocidas.
- **Resultado esperado:** ampliar detección con reglas de ruta POSIX generales que preserven URLs y rutas API, y agregar pruebas para raíces variadas y falsos positivos.
- **Recomendación:** `REMEDIATE`.

## Controles que sí funcionan

- `.env` y `.env.*` (salvo `.env.example`) se excluyen del escaneo de contenido; el índice prohíbe `.env` real, `.local`, `temporary`, bases locales y llaves privadas.
- Los mensajes de hallazgo no imprimen el texto que coincide con un patrón de secreto.
- Las excepciones UI/UX se limitan a snippets exactos por archivo; no se excluye el directorio completo.
- `pnpm audit` registró cero vulnerabilidades en la resolución consultada. El archivo `.env.example` revisado contiene solo defaults locales, sin credenciales.
- El parser YAML confirmó sintaxis YAML válida y presencia del job SQLite, el job PostgreSQL y la imagen del servicio requerida. La cobertura no incluye validación semántica completa de expresiones GitHub Actions ni ejecución remota del workflow.

## Estado de CA-05..CA-07

- **CA-05:** tests y scan pasan, pero `NOT_READY` hasta cerrar los dos defectos del scanner y aportar evidencia RED/GREEN/REFACTOR completa. El reporte Developer indica que la salida RED detallada no quedó guardada como evidencia separada.
- **CA-06:** sintaxis YAML parseada con `js-yaml` y estructura requerida inspeccionada; queda pendiente que Tester confirme el criterio y que una validación semántica oficial esté disponible si el CTO la exige.
- **CA-07:** auditoría completada con hallazgo MEDIUM de pytest y hallazgos de cobertura P4; requiere correcciones. `uv audit`/`pnpm audit` no reportaron HIGH/CRITICAL, por lo que no hay vulnerabilidades severas descartadas como informativas.

## Dictamen

`NOT_READY`. Corregir y reauditar los tres hallazgos; luego Tester debe confirmar CA-05/06. No marcar T03 `PASSED` ni registrar `RIESGO ACEPTADO` sin G-10. No se instaló ninguna herramienta, no se usó Docker ni se modificó código.

---

## Revisión posterior a remediación — 2026-11-21

**Conclusión de reauditoría:** `NOT_READY`  
**Cobertura:** revisión de addendum Developer, scanner/tests/ignore, reportes y evidencia actual; ejecución independiente de pruebas y checks de auditoría; Tester final aún pendiente. No se modificó código.

### Verificaciones actuales

- `pytest 9.2.0` está fijado en `backend/uv.lock`; el rango declara `>=9.0.3,<10.0`. `uv audit --project backend --locked` reporta cero vulnerabilidades conocidas y cero estados adversos. `pnpm audit --json` reporta 0 advisories (272 dependencias resueltas).
- `.tmp/` está en `.gitignore`; `git check-ignore -v backend/.tmp/audit-probe.txt` confirma la regla. `.tmp` está en `_UNSAFE_PARTS`; la prueba unitaria comprueba `is_forbidden_git_path()` para esa ruta.
- El detector ahora incluye 26 raíces POSIX comunes. La prueba sintética de raíz `srv` pasa; URLs y rutas `/api/...` quedan excluidas. La lista de snippets sigue basada en rutas y cadenas exactas, sin comodines ni exclusiones de directorio/archivo completo.
- Reejecutados suite unitaria (15 pasadas), Ruff, mypy, `check-hygiene.py` (0 hallazgos) y parseo `js-yaml` del workflow con presencia de los jobs y el servicio pgvector requeridos. Evidencia de auditor: `reports/implementation/F00/evidence/F00-T03-auditor-review.txt`; la evidencia de remediación está en `reports/implementation/F00/evidence/`.
- Los reportes conservan dos pares RED/GREEN reales de remediación. El informe de Developer confirma que falta la salida RED de la primera implementación original; no se reconstruye ni se presume por las corridas posteriores. El dictamen anterior de Tester `NO-PASSED` sigue vigente hasta que Tester emita re-verificación.

### Cierres de hallazgos originales

#### AUD-F00-T03-01 — pytest vulnerable en desarrollo

- **Estado:** `CLOSED` · severidad original `MEDIUM` · evidencia de cierre `CORROBORATED` · cobertura `SUFFICIENT`.
- **Evidencia:** lock actualizado a pytest `9.2.0`, versión superior al fix `9.0.3`; `uv audit --locked` ya no reporta vulnerabilidades. Se deduplicaron los dos IDs originales como el mismo CVE.
- **Impacto residual conocido:** ninguno identificado para este advisory en las dependencias resueltas. No se aceptó el riesgo; se corrigió.
- **Resultado esperado:** versiones fijadas permanecen en lock y `uv audit` se repite limpio en CI/local.

#### AUD-F00-T03-02 — `.tmp` omitido/no prohibido en índice

- **Estado:** `CLOSED` · severidad original `MEDIUM` · evidencia de cierre `REPRODUCED` · cobertura `SUFFICIENT`.
- **Evidencia:** `.tmp/` ignorado por Git, `.tmp` prohibido por el predicado de índice, y prueba positiva añadida. Se confirmó con `git check-ignore` y la función de control.
- **Impacto residual conocido:** el contenido local `.tmp` sigue fuera del escaneo de contenido, pero queda fuera del índice por las dos barreras revisadas. La protección depende de que el camino sea detectado por el predicado antes de un commit.
- **Resultado esperado:** mantener las dos barreras y la prueba de regresión; cualquier `git add -f` a `.tmp` debe producir hallazgo.

#### AUD-F00-T03-03 — raíces POSIX no enumeradas

- **Estado:** `OPEN / PARTIALLY REMEDIATED` · severidad `MEDIUM` · evidencia `REPRODUCED` · confianza `HIGH` · cobertura `LIMITED`.
- **Evidencia:** el caso anterior bajo `srv` ahora se detecta y la suite prueba ese caso. Sin embargo, `_POSIX_ROOT_NAMES` sigue siendo una lista cerrada de 26 nombres. Una ruta sintética bajo una raíz personalizada no incluida todavía devuelve `host path = False`.
- **Impacto:** el escáner no garantiza la política P4 para toda ruta absoluta POSIX; roots personalizados de mount o workspace podrían escapar.
- **Probabilidad:** `LOW–MEDIUM`, según los sistemas/contenedores documentados y sus mounts.
- **Resultado esperado:** definir el conjunto de raíces aceptadas como requisito, o generalizar la detección preservando URLs/rutas API con pruebas positivas y negativas. No afirmar cobertura universal mientras el detector siga enumerado.
- **Recomendación:** `REMEDIATE`.

### Hallazgo nuevo

#### AUD-F00-T03-04 — allowlist exime evidencia propia con texto de ruta POSIX

- **Severidad / evidencia / confianza:** `MEDIUM` · `REPRODUCED` · `HIGH`.
- **Activo:** reportes públicos y confiabilidad de `P4=0`.
- **Escenario:** una cadena con forma de ruta absoluta se mantiene dentro de `reports/implementation/F00/evidence/F00-T03-remediation-red.txt`; `SAFE_SYNTHETIC_SNIPPETS` contiene una excepción exacta para ese propio reporte.
- **Evidencia:** el scanner devuelve cero para el archivo debido a esa excepción; al evaluar el mismo contenido bajo una ruta sin excepción, devuelve `host path`. Es una fixture sintética, no una ruta real del host, pero la excepción sale del límite aprobado para snippets upstream y hace que el resultado cero dependa de una whitelist de reporte propia.
- **Reproducción segura:** lectura y evaluación pura del texto; no se escribió el path de prueba en otro artefacto.
- **Impacto:** un reporte propio puede incluir texto path-like y quedar exento, debilitando la garantía de P4 y haciendo más fácil normalizar accidentalmente un valor real dentro del mismo archivo.
- **Probabilidad:** `LOW`, condicionada a contenido path-like en evidencia; consecuencia de publicar evidencia no normalizada.
- **Cobertura:** `SUFFICIENT` para reproducir la excepción y su efecto.
- **Resultado esperado:** redactar/normalizar esa línea de evidencia a un marcador no absoluto (`<SYNTHETIC_POSIX_PATH>`) y eliminar la excepción específica al reporte; conservar el test construyendo el valor por concatenación en runtime para que la prueba siga siendo positiva sin persistir una ruta absoluta.
- **Recomendación:** `REMEDIATE`.

### Estado de aceptación

- **CA-05:** ejecución actual pasa, pero **no lo cierro**. Los ciclos de remediación sí prueban correcciones test-first; la salida RED de la implementación original sigue ausente y el Tester anterior dejó `NO-PASSED`. La nueva verificación independiente de Tester debe decidir contra el criterio formal si las evidencias RED/GREEN posteriores son suficientes. No inferir `PASSED`.
- **CA-06:** YAML parse y estructura requerida pasan con `js-yaml` disponible. La cobertura no incluye validador semántico completo de GitHub Actions; no se ejecutó `actionlint` ni CI remoto.
- **CA-07:** vulnerabilidad pytest cerrada, npm audit limpio, sin HIGH/CRITICAL reportados; la auditoría mantiene los dos hallazgos P4 abiertos arriba. No se declara riesgo aceptado.
- **Dictamen re-auditor:** `NOT_READY` hasta resolver AUD-F00-T03-03 y -04 y recibir dictamen independiente Tester sobre CA-05/06. CA-05 no se cierra por inferencia del reporte de Developer.

## Revisión final independiente posterior a Tester — 2026-11-21

**Dictamen de Auditor:** `NOT_READY` para CA-07 / cierre de F00-T03. El Tester re-verificó y dictaminó `PASSED` para CA-05 y CA-06; ese resultado es independiente y aceptado para esos criterios. La ausencia de la salida RED de la implementación original permanece documentada como limitación histórica y no se reconstruye; el Tester aceptó los dos ciclos de remediación RED/GREEN preservados para la versión actual. CA-06 tiene parseo YAML y estructura mínima confirmados, sin validación semántica completa de GitHub Actions.

### Evidencia y cierres confirmados

- **AUD-F00-T03-01 — pytest:** `CLOSED`. El lock resuelve pytest 9.2.0 y `uv audit --project backend --locked` está limpio. Los IDs de advisory iniciales correspondían a una sola causa; no quedan avisos de ese advisory en la resolución actual.
- **AUD-F00-T03-02 — `.tmp`:** `CLOSED`. `.tmp/` está ignorado y la ruta está prohibida por el control de índice, con prueba positiva. La evidencia independiente previa confirma ambas barreras.
- **CA-05:** Tester `PASSED` tras 12 pruebas enfocadas y 15 unitarias, scan real limpio, Ruff y mypy en cero. Acepto su dictamen. La limitación de evidencia RED original no invalida la evidencia durable de los dos ciclos de remediación que el Tester evaluó.
- **CA-06:** Tester `PASSED` con parser YAML disponible y comprobación de jobs SQLite/pgvector. La cobertura no acredita evaluación semántica integral de expresiones Actions ni ejecución del workflow.
- **Auditoría de dependencias:** `uv audit` sin vulnerabilidades y `pnpm audit` con cero advisories en la resolución consultada. No quedan HIGH/CRITICAL descartados como informativos.

### Hallazgos P4 que siguen abiertos

#### AUD-F00-T03-03 — detección POSIX basada en raíces enumeradas

- **Severidad:** `MEDIUM`; **estado:** `OPEN`; **confianza:** `HIGH`.
- **Evidencia reproducible:** se detectan las 26 raíces incluidas y el caso de prueba `/srv`; una ruta sintética bajo una raíz personalizada no incluida aún devuelve `host path = False`. URLs y rutas API probadas se excluyen.
- **Causa:** detector basado en lista cerrada, no en una definición exhaustiva de rutas host POSIX.
- **Impacto:** un path absoluto bajo un mount o workspace no previsto puede escapar a P4 aunque el escaneo real concluya con cero hallazgos.
- **Cobertura:** `LIMITED`; prueba positiva sobre raíces conocidas, no universal.
- **Recomendación:** generalizar el detector con criterios documentados y pruebas positivas/negativas para raíces diversas y falsos positivos; hasta entonces, no afirmar P4 universal.

#### AUD-F00-T03-04 — excepción de scanner para evidencia propia

- **Severidad:** `MEDIUM`; **estado:** `OPEN`; **confianza:** `HIGH`.
- **Evidencia reproducible:** una línea path-like dentro de la evidencia RED de remediación está exenta por una entrada específica en `SAFE_SYNTHETIC_SNIPPETS`; el contenido equivalente en una ubicación no exceptuada sí activa el detector.
- **Causa:** la allowlist exacta incluye evidencia del propio proyecto, fuera del conjunto de snippets sintéticos upstream acordado.
- **Impacto:** el escaneo puede declarar cero para una ruta path-like en un reporte propio; por ello, el resultado actual no acredita P4=0 estricto en los archivos del expediente.
- **Cobertura:** `SUFFICIENT` para reproducir la exención; no demuestra que exista una ruta real del host en el archivo.
- **Recomendación:** normalizar el texto a un marcador no absoluto y retirar la excepción del reporte; conservar la prueba construyendo el caso sintético en runtime.

### Disposición final

**CA-07: `NOT-PASSED` / sin dictamen limpio de Auditor.** Los controles de dependencias ya están limpios, pero los dos hallazgos P4 continúan abiertos y uno exime evidencia propia. No se declara `RIESGO ACEPTADO`; no corresponde cerrar CA-07 hasta corregir y reauditar ambos hallazgos. No se realizaron cambios de código ni instalaciones en esta reauditoría.

## Reauditoría final de remediación P4 — 2026-11-21

**Conclusión:** `READY` para CA-07 dentro del alcance F00-T03. Ambos hallazgos P4 anteriores quedan cerrados con comprobación actual reproducida; no identifico hallazgos bloqueantes abiertos en esta tarea.

### AUD-F00-T03-03 — detección POSIX de raíces personalizadas

- **Estado:** `CLOSED`; severidad original `MEDIUM`; evidencia `REPRODUCED`; confianza `HIGH`; cobertura `SUFFICIENT` para el control de rutas absolutas documentales revisado.
- **Cambio inspeccionado:** `_POSIX_ROOT_PATH` ya no enumera nombres de raíz. La prueba construye en runtime una ruta bajo un mount sintético personalizado; no se encontró allowlist de reporte/evidencia para ocultar ese contenido.
- **Reproducción actual:** la prueba focalizada `test_detects_posix_absolute_path_under_custom_mount_root` pasa; al evaluar el mismo patrón, `find_content_issues` reporta `host path`. URLs y endpoints API siguen cubiertos por pruebas negativas, y rutas relativas de navegación no se clasifican como absolutas.
- **Evidencia:** `evidence/F00-T03-custom-root-red.txt` conserva el fallo del detector anterior; `evidence/F00-T03-custom-root-green.txt` registra la suite tras la corrección (13 pasadas). La reejecución actual de la suite focalizada terminó en 13 pasadas, 0 fallos.
- **Causa y cierre:** el detector anterior dependía de raíces enumeradas; la expresión actual cubre rutas POSIX absolutas con segmentos generales. El caso de raíz personalizada previamente no detectado ahora falla cerrado como hallazgo.

### AUD-F00-T03-04 — excepción de scanner para evidencia propia

- **Estado:** `CLOSED`; severidad original `MEDIUM`; evidencia `CORROBORATED`; confianza `HIGH`; cobertura `SUFFICIENT`.
- **Inspección actual:** `SAFE_SYNTHETIC_SNIPPETS` no contiene claves de `reports/` ni de `reports/implementation/.../evidence/`. La excepción exacta del reporte propio observada en la auditoría anterior fue retirada. El texto de ruta en la evidencia RED se sustituyó por `<SYNTHETIC_POSIX_PATH>`.
- **Reproducción actual:** el scanner inspecciona la evidencia propia sin excepción y el escaneo total concluye `0 findings (P4=0, no secrets or prohibited indexed files)`. Las excepciones restantes corresponden a snippets sintéticos puntuales de archivos upstream documentados; no eximen reportes ni archivos completos.
- **Causa y cierre:** el falso negativo provenía de una excepción exacta asociada a evidencia del proyecto. Se eliminó esa excepción y se normalizó la evidencia, conservando el test sintético con construcción en runtime.

### Verificaciones de cierre CA-07

- `uv run --project backend pytest --config-file backend/pyproject.toml tests/unit/test_check_hygiene.py -q --basetemp tests/.pytest-tmp-auditor-p4` → 13 pasadas, 0 fallos.
- `uv run --project backend python tools/scripts/check-hygiene.py` → 0 hallazgos, código de salida 0.
- Escaneo estático confirmó que el catálogo de excepciones no apunta a reportes/evidencias propias. No leí `.env`, no instalé herramientas ni modifiqué código.
- Junto con las verificaciones anteriores de `uv audit` limpio, `pnpm audit` sin advisories, pytest actualizado y `.tmp` ignorado/prohibido en el índice, no quedan hallazgos originales abiertos en T03.
- Limitación fuera de bloqueo CA-07: la revisión de CI acredita parseo YAML y estructura mínima requerida; no acredita ejecución del workflow ni evaluación semántica completa de expresiones GitHub Actions.

**Dictamen final de Auditor para CA-07:** `READY`. Se cierran AUD-F00-T03-03 y AUD-F00-T03-04. Este dictamen no sustituye el de Tester ni declara verificados criterios fuera del alcance auditado.
