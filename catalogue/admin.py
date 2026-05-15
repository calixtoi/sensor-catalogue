from django.contrib import admin
from import_export import resources, fields
from import_export.admin import ImportExportModelAdmin
from import_export.widgets import ForeignKeyWidget
from .models import Category, Component, Specification


class SpecificationInline(admin.TabularInline):
    model = Specification
    extra = 2
    fields = ('key', 'value', 'unit', 'order')


class ComponentResource(resources.ModelResource):
    category = fields.Field(
        column_name='category',
        attribute='category',
        widget=ForeignKeyWidget(Category, 'name'),
    )

    class Meta:
        model = Component
        import_id_fields = ('part_number',)
        fields = (
            'part_number', 'name', 'category', 'description',
            'interface', 'resolution', 'max_range', 'node_address',
            'voltage', 'connector_type', 'cable_length',
            'housing_material', 'housing_dimensions',
            'colors', 'protection_degree', 'temperature_range',
        )


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'parent', 'slug', 'order', 'component_count')
    list_filter = ('parent',)
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}
    ordering = ('parent__name', 'order', 'name')

    def component_count(self, obj):
        return obj.components.count()
    component_count.short_description = 'Components'


@admin.register(Component)
class ComponentAdmin(ImportExportModelAdmin):
    resource_class = ComponentResource
    list_display = ('part_number', 'name', 'category', 'interface', 'resolution', 'connector_type', 'is_active', 'updated_at')
    list_filter = ('category', 'is_active', 'interface', 'connector_type')
    search_fields = ('part_number', 'name', 'description', 'interface', 'node_address')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [SpecificationInline]
    fieldsets = (
        ('Identity', {
            'fields': ('part_number', 'name', 'category', 'description', 'image', 'is_active'),
        }),
        ('Sensor / Interface', {
            'fields': ('interface', 'resolution', 'max_range', 'node_address'),
        }),
        ('Electrical', {
            'fields': ('voltage', 'current', 'power', 'protection_class'),
        }),
        ('Housing & Mechanical', {
            'fields': ('housing_material', 'housing_dimensions', 'weight', 'protection_degree', 'temperature_range'),
        }),
        ('Connectivity', {
            'fields': ('connector_type', 'pin_configuration', 'cable_length'),
        }),
        ('Signal Devices', {
            'fields': ('colors',),
            'classes': ('collapse',),
        }),
        ('References', {
            'fields': ('datasheet_url', 'created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )


@admin.register(Specification)
class SpecificationAdmin(admin.ModelAdmin):
    list_display = ('component', 'key', 'value', 'unit')
    list_filter = ('component__category',)
    search_fields = ('component__part_number', 'key', 'value')
    autocomplete_fields = ['component']
