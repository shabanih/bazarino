from rest_framework import generics, permissions
from rest_framework.exceptions import ValidationError

from .models import Favorite
from .serializers import FavoriteSerializer
from apps.listings.models import Listing


class FavoriteListCreateView(generics.ListCreateAPIView):
    serializer_class = FavoriteSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Favorite.objects.filter(
            user=self.request.user,
            listing__status=Listing.Status.PUBLISHED,
        ).select_related(
            'listing',
        )

    def perform_create(self, serializer):
        listing = serializer.validated_data['listing']

        if listing.status != Listing.Status.PUBLISHED:
            raise ValidationError(
                'فقط آگهی‌های منتشرشده را می‌توانید به علاقه‌مندی‌ها اضافه کنید.'
            )

        if Favorite.objects.filter(
            user=self.request.user,
            listing=listing,
        ).exists():
            raise ValidationError(
                'این آگهی قبلاً به علاقه‌مندی‌های شما اضافه شده است.'
            )

        serializer.save(user=self.request.user)


class FavoriteDeleteView(generics.DestroyAPIView):
    serializer_class = FavoriteSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Favorite.objects.filter(
            user=self.request.user,
        )
