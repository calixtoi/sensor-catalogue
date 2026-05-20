from django import template
from django.contrib.staticfiles.finders import find as static_find
from django.templatetags.static import static
from catalogue.models import Category

register = template.Library()


@register.filter
def manufacturer_logo_url(name):
    """Return the static URL for a manufacturer logo, or '' if no file exists."""
    for ext in ('png', 'jpg', 'jpeg', 'svg', 'gif'):
        path = f'img/manufacturers/{name}.{ext}'
        if static_find(path):
            return static(path)
    return ''

_SECTION_META = {
    'pin_assignment': ('Pin Assignment (Steckerbelegung)', 'bi-plug-fill',   'danger'),
    'electrical':     ('Electrical Data',                  'bi-lightning-charge-fill', 'warning'),
    'performance':    ('Performance / Measurement',        'bi-speedometer2',          'primary'),
    'dimensions':     ('Dimensions',                       'bi-rulers',                'secondary'),
    'environmental':  ('Environmental',                    'bi-thermometer-half',      'success'),
    'general':        ('General',                          'bi-info-circle',           'dark'),
    'other':          ('Other',                            'bi-list-ul',               'dark'),
}


@register.filter
def section_label(key):
    return _SECTION_META.get(key, (key.replace('_', ' ').title(), '', ''))[0]


@register.filter
def section_icon(key):
    return _SECTION_META.get(key, ('', 'bi-list-ul', ''))[1]


@register.filter
def section_color(key):
    return _SECTION_META.get(key, ('', '', 'dark'))[2]


@register.inclusion_tag('catalogue/partials/sidebar.html', takes_context=True)
def sidebar_categories(context):
    root_categories = Category.objects.filter(parent__isnull=True).prefetch_related(
        'children',
        'children__children',
        'children__children__children',
    ).order_by('order', 'name')

    request = context.get('request')
    current_slug = request.resolver_match.kwargs.get('slug', '') if request else ''

    active_slugs = set()
    start_cat = None
    if current_slug:
        try:
            start_cat = Category.objects.select_related(
                'parent', 'parent__parent', 'parent__parent__parent'
            ).get(slug=current_slug)
        except Category.DoesNotExist:
            pass
    else:
        component = context.get('component')
        if component:
            try:
                start_cat = Category.objects.select_related(
                    'parent', 'parent__parent', 'parent__parent__parent'
                ).get(pk=component.category_id)
            except Category.DoesNotExist:
                pass

    if start_cat:
        cat = start_cat
        while cat:
            active_slugs.add(cat.slug)
            cat = cat.parent

    return {
        'root_categories': root_categories,
        'current_slug': current_slug,
        'active_slugs': active_slugs,
    }
