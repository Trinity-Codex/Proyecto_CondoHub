# Tasks

## 1. Modelo

- [ ] 1.1 Agregar `RecordatorioComunicado.numero`, cambiar la restricción única a `(comunicado, usuario, numero)` y crear la migración `comunicados.0005` (D2). Verificar con una prueba que se admiten dos recordatorios con distinto número y no dos con el mismo.

## 2. Recordatorios

- [ ] 2.1 Calcular el recordatorio que toca hoy con `k = d // N` y el tope de 30 días (D1). Verificar con pruebas con fechas fijas: días 3, 6 y 9 con N = 3; días 5, 10 y 15 con N = 5; dos corridas el mismo día no duplican; si no corrió el día 6, el 7 sale uno solo; al leer no hay más; vencido o publicado hace más de 30 días no se recuerda.

## 3. Pantallas

- [ ] 3.1 Mostrar en «Quién leyó el comunicado» la cantidad de recordatorios y la fecha del último de cada residente que aún no lee (D3). Verificar con una prueba.
- [ ] 3.2 Actualizar la etiqueta y la ayuda de los ajustes (D4). Revisar ambas pantallas en el navegador a 1440×900, 375×812 y con el texto al 200 %.

## 4. Verificación

- [ ] 4.1 Correr `python manage.py makemigrations --check`, `python manage.py test apps` con MySQL y `openspec validate --all --strict`; todo debe pasar.
- [ ] 4.2 Ejecutar `/code-review medium` y corregir lo que corresponda.

## Workflow follow-up

- Publicar la propuesta en un PR borrador con `Closes #149`.
- Archivar el cambio en el mismo PR antes de unir, y unir con la autorización de Maximiliano.
