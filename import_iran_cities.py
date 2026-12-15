
import os
import json
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bazarino.settings")
django.setup()

from django.db import transaction
from apps.locations.models import Province, City

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

with open(os.path.join(BASE_DIR, "data", "iran_cities.json"), encoding="utf-8") as file:
    source_cities = json.load(file)

with open(os.path.join(BASE_DIR, "data", "iran_provinces.json"), encoding="utf-8") as file:
    source_provinces = json.load(file)

province_names = {
    item["id"]: item["name"]
    for item in source_provinces
}

database_provinces = {
    province.name: province
    for province in Province.objects.filter(is_active=True)
}

created_count = 0
existing_count = 0
missing_count = 0

with transaction.atomic():
    for item in source_cities:
        province_name = province_names.get(item["province_id"])
        province = database_provinces.get(province_name)

        if province is None:
            missing_count += 1
            continue

        city, created = City.objects.get_or_create(
            name=item["name"],
            province=province,
            defaults={"is_active": True}
        )

        if created:
            created_count += 1
        else:
            existing_count += 1

print("شهرهای جدید ثبت‌شده:", created_count)
print("شهرهای از قبل موجود:", existing_count)
print("موارد بدون استان متناظر:", missing_count)
print("مجموع شهرهای دیتابیس:", City.objects.count())
