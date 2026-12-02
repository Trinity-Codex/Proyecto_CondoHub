## Context

El aviso (`apps/pagos/aviso.py`) y el detalle ya reciben `egresos_para_residente(periodo)`, que agrupa por categoría y oculta descripción, proveedor y fecha por privacidad (#115). La emisión reparte el **total** de egresos con `ESTRATEGIAS[periodo.criterio_prorrateo].calcular()` (método del resto mayor), no egreso por egreso.

## Decisions

1. **Monto de la unidad por egreso:** se calcula con la misma estrategia del período sobre las mismas unidades que la emisión, una vez por egreso. No se reimplementa el prorrateo. Como el resto mayor se aplica al total y no a cada egreso, la suma de las partes puede diferir en unos pesos del cobro: el cobro manda y se muestra una nota solo si hay diferencia. Es informativo y no se guarda.
2. **Privacidad (conflicto con #115):** el residente ve proveedor, descripción, N° de documento y fecha de los egresos que no son remuneraciones, porque la liquidación del cliente lo pide. Las remuneraciones se mantienen en una sola línea y sin datos personales (opción C1). Riesgo aceptado: una descripción libre podría nombrar a un tercero; se muestra con el escape normal de Django.
3. **Una sola fuente:** `egresos_para_residente` sigue siendo la única consulta de egresos del residente; devuelve además las filas por categoría. El aviso y el detalle la comparten.
4. **Egresos contra fondos:** se leen de `MovimientoFondo` de tipo EGRESO con fecha dentro del mes del período. No hay modelo nuevo.
5. **Último pago:** el pago vigente más reciente de la unidad (`Pago.objects.vigentes()`), con fecha, monto y folio. El folio es «Pago N° {pk}», igual que el comprobante (el modelo no tiene un campo `folio`). Solo cuenta los pagos de cobros que quien mira puede ver (#46) y hasta el período del aviso.
6. **Gráfico:** barras con una `<table>` de anchos porcentuales (CSS 2 básico de xhtml2pdf), 12 meses terminando en el período; los meses sin datos salen en cero y menos de 12 meses no falla.
7. **Campos de otros Issues:** `{% if %}` sobre `egreso.numero_documento`, `condominio.datos_transferencia` y `condominio.mensaje_cobro`, con `|linebreaksbr` y sin `|safe`; el aviso se genera igual si no existen.

## Risks / Trade-offs

- Descripción libre visible al residente (decisión 2).
- Rendimiento: 60 egresos × unidades del condominio; objetivo menos de 3 s, con prueba.
- El detalle y el aviso deben seguir cuadrando con Mi cuenta y con el reporte de morosidad.
