# Spec Delta

## MODIFIED Requirements

### Requirement: Recordatorio de comunicados sin leer
El sistema SHALL recordar, por la campana y por correo, a cada residente destinatario que no leyó un comunicado vigente, cada N días desde su publicación y hasta 30 días después, con N configurable por el administrador de cada condominio (por defecto 3). El sistema MUST NOT enviar dos recordatorios del mismo comunicado a la misma persona el mismo día, y MUST dejar de recordar cuando la persona lo lee.

#### Scenario: Recordatorio a quien no leyó
- **WHEN** se ejecuta el comando de recordatorios después del plazo de un comunicado vigente
- **THEN** solo los residentes destinatarios que no lo leyeron reciben un recordatorio, y no el comité ni quien ya lo leyó

#### Scenario: Repetición cada N días
- **WHEN** un residente no lee un comunicado vigente publicado hace 3, 6 o 9 días, con el plazo por defecto
- **THEN** recibe un recordatorio en cada uno de esos días; con el plazo en 5, en los días 5, 10 y 15

#### Scenario: Sin repetir
- **WHEN** el comando se ejecuta dos veces el mismo día, o el día siguiente a un recordatorio
- **THEN** no envía otro recordatorio a la misma persona por el mismo comunicado hasta que se cumplan otros N días

#### Scenario: El comando no corrió un día
- **WHEN** el comando no corrió el día 6 y corre el día 7
- **THEN** envía un solo recordatorio, el que corresponde al día 6, y no uno por cada día que faltó

#### Scenario: Deja de recordar al leer
- **WHEN** el residente lee el comunicado después del primer recordatorio
- **THEN** no recibe más recordatorios de ese comunicado

#### Scenario: Plazo del condominio
- **WHEN** el administrador cambia el plazo a un valor entre 1 y 30 días
- **THEN** los recordatorios de su condominio usan ese plazo; otros roles reciben 403 en esa pantalla

#### Scenario: Comunicados que no se recuerdan
- **WHEN** el comunicado venció, aún no cumple el plazo, se publicó hace más de 30 días, o la cuenta está inactiva
- **THEN** no se envía recordatorio

#### Scenario: Recordatorios en el panel de lectura
- **WHEN** el administrador abre «Quién leyó el comunicado»
- **THEN** ve, para cada residente que aún no lo lee, cuántos recordatorios recibió y la fecha del último
