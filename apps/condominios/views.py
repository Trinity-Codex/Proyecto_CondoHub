"""
Vistas de edificios, unidades y residentes (RF01, Issue #10).

Permisos:
  - Datos del condominio (nombre, logo, portada, #116): administrador
  - Ver el logo y la portada:                          cualquier miembro del condominio
  - Ver edificios, unidades y residentes:              administrador y comité
  - Crear/editar/eliminar edificios y unidades,
    asignar residentes y darlos de baja:               administrador
  - Residentes y conserje:                             sin acceso (403)

Todo se trabaja desde la página Unidades: las acciones vuelven a ella.
"""
import mimetypes

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import IntegrityError, transaction
from django.db.models import Count, Exists, OuterRef, Prefetch
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.cache import add_never_cache_headers
from django.views import View
from django.views.generic import CreateView, DeleteView, FormView, ListView, UpdateView

from apps.auditoria.servicios import Accion, registrar
from apps.core.formato import formatear_rut
from apps.core.listados import FiltrosGetMixin, normalizar_busqueda
from apps.core.permisos import (
    ADMINISTRADOR,
    COMITE,
    CondominioQuerysetMixin,
    RolRequeridoMixin,
    condominios_del_usuario,
)
from apps.cuentas.views import enviar_invitacion

from . import importacion
from .auditoria import AuditarCambiosMixin, datos_de, registrar_cambio, registrar_roles, roles_de
from .busqueda import filtrar_unidades, ver_rut
from .forms import CondominioDatosForm, EdificioForm, ImportarForm, ResidenteForm, UnidadForm
from .models import Condominio, Edificio, Membresia, Residente, Unidad


def url_unidades(edificio=None):
    """Página Unidades; con edificio, baja directo hasta su tarjeta."""
    url = reverse("condominios:unidades")
    return f"{url}#edificio-{edificio.pk}" if edificio else url


def avisar_si_alicuotas_descuadradas(request):
    """Después de un cambio en las unidades, avisa si las alícuotas ya no suman 1 (100 %)."""
    suma = request.condominio.suma_alicuotas()
    if suma != 1:
        messages.warning(
            request,
            f"Las alícuotas del condominio suman {suma:.6f} y deberían sumar 1. "
            "Ajústalas para que el prorrateo de los gastos comunes reparta el total exacto.",
        )


OCUPACIONES = {"con_residentes": "Con residentes", "sin_residentes": "Sin residentes"}


class UnidadesAccesoMixin(RolRequeridoMixin):
    """
    Quién ve Unidades: el listado y sus sugerencias (Issue #82) comparten este mixin para que sus permisos
    no puedan diferir. Va primero en la vista; el queryset de partida son los edificios del condominio activo.
    """

    roles_permitidos = [ADMINISTRADOR, COMITE]
    model = Edificio


def _residentes_activos():
    """Residentes que lista Unidades (criterio de residencia vigente de #80), con su usuario en la misma consulta."""
    return Residente.objects.filter(activo=True).select_related("usuario")


class UnidadesView(FiltrosGetMixin, UnidadesAccesoMixin, CondominioQuerysetMixin, ListView):
    """
    Edificios del condominio con sus unidades y residentes, filtrables por ocupación (Issue #80) y por
    búsqueda `?q=` (Issue #82, reglas en busqueda.py).
    """

    template_name = "condominios/unidades.html"
    context_object_name = "edificios"
    parametros_filtro = {"ocupacion": list(OCUPACIONES)}
    busqueda = True

    @staticmethod
    def _con_residente_activo():
        """Criterio de residencia vigente: el mismo del panel de inicio y de los residentes que lista la página."""
        return Exists(Residente.objects.filter(unidad=OuterRef("pk"), activo=True))

    def _buscar(self, unidades):
        return filtrar_unidades(unidades, self.texto_busqueda(), ver_rut=ver_rut(self.request))

    def get_queryset(self):
        # prefetch_related trae unidades y residentes en pocas consultas (no una por unidad).
        unidades = self._buscar(Unidad.objects.all())
        ocupacion = self.filtro("ocupacion")
        if ocupacion:
            ocupada = self._con_residente_activo()
            unidades = unidades.filter(ocupada if ocupacion == "con_residentes" else ~ocupada)
        return super().get_queryset().prefetch_related(
            Prefetch("unidades", queryset=unidades), Prefetch("unidades__residentes", queryset=_residentes_activos())
        )

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["suma_alicuotas"] = self.request.condominio.suma_alicuotas()
        # Una consulta cuenta las unidades de ambos grupos, solo del condominio activo: dentro del resultado
        # de la búsqueda y antes de filtrar por ocupación.
        edificios = super().get_queryset()
        por_ocupacion = (
            self._buscar(Unidad.objects.filter(edificio__in=edificios)).annotate(ocupada=self._con_residente_activo())
            .order_by().values("ocupada").annotate(n=Count("pk"))
        )
        cantidades = {
            ("con_residentes" if fila["ocupada"] else "sin_residentes"): fila["n"] for fila in por_ocupacion
        }
        opciones = [("con_residentes", "Con residentes", "al-dia"), ("sin_residentes", "Sin residentes", "reserva")]
        contexto["chips"] = self.chips("ocupacion", opciones, cantidades, singular="unidad", plural="unidades")
        contexto["busqueda_q"] = self.texto_busqueda()
        contexto["ocupacion_activa"] = self.filtro("ocupacion")
        return contexto


# Sugerencias de la búsqueda (Issue #82): tope de filas y largo mínimo del texto.
SUGERENCIAS_MAXIMO = 10
SUGERENCIAS_LARGO_MINIMO = 2


class SugerenciasUnidadesView(UnidadesAccesoMixin, CondominioQuerysetMixin, ListView):
    """
    JSON con hasta 10 unidades que coinciden con `?q=`, con las mismas reglas, roles y condominio que el
    listado. Solo lleva lo que el listado ya muestra a ese rol: el RUT (con puntos) solo al administrador,
    y sin ids (la sugerencia elegida se resuelve en el listado por `q`). No se registra ni se guarda el texto
    buscado (decisión 6 de la propuesta) y no se limita la frecuencia en el PMV (decisión 5).
    """

    http_method_names = ["get"]

    @staticmethod
    def _residente(residente, con_rut):
        fila = {"nombre": str(residente.usuario)}
        if con_rut and residente.usuario.rut:
            fila["rut"] = formatear_rut(residente.usuario.rut)
        return fila

    def _sugerencias(self, texto):
        con_rut = ver_rut(self.request)
        unidades = (
            filtrar_unidades(Unidad.objects.filter(edificio__in=self.object_list), texto, ver_rut=con_rut)
            .select_related("edificio")
            .prefetch_related(Prefetch("residentes", queryset=_residentes_activos()))
        )
        # Una fila de más dice si hay más coincidencias sin contarlas todas.
        filas = list(unidades[: SUGERENCIAS_MAXIMO + 1])
        resultados = [
            {
                "edificio": unidad.edificio.nombre,
                "unidad": unidad.numero,
                "residentes": [self._residente(r, con_rut) for r in unidad.residentes.all()],
            }
            for unidad in filas[:SUGERENCIAS_MAXIMO]
        ]
        return resultados, len(filas) > SUGERENCIAS_MAXIMO

    def render_to_response(self, context, **response_kwargs):
        texto = normalizar_busqueda(self.request.GET.get("q", ""))
        resultados, hay_mas = [], False
        if len(texto) >= SUGERENCIAS_LARGO_MINIMO:  # con menos no se consulta ninguna unidad
            resultados, hay_mas = self._sugerencias(texto)
        respuesta = JsonResponse({"resultados": resultados, "hay_mas": hay_mas})
        add_never_cache_headers(respuesta)  # datos personales: que ni el navegador ni un proxy guarden copia
        return respuesta


class EliminarConMotivosMixin:
    """
    Para eliminar edificios y unidades: si el objeto tiene datos que se
    perderían en cascada (ver motivos_para_no_eliminar() en el modelo), la
    página de confirmación lo explica y no se permite borrarlo.
    """

    template_name = "condominios/confirmar_eliminar.html"

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["motivos"] = self.object.motivos_para_no_eliminar()
        return contexto

    def form_valid(self, form):
        motivos = self.object.motivos_para_no_eliminar()
        if motivos:
            messages.error(self.request, f"No se puede eliminar {self.object}: {'; '.join(motivos)}.")
            return redirect(self.get_success_url())
        # Auditoría (#27): se registra ANTES de borrar (después el objeto ya no tiene id),
        # en la misma transacción que el borrado.
        with transaction.atomic():
            registrar(self.request.user, self.request.condominio, Accion.ELIMINAR, self.object, antes=datos_de(self.object))
            return super().form_valid(form)


# --------------------------------------------------------------------------
# Edificios
# --------------------------------------------------------------------------
class EdificioFormMixin:
    """Lo que comparten crear y editar un edificio."""

    model = Edificio
    form_class = EdificioForm
    template_name = "condominios/formulario.html"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["condominio"] = self.request.condominio
        return kwargs

    def get_success_url(self):
        return url_unidades(self.object)


class EdificioCreateView(RolRequeridoMixin, EdificioFormMixin, AuditarCambiosMixin, CreateView):
    roles_permitidos = [ADMINISTRADOR]
    extra_context = {"titulo": "Nuevo edificio"}

    def form_valid(self, form):
        form.instance.condominio = self.request.condominio
        messages.success(self.request, f"Edificio «{form.instance.nombre}» creado. Ahora agrega sus unidades.")
        return super().form_valid(form)


class EdificioUpdateView(RolRequeridoMixin, CondominioQuerysetMixin, EdificioFormMixin, AuditarCambiosMixin, UpdateView):
    roles_permitidos = [ADMINISTRADOR]
    extra_context = {"titulo": "Editar edificio"}

    def form_valid(self, form):
        messages.success(self.request, "Edificio actualizado.")
        return super().form_valid(form)


class EdificioDeleteView(RolRequeridoMixin, CondominioQuerysetMixin, EliminarConMotivosMixin, DeleteView):
    roles_permitidos = [ADMINISTRADOR]
    model = Edificio

    def get_success_url(self):
        return url_unidades()

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        if not self.object.pk:  # pk = None: se eliminó de verdad
            messages.success(self.request, "Edificio eliminado.")
        return respuesta


# --------------------------------------------------------------------------
# Unidades
# --------------------------------------------------------------------------
class UnidadFormMixin:
    """Lo que comparten crear y editar una unidad."""

    model = Unidad
    form_class = UnidadForm
    template_name = "condominios/formulario.html"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["condominio"] = self.request.condominio
        return kwargs

    def get_success_url(self):
        return url_unidades(self.object.edificio)

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        avisar_si_alicuotas_descuadradas(self.request)
        return respuesta


class UnidadCreateView(RolRequeridoMixin, UnidadFormMixin, AuditarCambiosMixin, CreateView):
    roles_permitidos = [ADMINISTRADOR]
    extra_context = {"titulo": "Nueva unidad"}

    def get_initial(self):
        """Desde el botón "Agregar unidad" de un edificio, ese edificio viene elegido (?edificio=<id>)."""
        return {"edificio": self.request.GET.get("edificio")}

    def form_valid(self, form):
        messages.success(self.request, f"Unidad {form.instance.numero} creada.")
        return super().form_valid(form)


class UnidadUpdateView(RolRequeridoMixin, CondominioQuerysetMixin, UnidadFormMixin, AuditarCambiosMixin, UpdateView):
    roles_permitidos = [ADMINISTRADOR]
    campo_condominio = "edificio__condominio"
    extra_context = {"titulo": "Editar unidad"}

    def form_valid(self, form):
        messages.success(self.request, f"Unidad {form.instance.numero} actualizada.")
        return super().form_valid(form)


class UnidadDeleteView(RolRequeridoMixin, CondominioQuerysetMixin, EliminarConMotivosMixin, DeleteView):
    roles_permitidos = [ADMINISTRADOR]
    model = Unidad
    campo_condominio = "edificio__condominio"

    def get_success_url(self):
        return url_unidades(self.object.edificio)

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        if not self.object.pk:
            messages.success(self.request, "Unidad eliminada.")
            avisar_si_alicuotas_descuadradas(self.request)
        return respuesta


# --------------------------------------------------------------------------
# Residentes
# --------------------------------------------------------------------------
class ResidenteCreateView(RolRequeridoMixin, FormView):
    """Asignar un residente a una unidad (buscando su cuenta por correo)."""

    roles_permitidos = [ADMINISTRADOR]
    form_class = ResidenteForm
    template_name = "condominios/formulario.html"

    def get_unidad(self):
        # Solo unidades del condominio activo: la de otro condominio responde 404.
        if not hasattr(self, "_unidad"):
            self._unidad = get_object_or_404(
                Unidad.objects.select_related("edificio"),
                pk=self.kwargs["unidad_pk"],
                edificio__condominio=self.request.condominio,
            )
        return self._unidad

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["unidad"] = self.get_unidad()
        return kwargs

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["titulo"] = f"Agregar residente a {self.get_unidad()}"
        return contexto

    def form_valid(self, form):
        # Auditoría (#27): la residencia (nueva o reactivada) y los roles que cambian con ella.
        persona, condominio = form.cleaned_data["usuario"], self.request.condominio
        previo = Residente.objects.filter(usuario=persona, unidad=self.get_unidad()).select_related("usuario", "unidad__edificio").first()
        antes, roles_antes = (datos_de(previo) if previo else None), roles_de(persona, condominio)
        with transaction.atomic():
            residente = form.save()
            registrar_cambio(self.request.user, condominio, residente, antes)
            registrar_roles(self.request.user, condominio, persona, roles_antes)
        messages.success(self.request, f"{residente.usuario} quedó como {residente.get_tipo_display().lower()} de {residente.unidad}.")
        return redirect(url_unidades(residente.unidad.edificio))


class ResidenteBajaView(RolRequeridoMixin, View):
    """Dar de baja a un residente (solo por POST, desde el botón de la página Unidades)."""

    roles_permitidos = [ADMINISTRADOR]
    http_method_names = ["post"]

    def post(self, request, pk):
        residente = get_object_or_404(
            Residente.objects.select_related("usuario", "unidad__edificio"),
            pk=pk,
            activo=True,
            unidad__edificio__condominio=request.condominio,
        )
        antes, roles_antes = datos_de(residente), roles_de(residente.usuario, request.condominio)
        with transaction.atomic():
            residente.dar_de_baja()
            # Auditoría (#27): la baja y, si ya no vive en otra unidad, el rol residente que pierde.
            registrar_cambio(request.user, request.condominio, residente, antes)
            registrar_roles(request.user, request.condominio, residente.usuario, roles_antes)
        messages.success(request, f"{residente.usuario} ya no es residente de {residente.unidad}.")
        return redirect(url_unidades(residente.unidad.edificio))


# --------------------------------------------------------------------------
# Importar desde planilla (Issue #13)
# --------------------------------------------------------------------------
CLAVE_SESION = "importacion_unidades"


class ImportarView(RolRequeridoMixin, FormView):
    """
    Paso 1: subir el CSV y ver la vista previa. No guarda nada en la base de datos: si el
    archivo no tiene errores, su texto queda en la sesión para confirmarlo en el paso 2.
    """

    roles_permitidos = [ADMINISTRADOR]
    form_class = ImportarForm
    template_name = "condominios/importar.html"

    def form_valid(self, form):
        self.request.session.pop(CLAVE_SESION, None)
        texto = importacion.decodificar(form.cleaned_data["archivo"].read())
        try:
            resultado = importacion.validar(importacion.leer(texto), self.request.condominio)
        except importacion.ArchivoInvalido as error:
            form.add_error("archivo", str(error))
            return self.form_invalid(form)
        if resultado.valido:
            self.request.session[CLAVE_SESION] = {"condominio": self.request.condominio.pk, "texto": texto}
        return self.render_to_response(self.get_context_data(form=form, resultado=resultado))


class ConfirmarImportacionView(RolRequeridoMixin, View):
    """Paso 2: vuelve a validar el archivo de la sesión (los datos pudieron cambiar) y lo importa todo o nada."""

    roles_permitidos = [ADMINISTRADOR]

    def post(self, request):
        guardado = request.session.get(CLAVE_SESION)
        if not guardado or guardado["condominio"] != request.condominio.pk:
            messages.error(request, "No hay una planilla revisada para importar. Súbela de nuevo.")
            return redirect("condominios:importar")
        resultado = importacion.validar(importacion.leer(guardado["texto"]), request.condominio)
        if not resultado.valido:
            request.session.pop(CLAVE_SESION)
            messages.error(request, "Los datos cambiaron desde la vista previa y la planilla ya tiene errores. Revísala de nuevo.")
            contexto = {"form": ImportarForm(), "resultado": resultado}
            return render(request, "condominios/importar.html", contexto)
        try:
            with transaction.atomic():
                cuentas_nuevas = importacion.aplicar(resultado, request.condominio, usuario=request.user)
                if request.POST.get("enviar_invitaciones"):
                    for usuario in cuentas_nuevas:
                        # on_commit: si la importación se revierte, no sale ningún correo.
                        transaction.on_commit(lambda u=usuario: enviar_invitacion(request, u, Membresia.Rol.RESIDENTE))
        except IntegrityError:
            # Alguien creó la misma cuenta o unidad mientras tanto: no quedó nada guardado.
            messages.error(request, "Otra persona cambió los datos mientras importabas y no se guardó nada. Sube la planilla de nuevo.")
            return redirect("condominios:importar")
        request.session.pop(CLAVE_SESION)
        r = resultado.resumen
        mensaje = (
            f"Planilla importada: {r['unidades_nuevas']} unidades nuevas, {r['unidades_actualizadas']} actualizadas, "
            f"{r['cuentas_nuevas']} cuentas nuevas y {r['residentes_nuevos']} residentes nuevos."
        )
        if cuentas_nuevas and request.POST.get("enviar_invitaciones"):
            mensaje += " Enviamos las invitaciones a las cuentas nuevas."
        messages.success(request, mensaje)
        return redirect("condominios:unidades")


class PlantillaImportacionView(RolRequeridoMixin, View):
    """Plantilla CSV de ejemplo, con las mismas columnas que acepta la importación."""

    roles_permitidos = [ADMINISTRADOR]

    def get(self, request):
        respuesta = HttpResponse(importacion.plantilla(), content_type="text/csv; charset=utf-8")
        respuesta["Content-Disposition"] = 'attachment; filename="plantilla-unidades-condohub.csv"'
        return respuesta


# ---------------------------------------------------------------------------
# Identidad visual del condominio (#116, RQ-01)
# ---------------------------------------------------------------------------
IMAGENES = ("logo", "portada")


class CondominioDatosView(RolRequeridoMixin, AuditarCambiosMixin, UpdateView):
    """«Datos del condominio»: el administrador edita nombre, dirección, comuna, logo, portada y datos de pago (#151)."""

    roles_permitidos = [ADMINISTRADOR]
    form_class = CondominioDatosForm
    template_name = "condominios/datos.html"

    def get_object(self, queryset=None):
        # Siempre el condominio activo: no hay pk en la URL, así no se puede apuntar a otro.
        return Condominio.objects.get(pk=self.request.condominio.pk)

    def form_valid(self, form):
        # Nombres guardados antes del cambio (desde la base: el formulario ya modificó self.object).
        anteriores = dict(zip(IMAGENES, Condominio.objects.filter(pk=self.object.pk).values_list(*IMAGENES).get()))
        respuesta = super().form_valid(form)
        almacenamiento = Condominio._meta.get_field("logo").storage
        for campo, nombre in anteriores.items():
            actual = getattr(self.object, campo).name
            if nombre and nombre != actual:
                # La imagen vieja se borra recién cuando el cambio quedó guardado.
                transaction.on_commit(lambda n=nombre: almacenamiento.delete(n))
        messages.success(self.request, "Datos del condominio guardados.")
        return respuesta

    def get_success_url(self):
        return reverse("condominios:datos")


class ImagenCondominioView(LoginRequiredMixin, View):
    """
    Entrega el logo o la portada de un condominio solo a quien es miembro de él (o al
    superusuario). Las imágenes no son archivos públicos: sin sesión se va al inicio de
    sesión, y desde otro condominio la respuesta es 404 (no se confirma que exista).
    """

    def get(self, request, pk, tipo):
        if tipo not in IMAGENES:
            raise Http404
        condominio = get_object_or_404(condominios_del_usuario(request.user), pk=pk)
        archivo = getattr(condominio, tipo)
        if not archivo:
            raise Http404
        try:
            contenido = archivo.open("rb")
        except FileNotFoundError:
            raise Http404 from None
        tipo_mime = mimetypes.guess_type(archivo.name)[0]
        if tipo_mime not in ("image/jpeg", "image/png"):
            raise Http404  # solo se guardan JPG y PNG; cualquier otra cosa no se entrega
        respuesta = FileResponse(contenido, content_type=tipo_mime)
        # La URL cambia con cada imagen nueva (?v=...): se puede guardar un día, pero solo en
        # el navegador de la persona (private), nunca en un proxy compartido.
        respuesta["Cache-Control"] = "private, max-age=86400"
        respuesta["Content-Disposition"] = "inline"
        return respuesta
