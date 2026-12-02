## 1. PR 1: modelo, subida y archivo (`Refs #153`)

- [x] 1.1 Validar este cambio con `openspec validate agregar-fotos-a-mantenciones --strict`
- [x] 1.2 Archivar `agregar-mantenciones-obligatorias` (#123) con `/opsx:archive`, en este mismo PR
- [x] 1.3 `CampoFotos` en `apps/incidentes/forms.py` con `maximo` y `objeto` como atributos, sin cambiar el comportamiento de incidentes
- [x] 1.4 Modelo `FotoEjecucion` con `subir` y `eliminar` (cupo bajo bloqueo, auditoría, archivo borrado si se revierte) y su migración
- [x] 1.5 Formulario y vista de subida (`mantenciones:foto_subir`, solo POST, administrador) y vista del archivo con permisos
- [x] 1.6 Fotos opcionales en el formulario de registrar la ejecución
- [x] 1.7 Pruebas en `apps/mantenciones/tests.py`: archivo falso, más de 5 MB, foto número 11, 403 por rol, 404 de otro condominio, auditoría de subida y baja, subida apagada, reversión que borra el archivo
- [x] 1.8 Correr `makemigrations --check`, `python manage.py test apps` y `openspec validate --all --strict`

## 2. PR 2: historial, demo y cierre (`Closes #153`)

- [x] 2.1 Vista y plantilla `mantenciones:historial` con las ejecuciones y sus fotos en dos columnas, y botón de borrar para el administrador
- [x] 2.2 Enlace al historial desde la lista de mantenciones
- [x] 2.3 `mantenciones:foto_subir` en `POST_PERMITIDOS` de `apps/core/middleware_demo.py` y su prueba
- [x] 2.4 Datos demo en `apps/mantenciones/demo.py`: una ejecución con una foto de antes y una de después
- [ ] 2.5 Revisar a 1440×900, 375×812 y con el texto al 200 %
- [x] 2.6 Verificación completa, `/code-review medium` con foco en la subida de archivos y `/opsx:archive`
