from rest_framework import viewsets, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from catalogue.models import Category, Component
from catalogue.matching import find_matching_glands_for_cable, find_matching_cables_for_gland
from .serializers import CategorySerializer, ComponentListSerializer, ComponentDetailSerializer, MatchResultSerializer


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.all().order_by('order', 'name')
    serializer_class = CategorySerializer
    lookup_field = 'slug'
    filter_backends = [filters.SearchFilter]
    search_fields = ['name']

    @action(detail=True, url_path='components')
    def components(self, request, slug=None):
        category = self.get_object()
        qs = Component.objects.filter(
            Q(category=category) | Q(category__parent=category),
            is_active=True,
        ).select_related('category')
        serializer = ComponentListSerializer(qs, many=True, context={'request': request})
        return Response(serializer.data)


class ComponentViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Component.objects.filter(is_active=True).select_related(
        'category', 'category__parent'
    ).prefetch_related('specifications')
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['part_number', 'name', 'description', 'specifications__value']
    ordering_fields = ['part_number', 'name', 'created_at']
    ordering = ['part_number']
    lookup_field = 'part_number'

    def get_serializer_class(self):
        if self.action == 'list':
            return ComponentListSerializer
        return ComponentDetailSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        category_slug = self.request.query_params.get('category')
        if category_slug:
            qs = qs.filter(
                Q(category__slug=category_slug) |
                Q(category__parent__slug=category_slug)
            )
        return qs

    @action(detail=True, url_path='matches')
    def matches(self, request, part_number=None):
        """
        Get compatible glands (for cables) or cables (for glands).
        Returns matched components with fit scores and recommendations.
        """
        component = self.get_object()

        compatible_glands = []
        compatible_cables = []

        if component.fit_options.exists():
            # This is a cable; find compatible glands
            compatible_glands = find_matching_glands_for_cable(component)
        elif component.thread_size and component.category.slug.startswith('cable-glands-caps'):
            # This is a gland; find compatible cables
            compatible_cables = find_matching_cables_for_gland(component)

        data = {
            'compatible_glands': MatchResultSerializer(compatible_glands, many=True).data,
            'compatible_cables': MatchResultSerializer(compatible_cables, many=True).data,
        }

        return Response(data)
