from functools import wraps

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.db.models import Q

from .forms import RegistrationForm, ComponentEditForm, SpecificationFormSet
from .models import Category, Component, UserProfile


# ── Auth helpers ──────────────────────────────────────────────────────

def approved_required(view_func):
    """Allow staff or users with an approved profile to proceed."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f"{reverse('catalogue:login')}?next={request.path}")
        if request.user.is_staff:
            return view_func(request, *args, **kwargs)
        try:
            if request.user.profile.is_approved:
                return view_func(request, *args, **kwargs)
        except UserProfile.DoesNotExist:
            pass
        messages.warning(request, 'Your account is pending approval by an administrator.')
        return redirect('catalogue:home')
    return _wrapped


# ── Auth views ────────────────────────────────────────────────────────

def register(request):
    if request.user.is_authenticated:
        return redirect('catalogue:home')
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            UserProfile.objects.create(user=user, is_approved=False)
            messages.success(
                request,
                'Account created! An administrator will review and approve it before you can edit components.',
            )
            return redirect('catalogue:login')
    else:
        form = RegistrationForm()
    return render(request, 'catalogue/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('catalogue:home')
    next_url = request.GET.get('next', '')
    error = None
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect(next_url or reverse('catalogue:home'))
        error = 'Invalid username or password.'
    return render(request, 'catalogue/login.html', {'next': next_url, 'error': error})


def logout_view(request):
    logout(request)
    return redirect('catalogue:home')


# ── Catalogue views ───────────────────────────────────────────────────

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
    subcategories = category.children.prefetch_related('children')

    has_node_address = False
    has_max_range = False
    if subcategories.exists():
        components = Component.objects.none()
    else:
        components = Component.objects.filter(
            category=category, is_active=True
        ).select_related('category').prefetch_related('specifications')
        has_node_address = components.filter(node_address__gt='').exists()
        has_max_range = components.filter(max_range__gt='').exists()

    breadcrumbs = _build_breadcrumbs(category)
    all_root = Category.objects.filter(parent__isnull=True)

    return render(request, 'catalogue/category.html', {
        'category': category,
        'subcategories': subcategories,
        'components': components,
        'breadcrumbs': breadcrumbs,
        'all_root': all_root,
        'has_node_address': has_node_address,
        'has_max_range': has_max_range,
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

    all_datasheets = component.datasheets.all()
    current_datasheet = all_datasheets.filter(is_current=True).prefetch_related('sections').first()
    datasheet_sections = {}
    if current_datasheet:
        datasheet_sections = current_datasheet.sections_by_type()

    return render(request, 'catalogue/component_detail.html', {
        'component': component,
        'related_components': related,
        'breadcrumbs': breadcrumbs,
        'all_datasheets': all_datasheets,
        'current_datasheet': current_datasheet,
        'datasheet_sections': datasheet_sections,
    })


@approved_required
@require_POST
def upload_image(request, part_number):
    component = get_object_or_404(Component, part_number=part_number)
    img = request.FILES.get('image')
    if img:
        component.image = img
        component.save(update_fields=['image'])
    return redirect(component.get_absolute_url())


@approved_required
def component_edit(request, part_number):
    component = get_object_or_404(Component, part_number=part_number)
    if request.method == 'POST':
        form = ComponentEditForm(request.POST, instance=component)
        formset = SpecificationFormSet(request.POST, instance=component)
        if form.is_valid() and formset.is_valid():
            form.save()
            formset.save()
            messages.success(request, f'{component.part_number} saved successfully.')
            return redirect(component.get_absolute_url())
    else:
        form = ComponentEditForm(instance=component)
        formset = SpecificationFormSet(instance=component)

    breadcrumbs = _build_breadcrumbs(component.category)
    return render(request, 'catalogue/component_edit.html', {
        'component': component,
        'form': form,
        'formset': formset,
        'breadcrumbs': breadcrumbs,
    })


# ── Helpers ───────────────────────────────────────────────────────────

def _build_breadcrumbs(category):
    crumbs = [category]
    current = category
    while current.parent:
        current = current.parent
        crumbs.insert(0, current)
    return crumbs
