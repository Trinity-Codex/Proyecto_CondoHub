# Proposal

Closes #149 · MoSCoW: **Should** · Hito «Ajustes cliente» (unir a más tardar el viernes 11-dic) · Respuesta 6 del cliente (27-nov).

## Why

El cliente quiere que el recordatorio de un comunicado sin leer se repita **cada tres días** mientras el residente no lo lea. Hoy (#120) se envía una sola vez por comunicado y persona.

## What Changes

- El recordatorio se repite cada N días desde la publicación (N = el ajuste del condominio, 3 por defecto: días 3, 6, 9…) mientras se cumplan tres condiciones: el comunicado sigue vigente, el residente no lo ha leído y no pasaron más de 30 días desde la publicación.
- Se deja de enviar en cuanto el residente lo lee.
- Nunca dos recordatorios del mismo comunicado a la misma persona el mismo día, aunque el comando corra dos veces. Si el comando no corrió un día, la siguiente corrida envía solo el recordatorio que toca, sin «ponerse al día».
- `RecordatorioComunicado` guarda el número de recordatorio (1, 2, 3…), con migración. Los ya enviados quedan como el primero.
- El panel «Quién leyó el comunicado» muestra, para cada residente que aún no lee, cuántos recordatorios recibió y la fecha del último.
- La pantalla de ajustes explica que N es «cada cuántos días se recuerda».

**Fuera del alcance:**
- Cambiar el tope de 30 días o hacerlo configurable.
- Recordatorios para el comité o el conserje.
- Programar el comando en el servidor (#29).

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `comunicacion`: MODIFIED «Recordatorio de comunicados sin leer».

## Impact

- **Mis carpetas:** `apps/comunicados` (`recordatorios.py`, `models.py`, migración `0005`, `forms.py`, plantillas `lecturas.html` y `ajustes.html`, y pruebas).
- **Sin cambios** en el comando: sigue siendo `python manage.py enviar_recordatorios_comunicados [--fecha AAAA-MM-DD]`.
