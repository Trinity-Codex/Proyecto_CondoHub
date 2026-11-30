# Tasks

## 1. Modelo y migración

- [x] 1.1 Campo `Egreso.numero_documento` y migración `0009`; verificar con `makemigrations --check` y que los egresos existentes quedan con cadena vacía.

## 2. Formulario, lista y admin

- [x] 2.1 Campo en `EgresoForm` con ayuda y placeholder; verificar que es opcional.
- [x] 2.2 Número en la lista de egresos de `periodo_detalle.html`; revisar la UI a 1440×900 y 375×812.
- [x] 2.3 `list_display` y `search_fields` del admin de `Egreso`.

## 3. Demo

- [x] 3.1 Números ficticios en `apps/gastos/demo.py` (egresos con documento y otros sin él).

## 4. Pruebas

- [x] 4.1 Pruebas en `apps/gastos/tests.py` (crear, editar, sin número, período emitido, admin, lista); `python manage.py test apps` completo y `openspec validate --strict`.

## Workflow follow-up

- La prueba del aviso PDF se agrega solo si `pagos/pdf/aviso.html` ya muestra el número (#152); si no, se declara en el PR.
- `/code-review medium` antes de abrir el PR; archivar el cambio en este PR (`Closes #154`).
