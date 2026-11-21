# F01-T01 — Reporte de Developer

**Estado:** `DONE_WITH_CONCERNS` — implementación y verificaciones de Developer completas; CA-02 pendiente del dictamen independiente de Tester.  
**Fecha:** `2026-11-21`  
**Riesgo:** `2`  
**Criterios:** `CA-01`, `CA-02`.

## Alcance entregado

- Dominio puro añadido en `backend/app/domain/`: perfiles documentales, validación general y por perfil, políticas de cuota/espacio y reglas de capacidad/borrado RBAC.
- 34 funciones de prueba nuevas en `tests/unit/test_domain_policies.py`, 46 casos recolectados por parametrización; suite completa: 62 pasadas, 0 fallos.
- Cinco perfiles base RF-04: `general-note`, `invoice-receipt`, `utility-rent-receipt`, `legal-contract`, `record-appointment`. Perfiles propios no limitados por contador; slug derivado del nombre. Campos admiten labels ES/EN y esquema tipado (`text`, `date`, `time`, `number`, `currency`, `identity_doc`, `boolean`, `enum`).
- Validaciones generales de fecha ISO/local, hora, nombre y documento de identidad configurado. Reglas profile-scoped (`required_fields`) solo se procesan si se pasan junto al perfil correspondiente; la regla de campos de factura no afecta el perfil legal.
- Cuota: mínimo 512 MiB, aviso desde 85 % de uso proyectado, reserva libre mínima 2 GiB, tamaño máximo por archivo 50 MiB. Entrada exacta de 50 MiB se admite si cuota y reserva lo permiten. Telemetría bool/negativa se rechaza.
- RBAC puro: máximo total 4 cuentas con composición de un único admin + hasta 3 users; solo `admin` puede agregar el bootstrap admin y el user solo elimina documentos propios.

## Evidencia cronológica TDD

1. **Tests escritos primero.** La primera ejecución produjo `ModuleNotFoundError: app` porque el paquete de dominio aún no existía; se conserva en `evidence/F01-T01-red-initial.txt` como contexto técnico y no se cuenta como RED funcional. Un segundo intento sin `-c pyproject.toml` repitió el mismo error de invocación pytest; se corrigió usando el `pyproject.toml` del backend y no se contabiliza como comportamiento.
2. **RED funcional de dominio.** Con las pruebas recolectadas contra esqueleto sin implementar: `35 failed, 1 passed`; evidencia `F01-T01-red-domain.txt`. Las rutas absolutas de raíz/runtime se normalizaron.
3. **GREEN inicial:** 36 casos pasan tras implementar perfiles, validaciones, cuota y RBAC (`F01-T01-green.txt`). Al ampliar fronteras de cuenta/medición se detectó otra regresión de límite.
4. **RED de cuota exacta:** `44 passed, 1 failed` al convertir 85 % a `int` que truncaba el umbral; evidencia `F01-T01-red-boundary.txt`. Causa: `floor(quota * .85)` podía quedar fraccionalmente bajo 85 %.
5. **GREEN límite:** cálculo corregido con enteros (`projected_usage * 100 >= quota_bytes * 85`); el fixture prueba el primer byte entero que alcanza el umbral y el inmediatamente inferior. Suite focalizada `45 passed` en `F01-T01-green.txt`.
6. **RED etiquetas bilingües:** `45 passed, 1 failed` porque `ProfileField` no aceptaba `label_es`/`label_en`; evidencia `F01-T01-red-profile-labels.txt`. Añadidos los campos bilingües con fallback controlado al label existente; GREEN focalizado `46 passed` en `F01-T01-green-profile-labels.txt`.
7. **REFACTOR:** Ruff global encontró un import ordenado incorrectamente en prueba preexistente `tests/unit/test_health_and_config.py`; fue un ajuste de higiene autorizado, se capturó el primer diagnóstico en `F01-T01-ruff.txt`, se ordenó el import y se verificó todo el ámbito. Evidencias finales: `F01-T01-refactor-{pytest,ruff,mypy}.txt`.

## Resultado de verificaciones

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Suite focalizada dominio | 46 passed, 0 failed | `F01-T01-green-profile-labels.txt` |
| Suite completa `tests/unit` | 62 passed, 0 failed | `F01-T01-refactor-pytest.txt` |
| Ruff global (`app`, `tests`, `tools`) | `All checks passed` | `F01-T01-refactor-ruff.txt` |
| Mypy backend | 0 errores, 9 archivos | `F01-T01-refactor-mypy.txt` |
| Higiene repo real, post-reporte | pendiente de ejecución post-reporte por Architect; antes del reporte el último escaneo fue 0/P4=0 | evidencia Architect al cierre |

El único aviso de la suite es la deprecación Starlette/httpx previamente observada en F00; no afecta los resultados ni se cambió una dependencia fuera del alcance.

## Problemas y límites (campos de diagnóstico)

| Comportamiento / reproducción | Causa raíz | Corrección | Verificación / regresión | Superficie | Incertidumbre restante |
|---|---|---|---|---|---|
| La primera carga de tests no importaba `app.domain`. | El paquete del dominio aún no existía; además, pytest requería el archivo de configuración del backend al ejecutar una ruta de test explícita. | Crear módulos de dominio y usar `uv run pytest -c pyproject.toml ...` desde `backend/`. | Se conserva error inicial como diagnóstico y luego RED funcional con 36 casos recolectados. | Ejecución de tests en backend. | Ninguna en el comando final configurado. |
| La alerta con `int(quota * .85)` fallaba en el valor entero inmediatamente inferior/umbral. | Truncamiento de punto flotante en una cuota cuyo 85 % no es un entero. | Comparación entera sin truncar. | RED 44/1 → GREEN posterior 45/45 y suite global 62/62. | Dominio de cuota. | Ninguna para el umbral definido. |
| Los campos no aceptaban labels bilingües. | El objeto `ProfileField` solo exponía un label. | Añadir `label_es` y `label_en`, con labels base traducidos y fallback para perfiles propios. | RED 45/1 → GREEN 46/46. | Perfiles del dominio. | La política de unicidad global de slug corresponde al repositorio/servicio de persistencia de T02. |
| Ruff reportó imports desordenados en prueba existente. | Orden previo no conforme con Ruff global. | Aplicado `ruff --fix` a import de `TestClient`; sin cambio conductual. | Diagnóstico RED conservado; refactor Ruff global y suite completa pasan. | `tests/unit/test_health_and_config.py`. | Ninguna. |

## Límites y siguiente paso

- No instalé dependencias ni edité `pyproject.toml`/lockfiles. No Git en esta tarea; el commit inicial F00 fue realizado por Architect conforme CA-01.
- No usé Docker, APIs LLM, OCR/embeddings, remoto, secretos ni `%TEMP%`.
- Solo modifiqué `backend/app/domain/**`, `tests/unit/test_domain_policies.py` y la importación de `tests/unit/test_health_and_config.py`; evidencias e informe quedaron bajo `reports/implementation/F01/`.
- Tester debe emitir dictamen independiente de CA-02. No se crea commit de T01 hasta tener reporte Tester, reportes oficiales completos y check-hygiene=0.
