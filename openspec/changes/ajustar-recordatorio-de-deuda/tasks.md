# Tasks

## 1. Modelo

- [ ] 1.1 Agregar `RecordatorioEnviado.dia`, cambiar la restricción única a `(cobro, usuario, tipo, dia)` y crear la migración `notificaciones.0003`, que marca los avisos `DESPUES` existentes con `dia = 3` (D3). Verificar con pruebas en `apps/notificaciones/tests.py`: se admiten dos avisos de deuda con distinto día y no dos con el mismo.

## 2. Recordatorios

- [ ] 2.1 `DIAS_AVISO_DEUDA = [3]`, ventanas por día y `tipo_de_aviso` que devuelve `(tipo, dia)` (D1, D2). Verificar con pruebas con fechas fijas: con vencimiento el 10, nada el 11 ni el 12 y aviso el 13; si no corrió el 13, sale el 14 una sola vez; dos corridas el mismo día no duplican; si pagó antes del 13, no hay aviso.
- [ ] 2.2 Verificar con una prueba que cambiar la lista a `[3, 15]` produce un segundo aviso el día 25 sin cambiar otro código.
- [ ] 2.3 Verificar que las pruebas del aviso `ANTES` siguen pasando sin cambios.
- [ ] 2.4 Actualizar la fecha de ejemplo en `apps/notificaciones/demo.py` (D5).

## 3. Verificación

- [ ] 3.1 Correr `python manage.py makemigrations --check`, `python manage.py test apps` con MySQL y `openspec validate --all --strict`; todo debe pasar.
- [ ] 3.2 Probar el comando sobre la demo local con `--fecha` (día 12: sin aviso de deuda; día 13: con aviso).
- [ ] 3.3 Ejecutar `/code-review medium` y corregir lo que corresponda.

## Workflow follow-up

- Publicar la propuesta en un PR borrador con `Closes #150`.
- Cuando el cliente responda la pregunta B, ajustar `DIAS_AVISO_DEUDA` (B1 o B3) o abrir un Issue (B2).
- Archivar el cambio en el mismo PR antes de unir, y unir con la autorización de Maximiliano.
