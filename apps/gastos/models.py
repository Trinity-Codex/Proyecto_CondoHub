"""
Gastos comunes (RF02).

Un PERÍODO es un mes de un condominio (ej. "Octubre 2026"). Durante el mes el
administrador registra los EGRESOS: lo que el condominio gastó (sueldos, luz y
agua de áreas comunes, mantenciones...). Al cerrar el mes, la suma de egresos
se reparte entre las unidades según su alícuota (Issue #2: cálculo y emisión).

Estados del período:
    ABIERTO  -> se pueden agregar, editar y eliminar egresos
    EMITIDO  -> ya se calcularon y cobraron los gastos comunes: los egresos
                quedan bloqueados (cambiarlos descuadraría lo ya cobrado)

Al EMITIR, se crea un DetalleGastoComun por unidad: lo que esa unidad debe pagar
ese mes. Sobre él se construyen el estado de cuenta (#3) y los pagos (#4).

Basado en las tablas "gasto_comun" y "detalle_gasto_comun" del modelo ER del
Informe 2; aquí además se guarda el detalle de cada egreso.
"""
from datetime import date
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse

from apps.notificaciones.observador import Sujeto

# Monto máximo de un egreso: 999.999.999 pesos. Evita errores de tipeo con
# demasiados ceros y cabe holgado en la columna de MySQL.
MONTO_MAXIMO = 999_999_999

MESES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]

# Día del mes siguiente en que vencen los gastos comunes de un período (Issue #62).
# Ej.: el período de noviembre vence el 10 de diciembre.
DIA_VENCIMIENTO = 10


def primer_dia_mes_siguiente(anio, mes):
    """1 del mes siguiente al período: la fecha más temprana en que puede vencer."""
    return date(anio + 1, 1, 1) if mes == 12 else date(anio, mes + 1, 1)


def vencimiento_por_defecto(anio, mes):
    """Día DIA_VENCIMIENTO del mes siguiente: noviembre 2026 -> 10-12-2026; diciembre -> 10 de enero."""
    return primer_dia_mes_siguiente(anio, mes).replace(day=DIA_VENCIMIENTO)


class PeriodoGasto(Sujeto, models.Model):
    """
    Mes de gastos comunes de un condominio.

    Es un "Sujeto" del patrón Observer: al emitirse avisa a los residentes
    (ver apps/notificaciones/observador.py y servicios.emitir_periodo()).
    """

    class Estado(models.TextChoices):
        ABIERTO = "ABIERTO", "Abierto"
        EMITIDO = "EMITIDO", "Emitido"

    class Criterio(models.TextChoices):
        """
        Cómo se reparte el total entre las unidades. Cada valor corresponde a una
        estrategia de apps/gastos/prorrateo.py (patrón Strategy).
        """
        ALICUOTA = "ALICUOTA", "Según la alícuota de cada unidad (Ley 21.442)"
        PARTES_IGUALES = "PARTES_IGUALES", "En partes iguales"

    condominio = models.ForeignKey(
        "condominios.Condominio", on_delete=models.CASCADE, related_name="periodos_gasto"
    )
    anio = models.PositiveSmallIntegerField(
        "año", validators=[MinValueValidator(2000), MaxValueValidator(2100)]
    )
    mes = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(12)])
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.ABIERTO)
    # Ley 21.442: el fondo común de reserva no puede ser menor al 5 % de los
    # gastos comunes ordinarios. Se guarda por período por si la asamblea lo cambia.
    porcentaje_fondo_reserva = models.DecimalField(
        "% fondo de reserva",
        max_digits=5,
        decimal_places=2,
        default=Decimal("5"),
        validators=[MinValueValidator(Decimal("5")), MaxValueValidator(Decimal("100"))],
        help_text="Mínimo 5 % (Ley 21.442).",
    )
    criterio_prorrateo = models.CharField(
        "criterio de prorrateo",
        max_length=20,
        choices=Criterio.choices,
        default=Criterio.ALICUOTA,
        help_text="Por defecto, según la alícuota. Usa otro solo si el reglamento del condominio lo indica.",
    )
    # Hasta cuándo se paga sin quedar atrasado. Si se deja vacía, save() pone el
    # día DIA_VENCIMIENTO del mes siguiente (ver vencimiento_por_defecto).
    fecha_vencimiento = models.DateField(
        "fecha de vencimiento",
        blank=True,
        help_text=f"Si la dejas vacía, vence el día {DIA_VENCIMIENTO} del mes siguiente.",
    )
    # Ley 21.442: repartir en partes iguales (y no según la alícuota) solo vale si
    # el reglamento de copropiedad lo autoriza. Aquí se anota el artículo.
    referencia_reglamento = models.CharField(
        "referencia del reglamento",
        max_length=200,
        blank=True,
        help_text="Artículo del reglamento de copropiedad que autoriza el criterio. "
        "Obligatoria si se reparte en partes iguales. Ej.: Art. 12 del reglamento de copropiedad.",
    )
    fecha_emision = models.DateTimeField("fecha de emisión", null=True, blank=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "período de gastos"
        verbose_name_plural = "períodos de gastos"
        ordering = ["-anio", "-mes"]
        constraints = [
            # Un solo período por mes en cada condominio.
            models.UniqueConstraint(fields=["condominio", "anio", "mes"], name="uq_periodo_mes"),
        ]

    def __str__(self):
        return f"{self.nombre_mes} {self.anio}"

    def get_absolute_url(self):
        return reverse("gastos:periodo_detalle", args=[self.pk])

    def clean(self):
        """
        Reglas del período que valen en el formulario y también en el /admin/ de Django:
          - partes iguales exige la referencia del reglamento (Ley 21.442);
          - el vencimiento no puede ser antes del 1 del mes siguiente al período.
        """
        super().clean()
        errores = {}
        if self.criterio_prorrateo == self.Criterio.PARTES_IGUALES and not self.referencia_reglamento.strip():
            errores["referencia_reglamento"] = (
                "Para repartir en partes iguales indica el artículo del reglamento de copropiedad que lo autoriza."
            )
        if self.fecha_vencimiento and self.anio and self.mes:
            desde = primer_dia_mes_siguiente(self.anio, self.mes)
            if self.fecha_vencimiento < desde:
                errores["fecha_vencimiento"] = (
                    f"El período vence en el mes siguiente: la fecha debe ser desde el {desde:%d-%m-%Y}."
                )
        if errores:
            raise ValidationError(errores)

    def save(self, *args, **kwargs):
        if not self.fecha_vencimiento:
            self.fecha_vencimiento = vencimiento_por_defecto(self.anio, self.mes)
        super().save(*args, **kwargs)

    @property
    def nombre_mes(self):
        """Nombre del mes con mayúscula inicial: "Octubre"."""
        return MESES[self.mes - 1].capitalize()

    @property
    def esta_abierto(self):
        return self.estado == self.Estado.ABIERTO

    def total_egresos(self):
        """Suma de todos los egresos del período (0 si no hay)."""
        return self.egresos.aggregate(total=models.Sum("monto"))["total"] or 0


class Egreso(models.Model):
    """Gasto del condominio dentro de un período (ej. sueldo del conserje, cuenta de la luz)."""

    class Categoria(models.TextChoices):
        REMUNERACIONES = "REMUNERACIONES", "Remuneraciones"
        CONSUMOS = "CONSUMOS", "Consumos básicos (luz, agua, gas)"
        MANTENCION = "MANTENCION", "Mantención y reparaciones"
        ASEO = "ASEO", "Aseo"
        SEGURIDAD = "SEGURIDAD", "Seguridad"
        ADMINISTRACION = "ADMINISTRACION", "Administración"
        OTROS = "OTROS", "Otros"

    periodo = models.ForeignKey(PeriodoGasto, on_delete=models.CASCADE, related_name="egresos")
    categoria = models.CharField("categoría", max_length=20, choices=Categoria.choices)
    descripcion = models.CharField("descripción", max_length=200)
    # Pesos chilenos: enteros, sin decimales, y al menos $1.
    monto = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(MONTO_MAXIMO)])
    fecha = models.DateField(default=date.today, help_text="Fecha de la boleta o factura.")
    # Número de la boleta o factura (Issue #154). Opcional: hay egresos sin documento (sueldos).
    # El aviso de cobro lo lee con este nombre exacto.
    numero_documento = models.CharField("N° de documento", max_length=30, blank=True, default="")
    # Proveedor al que se pagó (Issue #9). Es opcional: hay egresos sin proveedor
    # (sueldos, cuentas de luz y agua...). SET_NULL: si un proveedor se eliminara,
    # el egreso se conserva (solo pierde el vínculo), así no se altera el total del período.
    # El comprobante adjunto llega en la fase 2.
    proveedor = models.ForeignKey(
        "proveedores.Proveedor", on_delete=models.SET_NULL, null=True, blank=True, related_name="egresos"
    )
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="egresos_registrados"
    )
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["fecha", "pk"]

    def __str__(self):
        return f"{self.descripcion} (${self.monto})"


class DetalleGastoComun(models.Model):
    """
    Cobro de gastos comunes de UNA unidad en UN período (tabla "detalle_gasto_comun"
    del Informe 2). Se crea uno por unidad al emitir el período (Issue #2).

    CONTRATO DEL EQUIPO: Winderson construye sobre este modelo el estado de
    cuenta (#3) y los pagos (#4). Sus nombres están acordados en
    docs/equipo/PLAN_DE_TRABAJO.md; si hay que cambiarlos, se conversa antes.
    """

    class Estado(models.TextChoices):
        PENDIENTE = "PENDIENTE", "Pendiente"
        PAGADO = "PAGADO", "Pagado"
        MOROSO = "MOROSO", "Moroso"

    periodo = models.ForeignKey(PeriodoGasto, on_delete=models.CASCADE, related_name="detalles")
    # RESTRICT (sugerencia de Maximiliano en #34): no se puede borrar una unidad
    # que tiene cobros, para no perder sus deudas ni su historial. A diferencia de
    # PROTECT, sí permite borrar el condominio completo, porque en esa misma
    # operación los cobros se borran a través de su período (cargar_demo --reiniciar).
    unidad = models.ForeignKey("condominios.Unidad", on_delete=models.RESTRICT, related_name="cobros")
    # Parte de los egresos del período que le toca a la unidad (según su alícuota), en pesos.
    monto = models.PositiveIntegerField()
    # Aporte de la unidad al fondo común de reserva (porcentaje del período sobre su monto), en pesos.
    monto_fondo_reserva = models.PositiveIntegerField()
    # Suma de los ítems de cobro que alcanzan a la unidad (RQ-02, #117): cuotas extraordinarias,
    # multas... El detalle de cada ítem está en sus LineaCobro (related_name="lineas").
    # 0 por defecto: los cobros emitidos antes de #117 no cambian.
    monto_items = models.PositiveIntegerField("ítems de cobro", default=0)
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.PENDIENTE)

    class Meta:
        verbose_name = "detalle de gasto común"
        verbose_name_plural = "detalles de gastos comunes"
        ordering = ["periodo", "unidad"]
        constraints = [
            # Una unidad recibe un solo cobro por período.
            models.UniqueConstraint(fields=["periodo", "unidad"], name="uq_detalle_periodo_unidad"),
        ]

    def __str__(self):
        return f"{self.unidad} - {self.periodo}: ${self.total}"

    @property
    def total(self):
        """Lo que la unidad debe pagar en el período (gastos + fondo de reserva + ítems de cobro)."""
        return self.monto + self.monto_fondo_reserva + self.monto_items


class ItemCobro(models.Model):
    """
    Concepto propio que el administrador agrega al cobro de un período (RQ-02, #117):
    una cuota extraordinaria, una multa... Se edita mientras el período está ABIERTO;
    al emitir se convierte en una LineaCobro por cada unidad alcanzada.

    Dos modos de monto (ver openspec/changes/agregar-items-de-cobro/design.md):
      - POR_UNIDAD: cada unidad alcanzada paga `monto` (sirve para multas).
      - PRORRATEO:  `monto` es el total y se reparte por alícuota entre las unidades
                    alcanzadas, sin perder pesos (sirve para cuotas extraordinarias).
    """

    class Modo(models.TextChoices):
        POR_UNIDAD = "POR_UNIDAD", "Monto por unidad"
        PRORRATEO = "PRORRATEO", "Total a prorratear según la alícuota"

    class Alcance(models.TextChoices):
        TODAS = "TODAS", "Todas las unidades"
        ALGUNAS = "ALGUNAS", "Solo algunas unidades"

    periodo = models.ForeignKey(PeriodoGasto, on_delete=models.CASCADE, related_name="items_cobro")
    nombre = models.CharField(max_length=120)
    modo = models.CharField("modo de monto", max_length=12, choices=Modo.choices, default=Modo.POR_UNIDAD)
    monto = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(MONTO_MAXIMO)])
    alcance = models.CharField(max_length=10, choices=Alcance.choices, default=Alcance.TODAS)
    # Solo con alcance ALGUNAS. Con TODAS se usan las unidades que existan al emitir.
    unidades = models.ManyToManyField("condominios.Unidad", blank=True, related_name="items_cobro")
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="items_cobro_registrados"
    )
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "ítem de cobro"
        verbose_name_plural = "ítems de cobro"
        ordering = ["creado", "pk"]

    def __str__(self):
        return f"{self.nombre} (${self.monto})"


class LineaCobro(models.Model):
    """
    Lo que un ítem de cobro le cobró a UNA unidad al emitir (una línea del detalle del
    residente). Se guarda, en vez de calcularse al vuelo, para que un mes ya cobrado no
    cambie si después cambian las alícuotas o las unidades. La suma de las líneas de un
    cobro es su `monto_items`.
    """

    detalle = models.ForeignKey(DetalleGastoComun, on_delete=models.CASCADE, related_name="lineas")
    # RESTRICT: un ítem ya cobrado no se puede borrar suelto (dejaría monto_items sin sus líneas);
    # sí se borra junto con su período o condominio, porque sus líneas caen en la misma operación.
    item = models.ForeignKey(ItemCobro, on_delete=models.RESTRICT, related_name="lineas")
    # Copia del nombre del ítem: lo que vio el residente queda igual.
    nombre = models.CharField(max_length=120)
    monto = models.PositiveIntegerField()

    class Meta:
        verbose_name = "línea de cobro"
        verbose_name_plural = "líneas de cobro"
        ordering = ["item__creado", "item__pk"]
        constraints = [
            models.UniqueConstraint(fields=["detalle", "item"], name="uq_linea_detalle_item"),
        ]

    def __str__(self):
        return f"{self.nombre}: ${self.monto}"


class MovimientoFondo(models.Model):
    """Libro contable del fondo: se corrige agregando ajustes, nunca editando movimientos."""

    class Tipo(models.TextChoices):
        INICIAL = "INICIAL", "Saldo inicial"
        INGRESO = "INGRESO", "Ingreso"
        EGRESO = "EGRESO", "Egreso"
        AJUSTE = "AJUSTE", "Ajuste"

    condominio = models.ForeignKey("condominios.Condominio", on_delete=models.CASCADE, related_name="movimientos_fondo")
    tipo = models.CharField(max_length=7, choices=Tipo.choices)
    monto = models.BigIntegerField()
    fecha = models.DateField("fecha contable")
    descripcion = models.CharField("descripción y respaldo", max_length=200)
    acuerdo = models.CharField("acuerdo o referencia justificativa", max_length=200, blank=True)
    proveedor = models.ForeignKey(
        "proveedores.Proveedor", on_delete=models.SET_NULL, null=True, blank=True, related_name="movimientos_fondo",
    )
    periodo = models.OneToOneField(
        PeriodoGasto, on_delete=models.RESTRICT, null=True, blank=True, related_name="ingreso_fondo",
    )
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="movimientos_fondo",
    )
    creado = models.DateTimeField(auto_now_add=True)
    # MySQL no admite unicidad parcial; NULL permite múltiples movimientos no iniciales.
    marca_inicial = models.PositiveSmallIntegerField(null=True, blank=True, editable=False)

    class Meta:
        ordering = ["fecha", "pk"]
        verbose_name = "movimiento del fondo"
        verbose_name_plural = "movimientos del fondo"
        constraints = [
            models.UniqueConstraint(fields=["condominio", "marca_inicial"], name="uq_fondo_inicial"),
            models.CheckConstraint(condition=(
                models.Q(tipo="INICIAL", monto__gte=0, periodo__isnull=True, marca_inicial=1, marca_inicial__isnull=False)
                | models.Q(tipo="INGRESO", monto__gte=0, periodo__isnull=False, marca_inicial__isnull=True)
                | models.Q(tipo="EGRESO", monto__lt=0, periodo__isnull=True, marca_inicial__isnull=True)
                | (models.Q(tipo="AJUSTE", periodo__isnull=True, marca_inicial__isnull=True) & ~models.Q(monto=0))
            ), name="ck_fondo_tipo_monto_origen"),
        ]
        indexes = [models.Index(fields=["condominio", "fecha"], name="fondo_condo_fecha_idx")]

    def clean(self):
        super().clean()
        errores = {}
        if not (self.descripcion or "").strip():
            errores["descripcion"] = "Indica la descripción y el respaldo del movimiento."
        if self.tipo in (self.Tipo.EGRESO, self.Tipo.AJUSTE) and not (self.acuerdo or "").strip():
            errores["acuerdo"] = "Indica el acuerdo autorizante o la referencia justificativa."
        if self.proveedor_id and self.proveedor.condominio_id != self.condominio_id:
            errores["proveedor"] = "El proveedor debe pertenecer al condominio activo."
        if self.periodo_id and self.periodo.condominio_id != self.condominio_id:
            errores["periodo"] = "El período debe pertenecer al condominio activo."
        if errores:
            raise ValidationError(errores)

    def get_absolute_url(self):
        return reverse("gastos:fondo_detalle", args=[self.pk])

    def __str__(self):
        return f"{self.get_tipo_display()}: {self.descripcion}"
