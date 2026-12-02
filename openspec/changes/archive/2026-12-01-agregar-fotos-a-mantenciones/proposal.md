# Proposal

## Why

El cliente pidió (respuesta 8, 27-nov) fotos de antes y después de **cada trabajo**, no solo de los incidentes. Hoy una ejecución de mantención (`EjecucionMantencion`) solo admite un certificado, así que la administración no puede mostrar visualmente qué se hizo. Las fotos de incidentes (#122) ya resolvieron la validación y el control de acceso: conviene reutilizarlas y no escribir otra versión.

## What Changes

- Nuevo modelo `FotoEjecucion` (ejecución, etapa «antes» o «después», imagen, quién la subió y cuándo), con las mismas reglas de subida que `FotoIncidente`: JPG o PNG reales, hasta 5 MB, nombre aleatorio, sin EXIF y cupo por ejecución.
- Subir fotos al registrar la ejecución y después desde su historial, con el mismo rol que registra ejecuciones (administrador). Solo el administrador las borra.
- Nueva vista de historial de la mantención: lista cada ejecución con sus fotos en dos columnas, antes y después. Hoy no existe un historial; la lista solo muestra el último certificado.
- Las fotos se entregan por una vista con permisos, nunca por `MEDIA_URL`, con las mismas reglas del certificado.
- Subida y baja quedan en el registro de auditoría (#27).
- La ruta de subida entra a `POST_PERMITIDOS` de la demo, como `incidentes:foto_subir`.
- Datos demo: una ejecución con una foto de antes y una de después, ficticias y livianas.
- Higiene: archivar el cambio `agregar-mantenciones-obligatorias` (#123) en el primer PR.

## Capabilities

### New Capabilities

### Modified Capabilities
- `mantenciones`: nuevo requisito de fotos de antes y después por ejecución, con su historial.

## Impact

- `apps/mantenciones`: modelo, migración, formulario, vistas, rutas, plantillas, demo y pruebas.
- `apps/incidentes/forms.py`: `CampoFotos` pasa a aceptar el máximo y el nombre del objeto como atributos, con los valores actuales por defecto. Los incidentes no cambian de comportamiento.
- `apps/core/middleware_demo.py`: una ruta nueva en `POST_PERMITIDOS` (excepción pendiente de confirmar, no es carpeta propia).
- Una migración nueva en `apps/mantenciones`.
- Sin dependencias nuevas.
