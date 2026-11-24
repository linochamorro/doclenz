# IMP-T03 — Frontend de comprobantes: Biblioteca, Importar, Visor con ítems, Búsqueda y Evals

- **Bloque:** `P-05-IMP` · **Depende de:** `IMP-T02` · **Rol:** Designer + Developer · **Riesgo:** 2
- **Criterios:** `CA-07` (≥14 pruebas frontend), `CA-08` · **Estado:** `PENDIENTE` · **Fecha:** `2026-11-23`

## 1. Objetivo
1. **Biblioteca:** sin selector manual de perfil; `accept` solo PDF/imágenes; filtro `Todos`/`Boletas`/`Facturas`; tabla/tarjetas con badge `Factura`/`Boleta`, serie-número, emisor+RUC, fecha, moneda+total y borrado según RBAC. Avisos claros ES/EN para `NOT_A_RECEIPT`, `UNREADABLE_RECEIPT` y `UNSUPPORTED_MEDIA_TYPE`.
2. **ImportFolderDialog:** traducir todos los códigos de motivo del resumen `imported`/`skipped`/`failed` (cierra el residual POST-02 de P-05a).
3. **Visor:** mantener descarga autenticada y panel de páginas/citas; añadir ficha editable de **Datos del comprobante** (cabecera tipo/serie/correlativo/fecha/hora/vencimiento/moneda/forma de pago; emisor RUC/razón social/dirección; cliente tipo/número/nombre/dirección; montos subtotal/IGV/descuentos/cargos/total + warnings) guardando vía `PATCH /api/v1/documents/{id}/receipt` con persistencia tras F5, y **tabla editable de ítems** (cantidad, unidad, descripción, precio unitario, importe; añadir/eliminar filas).
4. **Búsqueda/Consulta/Evals:** filtros `Todos`/`Boleta`/`Factura`, fecha exacta/rango y texto (placeholder RUC, razón social, serie o producto); citas al visor; etiquetas y métricas del dataset de comprobantes (clasificación/rechazo, precisión de campos e ítems).
5. **Calidad:** Dirección A, 0 gradientes, WCAG AA Claro/Oscuro, paridad ES/EN total, focus trap y teclado.

## 2. Verificación
Tester re-collect con `archivo::test` para **CA-07 ≥ 14** y CA-08; `pnpm test/typecheck/lint/build/audit` y higiene 0. Sin aserciones de ausencia como `PASSED`.

## 3. Límites
Sin Docker, LLM reales, push, `%TEMP%`, rutas de host, `RIESGO ACEPTADO` sin `G-10` ni commits sin reportes. No iniciar IMP-T04.
