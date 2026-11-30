## MODIFIED Requirements

### Requirement: Egresos del período
El sistema SHALL registrar los egresos de un período abierto con categoría, descripción, monto, fecha, proveedor opcional y número de boleta o factura opcional (hasta 30 caracteres); solo el administrador los crea, edita o elimina. Con el período emitido, el número de documento MUST NOT poder cambiarse.

#### Scenario: Comité consulta los egresos
- **WHEN** un miembro del comité abre un período
- **THEN** ve sus egresos, con el número de documento de los que lo tienen, y no tiene opciones para modificarlos

#### Scenario: Administrador registra y edita el número de documento
- **WHEN** el administrador crea o edita un egreso de un período abierto e indica el N° de documento
- **THEN** el número se guarda y aparece en la lista de egresos del período

#### Scenario: Egreso sin número de documento
- **WHEN** el administrador guarda un egreso sin N° de documento
- **THEN** el egreso se guarda sin error y la lista no muestra número para él

#### Scenario: Período emitido
- **WHEN** el administrador intenta editar el N° de documento de un egreso de un período emitido
- **THEN** el sistema rechaza el cambio y el número no se modifica

#### Scenario: Búsqueda en el admin
- **WHEN** un superusuario busca en el admin de egresos un número de documento
- **THEN** el listado devuelve el egreso que lo tiene
