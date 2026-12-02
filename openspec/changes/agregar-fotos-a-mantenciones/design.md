## Context

`FotoIncidente` (#122) ya tiene la validación (`CampoFotos`), el servicio de subida con cupo bajo bloqueo, la auditoría y la vista que entrega el archivo. `EjecucionMantencion` solo guarda un certificado y no hay un historial por mantención en la interfaz.

## Goals / Non-Goals

**Goals:** fotos de antes y después por ejecución con las mismas garantías que en incidentes; un historial legible.
**Non-Goals:** editar fotos, subida desde el celular con cámara dedicada, galería con zoom, cambiar el certificado.

## Decisions

1. **Reutilizar `CampoFotos`, no copiarlo.** Hoy fija el máximo (`MAX_FOTOS_POR_INCIDENTE`) y habla de «incidente» en sus mensajes. Se le agregan dos atributos de clase (`maximo`, `objeto`) con los valores actuales por defecto; el campo de mantenciones los sobrescribe con 10 y «ejecución». Los incidentes no cambian.
2. **Modelo `FotoEjecucion` aparte de `FotoIncidente`.** Una tabla genérica obligaría a migrar datos de #122. Se copia la forma del modelo (ejecución, imagen, etapa, `fecha_subida`, `subido_por` con SET_NULL) y los métodos `subir` y `eliminar` con la misma estructura: transacción, bloqueo de la ejecución para contar el cupo, archivo borrado si se revierte y auditoría antes de borrar.
3. **Cupo de 10 por ejecución, sumando antes y después.** Mismo valor que en incidentes; el cliente debe confirmarlo.
4. **Mismo interruptor `FOTOS_INCIDENTES_HABILITADAS`.** Depende del almacenamiento persistente (#29), igual que en incidentes. No se agrega una variable nueva (`config/settings.py` no se toca).
5. **Roles.** Subir y borrar: solo administrador, como registrar ejecuciones. Ver historial y archivos: administrador, comité y conserje, como el certificado. El residente no ve nada de mantenciones.
6. **Historial nuevo `mantenciones:historial`** (`<int:pk>/historial/`): lista las ejecuciones de la mantención, con sus fotos en dos columnas. Es la pantalla desde donde se suben fotos a una ejecución existente (`mantenciones:foto_subir`, solo POST).
7. **Archivo por vista**, no por `MEDIA_URL`, con `X-Content-Type-Options: nosniff` y caché privada, igual que `FotoArchivoView`.
8. **Demo.** `mantenciones:foto_subir` entra a `POST_PERMITIDOS`. Las fotos demo se generan con Pillow en memoria (imágenes de color liso) y solo si la subida está habilitada, como en `apps/incidentes/demo.py`.

## Risks / Trade-offs

- Duplicar `subir` y `eliminar` deja dos copias de una lógica delicada. Se acepta para no mezclar apps ni migrar #122; si aparece un tercer uso, conviene extraer un servicio común.
- Tocar `CampoFotos` afecta a incidentes: la prueba existente de #122 debe seguir pasando sin cambios.
- Sin almacenamiento persistente las fotos se pierden al reiniciar el servidor. Es el mismo riesgo abierto de #29.

## Migration Plan

Una migración nueva en `apps/mantenciones` que solo crea la tabla `FotoEjecucion`. No toca datos existentes. Revertir es borrar la tabla.

## Open Questions

- ¿Confirma el cliente el máximo de 10 fotos por ejecución y los 5 MB?
- ¿Puede el comité subir fotos? El Issue dice «los mismos roles que registran ejecuciones» (solo administrador); se asume eso.
