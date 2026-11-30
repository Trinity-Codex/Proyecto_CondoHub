# Tasks

## 1. Modelo y formulario

- [x] 1.1 Agregar `datos_transferencia` y `mensaje_cobro` a `Condominio` con la migración `condominios.0004` (D1). Verificar con una prueba en `apps/condominios/tests.py` que un condominio nuevo los tiene vacíos.
- [x] 1.2 Agregarlos a `CondominioDatosForm` con largo máximo 1.000, ayuda con ejemplo ficticio y sección «Datos de pago» en `datos.html` (D2). Verificar con pruebas: el administrador guarda ambos textos; más de 1.000 caracteres se rechaza; comité, conserje y residente reciben 403.
- [x] 1.3 Mostrar los textos escapados (D4). Verificar con una prueba que un `<script>` guardado aparece como texto.

## 2. Auditoría y demo

- [x] 2.1 Agregar los campos a `datos_de(Condominio)` (D3). Verificar con una prueba que el cambio deja un registro con el valor anterior y el nuevo, y que guardar sin cambios no registra.
- [x] 2.2 Datos de pago ficticios en `apps/condominios/demo.py` (D5). Verificar con `CargarDemoTest`.

## 3. Verificación

- [ ] 3.1 Revisar la pantalla en el navegador a 1440×900, 375×812 y con el texto al 200 %.
- [ ] 3.2 Correr `python manage.py makemigrations --check`, `python manage.py test apps` y `openspec validate --all --strict`; todo debe pasar.
- [ ] 3.3 Ejecutar `/code-review medium` y corregir lo que corresponda.

## Workflow follow-up

- Publicar la propuesta en un PR borrador con `Closes #151`.
- Si #152 se une antes, agregar en este PR la prueba de que el aviso PDF muestra ambos textos.
- Archivar el cambio en el mismo PR antes de unir, y unir con la autorización de Maximiliano.
