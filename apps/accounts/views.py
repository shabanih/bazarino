from django.db import transaction
from django.utils import timezone
from rest_framework import generics, permissions
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken, BlacklistedToken
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework import status

from django.contrib.auth import authenticate, get_user_model

from .models import PhoneOTP
from .serializers import RegisterSerializer, ProfileSerializer, VerifyOTPSerializer, RequestOTPSerializer, \
    LogoutSerializer, ChangePhoneRequestSerializer, ChangePhoneVerifySerializer
from .services import send_otp

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        phone_number = request.data.get('phone_number')
        password = request.data.get('password')

        if not phone_number or not password:
            return Response(
                {'detail': 'شماره موبایل و رمز عبور الزامی است.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        user = authenticate(
            request,
            phone_number=phone_number,
            password=password
        )

        if user is None:
            return Response(
                {'detail': 'شماره موبایل یا رمز عبور اشتباه است.'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        if not user.is_active:
            return Response(
                {'detail': 'حساب کاربری غیرفعال است.'},
                status=status.HTTP_403_FORBIDDEN
            )

        refresh = RefreshToken.for_user(user)

        return Response({
            'refresh': str(refresh),
            'access': str(refresh.access_token),
            'user': {
                'id': user.id,
                'phone_number': user.phone_number,
                'first_name': user.first_name,
                'last_name': user.last_name,
            }
        }, status=status.HTTP_200_OK)


class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = ProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class RequestOTPView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RequestOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        phone_number = serializer.validated_data['phone_number']

        send_otp(phone_number)

        return Response(
            {'detail': 'در صورت امکان، کد تأیید ارسال شد.'},
            status=status.HTTP_200_OK
        )


class VerifyOTPView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = VerifyOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        phone_number = serializer.validated_data['phone_number']
        code = serializer.validated_data['code']

        with transaction.atomic():
            otp = PhoneOTP.objects.select_for_update().filter(
                phone_number=phone_number,
                is_used=False,
                expires_at__gt=timezone.now(),
            ).order_by('-created_at').first()

            if not otp or not otp.verify_code(code):
                return Response(
                    {'detail': 'کد تأیید نامعتبر یا منقضی شده است.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            user, created = User.objects.get_or_create(
                phone_number=phone_number,
                defaults={
                    'is_active': True,
                }
            )
            if not user.is_phone_verified:
                user.is_phone_verified = True
                user.save(update_fields=['is_phone_verified'])

            if not user.is_active:
                return Response(
                    {'detail': 'حساب کاربری غیرفعال است.'},
                    status=status.HTTP_403_FORBIDDEN
                )

        refresh = RefreshToken.for_user(user)

        return Response({
            'detail': 'ورود با موفقیت انجام شد.',
            'is_new_user': created,
            'refresh': str(refresh),
            'access': str(refresh.access_token),
            'user': {
                'id': user.id,
                'phone_number': user.phone_number,
                'first_name': user.first_name,
                'last_name': user.last_name,
            }
        }, status=status.HTTP_200_OK)


class LogoutView(generics.GenericAPIView):
    serializer_class = LogoutSerializer
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            {'detail': 'با موفقیت از حساب کاربری خارج شدید.'},
            status=status.HTTP_205_RESET_CONTENT
        )


class ChangePhoneRequestView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ChangePhoneRequestSerializer(
            data=request.data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)

        phone_number = serializer.validated_data['phone_number']

        send_otp(phone_number)

        return Response(
            {'detail': 'در صورت امکان، کد تأیید ارسال شد.'},
            status=status.HTTP_200_OK
        )

class ChangePhoneVerifyView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ChangePhoneVerifySerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        phone_number = serializer.validated_data['phone_number']
        code = serializer.validated_data['code']

        with transaction.atomic():
            if User.objects.filter(phone_number=phone_number).exists():
                return Response(
                    {'detail': 'این شماره موبایل قبلاً ثبت شده است.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            otp = PhoneOTP.objects.select_for_update().filter(
                phone_number=phone_number,
                is_used=False,
                expires_at__gt=timezone.now(),
            ).order_by('-created_at').first()

            if not otp or not otp.verify_code(code):
                return Response(
                    {'detail': 'کد تأیید نامعتبر یا منقضی شده است.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            user = request.user
            user.phone_number = phone_number
            user.is_phone_verified = True

            user.save(update_fields=[
                'phone_number',
                'is_phone_verified',
            ])
            tokens = OutstandingToken.objects.filter(user=user)

            for token in tokens:
                BlacklistedToken.objects.get_or_create(token=token)

        return Response({
            'detail': 'شماره موبایل با موفقیت تغییر کرد.',
            'phone_number': user.phone_number,
        }, status=status.HTTP_200_OK)