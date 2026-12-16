"""Pruebas de reservas: disponibilidad (RF05) y reservas sin superposición (RF06)."""
from datetime import date, time, timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase, TransactionTestCase, skipUnlessDBFeature
from django.urls import reverse

from apps.core.pruebas import competir, crear_escenario

from .models import EspacioComun, Reserva

MANANA = date.today() + timedelta(days=1)


class ReglasReservaTest(TestCase):
    """Reglas de negocio del modelo (Reserva.clean)."""

    def setUp(self):
        self.e = crear_escenario()
        self.reservar(time(10), time(12))  # reserva existente: 10:00 a 12:00

    def reservar(self, inicio, fin, fecha=MANANA, unidad=None):
        reserva = Reserva(
            espacio=self.e.quincho, unidad=unidad or self.e.a101, solicitante=self.e.residente,
            fecha=fecha, hora_inicio=inicio, hora_fin=fin,
        )
        reserva.confirmar()
        return reserva

    def test_rechaza_horarios_que_se_topan(self):
        # Todas se superponen con 10:00-12:00 (RF06).
        for inicio, fin in [(time(10), time(12)), (time(11), time(13)), (time(9), time(11)), (time(9), time(13)), (time(10, 30), time(11))]:
            with self.assertRaises(ValidationError, msg=f"{inicio}-{fin}"):
                self.reservar(inicio, fin, unidad=self.e.a102)

    def test_permite_horarios_contiguos(self):
        self.reservar(time(12), time(14))  # empieza justo cuando termina la otra
        self.reservar(time(9), time(10))
        self.assertEqual(Reserva.objects.count(), 3)

    def test_otro_dia_no_se_topa(self):
        self.reservar(time(10), time(12), fecha=MANANA + timedelta(days=1))
        self.assertEqual(Reserva.objects.count(), 2)

    def test_cancelada_libera_el_horario(self):
        Reserva.objects.get().cancelar()
        self.reservar(time(10), time(12))
        self.assertEqual(Reserva.objects.count(), 2)
        self.assertEqual(Reserva.objects.filter(estado=Reserva.Estado.CONFIRMADA).count(), 1)

    def test_fuera_del_horario_del_espacio(self):
        with self.assertRaises(ValidationError):
            self.reservar(time(21), time(23))  # el quincho cierra a las 22:00

    def test_fecha_pasada(self):
        with self.assertRaises(ValidationError):
            self.reservar(time(15), time(16), fecha=date.today() - timedelta(days=1))

    def test_termino_antes_del_inicio(self):
        with self.assertRaises(ValidationError):
            self.reservar(time(16), time(15))


class VistasReservaTest(TestCase):
    def setUp(self):
        self.e = crear_escenario()

    def datos(self, **cambios):
        return {
            "espacio": self.e.quincho.pk, "unidad": self.e.a101.pk, "fecha": MANANA.isoformat(),
            "hora_inicio": "15:00", "hora_fin": "17:00", **cambios,
        }

    def test_residente_reserva(self):
        self.client.force_login(self.e.residente)
        respuesta = self.client.post(reverse("reservas:nueva"), self.datos())
        self.assertRedirects(respuesta, reverse("reservas:mis_reservas"))
        self.assertEqual(Reserva.objects.get().solicitante, self.e.residente)

    def test_formulario_muestra_el_tope(self):
        self.client.force_login(self.e.residente)
        self.client.post(reverse("reservas:nueva"), self.datos())
        self.client.force_login(self.e.residente_b)
        respuesta = self.client.post(reverse("reservas:nueva"), self.datos(unidad=self.e.b101.pk, hora_inicio="16:00"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "ya está reservado")
        self.assertEqual(Reserva.objects.count(), 1)

    def test_no_puede_reservar_con_unidad_ajena(self):
        self.client.force_login(self.e.residente)
        respuesta = self.client.post(reverse("reservas:nueva"), self.datos(unidad=self.e.b101.pk))
        self.assertIn("unidad", respuesta.context["form"].errors)

    def test_administrador_sin_unidad_no_reserva(self):
        self.client.force_login(self.e.administrador)
        self.assertEqual(self.client.get(reverse("reservas:nueva")).status_code, 403)

    def test_disponibilidad_del_dia(self):
        Reserva(espacio=self.e.quincho, unidad=self.e.a101, solicitante=self.e.residente,
                fecha=MANANA, hora_inicio=time(10), hora_fin=time(12)).confirmar()
        self.client.force_login(self.e.residente_b)
        respuesta = self.client.get(reverse("reservas:espacio_detalle", args=[self.e.quincho.pk]), {"fecha": MANANA.isoformat()})
        self.assertEqual(len(respuesta.context["reservas_del_dia"]), 1)

    def test_cancelar_propia_y_no_ajena(self):
        reserva = Reserva(espacio=self.e.quincho, unidad=self.e.a101, solicitante=self.e.residente,
                          fecha=MANANA, hora_inicio=time(10), hora_fin=time(12))
        reserva.confirmar()
        url = reverse("reservas:cancelar", args=[reserva.pk])
        self.client.force_login(self.e.residente_b)
        self.client.post(url)
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado, Reserva.Estado.CONFIRMADA)  # otro residente no puede
        self.client.force_login(self.e.residente)
        self.client.post(url)
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado, Reserva.Estado.CANCELADA)

    def test_cancelar_no_redirige_a_otro_sitio(self):
        reserva = Reserva(espacio=self.e.quincho, unidad=self.e.a101, solicitante=self.e.residente,
                          fecha=MANANA, hora_inicio=time(10), hora_fin=time(12))
        reserva.confirmar()
        self.client.force_login(self.e.residente)
        respuesta = self.client.post(reverse("reservas:cancelar", args=[reserva.pk]), {"volver": "https://sitio-malicioso.com/"})
        self.assertRedirects(respuesta, reverse("reservas:mis_reservas"))


class TarifaEspacioTest(TestCase):
    """Issue #76: la tarifa acepta puntos de miles; 0 sigue siendo gratis."""

    def setUp(self):
        self.e = crear_escenario()
        self.client.force_login(self.e.administrador)

    def datos(self, tarifa, nombre="Sala de eventos"):
        return {
            "nombre": nombre, "descripcion": "", "capacidad": 30, "tarifa": tarifa,
            "hora_apertura": "09:00", "hora_cierre": "22:00", "activo": "on",
        }

    def crear(self, tarifa, nombre="Sala de eventos"):
        return self.client.post(reverse("reservas:espacio_nuevo"), self.datos(tarifa, nombre))

    def test_tarifa_con_puntos_y_cero(self):
        for texto, esperado in [("0", 0), ("5.000", 5000), ("$ 12.500", 12500)]:
            self.crear(texto, nombre=f"Sala {texto}")
            self.assertEqual(EspacioComun.objects.get(nombre=f"Sala {texto}").tarifa, esperado)

    def test_tarifa_invalida_se_rechaza(self):
        for texto in ["-1", "1,5", "0.500"]:
            self.assertIn("tarifa", self.crear(texto).context["form"].errors, texto)

    def test_formulario_con_data_monto_y_acceso_por_rol(self):
        self.assertContains(self.client.get(reverse("reservas:espacio_nuevo")), "data-monto")
        self.client.force_login(self.e.residente)
        self.assertEqual(self.client.get(reverse("reservas:espacio_nuevo")).status_code, 403)


class TextoAmpliadoTest(TestCase):
    """Con el texto al 200 % (WCAG 1.4.4, hallazgo de la prueba #59) los botones saltan de línea y no se salen."""

    def test_los_grupos_de_botones_saltan_de_linea(self):
        e = crear_escenario()
        self.client.force_login(e.residente)
        for url in (reverse("reservas:espacios"), reverse("reservas:nueva")):
            with self.subTest(url=url):
                self.assertContains(self.client.get(url), "d-flex flex-wrap gap-2")


@skipUnlessDBFeature("has_select_for_update")
class ReservaConcurrenciaTest(TransactionTestCase):
    """Dos personas confirman el mismo horario a la vez, con dos conexiones reales a MySQL (RF06)."""

    def test_dos_reservas_simultaneas_dejan_solo_una(self):
        e = crear_escenario()

        def reservar():
            Reserva(
                espacio=e.quincho, unidad=e.a101, solicitante=e.residente,
                fecha=MANANA, hora_inicio=time(12), hora_fin=time(14),
            ).confirmar()

        self.assertEqual(competir(reservar), ["creado", "rechazado"])
        self.assertEqual(Reserva.objects.count(), 1)
