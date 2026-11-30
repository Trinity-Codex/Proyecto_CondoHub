# Proposal

## Why

En la liquidación de ejemplo del cliente (respuesta 1, 27-nov) cada egreso muestra el número de su boleta o factura. CondoHub guarda la fecha del documento y el proveedor, pero no su número.

Issue: Closes #154. Prioridad MoSCoW: **Should**, hito «Ajustes cliente» (unir a más tardar el 11-dic).

## What Changes

- **Campo `Egreso.numero_documento`** (`CharField` «N° de documento», hasta 30 caracteres, opcional): hay egresos sin documento (sueldos). Nombre acordado con #152, cuyo aviso de cobro lo leerá con `{% if %}`.
- **Formulario de egresos** con el campo nuevo; solo se edita con el período abierto, igual que el resto del egreso.
- **Lista de egresos del período** muestra el número bajo la descripción cuando existe.
- **Admin de Django**: `list_display` y `search_fields` incluyen el número.
- **Datos demo** con números ficticios («F-1023», «B-55…»).
- Migración `0009` que solo agrega la columna.

Fuera del alcance:
- Mostrar el número en el aviso PDF (#152, Winderson); la prueba correspondiente va en el PR que se una segundo.
- Exportación de egresos: no existe una exportación por egreso en `apps/gastos`; el reporte de gastos agrupa por categoría y no lista egresos individuales.
- Validar el formato o la unicidad del número.

## Capabilities

### New Capabilities
- Ninguna.

### Modified Capabilities
- `gastos-comunes`: modifica el requisito «Egresos del período».

## Impact

- `apps/gastos`: `models.py`, migración, `forms.py`, `admin.py`, `demo.py`, `periodo_detalle.html` y `tests.py`.
- Sin dependencias nuevas. Sin rutas de escritura nuevas (no toca `POST_PERMITIDOS`).
