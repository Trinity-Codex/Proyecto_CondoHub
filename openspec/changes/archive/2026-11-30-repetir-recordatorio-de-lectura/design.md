# Design

## Context

Motivación y alcance: ver `proposal.md`. Requisitos: ver la spec `comunicacion` de este cambio.

- `apps/comunicados/recordatorios.py` (#120) avisa cuando `N ≤ días desde la publicación ≤ N + 7`, una sola vez: `RecordatorioComunicado` tiene la restricción única `(comunicado, usuario)`.
- N sale de `AjustesComunicados.dias_de(condominio)`, entre 1 y 30, por defecto 3.
- La consulta ya acota los comunicados por fecha de publicación y solo toma los vigentes.

## Goals / Non-Goals

**Goals:** repetir cada N días hasta que se lea, sin duplicar en el mismo día ni acumular envíos atrasados.

**Non-Goals:** cambiar el tope de 30 días y recordatorios para el comité o el conserje.

## Decisions

### D1. Número de recordatorio que toca hoy

Con `d` = días desde la publicación (fecha local) y N el plazo del condominio, toca el recordatorio número `k = d // N` cuando `k ≥ 1` y `d ≤ 30`. Con N = 3, `k` cambia los días 3, 6, 9…; entre medio sigue igual. Así:

- Dos corridas el mismo día calculan el mismo `k`: el segundo intento ya existe y se omite.
- Si el comando no corrió el día 6 y corre el 7, `k = 2`: sale un solo recordatorio, el número 2, sin reenviar los que faltaron.
- Al leer, la persona sale de la lista: no hay más recordatorios.

Con `d ≤ 30` reemplaza a la ventana de 7 días de #120. Un comunicado viejo, como el de bienvenida de hace meses, sigue sin disparar avisos.

### D2. `RecordatorioComunicado.numero` y la migración `0005`

- Campo `numero` (`PositiveSmallIntegerField`, por defecto 1).
- La restricción única pasa a ser `(comunicado, usuario, numero)`. Se crea la nueva antes de borrar la vieja: MySQL no deja borrar un índice único que usa la clave foránea si no queda otro que la cubra (igual que en #150).
- Los recordatorios ya enviados quedan con `numero = 1`.

### D3. Panel de lectura

`Comunicado.lecturas_por_residente()` agrega a cada fila la cantidad de recordatorios y la fecha del último, con una consulta agregada (`Count` y `Max`), sin una consulta por persona. La tabla «Aún no leen» muestra las columnas «Recordatorios» y «Último». La tabla «Confirmaron» no cambia.

### D4. Texto de los ajustes

La etiqueta pasa a «Recordar cada (días)» y la ayuda explica la repetición y el tope de 30 días. El campo y sus límites (1 a 30) no cambian.

## Risks / Trade-offs

- **Más correos:** con N = 1, una persona podría recibir hasta 30 recordatorios. Es un ajuste explícito del administrador; la ayuda lo deja claro.
- **Cambio de N a mitad de camino:** `k` se recalcula con el N nuevo. Si con N = 3 ya se enviaron 2 y luego N pasa a 5, el día 10 toca el número 2, que ya existe, y no sale nada hasta el día 15. Se acepta: nunca envía de más.
- **Bajar N el mismo día:** si ya salió un recordatorio, el administrador baja N y el comando vuelve a correr ese día, `k` sube y puede salir un segundo recordatorio ese día. Evitarlo exigiría guardar la fecha simulada de cada envío; con un comando diario es muy improbable y se acepta.
