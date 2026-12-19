
from rest_framework import serializers
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        min_length=8
    )

    password_confirm = serializers.CharField(
        write_only=True
    )

    class Meta:
        model = User
        fields = [
            'phone_number',
            'first_name',
            'last_name',
            'password',
            'password_confirm',
        ]

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({
                'password_confirm': 'رمزهای عبور یکسان نیستند.'
            })

        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm')

        password = validated_data.pop('password')

        user = User.objects.create_user(
            password=password,
            **validated_data
        )

        return user


class ProfileSerializer(serializers.ModelSerializer):
    province_name = serializers.CharField(
        source='province.name',
        read_only=True
    )
    city_name = serializers.CharField(
        source='city.name',
        read_only=True
    )
    neighborhood_name = serializers.CharField(
        source='neighborhood.name',
        read_only=True
    )

    class Meta:
        model = User
        fields = [
            'id',
            'phone_number',
            'first_name',
            'last_name',
            'avatar',
            'province',
            'province_name',
            'city',
            'city_name',
            'neighborhood',
            'neighborhood_name',
        ]
        read_only_fields = ['id', 'phone_number']

    def validate_avatar(self, value):
        if value == '':
            return None

        if value:
            if value.size > 5 * 1024 * 1024:
                raise serializers.ValidationError(
                    'حجم تصویر پروفایل نباید بیشتر از ۵ مگابایت باشد.'
                )

            allowed_extensions = ['jpg', 'jpeg', 'png', 'webp']
            extension = value.name.rsplit('.', 1)[-1].lower()

            if extension not in allowed_extensions:
                raise serializers.ValidationError(
                    'فرمت تصویر باید JPG، PNG یا WebP باشد.'
                )

        return value

    def update(self, instance, validated_data):
        old_avatar = instance.avatar

        instance = super().update(instance, validated_data)

        if old_avatar and 'avatar' in validated_data:
            if old_avatar != instance.avatar:
                old_avatar.delete(save=False)

        return instance



    def validate(self, attrs):
        # اگر اطلاعات مکانی تغییر نکرده، اعتبارسنجی مکانی لازم نیست.
        location_fields = {'province', 'city', 'neighborhood'}

        if not location_fields.intersection(attrs):
            return attrs

        province = attrs.get(
            'province',
            getattr(self.instance, 'province', None)
        )
        city = attrs.get(
            'city',
            getattr(self.instance, 'city', None)
        )
        neighborhood = attrs.get(
            'neighborhood',
            getattr(self.instance, 'neighborhood', None)
        )

        if province and not province.is_active:
            raise serializers.ValidationError({
                'province': 'استان انتخاب‌شده فعال نیست.'
            })

        if city:
            if not city.is_active:
                raise serializers.ValidationError({
                    'city': 'شهر انتخاب‌شده فعال نیست.'
                })

            if not province or city.province_id != province.id:
                raise serializers.ValidationError({
                    'city': 'شهر انتخاب‌شده متعلق به استان موردنظر نیست.'
                })

        if neighborhood:
            if not neighborhood.is_active:
                raise serializers.ValidationError({
                    'neighborhood': 'محله انتخاب‌شده فعال نیست.'
                })

            if not city or neighborhood.city_id != city.id:
                raise serializers.ValidationError({
                    'neighborhood': 'محله انتخاب‌شده متعلق به شهر موردنظر نیست.'
                })

        return attrs




import re


class RequestOTPSerializer(serializers.Serializer):
    phone_number = serializers.CharField(max_length=15)

    def validate_phone_number(self, value):
        value = value.strip()

        if not re.fullmatch(r'09\d{9}', value):
            raise serializers.ValidationError(
                'شماره موبایل باید با فرمت 09xxxxxxxxx وارد شود.'
            )

        return value


class VerifyOTPSerializer(serializers.Serializer):
    phone_number = serializers.CharField(max_length=15)
    code = serializers.CharField(min_length=6, max_length=6)

    def validate_phone_number(self, value):
        value = value.strip()

        if not re.fullmatch(r'09\d{9}', value):
            raise serializers.ValidationError(
                'شماره موبایل معتبر نیست.'
            )

        return value

    def validate_code(self, value):
        if not value.isdigit():
            raise serializers.ValidationError(
                'کد تأیید باید شامل ۶ رقم باشد.'
            )

        return value


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()

    def validate_refresh(self, value):
        try:
            token = RefreshToken(value)
            return value
        except Exception:
            raise serializers.ValidationError(
                'توکن ورود معتبر نیست یا منقضی شده است.'
            )

    def save(self, **kwargs):
        refresh_token = self.validated_data['refresh']
        token = RefreshToken(refresh_token)
        token.blacklist()


class ChangePhoneRequestSerializer(serializers.Serializer):
    phone_number = serializers.CharField(max_length=15)

    def validate_phone_number(self, value):
        value = value.strip()

        if not value.isdigit():
            raise serializers.ValidationError(
                'شماره موبایل باید فقط شامل اعداد باشد.'
            )

        if User.objects.filter(phone_number=value).exists():
            raise serializers.ValidationError(
                'این شماره موبایل قبلاً ثبت شده است.'
            )

        if value == self.context['request'].user.phone_number:
            raise serializers.ValidationError(
                'شماره جدید با شماره فعلی یکسان است.'
            )

        return value

class ChangePhoneVerifySerializer(serializers.Serializer):
    phone_number = serializers.CharField(max_length=15)
    code = serializers.CharField(max_length=6)

    def validate_phone_number(self, value):
        value = value.strip()

        if not value.isdigit():
            raise serializers.ValidationError(
                'شماره موبایل معتبر نیست.'
            )

        if User.objects.filter(phone_number=value).exists():
            raise serializers.ValidationError(
                'این شماره موبایل قبلاً ثبت شده است.'
            )

        return value

    def validate_code(self, value):
        if not value.isdigit() or len(value) != 6:
            raise serializers.ValidationError(
                'کد تأیید باید ۶ رقم باشد.'
            )

        return value