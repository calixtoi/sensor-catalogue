from django import template
from catalogue.models import Category

register = template.Library()


@register.inclusion_tag('catalogue/partials/sidebar.html', takes_context=True)
def sidebar_categories(context):
    root_categories = Category.objects.filter(parent__isnull=True).prefetch_related(
        'children',
        'children__children',
    ).order_by('order', 'name')
    request = context.get('request')
    current_slug = request.resolver_match.kwargs.get('slug', '') if request else ''
    return {
        'root_categories': root_categories,
        'request': request,
        'current_slug': current_slug,
    }
