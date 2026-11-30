"""
Comunicados oficiales del condominio (RF09).

Un comunicado es GENERAL (para todo el condominio) o POR EDIFICIO. Al
publicarlo se notifica a los residentes que corresponda (RF10) usando el
patrón Observer: Comunicado es un "Sujeto" (ver apps/notificaciones/observador.py).

Vigencia y lectura (Issue #58, RF13):
  - vigente_hasta: opcional. Desde el día siguiente el comunicado está vencido y sale
    de la lista principal y del panel de inicio (sigue en "Ver vencidos").
  - LecturaComunicado: el residente lo marca como leído. El administrador ve el conteo
    POR UNIDAD (confirmaciones()): una unidad confirma si cualquiera de sus residentes leyó.

Aviso prioritario (Issue #118, RQ-03):
  - prioritario: el administrador lo marca al publicar y debe poner «Visible hasta».
  - Mientras esté vigente y el residente no lo haya confirmado, AvisoPrioritarioMiddleware
    (middleware.py) lo lleva a la pantalla del aviso en cada página. Confirmar crea la misma
    LecturaComunicado de #58, con su fecha y hora.
  - lecturas_por_residente(): quién confirmó y quién no, por PERSONA (administrador y comité).

Seguimiento de lectura (Issue #120, RQ-04):
  - comunicados_sin_leer(): el contador del menú del residente.
  - porcentajes_de_lectura(): por residente y por unidad, para el administrador.
  - AjustesComunicados y RecordatorioComunicado: el recordatorio a quien no lee después de N
    días (ver recordatorios.py y el comando enviar_recordatorios_comunicados).
"""
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models, transaction
from django.db.models import Count, Max
from django.urls import reverse

from apps.condominios.models import Membresia, Residente, Unidad
from apps.notificaciones.observador import Evento, Sujeto


class ComunicadoQuerySet(models.QuerySet):
    """Consultas reutilizables de comunicados (se usan con Comunicado.objects.<método>)."""

    def visibles_para(self, usuario, condominio, ve_todos):
        """
        Comunicados que un usuario puede ver en un condominio. Es la ÚNICA regla
        de visibilidad: la usan la lista, el detalle y el panel de inicio.
          - ve_todos=True (administrador, comité, conserje): todos los del condominio.
          - residente: los generales y los dirigidos a los edificios donde vive.
        """
        qs = self.filter(condominio=condominio)
        if ve_todos:
            return qs
        mis_edificios = usuario.residencias.filter(activo=True).values("unidad__edificio")
        return qs.filter(models.Q(tipo=Comunicado.Tipo.GENERAL) | models.Q(edificio__in=mis_edificios))

    def vigentes(self, hoy):
        """Sin fecha de vigencia, o hasta hoy inclusive (Issue #58)."""
        return self.filter(models.Q(vigente_hasta__isnull=True) | models.Q(vigente_hasta__gte=hoy))

    def vencidos(self, hoy):
        """Con la fecha "Visible hasta" ya pasada."""
        return self.filter(vigente_hasta__lt=hoy)

    def avisos_pendientes(self, usuario, condominio, hoy):
        """
        Avisos prioritarios vigentes dirigidos al residente que aún no confirmó (#118), del más
        antiguo al más nuevo: se muestran de a uno, en orden de publicación.
        """
        return (
            self.visibles_para(usuario, condominio, ve_todos=False)
            .vigentes(hoy)
            .filter(prioritario=True)
            .exclude(lecturas__usuario=usuario)
            .order_by("fecha_publicacion", "pk")
        )


class Comunicado(Sujeto, models.Model):
    class Tipo(models.TextChoices):
        GENERAL = "GENERAL", "General (todo el condominio)"
        POR_EDIFICIO = "POR_EDIFICIO", "Solo un edificio"

    condominio = models.ForeignKey("condominios.Condominio", on_delete=models.CASCADE, related_name="comunicados")
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="comunicados")
    titulo = models.CharField("título", max_length=150)
    contenido = models.TextField()
    tipo = models.CharField(max_length=20, choices=Tipo.choices, default=Tipo.GENERAL)
    # Solo se usa si tipo = POR_EDIFICIO.
    edificio = models.ForeignKey(
        "condominios.Edificio", on_delete=models.CASCADE, null=True, blank=True, related_name="comunicados"
    )
    fijado = models.BooleanField(default=False, help_text="Los fijados aparecen primero.")
    # Issue #118: bloquea la navegación del residente hasta que confirme la lectura.
    prioritario = models.BooleanField("aviso prioritario", default=False, db_default=False)
    # Issue #58: el día indicado todavía se ve; desde el siguiente está vencido.
    vigente_hasta = models.DateField("visible hasta", null=True, blank=True)
    fecha_publicacion = models.DateTimeField("fecha de publicación", auto_now_add=True)

    # Manager con los métodos de ComunicadoQuerySet (ej. Comunicado.objects.visibles_para(...)).
    objects = ComunicadoQuerySet.as_manager()

    class Meta:
        ordering = ["-fijado", "-fecha_publicacion"]

    def __str__(self):
        return self.titulo

    def get_absolute_url(self):
        return reverse("comunicados:detalle", args=[self.pk])

    def esta_vencido(self, hoy):
        return self.vigente_hasta is not None and self.vigente_hasta < hoy

    def unidades_destinatarias(self):
        """
        Unidades a las que va el comunicado y que tienen al menos un residente activo
        (el mismo criterio que destinatarios()). Base del conteo de lectura (Issue #58).
        """
        unidades = Unidad.objects.filter(edificio__condominio=self.condominio, residentes__activo=True)
        if self.tipo == self.Tipo.POR_EDIFICIO and self.edificio_id:
            unidades = unidades.filter(edificio=self.edificio)
        return unidades.distinct()

    def confirmaciones(self):
        """
        (confirmadas, destinatarias): conjuntos de unidades. Una unidad confirma si cualquiera
        de sus residentes activos marcó el comunicado como leído: el conteo es por unidad.
        """
        destinatarias = set(self.unidades_destinatarias().select_related("edificio"))
        lectores = self.lecturas.values("usuario")
        confirmadas = set(
            self.unidades_destinatarias().filter(residentes__activo=True, residentes__usuario__in=lectores)
            .select_related("edificio")
        )
        return confirmadas, destinatarias

    def porcentajes_de_lectura(self):
        """
        (por_residente, por_unidad): porcentajes enteros de lectura (#120), o None si no hay a
        quién medir. Por residente cuenta personas; por unidad usa el criterio de #58.
        """
        filas = self.lecturas_por_residente()
        confirmadas, destinatarias = self.confirmaciones()

        def porcentaje(parte, total):
            return round(100 * parte / total) if total else None

        return porcentaje(sum(1 for f in filas if f[2]), len(filas)), porcentaje(len(confirmadas), len(destinatarias))

    def residentes_destinatarios(self):
        """Residentes activos a los que va el comunicado (sin el comité): base de la lectura por persona."""
        residentes = Residente.objects.filter(activo=True, unidad__edificio__condominio=self.condominio)
        if self.tipo == self.Tipo.POR_EDIFICIO and self.edificio_id:
            residentes = residentes.filter(unidad__edificio=self.edificio)
        return residentes

    def lecturas_por_residente(self):
        """
        Lista de (usuario, unidades, fecha_de_lectura o None), una fila por persona, ordenada
        por edificio y unidad (#118). Solo para el administrador y el comité: es un dato personal.
        """
        lecturas = dict(self.lecturas.values_list("usuario_id", "leido"))
        filas = {}
        for r in self.residentes_destinatarios().select_related("usuario", "unidad__edificio").order_by(
            "unidad__edificio__nombre", "unidad__piso", "unidad__numero"
        ):
            usuario, unidades, _ = filas.setdefault(r.usuario_id, (r.usuario, [], lecturas.get(r.usuario_id)))
            unidades.append(r.unidad)
        return list(filas.values())

    def recordatorios_por_residente(self):
        """
        {usuario_id: (cantidad, fecha del último)} de los recordatorios de lectura enviados (#149).
        Una sola consulta agregada para todo el comunicado.
        """
        filas = self.recordatorios.values("usuario_id").annotate(cantidad=Count("pk"), ultimo=Max("enviado"))
        return {f["usuario_id"]: (f["cantidad"], f["ultimo"]) for f in filas}

    def destinatarios(self):
        """Usuarios que deben recibir el comunicado: residentes del condominio o del edificio."""
        residentes = Residente.objects.filter(activo=True, unidad__edificio__condominio=self.condominio)
        if self.tipo == self.Tipo.POR_EDIFICIO and self.edificio_id:
            residentes = residentes.filter(unidad__edificio=self.edificio)
        usuarios = {r.usuario for r in residentes.select_related("usuario")}
        # El comité también recibe todos los comunicados.
        usuarios |= {
            m.usuario
            for m in Membresia.objects.filter(
                condominio=self.condominio, rol=Membresia.Rol.COMITE, activo=True
            ).select_related("usuario")
        }
        usuarios.discard(self.autor)  # el autor no se notifica a sí mismo
        return list(usuarios)

    @transaction.atomic
    def publicar(self):
        """Guarda el comunicado y avisa a los observadores (RF09 + RF10)."""
        self.save()
        self.notificar(
            Evento(
                condominio=self.condominio,
                titulo="Nuevo comunicado",
                mensaje=self.titulo,
                destinatarios=self.destinatarios(),
                url=self.get_absolute_url(),
                # #120: el asunto dice de qué trata, sin abrir el correo.
                asunto=f"{'Aviso importante' if self.prioritario else 'Nuevo comunicado'}: {self.titulo}",
            )
        )


def comunicados_sin_leer(usuario, condominio, hoy):
    """Comunicados vigentes que el residente ve y aún no lee: el contador del menú (#120)."""
    return (
        Comunicado.objects.visibles_para(usuario, condominio, ve_todos=False)
        .vigentes(hoy)
        .exclude(lecturas__usuario=usuario)
    )


class AjustesComunicados(models.Model):
    """
    Ajustes de comunicados de un condominio (#120). Si no existe la fila, valen los valores
    por defecto: se crea recién cuando el administrador cambia algo.
    """

    DIAS_POR_DEFECTO = 3
    condominio = models.OneToOneField(
        "condominios.Condominio", on_delete=models.CASCADE, related_name="ajustes_comunicados"
    )
    dias_recordatorio = models.PositiveSmallIntegerField(
        "días para el recordatorio",
        default=DIAS_POR_DEFECTO,
        validators=[MinValueValidator(1), MaxValueValidator(30)],
        help_text="Días sin leer después de publicado. Entre 1 y 30.",
    )

    class Meta:
        verbose_name = "ajustes de comunicados"
        verbose_name_plural = "ajustes de comunicados"

    def __str__(self):
        return f"Ajustes de comunicados de {self.condominio}"

    @classmethod
    def dias_de(cls, condominio):
        ajuste = cls.objects.filter(condominio=condominio).values_list("dias_recordatorio", flat=True).first()
        return ajuste or cls.DIAS_POR_DEFECTO


class RecordatorioComunicado(models.Model):
    """
    Constancia de un recordatorio de lectura ya enviado (#120): uno por comunicado, persona y
    número. `numero` (#149): 1 el del día N, 2 el del día 2N, etc. Así el comando
    enviar_recordatorios_comunicados no repite un recordatorio aunque corra varias veces.
    """

    comunicado = models.ForeignKey("Comunicado", on_delete=models.CASCADE, related_name="recordatorios")
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="recordatorios_comunicados"
    )
    numero = models.PositiveSmallIntegerField("número de recordatorio", default=1)
    enviado = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "recordatorio de comunicado"
        verbose_name_plural = "recordatorios de comunicados"
        constraints = [
            models.UniqueConstraint(
                fields=["comunicado", "usuario", "numero"], name="uq_recordatorio_comunicado_usuario_numero"
            )
        ]

    def __str__(self):
        return f"Recordatorio de «{self.comunicado}» -> {self.usuario}"


class LecturaComunicado(models.Model):
    """
    Un residente marcó el comunicado como leído (Issue #58). Se guarda la persona, no la
    unidad: cada residente ve su propio estado y el conteo por unidad se calcula al
    mostrarlo (Comunicado.confirmaciones()).
    """

    comunicado = models.ForeignKey(Comunicado, on_delete=models.CASCADE, related_name="lecturas")
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="comunicados_leidos")
    leido = models.DateTimeField("leído", auto_now_add=True)

    class Meta:
        verbose_name = "lectura de comunicado"
        verbose_name_plural = "lecturas de comunicados"
        constraints = [models.UniqueConstraint(fields=["comunicado", "usuario"], name="uq_lectura_comunicado_usuario")]

    def __str__(self):
        return f"{self.usuario} leyó «{self.comunicado}»"
