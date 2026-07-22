from functools import wraps

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.db.models import Q

from .forms import RegistrationForm, ComponentEditForm, SpecificationFormSet
from .models import Category, Component, UserProfile
from .matching import find_matching_glands_for_cable, find_matching_cables_for_gland

# ── General Information reference data ─────────────────────────────

_TERMS_DATA = [
    {
        'heading': 'Communication & Electrical',
        'rows': [
            ('CO', 'CanOpen is a CAN-based communication protocol and allows to transfer information or process data.'),
            ('CO-Safety', 'CanOpen – Safety is a protocol extension to the proven CANopen Standard and allows to transfer functionally safe information or process data. In this context the Palfinger specific CANopen Safety protocol is meant, which only works together with Paltronic 40, 150 or 180.'),
            ('SIL', 'Safety Integrity Level'),
            ('NC "NPN"', 'Normally closed "type of bipolar transistor"'),
            ('NO "PNP"', 'Normally open "type of bipolar transistor"'),
            ('LED', 'Light-emitting diode'),
            ('DC', 'Direct current'),
            ('Bit', 'Bit = Binary digit'),
            ('DT', 'DEUTSCH DT Connector'),
            ('FS', 'Full scale or final value'),
            ('dB', 'Dezibel — auxiliary unit of measure used to indicate sound pressure'),
            ('SPL', 'Sound Pressure Level'),
        ],
    },
    {
        'heading': 'Materials, Units & Dimensions',
        'rows': [
            ('ABS', 'Acrylnitril-Butadien-Styrol-Copolymer'),
            ('PA.. + GA..', 'Glass fiber reinforced, heat stabilized polyamide'),
            ('PBT', 'Polybutylenterephtalat'),
            ('Lumen', 'Lumen is the SI derived unit of luminous flux'),
            ('L×W×H', 'Housing dimensions: L = Length × W = Width × H = Height'),
            ('D', 'Housing dimensions: D = Diameter'),
            ('Hz', 'Hertz is the SI unit for frequency'),
            ('M12', 'Metric ISO thread with an outer diameter of 12 mm'),
            ('Sa', 'Assured switching distance or safe switching distance (Sa = Sn × 0.81)'),
            ('Sn', 'Rated operating distance'),
        ],
    },
    {
        'heading': 'Catalogue Symbols',
        'rows': [
            ('▼ Product Life Cycle: Decline', 'No further use for new products.'),
            ('✗ / ✔ Component information', 'Component information is not available / is available.'),
            ('✗ / ✔ EEA number list', 'List with more EEA numbers is not available / is available.'),
            ('ℹ Additional information', 'Additional information about this product group is available.'),
        ],
    },
]

_STRATEGIC_FOCUS_DATA = [
    'Use strategic main suppliers to bundle volume',
    'Benefit from the easy use of already available Palfinger components',
    'Global aligned component portfolio based on common controller architecture',
    'Use preferred supplier for single sensor and signal devices types within the whole PALFINGER group',
    'Bundle demands worldwide',
    'Create homogeneous best prices worldwide',
    'Purchase local for local to optimize supply chain',
    'Long-term and sustainable supplier relationships',
    'High quality standards and availability is a matter of course',
]

_CONTACT_INFO_DATA = [
    {
        'name': 'Harald Vierlinger',
        'role': 'CoE Mechatronics - Head of Mechatronics Systems',
        'phone': '+43 6216 7660 85579',
        'email': 'H.Vierlinger@palfinger.com',
    },
    {
        'name': 'Christian Danter',
        'role': 'Global Supplier Management - Sourcing Group Lead Buyer SENSORS',
        'phone': '+43 7746 2281 83556',
        'email': 'C.Danter@palfinger.com',
    },
    {
        'name': 'Tobias Braunsberger',
        'role': 'Global Supplier Management - Sourcing Group Lead Buyer SIGNAL DEVICES',
        'phone': '+43 7746 2281 83715',
        'email': 'T.Braunsberger@palfinger.com',
    },
]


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
    query        = request.GET.get('q', '').strip()
    manufacturer = request.GET.get('manufacturer', '').strip()
    specs        = request.GET.get('specs', '').strip()

    results      = Component.objects.none()
    search_type  = None
    active_query = ''

    base_qs = Component.objects.filter(is_active=True).select_related(
        'category', 'category__parent', 'category__parent__parent'
    )

    if query:
        search_type  = 'partnum'
        active_query = query
        results = base_qs.filter(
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
        ).distinct()

    elif manufacturer:
        search_type  = 'manufacturer'
        active_query = manufacturer
        results = base_qs.filter(
            manufacturer__icontains=manufacturer
        ).distinct()

    elif specs:
        search_type  = 'specs'
        active_query = specs
        results = base_qs.filter(
            Q(part_number__icontains=specs) |
            Q(name__icontains=specs) |
            Q(manufacturer__icontains=specs) |
            Q(interface__icontains=specs) |
            Q(resolution__icontains=specs) |
            Q(max_range__icontains=specs) |
            Q(voltage__icontains=specs) |
            Q(current__icontains=specs) |
            Q(connector_type__icontains=specs) |
            Q(cable_length__icontains=specs) |
            Q(housing_material__icontains=specs) |
            Q(housing_dimensions__icontains=specs) |
            Q(protection_degree__icontains=specs) |
            Q(temperature_range__icontains=specs) |
            Q(node_address__icontains=specs) |
            Q(specifications__key__icontains=specs) |
            Q(specifications__value__icontains=specs)
        ).distinct()

    return render(request, 'catalogue/search_results.html', {
        'results': results,
        'query': active_query,
        'search_type': search_type,
        'count': results.count(),
    })


def category_list(request, slug):
    category = get_object_or_404(Category, slug=slug)
    subcategories = category.children.prefetch_related('children')

    has_node_address = False
    has_max_range = False
    has_interface = False
    has_resolution = False

    if subcategories.exists():
        components = Component.objects.none()
    else:
        components = Component.objects.filter(
            category=category, is_active=True
        ).select_related('category').prefetch_related('specifications')
        has_node_address = components.filter(node_address__gt='').exists()
        has_max_range = components.filter(max_range__gt='').exists()
        has_interface = components.filter(interface__gt='').exists()
        has_resolution = components.filter(resolution__gt='').exists()

    # Determine column labels — working lights repurpose resolution as lumen
    col_resolution_label = 'Resolution'
    col_max_range_label = 'Max Range'
    _cc = category
    while _cc:
        if _cc.slug == 'working-light':
            col_resolution_label = 'Lumen'
            col_max_range_label = 'Additional Info'
            break
        _cc = _cc.parent

    breadcrumbs = _build_breadcrumbs(category)
    all_root = Category.objects.filter(parent__isnull=True)

    # General Information pages: Terms, Strategic Focus, Contact Info
    terms_data = None
    strategic_focus_data = None
    contact_info_data = None

    if slug == 'terms-abbreviations':
        terms_data = _TERMS_DATA
    elif slug == 'strategic-focus':
        strategic_focus_data = _STRATEGIC_FOCUS_DATA
    elif slug == 'contact-information':
        contact_info_data = _CONTACT_INFO_DATA

    return render(request, 'catalogue/category.html', {
        'category': category,
        'subcategories': subcategories,
        'components': components,
        'breadcrumbs': breadcrumbs,
        'all_root': all_root,
        'has_node_address': has_node_address,
        'has_max_range': has_max_range,
        'has_interface': has_interface,
        'has_resolution': has_resolution,
        'col_resolution_label': col_resolution_label,
        'col_max_range_label': col_max_range_label,
        'terms_data': terms_data,
        'strategic_focus_data': strategic_focus_data,
        'contact_info_data': contact_info_data,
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

    # Detect label overrides for working lights (resolution = lumen, max_range = additional info)
    measurement_label = 'Resolution'
    range_label = 'Max Measurement Range'
    _cc = component.category
    while _cc:
        if _cc.slug == 'working-light':
            measurement_label = 'Lumen'
            range_label = 'Additional Info'
            break
        _cc = _cc.parent

    # Compute matching results for cables and glands
    compatible_glands = []
    compatible_cables = []
    recommended_accessories = []
    used_in_cables = []

    if component.fit_options.exists():
        # This is a cable; find compatible glands
        compatible_glands = find_matching_glands_for_cable(component)
        # Also show recommended accessories
        recommended_accessories = component.accessory_links_from.all()
    elif component.thread_size and component.category.slug.startswith('cable-glands-caps'):
        # This is a gland; find compatible cables
        compatible_cables = find_matching_cables_for_gland(component)

    # For accessories, show cables that recommend them
    if component.category.slug.startswith('accessories--'):
        used_in_cables = component.accessory_links_to.all()

    return render(request, 'catalogue/component_detail.html', {
        'component': component,
        'related_components': related,
        'breadcrumbs': breadcrumbs,
        'all_datasheets': all_datasheets,
        'current_datasheet': current_datasheet,
        'datasheet_sections': datasheet_sections,
        'measurement_label': measurement_label,
        'range_label': range_label,
        'compatible_glands': compatible_glands,
        'compatible_cables': compatible_cables,
        'recommended_accessories': recommended_accessories,
        'used_in_cables': used_in_cables,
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
