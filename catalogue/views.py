from django.shortcuts import render, get_object_or_404
from django.db.models import Q
from .models import Category, Component


def home(request):
    root_categories = Category.objects.filter(parent__isnull=True).prefetch_related('children')
    recent = Component.objects.filter(is_active=True).select_related('category').order_by('-created_at')[:6]
    total_components = Component.objects.filter(is_active=True).count()
    return render(request, 'catalogue/home.html', {
        'root_categories': root_categories,
        'recent_components': recent,
        'total_components': total_components,
    })


def search(request):
    query = request.GET.get('q', '').strip()
    results = Component.objects.none()

    if query:
        results = Component.objects.filter(is_active=True).filter(
            Q(part_number__icontains=query) |
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(category__name__icontains=query) |
            Q(category__parent__name__icontains=query) |
            Q(specifications__value__icontains=query) |
            Q(interface__icontains=query) |
            Q(resolution__icontains=query) |
            Q(node_address__icontains=query) |
            Q(max_range__icontains=query) |
            Q(voltage__icontains=query) |
            Q(connector_type__icontains=query)
        ).select_related('category', 'category__parent', 'category__parent__parent').distinct()

    return render(request, 'catalogue/search_results.html', {
        'results': results,
        'query': query,
        'count': results.count(),
    })


def category_list(request, slug):
    category = get_object_or_404(Category, slug=slug)
    subcategories = category.children.prefetch_related('components')

    if subcategories.exists():
        # Root category — show subcategories and their component counts
        components = Component.objects.none()
    else:
        # Leaf category — show components directly
        components = Component.objects.filter(
            category=category, is_active=True
        ).select_related('category').prefetch_related('specifications')

    breadcrumbs = _build_breadcrumbs(category)
    all_root = Category.objects.filter(parent__isnull=True)

    return render(request, 'catalogue/category.html', {
        'category': category,
        'subcategories': subcategories,
        'components': components,
        'breadcrumbs': breadcrumbs,
        'all_root': all_root,
    })


def component_detail(request, part_number):
    component = get_object_or_404(
        Component.objects.select_related('category', 'category__parent').prefetch_related('specifications'),
        part_number=part_number,
        is_active=True,
    )
    related = Component.objects.filter(
        category=component.category, is_active=True
    ).exclude(pk=component.pk)[:4]
    breadcrumbs = _build_breadcrumbs(component.category)

    return render(request, 'catalogue/component_detail.html', {
        'component': component,
        'related_components': related,
        'breadcrumbs': breadcrumbs,
    })


def _build_breadcrumbs(category):
    crumbs = [category]
    current = category
    while current.parent:
        current = current.parent
        crumbs.insert(0, current)
    return crumbs
