# Spec Delta

## ADDED Requirements

### Requirement: Datos de pago del condominio
El sistema SHALL permitir que el administrador guarde, en «Datos del condominio», los datos para transferir y un mensaje de la administración para el aviso de cobro, como texto de hasta 1.000 caracteres cada uno. Los textos MUST mostrarse escapados, sin interpretar HTML, y cada cambio MUST quedar en la auditoría.

#### Scenario: Guardar los datos de pago
- **WHEN** el administrador escribe los datos para transferir y el mensaje de la administración y guarda
- **THEN** quedan guardados en el condominio activo y el cambio queda en la auditoría con el valor anterior y el nuevo

#### Scenario: Texto con HTML
- **WHEN** el administrador guarda un texto que contiene `<script>`
- **THEN** el texto se muestra tal cual, como texto, y no se ejecuta

#### Scenario: Texto demasiado largo
- **WHEN** el administrador escribe más de 1.000 caracteres en uno de los campos
- **THEN** el formulario lo rechaza con un mensaje claro y no guarda ningún cambio

#### Scenario: Campos vacíos
- **WHEN** el condominio no tiene datos de pago ni mensaje
- **THEN** la pantalla y los avisos funcionan igual, sin mostrar esos bloques

#### Scenario: Acceso por rol
- **WHEN** un miembro del comité, un conserje o un residente intenta editar los datos de pago
- **THEN** recibe 403 y el condominio no cambia
