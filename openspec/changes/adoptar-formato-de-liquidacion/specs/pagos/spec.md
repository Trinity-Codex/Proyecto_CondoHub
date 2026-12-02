## MODIFIED Requirements

### Requirement: Estado de cuenta del residente
Mi cuenta SHALL mostrar los cobros, pagos y saldos de las unidades donde la residencia activa cubra algún día del mes cobrado, y el panel MUST aplicar ese filtro a la deuda. El detalle SHALL agrupar los egresos por categoría con subtotales que sumen el total del período. Cada egreso que no sea una remuneración SHALL mostrar su proveedor, descripción, N° de documento y fecha. Las remuneraciones SHALL salir en una sola línea «Remuneraciones del personal», sin descripciones libres, proveedores ni fechas de boleta. Cada ítem de cobro SHALL figurar como línea con nombre y monto.

#### Scenario: Residente al día
- **WHEN** un residente cuyos cobros están todos pagados abre Mi cuenta
- **THEN** ve saldo cero

#### Scenario: Cobro de otra unidad
- **WHEN** un residente abre por URL directa el cobro de una unidad que no es suya
- **THEN** el sistema responde 404

#### Scenario: Cobros anteriores a su llegada
- **WHEN** un residente cuya residencia comienza en marzo abre Mi cuenta y su unidad tiene una deuda de febrero
- **THEN** no ve el cobro de febrero y esa deuda no se suma a su saldo ni a la deuda de su panel de inicio

#### Scenario: Llegada a mitad de mes
- **WHEN** un residente cuya residencia comienza el 20 de marzo abre Mi cuenta
- **THEN** ve el cobro completo de marzo

#### Scenario: Cobro fuera de su período por URL directa
- **WHEN** un residente abre por URL directa un cobro de su unidad de un período anterior a su residencia
- **THEN** el sistema responde 404

#### Scenario: Residente dado de baja
- **WHEN** una persona dada de baja de una unidad, que sigue siendo residente activa de otra unidad, abre Mi cuenta
- **THEN** ve solo los cobros de la unidad donde sigue activa

#### Scenario: Egresos agrupados sin remuneraciones individuales
- **WHEN** un residente abre el detalle de su cobro y el período tiene los sueldos «Sueldo conserje (jornada completa)» y «Sueldo personal de aseo» y una factura de aseo con proveedor y N° de documento
- **THEN** ve una sola línea «Remuneraciones del personal» con la suma de ambos sueldos y sin sus descripciones, ve la factura con su proveedor, descripción, N° de documento y fecha, y la suma de los subtotales es igual al total de egresos del período

#### Scenario: Detalle completo solo para la administración
- **WHEN** un residente pide por URL directa el detalle de un período en gastos
- **THEN** el sistema responde 403, y el administrador y el comité reciben 200 con el detalle línea a línea

#### Scenario: Categoría fuera de las opciones del modelo
- **WHEN** un residente abre el detalle de un cobro cuyo período tiene un egreso con una categoría que no está entre las opciones del modelo
- **THEN** el sistema responde 200 y muestra esa categoría con su valor crudo y su subtotal

#### Scenario: Período con un solo egreso de remuneraciones
- **WHEN** un residente abre el detalle de un cobro cuyo período solo tiene un egreso de remuneraciones
- **THEN** ve la línea «Remuneraciones del personal» con ese subtotal (riesgo aceptado, ver design.md) y no ve la descripción libre del egreso

#### Scenario: Ítems de cobro desglosados en el detalle
- **WHEN** un residente abre el detalle de un cobro que tiene una cuota extraordinaria y una multa
- **THEN** ve una línea por cada ítem con su nombre y monto, y la parte de los gastos, el fondo de reserva y esas líneas suman el total a pagar

#### Scenario: Ítems de cobro en el estado de cuenta, el aviso y la descarga
- **WHEN** un residente abre Mi estado de cuenta, descarga el aviso de cobro en PDF o descarga sus datos, y su cobro tiene ítems
- **THEN** el estado de cuenta muestra en pantallas medianas y grandes el monto de ítems de cada cobro (en el celular el desglose queda en el detalle), y el aviso y la descarga muestran cada línea con su nombre y monto

#### Scenario: Multa dirigida a otra unidad
- **WHEN** el administrador cobra una multa solo a otra unidad del condominio y un residente abre el detalle, el aviso o la descarga de su propio cobro de ese período
- **THEN** no ve la línea de la multa ajena, y el cobro de la otra unidad por URL directa responde 404, igual que un cobro de otro condominio

## ADDED Requirements

### Requirement: Aviso de cobro con el formato de la liquidación
El aviso de cobro en PDF y el detalle del cobro SHALL seguir la estructura de la liquidación del cliente: encabezado con residente, fecha de emisión y último pago vigente; egresos con su monto de la unidad, calculado con el prorrateo de la emisión; egresos contra fondos; caja; evolución de 12 meses; y los textos de la administración. Si los montos de la unidad no cuadran con el cobro, el monto cobrado MUST prevalecer con una nota. El aviso MUST generarse aunque falten los datos de otros Issues.

#### Scenario: Encabezado con último pago
- **WHEN** un residente descarga el aviso de una unidad que tiene un pago vigente y otro anulado más reciente
- **THEN** el encabezado muestra su nombre, la fecha de emisión y la fecha y el monto del pago vigente más reciente

#### Scenario: Unidad sin pagos
- **WHEN** se descarga el aviso de una unidad sin pagos vigentes
- **THEN** el encabezado dice «Sin pagos registrados»

#### Scenario: Monto de la unidad con alícuotas distintas
- **WHEN** el período reparte por alícuota entre unidades de alícuotas distintas
- **THEN** el monto de la unidad de cada egreso es el que calcula la estrategia de prorrateo del período y la nota de diferencia solo aparece si la suma no coincide con el cobro

#### Scenario: Textos de la administración
- **WHEN** el condominio tiene datos para transferir con saltos de línea y una etiqueta HTML, y mensaje vacío
- **THEN** el aviso muestra las observaciones con los saltos de línea y la etiqueta como texto, y no muestra el bloque del mensaje

#### Scenario: Aviso sin los campos de otros Issues
- **WHEN** se genera el aviso de un egreso sin N° de documento en un condominio sin textos de la administración
- **THEN** el PDF se genera, con «—» en la columna N° de documento y sin los bloques de la administración

#### Scenario: Gráfico con menos de 12 meses
- **WHEN** el condominio tiene egresos de solo 4 meses
- **THEN** el aviso se genera y el gráfico muestra los 12 meses con los faltantes en cero

#### Scenario: Acceso por rol
- **WHEN** un residente de la unidad, el administrador o el comité piden el aviso, y luego lo pide un residente de otra unidad y un usuario de otro condominio
- **THEN** los tres primeros reciben el PDF en el mismo formato (el residente solo si el mes está dentro de su residencia) y los dos últimos reciben 404

#### Scenario: Suma que cuadra con Mi cuenta y con morosidad
- **WHEN** se compara el total del aviso con Mi cuenta y con el reporte de morosidad de la misma unidad y período
- **THEN** los tres muestran el mismo monto

#### Scenario: Rendimiento
- **WHEN** se genera el aviso de un período con 60 egresos
- **THEN** el PDF se entrega en menos de 3 segundos
