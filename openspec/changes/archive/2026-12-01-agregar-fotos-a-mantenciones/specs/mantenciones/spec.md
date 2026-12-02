## ADDED Requirements

### Requirement: Fotos de antes y después de una ejecución
El sistema SHALL permitir al administrador adjuntar fotos JPG o PNG reales, de hasta 5 MB y 10 por ejecución, en las etapas «antes» y «después» de una ejecución de mantención, con las mismas reglas de validación que las fotos de incidentes. Subida y baja MUST quedar en la auditoría, el historial SHALL mostrarlas en dos columnas y los archivos MUST NOT servirse por una URL pública.

#### Scenario: Fotos al registrar la ejecución
- **WHEN** el administrador registra una ejecución adjuntando una foto de antes y una de después, ambas válidas
- **THEN** la ejecución queda con las dos fotos en su etapa, a nombre del administrador, y cada subida queda en la auditoría

#### Scenario: Fotos desde el historial
- **WHEN** el administrador sube una foto «después» a una ejecución ya registrada
- **THEN** aparece en la columna «después» de esa ejecución con su fecha y su autor

#### Scenario: Archivo que no es una imagen
- **WHEN** se sube un archivo de texto renombrado a `.jpg`, o con extensión distinta de JPG y PNG
- **THEN** el sistema lo rechaza con un mensaje que nombra el archivo y no guarda nada

#### Scenario: Foto de más de 5 MB
- **WHEN** se sube una imagen que pesa más de 5 MB
- **THEN** el sistema la rechaza indicando su peso y el máximo permitido

#### Scenario: Foto número 11
- **WHEN** una ejecución ya tiene 10 fotos y se intenta subir otra
- **THEN** el sistema la rechaza indicando que el máximo es 10 por ejecución

#### Scenario: Subir o borrar sin permiso
- **WHEN** un miembro del comité, el conserje o un residente intenta subir o borrar una foto de una ejecución
- **THEN** el sistema responde 403 y la foto no cambia

#### Scenario: Quién ve el historial y las fotos
- **WHEN** el administrador, el comité o el conserje abren el historial de una mantención de su condominio
- **THEN** ven cada ejecución con sus fotos; un residente recibe 403 y quien pertenece a otro condominio, 404

#### Scenario: Archivo por URL directa sin permiso
- **WHEN** un residente, o alguien de otro condominio, pide el archivo de una foto por su URL
- **THEN** el sistema responde 403 o 404 según el caso y no entrega la imagen

#### Scenario: Borrar una foto
- **WHEN** el administrador borra una foto
- **THEN** la foto y su archivo desaparecen y la baja queda en la auditoría

#### Scenario: Subida de fotos apagada
- **WHEN** la subida de fotos está apagada (`FOTOS_INCIDENTES_HABILITADAS` en falso) y alguien adjunta una foto a una ejecución
- **THEN** el formulario la rechaza con el mismo mensaje que en incidentes y no se escribe ningún archivo

#### Scenario: Subida que se revierte
- **WHEN** falla la auditoría u otro paso después de haber guardado un archivo
- **THEN** la transacción se revierte y el archivo ya escrito se borra del disco

#### Scenario: Subida en la demo de solo lectura
- **WHEN** el cliente sube una foto a una ejecución en la demo con el modo de solo lectura activo
- **THEN** la subida se permite, porque su ruta está en la lista de escrituras permitidas de la demo
