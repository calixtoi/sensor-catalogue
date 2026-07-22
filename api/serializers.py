from rest_framework import serializers
from catalogue.models import Category, Component, Specification, ComponentFitOption, ComponentAccessoryLink


class CategorySerializer(serializers.ModelSerializer):
    parent_name = serializers.CharField(source='parent.name', read_only=True)
    component_count = serializers.IntegerField(source='components.count', read_only=True)

    class Meta:
        model = Category
        fields = ('id', 'name', 'slug', 'parent', 'parent_name', 'description', 'icon', 'component_count')


class SpecificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Specification
        fields = ('id', 'key', 'value', 'unit', 'display_value', 'order')


class ComponentFitOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ComponentFitOption
        fields = ('id', 'thread_size', 'diameter_min_mm', 'diameter_max_mm', 'raw_text', 'order')


class ComponentListSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)
    category_root = serializers.CharField(source='category_root.name', read_only=True)

    class Meta:
        model = Component
        fields = (
            'id', 'part_number', 'name', 'category', 'category_name',
            'category_root', 'interface', 'resolution', 'voltage',
            'connector_type', 'image', 'updated_at',
        )


class ComponentDetailSerializer(serializers.ModelSerializer):
    specifications = SpecificationSerializer(many=True, read_only=True)
    fit_options = ComponentFitOptionSerializer(many=True, read_only=True)
    accessory_links_from = ComponentAccessoryLinkSerializer(many=True, read_only=True)
    accessory_links_to = ComponentAccessoryLinkSerializer(many=True, read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    category_slug = serializers.CharField(source='category.slug', read_only=True)
    category_root_name = serializers.CharField(source='category_root.name', read_only=True)
    subcategory_name = serializers.SerializerMethodField()

    class Meta:
        model = Component
        fields = (
            'id', 'part_number', 'name',
            'category', 'category_name', 'category_slug',
            'category_root_name', 'subcategory_name',
            'description', 'image',
            'voltage', 'current', 'power', 'protection_class',
            'housing_material', 'housing_dimensions', 'weight',
            'protection_degree', 'temperature_range',
            'interface', 'resolution', 'max_range', 'node_address',
            'connector_type', 'pin_configuration', 'cable_length',
            'colors', 'datasheet_url',
            'thread_size', 'diameter_min_mm', 'diameter_max_mm', 'outer_diameter_mm',
            'shielded', 'is_primary_fitting', 'manufacturer_part_number',
            'specifications', 'fit_options', 'accessory_links_from', 'accessory_links_to',
            'created_at', 'updated_at',
        )

    def get_subcategory_name(self, obj):
        sub = obj.subcategory
        return sub.name if sub else None


class MatchResultSerializer(serializers.Serializer):
    """Serializer for cable/gland compatibility match results."""
    component = ComponentListSerializer(read_only=True)
    fit_score = serializers.IntegerField()
    recommendation = serializers.CharField()
    thread_match = serializers.BooleanField()
    od_match = serializers.CharField()
    range_overlap = serializers.BooleanField()
    primary = serializers.BooleanField()
    notes = serializers.CharField()


class ComponentAccessoryLinkSerializer(serializers.ModelSerializer):
    to_component_data = ComponentListSerializer(source='to_component', read_only=True)

    class Meta:
        model = ComponentAccessoryLink
        fields = (
            'id', 'to_component', 'to_component_data', 'unresolved_label',
            'match_type', 'recommendation', 'source_text',
        )
