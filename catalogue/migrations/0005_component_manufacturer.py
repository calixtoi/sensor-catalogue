from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('catalogue', '0004_userprofile'),
    ]

    operations = [
        migrations.AddField(
            model_name='component',
            name='manufacturer',
            field=models.CharField(blank=True, max_length=200),
        ),
    ]
