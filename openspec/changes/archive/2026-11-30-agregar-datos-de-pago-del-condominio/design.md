# Design

## Context

Motivación y alcance: ver `proposal.md`. Requisitos: ver la spec `condominios` de este cambio.

- «Datos del condominio» (#116) ya es la pantalla del administrador para nombre, dirección, comuna, logo y portada: `CondominioDatosView` (`RolRequeridoMixin` + `AuditarCambiosMixin`) con `CondominioDatosForm`.
- `AuditarCambiosMixin` registra en la auditoría lo que devuelve `datos_de(condominio)` (`apps/condominios/auditoria.py`).
- Winderson (#152) leerá los campos en el aviso PDF y en el detalle del cobro. Django muestra vacío un atributo que no existe, así que cualquiera de los dos PR puede unirse primero.

## Goals / Non-Goals

**Goals:** guardar dos textos libres de la administración, editables solo por el administrador, auditados y seguros de mostrar.

**Non-Goals:** mostrarlos en el aviso (#152), validar datos bancarios y habilitar la edición en la demo de Render.

## Decisions

### D1. Dos `TextField` con los nombres acordados

`datos_transferencia` y `mensaje_cobro`: `TextField(blank=True, default="")`, migración `condominios.0004`. `TextField` y no un modelo de cuenta bancaria: la liquidación del cliente los trae como texto libre y cada administración los escribe a su manera. El largo máximo (1.000) se valida en el formulario con `max_length`, sin restringir la columna.

### D2. Sección «Datos de pago» en la misma pantalla

Una tercera sección numerada en `datos.html`, con `_campo.html` (C6) y `Textarea` de 4 filas. La ayuda trae un ejemplo ficticio (Banco Ejemplo, RUT 11.111.111-1). El formulario quita los espacios al inicio y al final, y `TextoLibreField` convierte los saltos de línea CR+LF del navegador en LF antes de validar el largo, para que el límite coincida con el contador del navegador.

### D3. Auditoría

Se agregan los dos campos a `datos_de(Condominio)`. Así `AuditarCambiosMixin` registra el valor anterior y el nuevo, solo si cambiaron, en la misma transacción que el guardado.

### D4. Escape

Los textos se muestran con el escape automático de las plantillas de Django (nunca `|safe`), con `|linebreaksbr` para respetar los saltos de línea. Una prueba guarda `<script>` y comprueba que la página lo muestra como texto.

### D5. Demo

Los dos condominios de `cargar_demo` reciben datos de pago y mensaje ficticios. No cambian las cantidades que comprueba `CargarDemoTest`.

## Risks / Trade-offs

- **Datos de pago en la auditoría:** el registro guarda los textos completos. Son datos de la administración, no personales, y la auditoría existe justamente para estos cambios.
- **Demo de Render:** como la pantalla no está en `POST_PERMITIDOS`, el cliente ve los datos de ejemplo pero no puede editarlos. Se le pregunta a Walther en el PR.
- **Título «Identificación» con el texto al 200 %:** a 375 px la palabra no cabe y desplaza la página 12 px. Ya pasaba antes de este cambio y viene del estilo común `.seccion-titulo` (#78); se avisa a su dueño en vez de cambiarlo aquí.
