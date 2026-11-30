# Recordatorio de deuda al tercer día (#150): RecordatorioEnviado guarda el día del aviso.

from django.conf import settings
from django.db import migrations, models

# Primer día de aviso de deuda de la regla nueva (DIAS_AVISO_DEUDA = [3]). Va escrito aquí y no
# importado: una migración no debe cambiar si después cambia la constante.
DIA_AVISO_ANTERIOR = 3


def marcar_avisos_de_deuda_ya_enviados(apps, schema_editor):
    """
    Los avisos DESPUES enviados con la regla anterior (#57, del día 1 al 7) cuentan como el aviso
    del día 3: así nadie recibe de nuevo el aviso de deuda de un cobro del que ya fue avisado.
    """
    RecordatorioEnviado = apps.get_model("notificaciones", "RecordatorioEnviado")
    RecordatorioEnviado.objects.filter(tipo="DESPUES").update(dia=DIA_AVISO_ANTERIOR)


class Migration(migrations.Migration):

    dependencies = [
        ("gastos", "0009_numero_documento_egreso"),
        ("notificaciones", "0002_recordatorioenviado"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    # Primero la restricción nueva y después se borra la vieja: MySQL no deja borrar un índice
    # único que la clave foránea `cobro` está usando si no queda otro que la cubra.
    operations = [
        migrations.AddField(
            model_name="recordatorioenviado",
            name="dia",
            field=models.PositiveSmallIntegerField(default=0, verbose_name="día del aviso"),
        ),
        migrations.RunPython(marcar_avisos_de_deuda_ya_enviados, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name="recordatorioenviado",
            constraint=models.UniqueConstraint(
                fields=("cobro", "usuario", "tipo", "dia"), name="uq_recordatorio_cobro_usuario_tipo_dia"
            ),
        ),
        migrations.RemoveConstraint(
            model_name="recordatorioenviado",
            name="uq_recordatorio_cobro_usuario_tipo",
        ),
    ]
