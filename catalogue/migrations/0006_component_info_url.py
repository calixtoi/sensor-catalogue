from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('catalogue', '0005_component_manufacturer'),
    ]

    operations = [
        migrations.AddField(
            model_name='component',
            name='info_url',
            field=models.URLField(blank=True, help_text='Manufacturer product page or documentation URL'),
        ),
    ]
