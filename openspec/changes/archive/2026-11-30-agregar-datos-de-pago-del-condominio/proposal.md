# Proposal

Closes #151 · MoSCoW: **Should** · Hito «Ajustes cliente» (unir a más tardar el viernes 11-dic) · Respuesta 1 del cliente (27-nov).

## Why

El cliente quiere que el estado de gastos comunes se parezca a la liquidación de ejemplo que envió. Esa liquidación trae dos textos de la administración que CondoHub hoy no guarda: los **datos para transferir** (banco, tipo y número de cuenta, RUT y correo para enviar el comprobante) y un **mensaje de la administración** (por ejemplo, el plazo de pago o cómo identificar la transferencia).

## What Changes

- Dos campos de texto en `Condominio`, con los **nombres acordados con Winderson** (#152 los lee en el aviso PDF y en el detalle del cobro):
  - `datos_transferencia`: `TextField(blank=True, default="")`
  - `mensaje_cobro`: `TextField(blank=True, default="")`
- Se editan en «Datos del condominio» (#116), en una sección nueva «Datos de pago». Solo el administrador; comité, conserje y residente reciben 403.
- Hasta 1.000 caracteres cada uno, con un ejemplo **ficticio** como ayuda. El texto se guarda tal cual y se muestra escapado (sin HTML).
- El cambio queda en la auditoría (#27), porque son datos de pago.
- Datos demo ficticios en los dos condominios de `cargar_demo`.

**Fuera del alcance:**
- Mostrar los textos en el aviso PDF y en el detalle del cobro: lo hace Winderson en #152. La prueba que comprueba que el PDF los muestra la agrega el PR que se una segundo.
- Validar que los datos bancarios sean reales (es texto libre de la administración).
- Habilitar la edición en la demo de Render: «Datos del condominio» no está en `POST_PERMITIDOS` y la decisión es de Walther.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `condominios`: se agrega el requisito «Datos de pago del condominio».

## Impact

- **Mis carpetas:** `apps/condominios` (modelo, migración, formulario, plantilla `datos.html`, auditoría, `demo.py` y pruebas).
- **Sin cambios** en `config/`, `templates/base.html`, `requirements.txt` ni en las carpetas de Winderson.
- **Contrato:** los nombres `datos_transferencia` y `mensaje_cobro` no cambian sin avisar a Winderson.
