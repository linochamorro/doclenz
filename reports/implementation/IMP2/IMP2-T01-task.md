# IMP2-T01 — Reconstrucción visual OCR/PDF + fix RUC SUNAT + extractor multi-formato + reextract

- **Bloque:** `P-05-IMP2` (mejora tras la Ronda 2 exploratoria de Lino) · **Riesgo:** 2
- **Paquete:** `docs/sdd/packages/P-05-IMP2-sunat-parser-viewer.md` · **Criterios:** `CA-01`, `CA-02`, `CA-03`
- **Rol:** Developer · **Estado:** `EN CURSO — Paso 0 verificado` · **Fecha:** `2026-11-24`
- **P4 = 0** (ruta exacta del proyecto solo en prompts en memoria; datos 100 % sintéticos)

---

## 1. Paso 0 — Verificación obligatoria

### 1.1 Contratos y skills
Leídos íntegramente los cinco contratos de rol (`architect`, `developer`, `designer`, `tester`, `auditor`). Skills accesibles y leídas: `browser-qa`, `impeccable`, `root-cause-diagnosis`, `performance-review` (más `security-audit` disponible).

### 1.2 Subagentes independientes
Cuatro probes (Developer, Designer, Tester, Auditor) con la ruta exacta del proyecto **en memoria** y sin escritura en disco:

| Rol | Contrato | Skills verificadas | Paquete IMP2 | Otro | Fallos |
|---|---|---|---|---|---|
| `Developer` | SÍ | `root-cause-diagnosis`, `performance-review` | SÍ | `local_ocr.py` leído | NINGUNO |
| `Designer` | SÍ | `browser-qa`, `impeccable` | SÍ | dirección visual leída | NINGUNO |
| `Tester` | SÍ | `browser-qa` | SÍ | re-collect y P4 confirmados | NINGUNO |
| `Auditor` | SÍ | `security-audit`, `performance-review` | SÍ | contrato API leído | NINGUNO |

**Dictamen Paso 0:** acceso operativo real; sin `NEEDS_CONTEXT`. Cualquier error de ruta/CWD en el prompt se corrige y reintenta autónomamente.

### 1.3 Hallazgo de acceso relevante
El Developer confirmó que `_recognize()` en `local_ocr.py` solo toma `item[1]` (texto) sin reconstrucción por coordenadas y que `_extract_pdf()` usa `page.get_text("text")`: son los dos puntos concretos a modificar.

### 1.4 Línea base
Git: 20 commits limpios en `main` hasta `b07ffee`, sin push; gobernanza de apertura P-05-IMP2 pendiente de commit. `check-hygiene.py = 0 findings`. Sin Docker, LLM reales, dependencias nuevas ni borrado de `temporary/`.

---

## 2. Alcance (CA-01 ≥8, CA-02 ≥20, CA-03 ≥6)
1. **Reconstrucción visual `(y, x)`** en `LocalOcrAdapter`: RapidOCR `bbox` agrupando líneas por tolerancia vertical y ordenando tokens por `x_min`; PyMuPDF con `get_text("words")` en orden visual, con fallback OCR.
2. **Fix RUC SUNAT**: pesos `(5,4,3,2,7,6,5,4,3,2)`, `diff = 11 - (weighted % 11)` y `10→0 / 11→1`; warning `INVALID_RUC_CHECK_DIGIT` nunca bloqueante.
3. **Series y correlativos**: `([FB][A-Z0-9]{3}|E[B0-9][0-9]{2})` + `-` + `\d{1,8}`, con señal estructural fuerte; rechazo de constancias de pasarela como `NOT_A_RECEIPT`.
4. **Extractor multi-layout** de los 4 formatos sintéticos: cabecera, emisor, dirección multilínea, cliente/DNI/RUC (2 RUCs en facturas), moneda, forma de pago, montos multilínea (`S/`, `S/.`, ruido `Si`) e ítems.
5. **`POST /api/v1/documents/{id}/reextract`** (admin y user) con origen protegido, sin huérfanos y `is_manually_edited=False`; Evals actualizados sin regresión.

## 3. Límites
100 % datos sintéticos (RUCs válidos módulo 11); sin constancias de pasarela aceptadas; sin Docker (G-7), LLM reales (G-5), dependencias nuevas (G-8), push (G-12), borrado de `temporary/` (G-11), `%TEMP%`, rutas de host, `RIESGO ACEPTADO` sin `G-10` ni commits sin reportes.
