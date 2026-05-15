from rest_framework import serializers
from catalogue.models import Category, Component, Specification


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
            'specifications', 'created_at', 'updated_at',
        )

    def get_subcategory_name(self, obj):
        sub = obj.subcategory
        return sub.name if sub else None
