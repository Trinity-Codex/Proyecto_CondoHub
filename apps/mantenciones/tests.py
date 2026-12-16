"""Pruebas de mantenciones (Issue #123): estados, fechas, permisos por rol, aislamiento y auditoría."""
import tempfile
from datetime import date, timedelta
from io import BytesIO
from pathlib import Path
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.auditoria.models import RegistroAuditoria
from apps.auditoria.servicios import Accion
from apps.condominios.models import Condominio, Membresia
from PIL import Image
from apps.core.pruebas import crear_escenario, crear_usuario
from apps.proveedores.models import Proveedor

from . import demo
from .models import MAX_FOTOS_POR_EJECUCION, EjecucionMantencion, FotoEjecucion, Mantencion, sumar_meses


def crear_mantencion(condominio, nombre="Recarga de extintores", dias=30, meses=12, **extra):
    """Una mantención cuya próxima fecha está `dias` días desde hoy (negativo = atrasada)."""
    return Mantencion.objects.create(
        condominio=condominio, nombre=nombre, frecuencia_meses=meses,
        proxima_fecha=timezone.localdate() + timedelta(days=dias), **extra,
    )


class SumarMesesTest(TestCase):
    """Suma de meses de calendario sin librerías externas."""

    def test_cambio_de_mes_y_de_anio(self):
        self.assertEqual(sumar_meses(date(2026, 11, 15), 1), date(2026, 12, 15))
        self.assertEqual(sumar_meses(date(2026, 12, 15), 1), date(2027, 1, 15))
        self.assertEqual(sumar_meses(date(2026, 3, 10), 6), date(2026, 9, 10))

    def test_fin_de_mes_se_ajusta_al_ultimo_dia(self):
        self.assertEqual(sumar_meses(date(2027, 1, 31), 1), date(2027, 2, 28))
        self.assertEqual(sumar_meses(date(2026, 8, 31), 1), date(2026, 9, 30))
        self.assertEqual(sumar_meses(date(2026, 12, 31), 2), date(2027, 2, 28))

    def test_anio_bisiesto(self):
        self.assertEqual(sumar_meses(date(2028, 1, 31), 1), date(2028, 2, 29))
        self.assertEqual(sumar_meses(date(2028, 2, 29), 12), date(2029, 2, 28))
        self.assertEqual(sumar_meses(date(2028, 2, 29), 48), date(2032, 2, 29))


class EstadoTest(TestCase):
    """El estado se calcula respecto de una fecha; no se guarda."""

    def setUp(self):
        self.e = crear_escenario()
        self.hoy = date(2026, 11, 16)

    def mantencion(self, proxima, **extra):
        return Mantencion(condominio=self.e.condominio, nombre="X", frecuencia_meses=6, proxima_fecha=proxima, **extra)

    def test_vencida_por_vencer_y_al_dia(self):
        self.assertEqual(self.mantencion(self.hoy - timedelta(days=1)).estado_en(self.hoy), Mantencion.Estado.VENCIDA)
        self.assertEqual(self.mantencion(self.hoy).estado_en(self.hoy), Mantencion.Estado.POR_VENCER)
        self.assertEqual(self.mantencion(self.hoy + timedelta(days=15)).estado_en(self.hoy), Mantencion.Estado.POR_VENCER)
        self.assertEqual(self.mantencion(self.hoy + timedelta(days=16)).estado_en(self.hoy), Mantencion.Estado.AL_DIA)

    def test_la_anticipacion_por_defecto_es_15_dias(self):
        self.assertEqual(self.mantencion(self.hoy).dias_anticipacion, 15)

    def test_la_anticipacion_es_configurable_por_mantencion(self):
        proxima = self.hoy + timedelta(days=30)
        self.assertEqual(self.mantencion(proxima).estado_en(self.hoy), Mantencion.Estado.AL_DIA)
        self.assertEqual(self.mantencion(proxima, dias_anticipacion=30).estado_en(self.hoy), Mantencion.Estado.POR_VENCER)
        self.assertEqual(self.mantencion(proxima, dias_anticipacion=0).estado_en(self.hoy), Mantencion.Estado.AL_DIA)

    def test_el_estado_no_es_un_campo_guardado(self):
        self.assertNotIn("estado", [campo.name for campo in Mantencion._meta.get_fields()])

    def test_el_estado_de_hoy_usa_la_fecha_local(self):
        self.assertEqual(crear_mantencion(self.e.condominio, dias=-1).estado, Mantencion.Estado.VENCIDA)
        self.assertEqual(crear_mantencion(self.e.condominio, dias=5).estado, Mantencion.Estado.POR_VENCER)


class EjecucionTest(TestCase):
    def setUp(self):
        self.e = crear_escenario()
        self.client.force_login(self.e.administrador)

    def test_registrar_ejecucion_recalcula_la_proxima_fecha(self):
        m = Mantencion.objects.create(
            condominio=self.e.condominio, nombre="Ascensores", frecuencia_meses=1, proxima_fecha=date(2028, 1, 10),
        )
        hoy = timezone.localdate()
        # La próxima fecha parte de cuándo se HIZO, no de la que tocaba.
        respuesta = self.client.post(reverse("mantenciones:ejecucion", args=[m.pk]), {"fecha": hoy.isoformat(), "observacion": "Todo bien"})
        self.assertRedirects(respuesta, reverse("mantenciones:lista"))
        m.refresh_from_db()
        self.assertEqual(m.proxima_fecha, sumar_meses(hoy, 1))
        ejecucion = EjecucionMantencion.objects.get()
        self.assertEqual((ejecucion.mantencion, ejecucion.fecha, ejecucion.observacion, ejecucion.usuario),
                         (m, hoy, "Todo bien", self.e.administrador))

    def test_fin_de_mes_al_registrar(self):
        m = crear_mantencion(self.e.condominio, meses=1, dias=-3)
        m.registrar_ejecucion(self.e.administrador, date(2027, 1, 31))
        m.refresh_from_db()
        self.assertEqual(m.proxima_fecha, date(2027, 2, 28))

    def test_no_se_acepta_una_fecha_futura(self):
        m = crear_mantencion(self.e.condominio)
        manana = timezone.localdate() + timedelta(days=1)
        respuesta = self.client.post(reverse("mantenciones:ejecucion", args=[m.pk]), {"fecha": manana.isoformat()})
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(EjecucionMantencion.objects.exists())
        self.assertFalse(RegistroAuditoria.objects.exists())

    def test_la_ejecucion_queda_en_auditoria(self):
        m = crear_mantencion(self.e.condominio, meses=6, dias=-3)
        anterior = m.proxima_fecha
        m.registrar_ejecucion(self.e.administrador, date(2027, 1, 31))
        registro = RegistroAuditoria.objects.get()
        self.assertEqual(registro.accion, "crear")
        self.assertEqual(registro.objeto_tipo, "ejecucionmantencion")
        self.assertEqual(registro.usuario_id, self.e.administrador.pk)
        self.assertEqual(registro.condominio_id, self.e.condominio.pk)
        self.assertEqual(registro.antes, {"proxima_fecha": anterior.isoformat()})
        self.assertEqual(registro.despues, {"fecha_ejecucion": "2027-01-31", "proxima_fecha": "2027-07-31", "con_certificado": False})

    def test_si_la_auditoria_falla_no_queda_la_ejecucion(self):
        m = crear_mantencion(self.e.condominio)
        anterior = m.proxima_fecha
        m.condominio = None  # fuerza un error dentro de la transacción, después de crear la ejecución
        with self.assertRaises(Exception):
            m.registrar_ejecucion(self.e.administrador, timezone.localdate())
        self.assertFalse(EjecucionMantencion.objects.exists())
        self.assertEqual(Mantencion.objects.get(pk=m.pk).proxima_fecha, anterior)


class CrearYEditarTest(TestCase):
    def setUp(self):
        self.e = crear_escenario()
        self.client.force_login(self.e.administrador)
        self.proveedor = Proveedor.objects.create(
            condominio=self.e.condominio, rut="76.123.456-0", razon_social="Ascensores Sur SpA", rubro="Ascensores",
        )

    def datos(self, **extra):
        base = {"nombre": "Revisión de red húmeda", "frecuencia_meses": 6, "proxima_fecha": "2026-12-01",
                "proveedor": self.proveedor.pk, "dias_anticipacion": 20}
        return {**base, **extra}

    def test_crear_pone_el_condominio_y_audita(self):
        respuesta = self.client.post(reverse("mantenciones:nueva"), self.datos())
        self.assertRedirects(respuesta, reverse("mantenciones:lista"))
        m = Mantencion.objects.get()
        self.assertEqual((m.condominio, m.nombre, m.frecuencia_meses, m.dias_anticipacion, m.proveedor),
                         (self.e.condominio, "Revisión de red húmeda", 6, 20, self.proveedor))
        registro = RegistroAuditoria.objects.get()
        self.assertEqual((registro.accion, registro.objeto_tipo, registro.objeto_id), ("crear", "mantencion", str(m.pk)))
        self.assertEqual(registro.usuario_id, self.e.administrador.pk)
        self.assertEqual(registro.despues["nombre"], "Revisión de red húmeda")

    def test_la_anticipacion_por_defecto_aparece_en_el_formulario(self):
        respuesta = self.client.get(reverse("mantenciones:nueva"))
        self.assertEqual(respuesta.context["form"]["dias_anticipacion"].value(), 15)

    def test_la_frecuencia_debe_ser_positiva(self):
        for malo in (0, -1):
            respuesta = self.client.post(reverse("mantenciones:nueva"), self.datos(frecuencia_meses=malo))
            self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(Mantencion.objects.exists())

    def test_el_proveedor_es_opcional(self):
        self.client.post(reverse("mantenciones:nueva"), self.datos(proveedor=""))
        self.assertIsNone(Mantencion.objects.get().proveedor)

    def test_no_se_acepta_el_proveedor_de_otro_condominio(self):
        ajeno = Proveedor.objects.create(
            condominio=self.e.ajeno, rut="77.234.567-4", razon_social="Aseo Ajeno", rubro="Aseo",
        )
        respuesta = self.client.post(reverse("mantenciones:nueva"), self.datos(proveedor=ajeno.pk))
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(Mantencion.objects.exists())

    def test_editar_guarda_y_audita_solo_lo_que_cambia(self):
        m = crear_mantencion(self.e.condominio, dias=10, meses=12)
        respuesta = self.client.post(
            reverse("mantenciones:editar", args=[m.pk]),
            self.datos(nombre="Recarga de extintores", frecuencia_meses=6, proxima_fecha=m.proxima_fecha.isoformat(),
                       proveedor="", dias_anticipacion=15, proxima_fecha_cargada=m.proxima_fecha.isoformat()),
        )
        self.assertRedirects(respuesta, reverse("mantenciones:lista"))
        m.refresh_from_db()
        self.assertEqual(m.frecuencia_meses, 6)
        registro = RegistroAuditoria.objects.get()
        self.assertEqual(registro.accion, "modificar")
        self.assertEqual(registro.antes, {"frecuencia_meses": 12})
        self.assertEqual(registro.despues, {"frecuencia_meses": 6})

    def test_guardar_sin_cambios_no_deja_registro(self):
        m = crear_mantencion(self.e.condominio, dias=10)
        self.client.post(
            reverse("mantenciones:editar", args=[m.pk]),
            self.datos(nombre=m.nombre, frecuencia_meses=m.frecuencia_meses, proxima_fecha=m.proxima_fecha.isoformat(),
                       proveedor="", dias_anticipacion=m.dias_anticipacion,
                       proxima_fecha_cargada=m.proxima_fecha.isoformat()),
        )
        self.assertFalse(RegistroAuditoria.objects.exists())

    def test_formulario_de_edicion_viejo_no_pisa_la_fecha_de_una_ejecucion(self):
        """Pestaña vieja: se abre la edición, se registra una ejecución en otra y luego se envía la primera."""
        m = crear_mantencion(self.e.condominio, dias=-10, meses=6)  # vencida
        url = reverse("mantenciones:editar", args=[m.pk])
        abierto = self.client.get(url).context["form"]  # lo que ve la pestaña vieja
        enviado = {**self.datos(proxima_fecha=m.proxima_fecha.isoformat(), proveedor=""),
                   "proxima_fecha_cargada": abierto["proxima_fecha_cargada"].value().isoformat()}
        self.client.post(reverse("mantenciones:ejecucion", args=[m.pk]), {"fecha": timezone.localdate().isoformat()})
        m.refresh_from_db()
        recalculada = m.proxima_fecha
        self.assertGreater(recalculada, timezone.localdate())
        auditoria_antes = RegistroAuditoria.objects.count()

        respuesta = self.client.post(url, enviado)

        # Redirige (PRG): recargar un POST reenviaría la fecha vieja. El GET muestra la fecha recalculada.
        self.assertRedirects(respuesta, url, fetch_redirect_response=False)  # si no, consumiría el aviso
        seguida = self.client.get(url)
        self.assertContains(seguida, "Revisa los datos actuales")
        self.assertEqual(seguida.context["form"]["proxima_fecha_cargada"].value(), recalculada)
        m.refresh_from_db()
        self.assertEqual(m.proxima_fecha, recalculada)
        self.assertEqual(m.estado, Mantencion.Estado.AL_DIA)
        self.assertEqual(RegistroAuditoria.objects.count(), auditoria_antes)

    def test_editar_sin_la_fecha_cargada_se_rechaza(self):
        m = crear_mantencion(self.e.condominio, dias=10)
        respuesta = self.client.post(
            reverse("mantenciones:editar", args=[m.pk]),
            self.datos(proxima_fecha=m.proxima_fecha.isoformat(), nombre="Otro nombre"),
        )
        self.assertEqual(respuesta.status_code, 200)
        m.refresh_from_db()
        self.assertNotEqual(m.nombre, "Otro nombre")

    def test_editar_la_fecha_a_mano_con_el_formulario_al_dia_funciona(self):
        m = crear_mantencion(self.e.condominio, dias=10)
        respuesta = self.client.post(
            reverse("mantenciones:editar", args=[m.pk]),
            self.datos(proxima_fecha="2030-01-15", proveedor="", proxima_fecha_cargada=m.proxima_fecha.isoformat()),
        )
        self.assertRedirects(respuesta, reverse("mantenciones:lista"))
        m.refresh_from_db()
        self.assertEqual(m.proxima_fecha, date(2030, 1, 15))


class AdminSoloLecturaTest(TestCase):
    """El admin de Django no debe escribir mantenciones: se saltaría la validación y la auditoría de las vistas."""

    def setUp(self):
        self.e = crear_escenario()
        self.superusuario = get_user_model().objects.create_superuser("root@example.com", "changeme")
        self.client.force_login(self.superusuario)
        self.m = crear_mantencion(self.e.condominio)

    def test_ni_agregar_ni_editar_ni_borrar(self):
        ejecucion = EjecucionMantencion.objects.create(mantencion=self.m, fecha=timezone.localdate())
        for modelo, objeto in (("mantencion", self.m), ("ejecucionmantencion", ejecucion)):
            lista = reverse(f"admin:mantenciones_{modelo}_changelist")
            self.assertEqual(self.client.get(lista).status_code, 200, modelo)  # se puede mirar
            self.assertEqual(self.client.get(reverse(f"admin:mantenciones_{modelo}_add")).status_code, 403, modelo)
            self.assertEqual(self.client.post(reverse(f"admin:mantenciones_{modelo}_add"), {}).status_code, 403, modelo)
            cambiar = reverse(f"admin:mantenciones_{modelo}_change", args=[objeto.pk])
            self.assertEqual(self.client.post(cambiar, {}).status_code, 403, modelo)  # solo ver: sin guardar
            borrar = reverse(f"admin:mantenciones_{modelo}_delete", args=[objeto.pk])
            self.assertEqual(self.client.post(borrar, {"post": "yes"}).status_code, 403, modelo)
        self.assertEqual(EjecucionMantencion.objects.count(), 1)
        self.assertTrue(Mantencion.objects.filter(pk=self.m.pk).exists())

    def test_el_superusuario_no_puede_registrar_una_ejecucion_futura(self):
        manana = timezone.localdate() + timedelta(days=1)
        self.client.post(reverse("admin:mantenciones_ejecucionmantencion_add"),
                         {"mantencion": self.m.pk, "fecha": manana.isoformat()})
        self.assertFalse(EjecucionMantencion.objects.exists())


class ListaTest(TestCase):
    def setUp(self):
        self.e = crear_escenario()
        self.client.force_login(self.e.administrador)

    def test_orden_por_urgencia_vencidas_primero(self):
        crear_mantencion(self.e.condominio, "Al día", dias=60)
        crear_mantencion(self.e.condominio, "Por vencer", dias=5)
        crear_mantencion(self.e.condominio, "Vencida reciente", dias=-2)
        crear_mantencion(self.e.condominio, "Vencida antigua", dias=-20)
        respuesta = self.client.get(reverse("mantenciones:lista"))
        self.assertEqual([m.nombre for m in respuesta.context["mantenciones"]],
                         ["Vencida antigua", "Vencida reciente", "Por vencer", "Al día"])

    def test_insignias_y_chips_por_estado(self):
        crear_mantencion(self.e.condominio, "Al día", dias=60)
        crear_mantencion(self.e.condominio, "Por vencer", dias=5)
        crear_mantencion(self.e.condominio, "Vencida", dias=-2)
        respuesta = self.client.get(reverse("mantenciones:lista"))
        for clase, texto in (("al-dia", "Al día"), ("con-deuda", "Por vencer"), ("moroso", "Vencida")):
            self.assertContains(respuesta, f'<span class="insignia insignia-{clase}">{texto}</span>', html=True)
        cantidades = {chip["valor"]: chip["cantidad"] for chip in respuesta.context["chips"]}
        self.assertEqual(cantidades, {"": 3, "VENCIDA": 1, "POR_VENCER": 1, "AL_DIA": 1})

    def test_filtrar_por_estado_y_valor_desconocido(self):
        crear_mantencion(self.e.condominio, "Por vencer", dias=5)
        crear_mantencion(self.e.condominio, "Vencida", dias=-2)
        respuesta = self.client.get(reverse("mantenciones:lista"), {"estado": "VENCIDA"})
        self.assertEqual([m.nombre for m in respuesta.context["mantenciones"]], ["Vencida"])
        # Los chips siguen contando todo, para poder cambiar de filtro.
        self.assertEqual(respuesta.context["chips"][0]["cantidad"], 2)
        respuesta = self.client.get(reverse("mantenciones:lista"), {"estado": "NADA"})
        self.assertEqual(len(respuesta.context["mantenciones"]), 2)

    def test_lista_vacia(self):
        self.assertContains(self.client.get(reverse("mantenciones:lista")), "Aún no hay mantenciones registradas.")


class PermisosTest(TestCase):
    def setUp(self):
        self.e = crear_escenario()
        self.m = crear_mantencion(self.e.condominio)
        self.rutas_de_escritura = [
            ("mantenciones:nueva", []), ("mantenciones:editar", [self.m.pk]), ("mantenciones:ejecucion", [self.m.pk]),
        ]

    def test_administrador_comite_y_conserje_ven_la_lista(self):
        for usuario, esperado in [(self.e.administrador, 200), (self.e.comite, 200), (self.e.conserje, 200),
                                  (self.e.residente, 403)]:
            self.client.force_login(usuario)
            self.assertEqual(self.client.get(reverse("mantenciones:lista")).status_code, esperado, usuario)

    def test_solo_el_administrador_ve_los_botones_de_escritura(self):
        self.client.force_login(self.e.administrador)
        self.assertContains(self.client.get(reverse("mantenciones:lista")), reverse("mantenciones:nueva"))
        for usuario in (self.e.comite, self.e.conserje):
            self.client.force_login(usuario)
            respuesta = self.client.get(reverse("mantenciones:lista"))
            self.assertNotContains(respuesta, reverse("mantenciones:nueva"))
            self.assertNotContains(respuesta, reverse("mantenciones:editar", args=[self.m.pk]))

    def test_comite_conserje_y_residente_no_pueden_escribir(self):
        for usuario in (self.e.comite, self.e.conserje, self.e.residente):
            self.client.force_login(usuario)
            for nombre, args in self.rutas_de_escritura:
                url = reverse(nombre, args=args)
                self.assertEqual(self.client.get(url).status_code, 403, (usuario, nombre))
                self.assertEqual(self.client.post(url, {"nombre": "X"}).status_code, 403, (usuario, nombre))
        self.assertEqual(Mantencion.objects.count(), 1)
        self.assertFalse(EjecucionMantencion.objects.exists())
        self.assertFalse(RegistroAuditoria.objects.exists())

    def test_sin_sesion_va_al_login(self):
        respuesta = self.client.get(reverse("mantenciones:lista"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn("iniciar-sesion", respuesta["Location"])


class AislamientoTest(TestCase):
    """Un administrador solo ve y toca lo de su condominio."""

    def setUp(self):
        self.e = crear_escenario()
        self.propia = crear_mantencion(self.e.condominio, "Propia")
        self.ajena = crear_mantencion(self.e.ajeno, "De otro condominio")
        self.client.force_login(self.e.administrador)

    def test_la_lista_no_muestra_las_de_otro_condominio(self):
        respuesta = self.client.get(reverse("mantenciones:lista"))
        self.assertContains(respuesta, "Propia")
        self.assertNotContains(respuesta, "De otro condominio")
        self.assertEqual(respuesta.context["chips"][0]["cantidad"], 1)

    def test_editar_y_registrar_ejecucion_de_otro_condominio_da_404(self):
        for nombre in ("mantenciones:editar", "mantenciones:ejecucion"):
            url = reverse(nombre, args=[self.ajena.pk])
            self.assertEqual(self.client.get(url).status_code, 404, nombre)
            self.assertEqual(self.client.post(url, {"nombre": "X", "fecha": "2026-01-01"}).status_code, 404, nombre)
        self.assertFalse(EjecucionMantencion.objects.exists())
        self.assertFalse(RegistroAuditoria.objects.exists())

    def test_el_condominio_no_se_puede_elegir_desde_el_formulario(self):
        self.client.post(reverse("mantenciones:nueva"), {
            "nombre": "Nueva", "frecuencia_meses": 3, "proxima_fecha": "2026-12-01", "dias_anticipacion": 15,
            "condominio": self.e.ajeno.pk,
        })
        self.assertEqual(Mantencion.objects.get(nombre="Nueva").condominio, self.e.condominio)


class DemoTest(TestCase):
    def test_deja_una_vencida_una_por_vencer_y_una_al_dia(self):
        e = crear_escenario()
        referencia = date(2026, 11, 16)
        ascensores = Proveedor.objects.create(
            condominio=e.condominio, rut="76.123.456-0", razon_social="Ascensores Sur SpA", rubro="Ascensores",
        )
        demo.cargar({"vista_verde": e.condominio, "proveedores": {"ascensores": ascensores},
                     "fecha_referencia_demo": referencia})
        estados = {m.nombre: (m.frecuencia_meses, m.estado_en(referencia)) for m in Mantencion.objects.all()}
        self.assertEqual(estados, {
            "Recarga de extintores": (12, Mantencion.Estado.POR_VENCER),
            "Revisión de red húmeda": (6, Mantencion.Estado.VENCIDA),
            "Mantención de ascensores": (1, Mantencion.Estado.AL_DIA),
        })
        self.assertEqual(Mantencion.objects.get(nombre="Mantención de ascensores").proveedor, ascensores)
        self.assertEqual(Condominio.objects.filter(mantenciones__isnull=False).distinct().count(), 1)


def imagen(nombre="foto.jpg", formato="JPEG"):
    """Imagen real mínima, lista para subir (el formato lo decide Pillow, no el nombre)."""
    contenido = BytesIO()
    Image.new("RGB", (20, 20), "red").save(contenido, format=formato)
    return SimpleUploadedFile(nombre, contenido.getvalue())


class FotosEjecucionTest(TestCase):
    """Fotos de antes y después de una ejecución (Issue #153): subida, límites, permisos, aislamiento y auditoría."""

    def setUp(self):
        self.e = crear_escenario()
        # Los archivos de prueba van a una carpeta temporal que se borra sola.
        self.media = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(override_settings(MEDIA_ROOT=self.media, FOTOS_INCIDENTES_HABILITADAS=True))
        self.mantencion = crear_mantencion(self.e.condominio)
        self.ejecucion = self.mantencion.registrar_ejecucion(self.e.administrador, timezone.localdate())

    def subir(self, usuario, *archivos, etapa=FotoEjecucion.Etapa.DESPUES, ejecucion=None):
        self.client.force_login(usuario)
        ejecucion = ejecucion or self.ejecucion
        return self.client.post(
            reverse("mantenciones:foto_subir", args=[ejecucion.pk]), {"etapa": etapa, "fotos": list(archivos)}, follow=True,
        )

    def registrar(self, **datos):
        self.client.force_login(self.e.administrador)
        return self.client.post(
            reverse("mantenciones:ejecucion", args=[self.mantencion.pk]), {"fecha": timezone.localdate().isoformat(), **datos},
        )

    def mensajes(self, respuesta):
        return [str(m) for m in respuesta.context["messages"]]

    def archivos_en_disco(self):
        return [p for p in Path(self.media).rglob("*") if p.is_file()]

    def auditoria(self, accion):
        return RegistroAuditoria.objects.filter(objeto_tipo="fotoejecucion", accion=accion)

    def foto(self, etapa=FotoEjecucion.Etapa.ANTES):
        return FotoEjecucion.subir(self.ejecucion, [(etapa, imagen())], self.e.administrador)[0]

    def test_registrar_con_foto_antes_y_despues(self):
        self.registrar(fotos_antes=imagen("a.jpg"), fotos_despues=imagen("d.png", "PNG"))
        nueva = EjecucionMantencion.objects.exclude(pk=self.ejecucion.pk).get()
        self.assertEqual(
            sorted(nueva.fotos.values_list("etapa", "subido_por")),
            [("ANTES", self.e.administrador.pk), ("DESPUES", self.e.administrador.pk)],
        )
        self.assertEqual(self.auditoria(Accion.CREAR).count(), 2)

    def test_registrar_sin_fotos_no_las_exige(self):
        self.registrar()
        self.assertEqual(EjecucionMantencion.objects.count(), 2)
        self.assertFalse(FotoEjecucion.objects.exists())

    def test_administrador_sube_foto_a_una_ejecucion_existente(self):
        self.subir(self.e.administrador, imagen())
        foto = FotoEjecucion.objects.get()
        self.assertEqual((foto.ejecucion, foto.etapa, foto.subido_por), (self.ejecucion, "DESPUES", self.e.administrador))
        self.assertEqual(self.auditoria(Accion.CREAR).count(), 1)

    def test_archivo_de_texto_renombrado_se_rechaza(self):
        falso = SimpleUploadedFile("falso.jpg", b"esto no es una imagen")
        respuesta = self.subir(self.e.administrador, falso)
        self.assertIn("«falso.jpg»", " ".join(self.mensajes(respuesta)))
        self.assertFalse(FotoEjecucion.objects.exists())
        self.assertEqual(self.archivos_en_disco(), [])

    def test_extension_distinta_de_jpg_y_png_se_rechaza(self):
        self.subir(self.e.administrador, SimpleUploadedFile("foto.gif", imagen().read()))
        self.assertFalse(FotoEjecucion.objects.exists())

    def test_mas_de_5_mb_se_rechaza(self):
        grande = SimpleUploadedFile("grande.jpg", b"0" * (5 * 1024 * 1024 + 1))
        respuesta = self.subir(self.e.administrador, grande)
        self.assertIn("5 MB", " ".join(self.mensajes(respuesta)))
        self.assertFalse(FotoEjecucion.objects.exists())

    def test_la_extension_de_la_ruta_va_en_lista_blanca(self):
        from .models import ruta_foto

        instancia = FotoEjecucion(ejecucion=self.ejecucion)
        self.assertTrue(ruta_foto(instancia, "x.png").endswith(".png"))
        self.assertTrue(ruta_foto(instancia, "x.svg").endswith(".bin"))

    def test_la_foto_numero_11_se_rechaza(self):
        for _ in range(MAX_FOTOS_POR_EJECUCION):
            self.foto()
        respuesta = self.subir(self.e.administrador, imagen())
        self.assertIn("hasta 10 fotos", " ".join(self.mensajes(respuesta)))
        self.assertEqual(self.ejecucion.fotos.count(), MAX_FOTOS_POR_EJECUCION)

    def test_el_cupo_suma_antes_y_despues_al_registrar(self):
        antes = [imagen(f"a{i}.jpg") for i in range(6)]
        despues = [imagen(f"d{i}.jpg") for i in range(5)]
        respuesta = self.registrar(fotos_antes=antes, fotos_despues=despues)
        self.assertEqual(respuesta.status_code, 200)  # vuelve al formulario con el error
        self.assertEqual(EjecucionMantencion.objects.count(), 1)

    def test_solo_el_administrador_sube(self):
        for usuario in (self.e.comite, self.e.conserje, self.e.residente):
            self.client.force_login(usuario)
            url = reverse("mantenciones:foto_subir", args=[self.ejecucion.pk])
            self.assertEqual(self.client.post(url, {"etapa": "ANTES", "fotos": [imagen()]}).status_code, 403, usuario)
        self.assertFalse(FotoEjecucion.objects.exists())

    def test_la_subida_solo_acepta_post(self):
        self.client.force_login(self.e.administrador)
        self.assertEqual(self.client.get(reverse("mantenciones:foto_subir", args=[self.ejecucion.pk])).status_code, 405)

    def test_ejecucion_de_otro_condominio_da_404(self):
        ajeno = Condominio.objects.get(nombre="Ajeno")
        otra = crear_mantencion(ajeno).registrar_ejecucion(self.e.administrador, timezone.localdate())
        self.client.force_login(self.e.administrador)
        respuesta = self.client.post(reverse("mantenciones:foto_subir", args=[otra.pk]), {"etapa": "ANTES", "fotos": [imagen()]})
        self.assertEqual(respuesta.status_code, 404)
        self.assertFalse(FotoEjecucion.objects.exists())

    def test_archivo_por_url_directa_segun_rol_y_condominio(self):
        foto = self.foto()
        url = reverse("mantenciones:foto", args=[foto.pk])
        for usuario, esperado in [(self.e.administrador, 200), (self.e.comite, 200), (self.e.conserje, 200),
                                  (self.e.residente, 403)]:
            self.client.force_login(usuario)
            self.assertEqual(self.client.get(url).status_code, esperado, usuario)
        # Un administrador de OTRO condominio pasa el rol, pero el filtro por condominio le da 404.
        ajeno = crear_usuario("admin-ajeno@prueba.cl")
        Membresia.objects.create(
            usuario=ajeno, condominio=Condominio.objects.get(nombre="Ajeno"), rol=Membresia.Rol.ADMINISTRADOR,
        )
        self.client.force_login(ajeno)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_el_archivo_se_sirve_con_cabeceras_seguras(self):
        foto = self.foto()
        self.client.force_login(self.e.administrador)
        respuesta = self.client.get(reverse("mantenciones:foto", args=[foto.pk]))
        self.assertEqual(respuesta["Content-Type"], "image/jpeg")
        self.assertEqual(respuesta["X-Content-Type-Options"], "nosniff")
        self.assertIn("private", respuesta["Cache-Control"])
        self.assertNotIn("/media/", foto.imagen.name)
        b"".join(respuesta.streaming_content)  # leerla la cierra: en Windows, abierta, impide borrar la carpeta temporal

    def test_eliminar_borra_fila_archivo_y_audita_la_baja(self):
        foto = self.foto()
        with self.captureOnCommitCallbacks(execute=True):
            foto.eliminar(self.e.administrador)
        self.assertFalse(FotoEjecucion.objects.exists())
        self.assertEqual(self.archivos_en_disco(), [])
        self.assertEqual(self.auditoria(Accion.ELIMINAR).count(), 1)

    @override_settings(FOTOS_INCIDENTES_HABILITADAS=False)
    def test_con_la_subida_apagada_no_se_escribe_nada(self):
        respuesta = self.subir(self.e.administrador, imagen())
        self.assertIn("aún no está habilitada", " ".join(self.mensajes(respuesta)))
        self.assertFalse(FotoEjecucion.objects.exists())
        self.assertEqual(self.archivos_en_disco(), [])

    @override_settings(FOTOS_INCIDENTES_HABILITADAS=False)
    def test_registrar_sin_fotos_funciona_con_la_subida_apagada(self):
        self.registrar()
        self.assertEqual(EjecucionMantencion.objects.count(), 2)

    def test_si_falla_la_auditoria_no_quedan_archivos_ni_filas(self):
        fotos = [("ANTES", imagen("a.jpg")), ("DESPUES", imagen("b.jpg"))]
        with mock.patch("apps.mantenciones.models.registrar", side_effect=[None, RuntimeError("falla controlada")]):
            with self.assertRaises(RuntimeError):
                FotoEjecucion.subir(self.ejecucion, fotos, self.e.administrador)
        self.assertFalse(FotoEjecucion.objects.exists())
        self.assertEqual(self.archivos_en_disco(), [])  # ni la foto que sí alcanzó a guardarse

    # --- Historial y borrado (Issue #153, parte 2) ---

    def ajeno_admin(self):
        ajeno = crear_usuario("admin-ajeno2@prueba.cl")
        Membresia.objects.create(
            usuario=ajeno, condominio=Condominio.objects.get(nombre="Ajeno"), rol=Membresia.Rol.ADMINISTRADOR,
        )
        return ajeno

    def test_historial_muestra_las_fotos_en_dos_columnas_a_quienes_ven_mantenciones(self):
        antes = self.foto(FotoEjecucion.Etapa.ANTES)
        despues = self.foto(FotoEjecucion.Etapa.DESPUES)
        url = reverse("mantenciones:historial", args=[self.mantencion.pk])
        for usuario in (self.e.administrador, self.e.comite, self.e.conserje):
            self.client.force_login(usuario)
            respuesta = self.client.get(url)
            self.assertContains(respuesta, reverse("mantenciones:foto", args=[antes.pk]))
            self.assertContains(respuesta, reverse("mantenciones:foto", args=[despues.pk]))
            self.assertContains(respuesta, "Antes")
            self.assertContains(respuesta, "Después")

    def test_historial_solo_da_formulario_y_borrado_al_administrador(self):
        foto = self.foto()
        url = reverse("mantenciones:historial", args=[self.mantencion.pk])
        borrar = reverse("mantenciones:foto_borrar", args=[foto.pk])
        self.client.force_login(self.e.administrador)
        self.assertContains(self.client.get(url), borrar)
        self.client.force_login(self.e.comite)
        self.assertNotContains(self.client.get(url), borrar)

    def test_historial_residente_403_y_otro_condominio_404(self):
        url = reverse("mantenciones:historial", args=[self.mantencion.pk])
        self.client.force_login(self.e.residente)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_login(self.ajeno_admin())
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_historial_sin_ejecuciones_lo_dice(self):
        vacia = crear_mantencion(self.e.condominio, "Sin hacer")
        self.client.force_login(self.e.administrador)
        respuesta = self.client.get(reverse("mantenciones:historial", args=[vacia.pk]))
        self.assertContains(respuesta, "Aún no se ha registrado ninguna ejecución")

    def test_la_lista_enlaza_al_historial(self):
        self.client.force_login(self.e.conserje)
        respuesta = self.client.get(reverse("mantenciones:lista"))
        self.assertContains(respuesta, reverse("mantenciones:historial", args=[self.mantencion.pk]))

    def test_borrar_foto_el_administrador_la_quita_con_su_archivo_y_audita(self):
        foto = self.foto()
        self.client.force_login(self.e.administrador)
        with self.captureOnCommitCallbacks(execute=True):
            respuesta = self.client.post(reverse("mantenciones:foto_borrar", args=[foto.pk]), follow=True)
        self.assertRedirects(respuesta, reverse("mantenciones:historial", args=[self.mantencion.pk]))
        self.assertFalse(FotoEjecucion.objects.exists())
        self.assertEqual(self.archivos_en_disco(), [])
        self.assertEqual(self.auditoria(Accion.ELIMINAR).count(), 1)

    def test_borrar_foto_sin_permiso_o_de_otro_condominio(self):
        foto = self.foto()
        url = reverse("mantenciones:foto_borrar", args=[foto.pk])
        for usuario, esperado in [(self.e.comite, 403), (self.e.conserje, 403), (self.e.residente, 403),
                                  (self.ajeno_admin(), 404)]:
            self.client.force_login(usuario)
            self.assertEqual(self.client.post(url).status_code, esperado, usuario)
        self.client.force_login(self.e.administrador)
        self.assertEqual(self.client.get(url).status_code, 405)  # solo POST
        self.assertTrue(FotoEjecucion.objects.filter(pk=foto.pk).exists())

    def test_la_demo_de_solo_lectura_permite_subir_pero_no_borrar(self):
        from apps.core.middleware_demo import es_escritura_bloqueada
        self.assertFalse(es_escritura_bloqueada("POST", "mantenciones:foto_subir"))
        self.assertTrue(es_escritura_bloqueada("POST", "mantenciones:foto_borrar"))

    @override_settings(FOTOS_INCIDENTES_HABILITADAS=True)
    def test_la_demo_deja_una_ejecucion_con_foto_de_antes_y_de_despues(self):
        referencia = date(2026, 11, 16)
        demo.cargar({"vista_verde": self.e.condominio, "usuarios": {"administrador": self.e.administrador},
                     "fecha_referencia_demo": referencia})
        ejecucion = EjecucionMantencion.objects.get(mantencion__nombre="Mantención de ascensores")
        self.assertEqual(sorted(ejecucion.fotos.values_list("etapa", flat=True)), ["ANTES", "DESPUES"])
        # No movió ninguna próxima fecha: siguen los tres estados de la demo.
        self.assertEqual(Mantencion.objects.get(nombre="Revisión de red húmeda").estado_en(referencia), Mantencion.Estado.VENCIDA)
