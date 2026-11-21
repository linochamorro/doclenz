# F01-T01 — Reporte de Tester

**Estado:** `PASSED` — CA-01 y CA-02  
**Fecha:** `2026-11-21`  
**Rol:** Tester independiente

## Alcance verificado

Verifiqué el commit inicial local de F00, el acceso del paso 0 y la implementación pura de dominio conforme a P-01 y al SDD. No modifiqué código, pruebas ni documentación operativa.

## CA-01 — PASSED

- El `HEAD` actual es el commit local inicial `11564c7` (`chore: establish DocLenz F00 foundation`) sobre `main`.
- El commit contiene la fundación F00 y no incluye `backend/app/domain/**` ni `tests/unit/test_domain_policies.py`; la implementación F01 permanece como cambios de trabajo posteriores al commit.
- `git remote -v` no devolvió remotos. `git check-ignore .env` confirmó `.env` ignorado por `.gitignore`.
- Evidencia precommit registrada por Architect: `evidence/F01-T01-f00-initial-commit.txt` reporta higiene 0/P4=0, rama `main`, commit y ausencia de remoto/push. Revisé el commit con `git show`.
- Paso 0: probes independientes de Developer, Tester y Auditor confirmaron lectura efectiva de sus contratos y de las skills `security-audit`/`root-cause-diagnosis` desde la raíz correcta. La ruta exacta se pasó en los prompts efímeros; no quedó escrita en este reporte.

## CA-02 — PASSED

- `tests/unit/test_domain_policies.py` contiene 34 funciones `test_` y 46 casos recolectados por parametrización (requisito: al menos 18 pruebas nuevas).
- Verifiqué perfiles base (5 slugs acordados), creación de 100 perfiles propios sin límite artificial, normalización de slug y rechazo de campos duplicados/tipos no admitidos.
- La validación cubre formatos de fecha/hora, nombre, DNI peruano, requeridos y regla por perfil. La prueba invoice-vs-legal demuestra que la regla de campos de factura no se filtra al perfil legal.
- Cuota: mínimo 512 MiB, umbral 85 % con prueba del byte inferior y exacto, reserva de 2 GiB, límite de 50 MiB inclusive/exclusivo y rechazos de cuota/mediciones inválidas.
- RBAC: máximo 4 cuentas con composición 1 admin + 3 users, bootstrap único de admin, y borrado: admin global, user propio y rechazo de documento ajeno/rol desconocido.
- Evidencia TDD revisada: RED funcional inicial `35 failed, 1 passed` → GREEN `36`; RED de frontera de cuota `44 passed, 1 failed` → GREEN `45`; RED de etiquetas bilingües `45 passed, 1 failed` → GREEN `46`; REFACTOR con regresión global. La corrida inicial que falló por import/invocación está registrada como error técnico y no se cuenta como RED funcional.

## Ejecución independiente

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Suite focalizada de dominio | `46 passed, 0 failed` | `evidence/F01-T01-tester-focused-pytest.txt` |
| Suite completa `tests/unit` | `62 passed, 0 failed` (un aviso Starlette/httpx) | `evidence/F01-T01-tester-unit-pytest.txt` |
| Ruff (`app`, `tests/unit`, `tools/scripts`) | 0 errores | `evidence/F01-T01-tester-ruff.txt` |
| Mypy | 0 errores, 9 archivos | `evidence/F01-T01-tester-mypy.txt` |
| Higiene repo real | 0 findings / P4=0 | `evidence/F01-T01-tester-hygiene.txt` |

Un primer intento del Tester apuntó por error a una ruta de tooling fuera del proyecto; conservé su salida normalizada en `evidence/F01-T01-tester-ruff-initial-path-error.txt` y repetí Ruff con las rutas correctas del proyecto. El resultado final es limpio. Los dos directorios de `pytest --basetemp` se crearon dentro de `backend/.tmp/` y se eliminaron tras verificar que resolvían dentro de la raíz del proyecto.

## Revisión de alcance y dictamen

Las modificaciones de producto F01-T01 que revisé se limitan a `backend/app/domain/**` y `tests/unit/test_domain_policies.py`; el único ajuste preexistente de higiene es el orden de import en `tests/unit/test_health_and_config.py`. La Architect revirtió los deltas de formato F00 fuera de alcance antes de esta verificación final. No se tocó `.env`, no se usó `%TEMP%`, Docker, APIs LLM, remoto ni commit adicional.

No encontré defectos reproducibles ni desviaciones bloqueantes frente a CA-01/CA-02. **Dictamen independiente: `PASSED`.** El commit de cambios F01-T01 corresponde a Architect después de cerrar reportes e higiene.
