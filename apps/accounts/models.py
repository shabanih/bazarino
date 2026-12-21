import hashlib
import secrets

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone

from apps.locations.models import Province, City, Neighborhood


class UserManager(BaseUserManager):

    def create_user(self, phone_number, password=None, **extra_fields):
        if not phone_number:
            raise ValueError('شماره موبایل الزامی است.')

        phone_number = phone_number.strip()

        user = self.model(
            phone_number=phone_number,
            **extra_fields
        )

        user.set_password(password)
        user.save(using=self._db)

        return user

    def create_superuser(self, phone_number, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('مدیر باید is_staff=True داشته باشد.')

        if extra_fields.get('is_superuser') is not True:
            raise ValueError('مدیر باید is_superuser=True داشته باشد.')

        return self.create_user(
            phone_number,
            password,
            **extra_fields
        )


class User(AbstractUser):

    username = None

    phone_number = models.CharField(
        max_length=20,
        unique=True,
        verbose_name='شماره موبایل'
    )

    first_name = models.CharField(
        max_length=150,
        blank=True,
        verbose_name='نام'
    )

    last_name = models.CharField(
        max_length=150,
        blank=True,
        verbose_name='نام خانوادگی'
    )

    email = models.EmailField(
        blank=True,
        null=True,
        verbose_name='ایمیل'
    )

    avatar = models.ImageField(
        upload_to='users/avatars/',
        blank=True,
        null=True,
        verbose_name='تصویر پروفایل'
    )

    is_phone_verified = models.BooleanField(
        default=False,
        verbose_name='شماره موبایل تأیید شده'
    )
    province = models.ForeignKey(
        Province,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='users',
        verbose_name='استان'
    )

    city = models.ForeignKey(
        City,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='users',
        verbose_name='شهر'
    )
    selected_cities = models.ManyToManyField(
        City,
        blank=True,
        related_name='selected_by_users',
        verbose_name='شهرهای انتخاب‌شده'
    )
    all_iran_selected = models.BooleanField(
        default=False,
        verbose_name='نمایش آگهی‌های کل ایران'
    )

    neighborhood = models.ForeignKey(
        Neighborhood,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='users',
        verbose_name='محله'
    )

    objects = UserManager()

    USERNAME_FIELD = 'phone_number'
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = 'کاربر'
        verbose_name_plural = 'کاربران'
        ordering = ['-date_joined']

    def __str__(self):
        return self.phone_number


class PhoneOTP(models.Model):
    phone_number = models.CharField(max_length=15, db_index=True)
    code_hash = models.CharField(max_length=64)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    is_used = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(
                fields=['phone_number', 'created_at']
            ),
        ]

    def __str__(self):
        return f'{self.phone_number} - {self.created_at}'

    @staticmethod
    def hash_code(code):
        return hashlib.sha256(code.encode()).hexdigest()

    @staticmethod
    def generate_code():
        return f'{secrets.randbelow(1000000):06d}'

    def is_expired(self):
        return timezone.now() >= self.expires_at

    def verify_code(self, code):
        if self.is_used or self.is_expired():
            return False

        if self.attempts >= 5:
            return False

        self.attempts += 1

        if secrets.compare_digest(
            self.code_hash,
            self.hash_code(code)
        ):
            self.is_used = True
            self.save(update_fields=['attempts', 'is_used'])
            return True

        self.save(update_fields=['attempts'])
        return False

