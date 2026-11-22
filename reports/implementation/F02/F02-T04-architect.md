# F02-T04 — cierre Architect

Estado: **PASSED**.

CA-09 fue verificado independientemente por Tester. El detalle de aceptación, métricas y teardown está en `F02-T04-tester.md`; el Developer y la secuencia RED/GREEN están en `F02-T04-developer.md` y `evidence/F02-T04-{red,green,focused-final}.txt`.

- Suite focal F02: **110 passed, 2 skipped, 0 failed**.
- Pruebas independientes del router de perfiles: **13 passed, 0 failed**.
- Suite global backend F00+F01+F02: **215 passed, 3 skipped, 0 failed**, 218 recolectadas; incluye `test_contract_guard.py`.
- Calidad final desde `backend/`: Ruff 0, format 26 archivos conforme, mypy estricto 44 archivos sin errores, `uv audit --locked` sin vulnerabilidades conocidas y `check-hygiene.py` 0/P4=0.
- Warning: StarletteDeprecationWarning preexistente al usar `httpx` con `TestClient`; no genera fallos.

Decisiones de implementación relevantes: se protegen los IDs/slugs de perfiles integrados para mantenerlos estables; perfiles en uso no se eliminan; el schema rechaza propiedades de control como `slug`/`is_system_default`; PATCH valida únicamente campos definidos en el perfil del documento y registra el actor/fecha de corrección. Las pruebas verifican perfil aislado, creación admin múltiple, user read-only, 403, 409 y errores de validación.

Revisión de cierre Architect: P4=0 después de los reportes, `uv audit` limpio, `tests/.tmp/` conserva solo directorios históricos F01-T02..T04, sin procesos `python`, `uv` o `pytest` propios activos. No se usaron `%TEMP%`, Docker, APIs externas ni se escribieron cambios Git.

Con T01, T02, T03 y T04 completadas, la secuencia de tareas F02 queda lista para cierre de fase; CA-10 queda satisfecho según evidencia ejecutada. La observación de licencia individual del diccionario OCR y los límites de evaluación sintética permanecen como recomendaciones documentadas, no como riesgo aceptado.
