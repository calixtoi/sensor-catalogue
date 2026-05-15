from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('catalogue', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='component',
            name='interface',
            field=models.CharField(blank=True, max_length=100, help_text='e.g. CO-Safety, 4...20mA, SSI'),
        ),
        migrations.AddField(
            model_name='component',
            name='resolution',
            field=models.CharField(blank=True, max_length=100, help_text='e.g. 1mm, 14 Bit/360°'),
        ),
        migrations.AddField(
            model_name='component',
            name='max_range',
            field=models.CharField(blank=True, max_length=100, help_text='e.g. 3500mm'),
        ),
        migrations.AddField(
            model_name='component',
            name='node_address',
            field=models.CharField(blank=True, max_length=50, help_text='CANopen node address e.g. 0x21'),
        ),
    ]
