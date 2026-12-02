"""Rutas de mantenciones (prefijo /mantenciones/ en config/urls.py)."""
from django.urls import path

from . import views

app_name = "mantenciones"

urlpatterns = [
    path("", views.MantencionListView.as_view(), name="lista"),
    path("nueva/", views.MantencionCreateView.as_view(), name="nueva"),
    path("<int:pk>/editar/", views.MantencionUpdateView.as_view(), name="editar"),
    path("<int:pk>/historial/", views.MantencionHistorialView.as_view(), name="historial"),
    path("<int:pk>/ejecucion/", views.EjecucionCreateView.as_view(), name="ejecucion"),
    path("ejecuciones/<int:pk>/certificado/", views.CertificadoView.as_view(), name="certificado"),
    # Fotos de antes y después (Issue #153): el archivo se entrega por la vista, no por MEDIA_URL.
    path("ejecuciones/<int:pk>/fotos/", views.FotoSubirView.as_view(), name="foto_subir"),
    path("fotos/<int:pk>/", views.FotoArchivoView.as_view(), name="foto"),
    path("fotos/<int:pk>/borrar/", views.FotoBorrarView.as_view(), name="foto_borrar"),
]
