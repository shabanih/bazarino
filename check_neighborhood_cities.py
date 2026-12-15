
import os
import json
import django
from collections import Counter

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bazarino.settings")
django.setup()

from apps.locations.models import City

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

with open(
    os.path.join(BASE_DIR, "data", "iran_neighborhoods.json"),
    encoding="utf-8"
) as file:
    neighborhoods = json.load(file)

# شناسه‌های فایل محله‌ها و شهر و استان متناظر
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

counts = Counter(item["cityId"] for item in neighborhoods)

print("\nنتیجه تطبیق شهرها با دیتابیس بازارینو:\n")

all_matched = True

for source_id, (city_name, province_name) in city_mapping.items():
    city = City.objects.filter(
        name=city_name,
        province__name=province_name,
        is_active=True
    ).first()

    if city:
        print(
            f"شناسه منبع: {source_id} | "
            f"{province_name} - {city.name} | "
            f"شناسه بازارینو: {city.id} | "
            f"تعداد محله: {counts[source_id]}"
        )
    else:
        all_matched = False
        print(
            f"یافت نشد: {province_name} - {city_name}"
        )

print("\nتمام شهرها تطبیق داده شدند:", all_matched)
print("مجموع محله‌های منبع:", sum(counts.values()))
