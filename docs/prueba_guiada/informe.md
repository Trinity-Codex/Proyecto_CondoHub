# Informe de la prueba guiada de usabilidad y accesibilidad (#59)

**Issue:** #59 · **Equipo:** Walther Mora, Maximiliano Soto y Winderson Castrillo · **Cierre:** 13 de diciembre de 2026
**Estado:** cerrado con la revisión de accesibilidad (sección 2). Las sesiones con participantes no se alcanzaron a
realizar en esta etapa; quedan para la siguiente, con el material ya preparado en esta carpeta.

Requisitos que respalda: RNF03 (usabilidad), RNF10 (accesibilidad) y NTI-12 (Informe 1). Meta de accesibilidad: WCAG 2.1 AA en los flujos del residente.

## 1. Participantes

No se realizaron sesiones con participantes en esta etapa. El equipo decidió cerrar la Issue con la revisión de
accesibilidad, que cubre el criterio WCAG 2.1 AA de los flujos del residente, y dejar la prueba con 3 a 5 personas
para la siguiente etapa.

Cuando se haga, se usa el material de esta carpeta tal como está: [guion](guion.md), [consentimiento](consentimiento.md)
y [registro.csv](registro.csv). Datos ficticios en todas las tareas y sin nombres ni datos personales de los participantes.

## 2. Revisión de accesibilidad (sábado 21 de noviembre)

**Método.** Revisión automática propia, ejecutada en el navegador sobre la demo local a 375 × 812 px (celular),
con la sesión de `residente@condohub.cl`. Por cada página se comprobó:
- contraste de cada texto visible (4,5:1; 3:1 en texto grande), calculado sobre el fondo real;
- etiqueta de cada campo, nombre accesible de botones y enlaces, texto alternativo de imágenes;
- idioma, título, un solo `h1`, región `<main>` e ids sin repetir;
- texto ampliado al 200 % sin desplazamiento horizontal (WCAG 1.4.4);
- formularios enviados con errores: `aria-invalid` y mensaje enlazado con `aria-describedby`.

No se usó axe ni Lighthouse: cargar librerías externas en el entorno de revisión no estaba permitido. Se recomienda confirmar con Lighthouse (pestaña de DevTools de Chrome) en la demo publicada.

**Páginas revisadas (15).** Inicio de sesión, inicio, Mi cuenta, detalle de un cobro, Mi aporte al fondo, Espacios comunes, Nueva reserva, Mis reservas, Incidentes, Reportar incidente, detalle de un incidente, Comunicados, detalle de un comunicado, Notificaciones, Mi perfil y Aviso de privacidad. Además, los formularios de reserva e incidente enviados vacíos.

**Resultados.**

| Criterio WCAG 2.1 | Resultado |
|---|---|
| 1.1.1 Contenido no textual | ✅ Todas las imágenes con `alt` |
| 1.3.1 Información y relaciones | ✅ Campos con etiqueta; errores enlazados al campo |
| 1.4.3 Contraste mínimo | ✅ Todo el texto cumple. La «b» naranja del logo (2,65:1) está exenta por ser parte de un logotipo |
| 1.4.4 Cambio de tamaño del texto | ⚠️ → ✅ Seis páginas con desplazamiento horizontal al 200 %; todas corregidas (PR #144 y #147) |
| 2.4.2 Título de página | ✅ Todas con título |
| 3.1.1 Idioma de la página | ✅ `lang="es"` |
| 3.3.1 Identificación de errores | ✅ `aria-invalid` y mensaje por campo |
| 4.1.2 Nombre, función, valor | ✅ Botones y enlaces con nombre accesible |

**Hallazgos de 1.4.4 (texto al 200 % a 375 px).**

| Página | Qué se salía | Estado |
|---|---|---|
| Inicio | «Reportar incidente» (+14 px) | Corregido (#144) |
| Espacios comunes | «Reservar» (+45 px) | Corregido (#144) |
| Nueva reserva | «Cancelar» (+59 px) | Corregido (#144) |
| Notificaciones | «Marcar todas como leídas» (+85 px) | Corregido (#144) |
| Reportar incidente | «Cancelar» (+23 px) | Corregido (#147, Winderson) |
| Detalle de un cobro | Montos con `text-nowrap` (+98 px) | Corregido (#147, Winderson) |

Verificación después de las correcciones (lunes 23 de noviembre): las seis páginas miden 375 px de ancho con el texto al 200 %, sin desplazamiento horizontal.

**Mejora sugerida (no exigida por AA).** Al enviar un formulario con errores, mover el foco al primer campo con error o a un resumen, para quien navega con teclado o lector de pantalla.

## 3. Resultados por tarea

Pendiente de las sesiones con participantes. Las cuatro tareas del [guion](guion.md) (ver la deuda, descargar el aviso,
reservar el quincho y reportar un incidente) se comprobaron funcionando en el navegador a 375 px durante la revisión
de la sección 2, pero eso no reemplaza medir tiempos, errores y ayuda con personas reales.

Cuando se hagan las sesiones, esta sección se llena con `registro.csv` (tasa de éxito = participantes que la
lograron solos ÷ total; tiempo mediano; errores promedio; facilidad del 1 al 7).

## 4. Problemas encontrados y decisión

De la revisión de accesibilidad:

| # | Problema | Gravedad | Decisión |
|---|---|---|---|
| 1 | Seis páginas del residente se salían de la pantalla con el texto al 200 % (WCAG 1.4.4) | Moderado | Corregido en #144 y #147 |
| 2 | En «Datos del condominio» (administrador), la palabra «Identificación» del título de sección desplaza 12 px con el texto al 200 % | Menor | Avisado al equipo (estilo común `.seccion-titulo`, #78) |
| 3 | Al enviar un formulario con errores, el foco no va al primer error | Menor (no exigido por AA) | Mejora sugerida para la siguiente etapa |
| 4 | No se pudo confirmar con axe o Lighthouse | Menor | Confirmar con Lighthouse en la demo publicada |

Los problemas de usabilidad con personas se agregan aquí cuando se hagan las sesiones.

## 5. Conclusión

Los flujos del residente cumplen WCAG 2.1 AA en lo revisado: contraste, etiquetas, nombres accesibles, imágenes,
estructura y errores de formularios. El único incumplimiento encontrado (texto al 200 % en celular) se corrigió en
las seis páginas antes de la entrega. Queda para la siguiente etapa la prueba con 3 a 5 participantes, con el material
ya preparado, y confirmar la revisión con Lighthouse en la demo publicada.
