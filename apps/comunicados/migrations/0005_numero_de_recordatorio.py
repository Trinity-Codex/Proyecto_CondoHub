# Repetir el recordatorio de lectura cada N días (#149): RecordatorioComunicado guarda su número.
# Los recordatorios ya enviados quedan como el número 1 (valor por defecto).

from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("comunicados", "0004_seguimiento_de_lectura"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    # Primero la restricción nueva y después se borra la vieja: MySQL no deja borrar un índice
    # único que la clave foránea `comunicado` está usando si no queda otro que la cubra.
    operations = [
        migrations.AddField(
            model_name="recordatoriocomunicado",
            name="numero",
            field=models.PositiveSmallIntegerField(default=1, verbose_name="número de recordatorio"),
        ),
        migrations.AddConstraint(
            model_name="recordatoriocomunicado",
            constraint=models.UniqueConstraint(
                fields=("comunicado", "usuario", "numero"), name="uq_recordatorio_comunicado_usuario_numero"
            ),
        ),
        migrations.RemoveConstraint(
            model_name="recordatoriocomunicado",
            name="uq_recordatorio_comunicado_usuario",
        ),
    ]
