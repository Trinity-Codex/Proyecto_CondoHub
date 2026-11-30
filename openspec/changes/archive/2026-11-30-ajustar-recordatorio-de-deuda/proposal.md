# Proposal

Closes #150 · MoSCoW: **Should** · Hito «Ajustes cliente» (unir a más tardar el viernes 11-dic) · Respuesta 5 del cliente (27-nov).

## Why

El cliente pidió que el recordatorio de deuda llegue **al tercer día después del vencimiento**, por la plataforma y por correo. Hoy (#57) el aviso «después» sale apenas pasa el vencimiento: en la práctica, al día siguiente.

## What Changes

- El aviso de deuda se envía **desde el tercer día después del vencimiento**, solo si la unidad sigue con saldo en ese cobro.
- Los días de envío quedan en **una sola lista**, `DIAS_AVISO_DEUDA = [3]`. Se le preguntó al cliente si quiere repetirlo (pregunta B del 30-nov). Si responde «una vez» o «el día 3 y el 15», adoptar la respuesta es solo cambiar la lista.
- Si el comando no corrió justo ese día, el aviso sale en la siguiente corrida de la misma semana (hasta 6 días después), una sola vez.
- `RecordatorioEnviado` guarda el **día del aviso**, para admitir más de un aviso de deuda por cobro y persona. Lleva una migración que conserva los avisos ya enviados.
- El aviso **antes del vencimiento** no cambia.
- El texto del aviso sigue indicando el monto, el vencimiento y el enlace al cobro.

**Fuera del alcance:**
- Repetir el aviso cada 7 días (opción B2): se agrega solo si el cliente la elige.
- Quitar el aviso previo al vencimiento: el cliente no lo pidió.
- Programar el comando en el servidor (#29).

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `comunicacion`: MODIFIED «Recordatorios de pago».

## Impact

- **Mis carpetas:** `apps/notificaciones` (`recordatorios.py`, `models.py`, migración `0003`, `demo.py` y pruebas).
- **Sin cambios** en otras apps ni en el comando, que sigue siendo `python manage.py enviar_recordatorios [--fecha AAAA-MM-DD]`.
