"""
Datos demo de mantenciones (Issue #123): ejemplos ficticios de Vista Verde.

Las fechas salen de la fecha de referencia de la demo ("fecha_referencia_demo"; sin ella, hoy) para que siempre haya
una mantención vencida, una por vencer y una al día, sin importar cuándo se cargue. Son ejemplos: no se afirma que
sean obligaciones legales ni que esas sean sus frecuencias; eso lo define cada condominio.

`cargar_demo` la llama porque "mantenciones" está en APPS_DEMO (apps/core/management/commands/cargar_demo.py).
"""
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from apps.incidentes.demo import imagen_ficticia

from .models import EjecucionMantencion, FotoEjecucion, Mantencion


def cargar(datos):
    condominio = datos["vista_verde"]
    proveedores = datos.get("proveedores", {})
    referencia = datos.get("fecha_referencia_demo") or timezone.localdate()
    fichas = [
        # (nombre, frecuencia en meses, días desde la referencia hasta la próxima fecha, proveedor)
        ("Recarga de extintores", 12, 10, None),  # dentro de los 15 días de anticipación: por vencer
        ("Revisión de red húmeda", 6, -12, None),  # fecha ya pasada: vencida
        ("Mantención de ascensores", 1, 25, proveedores.get("ascensores")),  # más allá de la ventana: al día
    ]
    creadas = {}
    for nombre, meses, dias, proveedor in fichas:
        creadas[nombre] = Mantencion.objects.create(
            condominio=condominio, nombre=nombre, frecuencia_meses=meses,
            proxima_fecha=referencia + timedelta(days=dias), proveedor=proveedor,
        )

    # Una ejecución ya hecha con fotos, para mostrar el historial. Se crea directo y no con registrar_ejecucion():
    # esa mueve la próxima fecha y descuadraría los tres estados de arriba.
    administrador = datos.get("usuarios", {}).get("administrador")
    ejecucion = EjecucionMantencion.objects.create(
        mantencion=creadas["Mantención de ascensores"], fecha=referencia - timedelta(days=5),
        observacion="Revisión mensual sin observaciones.", usuario=administrador,
    )
    # Sin la subida habilitada (sin almacenamiento persistente, #29) las fotos se perderían al reiniciar.
    if administrador and settings.FOTOS_INCIDENTES_HABILITADAS:
        FotoEjecucion.subir(ejecucion, [
            (FotoEjecucion.Etapa.ANTES, imagen_ficticia("Antes", "#8a5a44")),
            (FotoEjecucion.Etapa.DESPUES, imagen_ficticia("Después", "#2f7d5b")),
        ], administrador)
