
from rest_framework import serializers

from .models import (
    Category,
    CategoryAttribute,
    CategoryAttributeOption,
)


class CategoryAttributeOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = CategoryAttributeOption
        fields = [
            'id',
            'label',
            'value',
        ]


class CategoryAttributeSerializer(serializers.ModelSerializer):
    options = CategoryAttributeOptionSerializer(
        many=True,
        read_only=True
    )

    class Meta:
        model = CategoryAttribute
        fields = [
            'id',
            'name',
            'key',
            'field_type',
            'is_required',
            'is_filterable',
            'is_searchable',
            'unit',
            'help_text',
            'options',
        ]


class CategoryListSerializer(serializers.ModelSerializer):
    children_count = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = [
            'id',
            'name',
            'slug',
            'parent',
            'description',
            'icon',
            'image',
            'children_count',
        ]

    def get_children_count(self, obj):
        return obj.children.filter(is_active=True).count()


class CategoryDetailSerializer(serializers.ModelSerializer):
    attributes = serializers.SerializerMethodField()
    children = serializers.SerializerMethodField()
    parent_name = serializers.CharField(
        source='parent.name',
        read_only=True
    )

    class Meta:
        model = Category
        fields = [
            'id',
            'name',
            'slug',
            'parent',
            'parent_name',
            'description',
            'icon',
            'image',
            'attributes',
            'children',
        ]

    def get_attributes(self, obj):
        attributes = obj.attributes.filter(
            is_active=True
        ).prefetch_related('options')

        return CategoryAttributeSerializer(
            attributes,
            many=True,
            context=self.context
        ).data

    def get_children(self, obj):
        children = obj.children.filter(
            is_active=True
        ).order_by('sort_order', 'name')

        return CategoryListSerializer(
            children,
            many=True,
            context=self.context
        ).data



class CategoryAttributeOptionWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = CategoryAttributeOption
        fields = [
            'id',
            'label',
            'value',
            'sort_order',
        ]


class CategoryAttributeWriteSerializer(serializers.ModelSerializer):
    options = CategoryAttributeOptionWriteSerializer(
        many=True,
        required=False
    )

    class Meta:
        model = CategoryAttribute
        fields = [
            'id',
            'category',
            'name',
            'key',
            'field_type',
            'is_required',
            'is_filterable',
            'is_searchable',
            'unit',
            'help_text',
            'sort_order',
            'is_active',
            'options',
        ]

    def create(self, validated_data):
        options_data = validated_data.pop('options', [])
        attribute = CategoryAttribute.objects.create(**validated_data)

        for option_data in options_data:
            CategoryAttributeOption.objects.create(
                attribute=attribute,
                **option_data
            )

        return attribute


class CategoryWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = [
            'id',
            'name',
            'slug',
            'parent',
            'description',
            'icon',
            'is_active',
            'sort_order',
        ]
