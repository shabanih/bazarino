
from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework.exceptions import ValidationError

from .models import Province, City, Neighborhood
from .serializers import (
    ProvinceSerializer,
    CitySerializer,
    NeighborhoodSerializer,
)


class ProvinceListView(generics.ListAPIView):
    serializer_class = ProvinceSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return Province.objects.filter(
            is_active=True
        ).order_by('name')


class CityListView(generics.ListAPIView):
    serializer_class = CitySerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        province_id = self.request.query_params.get('province_id')

        if not province_id:
            raise ValidationError({
                'province_id': 'شناسه استان الزامی است.'
            })

        return City.objects.filter(
            province_id=province_id,
            province__is_active=True,
            is_active=True
        ).order_by('name')


class NeighborhoodListView(generics.ListAPIView):
    serializer_class = NeighborhoodSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        city_id = self.request.query_params.get('city_id')

        if not city_id:
            raise ValidationError({
                'city_id': 'شناسه شهر الزامی است.'
            })

        return Neighborhood.objects.filter(
            city_id=city_id,
            city__is_active=True,
            is_active=True
        ).order_by('name')
