from django.contrib import admin, messages
from django.utils import timezone
from django.utils.html import format_html
from import_export import resources, fields
from import_export.admin import ImportExportModelAdmin
from import_export.widgets import ForeignKeyWidget
from .models import Category, Component, Specification, Datasheet, DatasheetSection, UserProfile, ComponentFitOption, ComponentAccessoryLink
from .pdf_parser import parse_pdf_datasheet


# ── Inlines ────────────────────────────────────────────────────────────

class SpecificationInline(admin.TabularInline):
    model = Specification
    extra = 2
    fields = ('key', 'value', 'unit', 'order')


class DatasheetInline(admin.TabularInline):
    model = Datasheet
    extra = 0
    fields = ('version', 'file', 'is_current', 'uploaded_at', 'parsed_at', 'download_link')
    readonly_fields = ('uploaded_at', 'parsed_at', 'download_link')
    show_change_link = True

    def download_link(self, obj):
        if obj.pk and obj.file:
            return format_html('<a href="{}" target="_blank">Download PDF</a>', obj.file.url)
        return '—'
    download_link.short_description = 'PDF'


class DatasheetSectionInline(admin.TabularInline):
    model = DatasheetSection
    extra = 1
    fields = ('section', 'key', 'value', 'order')
    ordering = ('section', 'order')


class ComponentFitOptionInline(admin.TabularInline):
    model = ComponentFitOption
    extra = 1
    fields = ('thread_size', 'diameter_min_mm', 'diameter_max_mm', 'raw_text', 'order')
    ordering = ('order',)


class ComponentAccessoryLinkInline(admin.TabularInline):
    model = ComponentAccessoryLink
    fk_name = 'from_component'
    extra = 1
    fields = ('to_component', 'unresolved_label', 'match_type', 'recommendation', 'source_text')
    autocomplete_fields = ['to_component']


# ── Resources (CSV import/export) ─────────────────────────────────────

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
            'thread_size', 'diameter_min_mm', 'diameter_max_mm', 'outer_diameter_mm',
            'shielded', 'is_primary_fitting', 'manufacturer_part_number',
        )


# ── Category admin ─────────────────────────────────────────────────────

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


# ── Component admin ────────────────────────────────────────────────────

@admin.register(Component)
class ComponentAdmin(ImportExportModelAdmin):
    resource_class = ComponentResource
    list_display = (
        'part_number', 'name', 'category', 'interface', 'resolution',
        'connector_type', 'datasheet_count', 'is_active', 'updated_at',
    )
    list_filter = ('category', 'is_active', 'interface', 'connector_type', 'thread_size')
    search_fields = ('part_number', 'name', 'description', 'interface', 'node_address', 'manufacturer_part_number')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [SpecificationInline, ComponentFitOptionInline, ComponentAccessoryLinkInline, DatasheetInline]
    fieldsets = (
        ('Identity', {
            'fields': ('part_number', 'name', 'category', 'manufacturer', 'manufacturer_part_number', 'description', 'image', 'is_active'),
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
        ('Fit / Matching Data', {
            'fields': ('thread_size', 'diameter_min_mm', 'diameter_max_mm', 'outer_diameter_mm', 'shielded', 'is_primary_fitting'),
            'classes': ('collapse',),
        }),
        ('Signal Devices', {
            'fields': ('colors',),
            'classes': ('collapse',),
        }),
        ('References', {
            'fields': ('datasheet_url', 'info_url', 'created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )

    def datasheet_count(self, obj):
        count = obj.datasheets.count()
        if count:
            return format_html(
                '<span title="{} version(s)">'
                '<i class="fa fa-file-pdf-o"></i> {}</span>',
                count, count,
            )
        return '—'
    datasheet_count.short_description = 'Datasheets'


# ── Specification admin ────────────────────────────────────────────────

@admin.register(Specification)
class SpecificationAdmin(admin.ModelAdmin):
    list_display = ('component', 'key', 'value', 'unit')
    list_filter = ('component__category',)
    search_fields = ('component__part_number', 'key', 'value')
    autocomplete_fields = ['component']


# ── Datasheet admin ────────────────────────────────────────────────────

@admin.register(Datasheet)
class DatasheetAdmin(admin.ModelAdmin):
    list_display = (
        'component', 'version', 'is_current', 'parsed_status',
        'download_link', 'uploaded_at',
    )
    list_filter = ('is_current', 'component__category', 'component')
    search_fields = ('component__part_number', 'component__name', 'version', 'notes')
    readonly_fields = ('uploaded_at', 'parsed_at', 'download_link', 'parse_preview')
    autocomplete_fields = ['component']
    inlines = [DatasheetSectionInline]
    fieldsets = (
        ('Datasheet File', {
            'fields': ('component', 'file', 'version', 'is_current', 'notes'),
        }),
        ('Parsing Status', {
            'fields': ('uploaded_at', 'parsed_at', 'download_link', 'parse_preview'),
            'classes': ('collapse',),
        }),
    )
    actions = ['action_reparse', 'action_set_current']

    # ── Custom display columns ─────────────────────────────────────────

    def download_link(self, obj):
        if obj.pk and obj.file:
            return format_html(
                '<a class="button" href="{}" target="_blank">⬇ Download PDF</a>',
                obj.file.url,
            )
        return '—'
    download_link.short_description = 'PDF'

    def parsed_status(self, obj):
        if not obj.pk:
            return '—'
        count = obj.sections.count()
        if obj.parsed_at and count:
            return format_html(
                '<span style="color:green;">✓ {} rows</span>', count
            )
        if obj.file:
            return format_html('<span style="color:orange;">Not parsed</span>')
        return '—'
    parsed_status.short_description = 'Parsed Data'

    def parse_preview(self, obj):
        if not obj.pk:
            return 'Save the datasheet first to see parse results.'
        sections = obj.sections_by_type()
        if not sections:
            return 'No data extracted yet. Use "Re-parse PDF" action after saving.'
        rows = []
        for section_key, items in sections.items():
            label = dict(DatasheetSection.SECTION_CHOICES).get(section_key, section_key)
            rows.append(f'<strong>{label}</strong>')
            for item in items[:5]:
                rows.append(f'&nbsp;&nbsp;• {item.key}: {item.value}')
            if len(items) > 5:
                rows.append(f'&nbsp;&nbsp;… +{len(items)-5} more')
        return format_html('<br>'.join(rows))
    parse_preview.short_description = 'Extracted Data Preview'

    # ── Auto-parse on save ────────────────────────────────────────────

    def save_model(self, request, obj, form, change):
        new_file_uploaded = not change or 'file' in form.changed_data

        # Enforce single is_current per component
        if obj.is_current and obj.component_id:
            Datasheet.objects.filter(
                component_id=obj.component_id
            ).exclude(pk=obj.pk).update(is_current=False)

        # Auto-number version if blank
        if not obj.version and obj.component_id:
            existing = Datasheet.objects.filter(component_id=obj.component_id).count()
            obj.version = f'v{existing + 1}.0'

        super().save_model(request, obj, form, change)

        if new_file_uploaded and obj.file:
            self._run_parse(request, obj)

    def _run_parse(self, request, datasheet: Datasheet):
        """Parse the PDF and populate DatasheetSection records."""
        try:
            extracted = parse_pdf_datasheet(datasheet.file.path)
        except Exception as exc:
            messages.error(request, f'PDF parse error: {exc}')
            return

        datasheet.sections.all().delete()

        if not extracted:
            messages.warning(
                request,
                'PDF uploaded but no data could be extracted. '
                'The PDF may be image-based or use an unsupported format. '
                'You can add data manually via the sections below.'
            )
            return

        DatasheetSection.objects.bulk_create([
            DatasheetSection(
                datasheet=datasheet,
                section=row['section'],
                key=row['key'],
                value=row['value'],
                order=row['order'],
            )
            for row in extracted
        ])
        datasheet.parsed_at = timezone.now()
        datasheet.save(update_fields=['parsed_at'])

        messages.success(
            request,
            f'PDF parsed: {len(extracted)} data points extracted across '
            f'{len(set(r["section"] for r in extracted))} sections.'
        )

    # ── Admin actions ─────────────────────────────────────────────────

    @admin.action(description='Re-parse PDF (clears and re-extracts all sections)')
    def action_reparse(self, request, queryset):
        for ds in queryset:
            if ds.file:
                self._run_parse(request, ds)
            else:
                messages.warning(request, f'{ds}: no file attached.')

    @admin.action(description='Set selected as current version for their component')
    def action_set_current(self, request, queryset):
        for ds in queryset:
            Datasheet.objects.filter(component=ds.component).update(is_current=False)
            ds.is_current = True
            ds.save(update_fields=['is_current'])
        messages.success(request, f'{queryset.count()} datasheet(s) marked as current.')


# ── DatasheetSection admin ─────────────────────────────────────────────

@admin.register(DatasheetSection)
class DatasheetSectionAdmin(admin.ModelAdmin):
    list_display = ('datasheet', 'section', 'key', 'value', 'order')
    list_filter = ('section', 'datasheet__component__category')
    search_fields = ('datasheet__component__part_number', 'key', 'value')
    ordering = ('datasheet', 'section', 'order')


# ── ComponentFitOption admin ───────────────────────────────────────

@admin.register(ComponentFitOption)
class ComponentFitOptionAdmin(admin.ModelAdmin):
    list_display = ('component', 'thread_size', 'diameter_min_mm', 'diameter_max_mm', 'order')
    list_filter = ('thread_size', 'component__category')
    search_fields = ('component__part_number', 'thread_size', 'raw_text')
    autocomplete_fields = ['component']
    ordering = ('component', 'order')


# ── ComponentAccessoryLink admin ────────────────────────────────

@admin.register(ComponentAccessoryLink)
class ComponentAccessoryLinkAdmin(admin.ModelAdmin):
    list_display = ('from_component', 'to_component', 'unresolved_label', 'match_type', 'recommendation')
    list_filter = ('match_type', 'recommendation', 'from_component__category')
    search_fields = ('from_component__part_number', 'to_component__part_number', 'unresolved_label')
    autocomplete_fields = ['from_component', 'to_component']
    ordering = ('from_component', 'unresolved_label')


# ── UserProfile admin ──────────────────────────────────────────────────

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'email', 'is_approved', 'date_joined')
    list_filter = ('is_approved',)
    search_fields = ('user__username', 'user__email')
    list_editable = ('is_approved',)
    ordering = ('is_approved', 'user__username')

    def email(self, obj):
        return obj.user.email
    email.short_description = 'Email'

    def date_joined(self, obj):
        return obj.user.date_joined.strftime('%d %b %Y')
    date_joined.short_description = 'Joined'
