
import os
import json
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bazarino.settings")
django.setup()

from django.db import transaction
from apps.locations.models import City, Neighborhood

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

with open(
    os.path.join(BASE_DIR, "data", "iran_neighborhoods.json"),
    encoding="utf-8"
) as file:
    source_neighborhoods = json.load(file)

# شناسه شهر در فایل منبع: نام شهر و استان
city_mapping = {
    1: ("تهران", "تهران"),
    2: ("کرج", "البرز"),
    3: ("مشهد", "خراسان رضوی"),
    4: ("اصفهان", "اصفهان"),
    5: ("تبریز", "آذربایجان شرقی"),
    6: ("شیراز", "فارس"),
    8: ("قم", "قم"),
    12: ("رشت", "گیلان"),
}

database_cities = {}

for source_id, (city_name, province_name) in city_mapping.items():
    city = City.objects.filter(
        name=city_name,
        province__name=province_name,
        is_active=True
    ).first()

    if city is None:
        raise Exception(
            f"شهر پیدا نشد: {province_name} - {city_name}"
        )

    database_cities[source_id] = city

created_count = 0
existing_count = 0
missing_count = 0

with transaction.atomic():
    for item in source_neighborhoods:
        city = database_cities.get(item["cityId"])

        if city is None:
            missing_count += 1
            continue

        neighborhood, created = Neighborhood.objects.get_or_create(
            city=city,
            name=item["display"],
            defaults={"is_active": True}
        )

        if created:
            created_count += 1
        else:
            existing_count += 1

print("محله‌های جدید ثبت‌شده:", created_count)
print("محله‌های از قبل موجود:", existing_count)
print("موارد بدون شهر متناظر:", missing_count)
print("مجموع محله‌های دیتابیس:", Neighborhood.objects.count())
