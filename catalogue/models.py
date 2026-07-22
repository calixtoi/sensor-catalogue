from django.contrib.auth.models import User
from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class Category(models.Model):
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='children',
    )
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=100, blank=True, help_text='Bootstrap icon class e.g. bi-activity')
    order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['order', 'name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        if self.parent:
            return f'{self.parent.name} → {self.name}'
        return self.name

    def get_absolute_url(self):
        return reverse('catalogue:category', kwargs={'slug': self.slug})

    @property
    def is_root(self):
        return self.parent is None

    def descendant_component_count(self):
        count = self.components.filter(is_active=True).count()
        for child in self.children.all():
            count += child.descendant_component_count()
        return count

    @property
    def full_path(self):
        if self.parent:
            return f'{self.parent.name} / {self.name}'
        return self.name


class Component(models.Model):
    part_number = models.CharField(max_length=50, unique=True, db_index=True)
    name = models.CharField(max_length=200)
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name='components',
    )
    description = models.TextField(blank=True)
    manufacturer = models.CharField(max_length=200, blank=True)
    image = models.ImageField(upload_to='components/', null=True, blank=True)

    # Electrical
    voltage = models.CharField(max_length=100, blank=True)
    current = models.CharField(max_length=100, blank=True)
    power = models.CharField(max_length=100, blank=True)
    protection_class = models.CharField(max_length=50, blank=True)

    # Mechanical / Housing
    housing_material = models.CharField(max_length=200, blank=True)
    housing_dimensions = models.CharField(max_length=200, blank=True)
    weight = models.CharField(max_length=50, blank=True)
    protection_degree = models.CharField(max_length=50, blank=True, help_text='e.g. IP67')
    temperature_range = models.CharField(max_length=100, blank=True)

    # Connectivity
    connector_type = models.CharField(max_length=100, blank=True)
    pin_configuration = models.TextField(blank=True)
    cable_length = models.CharField(max_length=100, blank=True)

    # Signal Devices specific
    colors = models.CharField(max_length=200, blank=True)

    # Sensor interface / measurement
    interface = models.CharField(max_length=100, blank=True, help_text='e.g. CO-Safety, 4...20mA, SSI')
    resolution = models.CharField(max_length=100, blank=True, help_text='e.g. 1mm, 14 Bit/360°')
    max_range = models.CharField(max_length=100, blank=True, help_text='e.g. 3500mm')
    node_address = models.CharField(max_length=50, blank=True, help_text='CANopen node address e.g. 0x21')

    # Fit / Matching data (cables, glands, etc.)
    thread_size = models.CharField(max_length=20, blank=True, help_text='e.g. M20, M25, PG29')
    diameter_min_mm = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, help_text='Clamping or accepted range min')
    diameter_max_mm = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, help_text='Clamping or accepted range max')
    outer_diameter_mm = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, help_text="Cable's outer diameter")
    shielded = models.CharField(max_length=10, blank=True, help_text="'Yes', 'No', or blank")
    is_primary_fitting = models.BooleanField(default=True, help_text='Gland=True, blind plug/cap/adaptor=False')
    manufacturer_part_number = models.CharField(max_length=100, blank=True, db_index=True, help_text='Vendor/manufacturer part number')

    # Meta
    datasheet_url = models.URLField(blank=True)
    info_url = models.URLField(blank=True, help_text='Manufacturer product page or documentation URL')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['part_number']

    def __str__(self):
        return f'{self.part_number} – {self.name}'

    def get_absolute_url(self):
        return reverse('catalogue:component_detail', kwargs={'part_number': self.part_number})

    @property
    def category_root(self):
        current = self.category
        while current.parent:
            current = current.parent
        return current

    @property
    def subcategory(self):
        """Second-level ancestor (direct child of root)."""
        current = self.category
        while current.parent and current.parent.parent:
            current = current.parent
        return current if current.parent else None

    @property
    def category_ancestors(self):
        """Full ancestor chain from root down to (not including) the direct category."""
        crumbs, current = [], self.category.parent
        while current:
            crumbs.insert(0, current)
            current = current.parent
        return crumbs


def _datasheet_upload_path(instance, filename):
    part = instance.component.part_number if instance.component_id else 'unknown'
    return f'datasheets/{part}/{filename}'


class Datasheet(models.Model):
    component = models.ForeignKey(
        'Component',
        on_delete=models.CASCADE,
        related_name='datasheets',
    )
    version = models.CharField(
        max_length=50, blank=True,
        help_text='e.g. v1.2, Rev.A, 2024-01 — leave blank to auto-number',
    )
    file = models.FileField(upload_to=_datasheet_upload_path)
    notes = models.TextField(blank=True, help_text='Change summary / release notes')
    is_current = models.BooleanField(
        default=True,
        help_text='Mark as the active version shown on the component page',
    )
    parsed_at = models.DateTimeField(null=True, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        version_str = self.version or f'#{self.pk}'
        return f'{self.component.part_number} – Datasheet {version_str}'

    @property
    def filename(self):
        import os
        return os.path.basename(self.file.name) if self.file else ''

    def sections_by_type(self):
        """Returns an ordered dict: section_key → [DatasheetSection, ...]"""
        result = {}
        for s in self.sections.order_by('section', 'order'):
            result.setdefault(s.section, []).append(s)
        return result


class DatasheetSection(models.Model):
    SECTION_CHOICES = [
        ('pin_assignment', 'Pin Assignment (Steckerbelegung)'),
        ('electrical', 'Electrical Data'),
        ('performance', 'Performance / Measurement'),
        ('dimensions', 'Dimensions'),
        ('environmental', 'Environmental'),
        ('general', 'General'),
        ('other', 'Other'),
    ]

    datasheet = models.ForeignKey(
        Datasheet,
        on_delete=models.CASCADE,
        related_name='sections',
    )
    section = models.CharField(max_length=30, choices=SECTION_CHOICES, default='general')
    key = models.CharField(max_length=300)
    value = models.CharField(max_length=1000)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['section', 'order', 'key']

    def __str__(self):
        return f'[{self.get_section_display()}] {self.key}: {self.value}'


class Specification(models.Model):
    component = models.ForeignKey(
        Component,
        on_delete=models.CASCADE,
        related_name='specifications',
    )
    key = models.CharField(max_length=200)
    value = models.CharField(max_length=500)
    unit = models.CharField(max_length=50, blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'key']

    def __str__(self):
        unit_str = f' {self.unit}' if self.unit else ''
        return f'{self.key}: {self.value}{unit_str}'

    @property
    def display_value(self):
        if self.unit:
            return f'{self.value} {self.unit}'
        return self.value


class ComponentFitOption(models.Model):
    component = models.ForeignKey(
        Component,
        on_delete=models.CASCADE,
        related_name='fit_options',
    )
    thread_size = models.CharField(max_length=20)
    diameter_min_mm = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    diameter_max_mm = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    raw_text = models.CharField(max_length=200, blank=True, help_text='Original source text, e.g. "M25 (9.0–17.0 mm)"')
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f'{self.component.part_number} – {self.thread_size} ({self.diameter_min_mm}–{self.diameter_max_mm}mm)'


class ComponentAccessoryLink(models.Model):
    from_component = models.ForeignKey(
        Component,
        on_delete=models.CASCADE,
        related_name='accessory_links_from',
        help_text='Cable or component recommending an accessory',
    )
    to_component = models.ForeignKey(
        Component,
        on_delete=models.CASCADE,
        related_name='accessory_links_to',
        null=True,
        blank=True,
        help_text='Accessory component (resolved via manufacturer PN)',
    )
    unresolved_label = models.CharField(
        max_length=200,
        blank=True,
        help_text='Human-readable accessory label if not resolved to a component',
    )
    match_type = models.CharField(
        max_length=50,
        blank=True,
        help_text="e.g. 'Existing map', 'Connector/pole' (v2+), 'Shield/EMC' (v2+)",
    )
    recommendation = models.CharField(
        max_length=50,
        blank=True,
        help_text="e.g. 'Mapped match', 'Possible — verify'",
    )
    source_text = models.CharField(
        max_length=500,
        blank=True,
        help_text='Original fragment from source Excel',
    )

    class Meta:
        ordering = ['from_component', 'unresolved_label', 'to_component']

    def __str__(self):
        if self.to_component:
            return f'{self.from_component.part_number} → {self.to_component.part_number}'
        return f'{self.from_component.part_number} → {self.unresolved_label}'


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    is_approved = models.BooleanField(
        default=False,
        help_text='Admin must approve before user can edit components.',
    )

    def __str__(self):
        status = 'approved' if self.is_approved else 'pending'
        return f'{self.user.username} ({status})'
