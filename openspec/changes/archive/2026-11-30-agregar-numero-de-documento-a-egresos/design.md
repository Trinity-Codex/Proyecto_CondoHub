# Design

## Context

`Egreso` ya guarda `fecha` («Fecha de la boleta o factura») y `proveedor`. #152 (aviso de cobro, Winderson) leerá `egreso.numero_documento` con `{% if %}`, por lo que el nombre y el tipo están fijados y el orden de unión de los PR no importa.

## Goals / Non-Goals

**Goals:** guardar, editar y mostrar el número; buscarlo en el admin; datos demo ficticios.
**Non-Goals:** validar formato o unicidad, mostrarlo en el aviso PDF, exportación (no existe por egreso).

## Decisions

1. **`CharField("N° de documento", max_length=30, blank=True, default="")`.** Texto, no número: hay prefijos («F-1023», «B-55»). Vacío en vez de `null`, según la convención de Django para textos. Sin unicidad: un mismo proveedor puede repetir folios entre boletas y facturas y el cliente no la pidió.
2. **Bloqueo por período emitido.** La vista de edición de egresos ya rechaza egresos de períodos emitidos; el campo hereda esa regla sin código nuevo. Se verifica con una prueba.
3. **Lista de egresos.** El número va bajo la descripción, junto al proveedor, para no agregar una columna en pantallas de 375 px.
4. **Una migración (`0009`)** solo con `AddField`; las filas existentes quedan con cadena vacía.
