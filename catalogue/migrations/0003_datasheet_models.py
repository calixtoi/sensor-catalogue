from django.db import migrations, models
import catalogue.models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('catalogue', '0002_component_sensor_fields'),
    ]

    operations = [
        migrations.CreateModel(
            name='Datasheet',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('version', models.CharField(
                    blank=True, max_length=50,
                    help_text='e.g. v1.2, Rev.A, 2024-01 — leave blank to auto-number',
                )),
                ('file', models.FileField(upload_to=catalogue.models._datasheet_upload_path)),
                ('notes', models.TextField(blank=True, help_text='Change summary / release notes')),
                ('is_current', models.BooleanField(
                    default=True,
                    help_text='Mark as the active version shown on the component page',
                )),
                ('parsed_at', models.DateTimeField(blank=True, null=True)),
                ('uploaded_at', models.DateTimeField(auto_now_add=True)),
                ('component', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='datasheets',
                    to='catalogue.component',
                )),
            ],
            options={'ordering': ['-uploaded_at']},
        ),
        migrations.CreateModel(
            name='DatasheetSection',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('section', models.CharField(
                    choices=[
                        ('pin_assignment', 'Pin Assignment (Steckerbelegung)'),
                        ('electrical', 'Electrical Data'),
                        ('performance', 'Performance / Measurement'),
                        ('dimensions', 'Dimensions'),
                        ('environmental', 'Environmental'),
                        ('general', 'General'),
                        ('other', 'Other'),
                    ],
                    default='general', max_length=30,
                )),
                ('key', models.CharField(max_length=300)),
                ('value', models.CharField(max_length=1000)),
                ('order', models.PositiveIntegerField(default=0)),
                ('datasheet', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='sections',
                    to='catalogue.datasheet',
                )),
            ],
            options={'ordering': ['section', 'order', 'key']},
        ),
    ]
