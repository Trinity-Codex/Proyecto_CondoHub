# Proposal

## Why

El cliente respondió (27-nov) que quiere el estado de gastos comunes con el formato de la liquidación de ejemplo que enviaron. Hoy el aviso de cobro y el detalle del cobro muestran un subtotal por categoría; la liquidación pide cada egreso con su proveedor, N° de documento y la parte que corresponde a la unidad, más datos del residente, último pago, gráfico de 12 meses y los textos de la administración.

Issue: Closes #152 (el último de sus 3 PR; los anteriores llevan `Refs #152`). Prioridad alta, MoSCoW Should. Vence el 11-dic.

## What Changes

- Encabezado del aviso y del detalle con residente, fecha de emisión y último pago (o «Sin pagos registrados»).
- Egresos por categoría, cada uno con proveedor, descripción, N° de documento (#154), fecha, monto de la unidad y monto total, con subtotales.
- **Monto de la unidad** por egreso: mismo prorrateo de la emisión (`ESTRATEGIAS`), informativo. Si la suma no cuadra al peso con el cobro, gana el monto cobrado y una nota lo explica.
- Sección «Egresos contra fondos» con los egresos del fondo de reserva del mes.
- Bloques «Observaciones de la administración» (`datos_transferencia`) y «Mensaje de la administración» (`mensaje_cobro`), de #151; se ocultan si están vacíos.
- Gráfico de barras de egresos de los últimos 12 meses (tabla o imagen del servidor; sin JavaScript en el PDF).
- PDF paginado sin cortar filas y con el encabezado de las tablas repetido.
- **BREAKING (de #115):** el residente pasa a ver descripción, proveedor y fecha de los egresos que no son remuneraciones. Las remuneraciones siguen en una sola línea, sin nombres.

## Capabilities

### New Capabilities
- Ninguna.

### Modified Capabilities
- `pagos`: se modifica «Estado de cuenta del residente» (ya no oculta el detalle de los egresos que no son sueldos) y se agrega «Aviso de cobro con el formato de la liquidación».

## Impact

- `apps/pagos`: `aviso.py`, `consultas.py`, `views.py`, plantillas `pagos/pdf/aviso.html` y `pagos/detalle.html`, `demo.py`, pruebas.
- Solo lectura de `apps/gastos` y `apps/condominios`; sin migraciones ni cambios en `reportes.py`.
- Fuera de alcance: remuneraciones por cargo (pregunta C), otros fondos y cobros que se repiten (D), vencimiento a 10 días (F), y editar los campos de #151/#154.
