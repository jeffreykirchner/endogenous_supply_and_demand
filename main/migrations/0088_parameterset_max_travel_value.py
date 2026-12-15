from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('main', '0087_parameterset_starting_cash'),
    ]

    operations = [
        migrations.AddField(
            model_name='parameterset',
            name='max_travel_value',
            field=models.IntegerField(default=0, verbose_name='Max Travel Value'),
        ),
    ]
