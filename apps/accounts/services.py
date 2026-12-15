
from datetime import timedelta

from django.utils import timezone
from rest_framework.exceptions import ValidationError

from .models import PhoneOTP


def send_otp(phone_number):
    now = timezone.now()

    # محدودیت ارسال مجدد: هر ۶۰ ثانیه
    recent_otp = PhoneOTP.objects.filter(
        phone_number=phone_number,
        created_at__gte=now - timedelta(seconds=60)
    ).exists()

    if recent_otp:
        raise ValidationError(
            'برای دریافت کد جدید باید ۶۰ ثانیه صبر کنید.'
        )

    # حداکثر ۵ درخواست در یک ساعت
    hourly_count = PhoneOTP.objects.filter(
        phone_number=phone_number,
        created_at__gte=now - timedelta(hours=1)
    ).count()

    if hourly_count >= 5:
        raise ValidationError(
            'تعداد درخواست‌های شما بیش از حد مجاز است.'
        )

    code = PhoneOTP.generate_code()

    PhoneOTP.objects.create(
        phone_number=phone_number,
        code_hash=PhoneOTP.hash_code(code),
        expires_at=now + timedelta(minutes=2)
    )

    # حالت آزمایشی؛ بعداً با پنل پیامکی جایگزین می‌شود.
    print(f'\n[BAZARINO OTP] {phone_number}: {code}\n')

    return True
