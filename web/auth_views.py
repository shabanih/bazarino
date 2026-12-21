from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect
from django.views.decorators.http import require_POST, require_http_methods
from django.views.decorators.csrf import ensure_csrf_cookie
from django.contrib.auth import login, logout
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import PhoneOTP
from apps.accounts.serializers import (
    RequestOTPSerializer,
    VerifyOTPSerializer,
)
from apps.accounts.services import send_otp
from django.contrib.auth import get_user_model

User = get_user_model()


@ensure_csrf_cookie
def web_login_modal(request):
    return JsonResponse({'detail': 'OK'})


@require_POST
def web_request_otp(request):
    serializer = RequestOTPSerializer(data=request.POST)

    if not serializer.is_valid():
        return JsonResponse({
            'success': False,
            'message': 'شماره موبایل معتبر نیست.'
        }, status=400)

    phone_number = serializer.validated_data['phone_number']

    try:
        send_otp(phone_number)
    except Exception as e:
        detail = getattr(e, 'detail', 'ارسال کد انجام نشد.')
        return JsonResponse({
            'success': False,
            'message': str(detail)
        }, status=400)

    request.session['login_phone'] = phone_number

    return JsonResponse({
        'success': True,
        'message': 'کد تأیید ارسال شد.'
    })


@require_POST
def web_verify_otp(request):
    phone_number = request.session.get('login_phone')

    if not phone_number:
        return JsonResponse({
            'success': False,
            'message': 'ابتدا شماره موبایل را وارد کنید.'
        }, status=400)

    serializer = VerifyOTPSerializer(data={
        'phone_number': phone_number,
        'code': request.POST.get('code', '')
    })

    if not serializer.is_valid():
        return JsonResponse({
            'success': False,
            'message': 'کد تأیید باید ۶ رقم باشد.'
        }, status=400)

    with transaction.atomic():
        otp = PhoneOTP.objects.select_for_update().filter(
            phone_number=phone_number,
            is_used=False,
            expires_at__gt=timezone.now()
        ).order_by('-created_at').first()

        if not otp or not otp.verify_code(serializer.validated_data['code']):
            return JsonResponse({
                'success': False,
                'message': 'کد تأیید نامعتبر یا منقضی شده است.'
            }, status=400)

        user, created = User.objects.get_or_create(
            phone_number=phone_number,
            defaults={'is_active': True}
        )

        if not user.is_active:
            return JsonResponse({
                'success': False,
                'message': 'حساب کاربری غیرفعال است.'
            }, status=403)

        if not user.is_phone_verified:
            user.is_phone_verified = True
            user.save(update_fields=['is_phone_verified'])

    login(
        request,
        user,
        backend='django.contrib.auth.backends.ModelBackend'
    )

    request.session.pop('login_phone', None)

    return JsonResponse({
        'success': True,
        'message': 'با موفقیت وارد بازارینو شدید.',
        'redirect_url': '/'
    })

def web_logout(request):
    logout(request)
    return redirect('/')
