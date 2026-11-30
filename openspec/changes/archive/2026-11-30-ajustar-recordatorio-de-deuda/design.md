# Design

## Context

Motivación y alcance: ver `proposal.md`. Requisitos: ver la spec `comunicacion` de este cambio.

- `apps/notificaciones/recordatorios.py` (#57) decide con `tipo_de_aviso(vencimiento, hoy)` si toca el aviso `ANTES` (1 a 3 días antes) o `DESPUES` (1 a 7 días después).
- `RecordatorioEnviado` tiene una restricción única `(cobro, usuario, tipo)`: hoy no admite dos avisos de deuda para el mismo cobro.
- El cliente aún no responde si quiere repetir el aviso de deuda (pregunta B: B1 una vez, B2 cada 7 días, B3 el día 3 y el 15).

## Goals / Non-Goals

**Goals:** el aviso de deuda al tercer día; que adoptar B1 o B3 sea solo cambiar una lista; no perder ni repetir avisos.

**Non-Goals:** la repetición cada 7 días (B2) y cambios al aviso previo al vencimiento.

## Decisions

### D1. `DIAS_AVISO_DEUDA` y sus ventanas

`DIAS_AVISO_DEUDA = [3]`: días después del vencimiento en que corresponde un aviso de deuda. Cada día `d` abre una ventana de `d` a `d + 6`, recortada para no cruzarse con el día siguiente de la lista. Si hoy cae en una ventana, toca el aviso de ese día. Ejemplos con vencimiento el 10:

- `[3]`: ventana del 13 al 19.
- `[3, 15]`: del 13 al 19 y del 25 al 31.

Si el comando no corre en toda la ventana, ese aviso se pierde y no se acumula: avisar tarde de algo viejo confunde más que ayuda. Con la lista vacía no hay aviso de deuda y el aviso previo sigue funcionando.

### D2. `tipo_de_aviso` devuelve también el día

`tipo_de_aviso(vencimiento, hoy)` pasa a devolver `(tipo, dia)`: `(ANTES, 0)`, `(DESPUES, d)` o `None`. La consulta de períodos busca vencimientos entre `hoy - (último día + 6)` y `hoy + DIAS_ANTES`.

### D3. `RecordatorioEnviado.dia` y la migración `0003`

- Campo `dia` (`PositiveSmallIntegerField`, por defecto 0): 0 para `ANTES` y `d` para cada aviso de deuda.
- La restricción única pasa a ser `(cobro, usuario, tipo, dia)`.
- La migración marca los avisos `DESPUES` ya enviados con `dia = 3`, para que nadie reciba de nuevo el aviso de deuda de un cobro del que ya fue avisado con la regla anterior.

### D4. Texto y canales

No cambian: el aviso de deuda dice «Tus gastos comunes de {período} están vencidos», con el saldo, la fecha de vencimiento y el enlace al cobro, por la campana y por correo (`NotificadorCorreo` respeta «recibir correos»).

### D5. Demo

`apps/notificaciones/demo.py` sigue sin crear avisos (cambiarían la cantidad de notificaciones según el día). Se actualiza la fecha de ejemplo para ver el aviso de deuda: el día 13 del mes en vez del 11.

## Risks / Trade-offs

- **Un aviso perdido si el comando no corre en 7 días:** se acepta. El cron diario (#29) lo hace improbable.
- **Avisos enviados con la regla anterior:** la migración los toma como el aviso del día 3; una persona avisada el día 1 no recibe otro el día 3.
