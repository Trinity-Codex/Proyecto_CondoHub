## 1. PR 1: encabezado y textos de la administración (`Refs #152`)

- [ ] 1.1 Validar este cambio con `openspec validate adoptar-formato-de-liquidacion --strict`
- [ ] 1.2 Consulta del último pago vigente de la unidad en `apps/pagos/consultas.py` (fecha, monto y folio; confirmar el folio)
- [ ] 1.3 Encabezado con residente (solo los de la unidad vigentes en el mes), fecha de emisión y último pago o «Sin pagos registrados», en `aviso.html` y `detalle.html`
- [ ] 1.4 Bloques «Observaciones de la administración» y «Mensaje de la administración» con `|linebreaksbr`, ocultos si están vacíos
- [ ] 1.5 Pruebas en `apps/pagos/tests.py`: encabezado, sin pagos, textos con HTML escapado, bloques ocultos, residente ajeno 404, otro condominio 404
- [ ] 1.6 Correr `makemigrations --check`, `python manage.py test apps` y `openspec validate --all --strict`

## 2. PR 2: egresos con detalle y fondo (`Refs #152`)

- [ ] 2.1 Extender `egresos_para_residente` con las filas por categoría (proveedor, descripción, N° de documento, fecha, monto total) sin tocar las remuneraciones
- [ ] 2.2 Monto de la unidad por egreso con `ESTRATEGIAS` y nota si la suma difiere del cobro
- [ ] 2.3 Sección «Egresos contra fondos» desde `MovimientoFondo` tipo EGRESO del mes
- [ ] 2.4 Plantillas del aviso y del detalle con la tabla por categoría, subtotales y «—» sin N° de documento
- [ ] 2.5 Actualizar las pruebas de #115 que asumían «sin descripción» y agregar: alícuotas distintas, partes iguales, remuneraciones en una línea, suma que cuadra con Mi cuenta y con morosidad
- [ ] 2.6 Datos demo ficticios en `apps/pagos/demo.py`
- [ ] 2.7 Verificación completa y `/code-review high`

## 3. PR 3: gráfico, paginación y cierre (`Closes #152`)

- [ ] 3.1 Consulta de egresos de los últimos 12 meses y gráfico de barras en tabla
- [ ] 3.2 Paginación del PDF: filas sin cortar y encabezado de tablas repetido
- [ ] 3.3 Pruebas: menos de 12 meses, aviso sin los campos de #151 y #154, PDF de 60 egresos en menos de 3 s
- [ ] 3.4 Revisar a 1440×900, 375×812 y con el texto al 200 %
- [ ] 3.5 Verificación completa, `/code-review high` y `/opsx:archive`
