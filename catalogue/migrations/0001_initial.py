# Generated migration – run: py manage.py migrate
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name='Category',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=200)),
                ('slug', models.SlugField(blank=True, max_length=200, unique=True)),
                ('description', models.TextField(blank=True)),
                ('icon', models.CharField(blank=True, help_text='Bootstrap icon class e.g. bi-activity', max_length=100)),
                ('order', models.PositiveIntegerField(default=0)),
                ('parent', models.ForeignKey(
                    blank=True, null=True,
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='children', to='catalogue.category',
                )),
            ],
            options={'verbose_name_plural': 'Categories', 'ordering': ['order', 'name']},
        ),
        migrations.CreateModel(
            name='Component',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('part_number', models.CharField(db_index=True, max_length=50, unique=True)),
                ('name', models.CharField(max_length=200)),
                ('description', models.TextField(blank=True)),
                ('image', models.ImageField(blank=True, null=True, upload_to='components/')),
                ('voltage', models.CharField(blank=True, max_length=100)),
                ('current', models.CharField(blank=True, max_length=100)),
                ('power', models.CharField(blank=True, max_length=100)),
                ('protection_class', models.CharField(blank=True, max_length=50)),
                ('housing_material', models.CharField(blank=True, max_length=200)),
                ('housing_dimensions', models.CharField(blank=True, max_length=200)),
                ('weight', models.CharField(blank=True, max_length=50)),
                ('protection_degree', models.CharField(blank=True, help_text='e.g. IP67', max_length=50)),
                ('temperature_range', models.CharField(blank=True, max_length=100)),
                ('connector_type', models.CharField(blank=True, max_length=100)),
                ('pin_configuration', models.TextField(blank=True)),
                ('cable_length', models.CharField(blank=True, max_length=100)),
                ('colors', models.CharField(blank=True, max_length=200)),
                ('datasheet_url', models.URLField(blank=True)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('category', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='components', to='catalogue.category',
                )),
            ],
            options={'ordering': ['part_number']},
        ),
        migrations.CreateModel(
            name='Specification',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('key', models.CharField(max_length=200)),
                ('value', models.CharField(max_length=500)),
                ('unit', models.CharField(blank=True, max_length=50)),
                ('order', models.PositiveIntegerField(default=0)),
                ('component', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='specifications', to='catalogue.component',
                )),
            ],
            options={'ordering': ['order', 'key']},
        ),
    ]
