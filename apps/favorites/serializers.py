from rest_framework import serializers
from .models import Favorite


class FavoriteSerializer(serializers.ModelSerializer):
    listing_title = serializers.CharField(
        source='listing.title',
        read_only=True
    )

    listing_price = serializers.DecimalField(
        source='listing.price',
        max_digits=15,
        decimal_places=0,
        read_only=True,
        allow_null=True
    )

    class Meta:
        model = Favorite
        fields = [
            'id',
            'listing',
            'listing_title',
            'listing_price',
            'created_at',
        ]
        read_only_fields = [
            'id',
            'created_at',
        ]