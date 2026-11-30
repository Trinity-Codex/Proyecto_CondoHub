# Spec Delta

## MODIFIED Requirements

### Requirement: Recordatorios de pago
El sistema SHALL ofrecer un comando que avise por la campana y por correo (patrón Observer) a cada residente con saldo en un período emitido, una vez en los 3 días previos al vencimiento y, como aviso de deuda, en cada día de una lista configurable después del vencimiento (hoy, el día 3). Si el comando no corre justo ese día, el aviso de deuda SHALL salir en la siguiente corrida dentro de los 6 días siguientes. El sistema MUST NOT avisar dos veces lo mismo, ni a quien ya pagó, ni a residentes fuera de su período de residencia.

#### Scenario: Aviso antes del vencimiento
- **WHEN** el comando corre 3 días antes del vencimiento y un residente tiene saldo en ese período
- **THEN** el residente recibe en la campana y por correo cuánto debe y cuándo vence, con enlace a su cobro

#### Scenario: Aviso después del vencimiento
- **WHEN** el cobro vence el día 10 y el residente sigue con saldo
- **THEN** no recibe aviso de deuda los días 11 y 12, y lo recibe el día 13 con el monto, la fecha de vencimiento y el enlace a su cobro

#### Scenario: El comando no corrió ese día
- **WHEN** el comando no corrió el día 13 y corre el día 14
- **THEN** el aviso de deuda sale el día 14, una sola vez

#### Scenario: Más de un aviso de deuda
- **WHEN** la lista de días de aviso es 3 y 15, y el cobro vence el día 10
- **THEN** el residente con saldo recibe un aviso de deuda el día 13 y otro el día 25

#### Scenario: Sin repetir
- **WHEN** el comando corre dos veces el mismo día, o en dos días seguidos dentro de la misma ventana
- **THEN** el residente recibe ese aviso una sola vez

#### Scenario: Ya pagó
- **WHEN** el cobro del residente está pagado antes del día del aviso
- **THEN** no recibe aviso

#### Scenario: Fuera de su período
- **WHEN** el residente llegó a la unidad después del mes del período, o fue dado de baja
- **THEN** no recibe aviso de ese cobro

#### Scenario: Persona que no recibe correos
- **WHEN** un residente con saldo tiene desactivado "recibir correos"
- **THEN** recibe el aviso en el sitio y no recibe correo

#### Scenario: Acceso por rol
- **WHEN** cualquier persona intenta ejecutar los recordatorios desde el sitio
- **THEN** no existe una página para hacerlo: solo se ejecutan con el comando en el servidor
