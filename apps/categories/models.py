
from django.db import models
from django.utils.text import slugify


class Category(models.Model):
    name = models.CharField(
        max_length=150,
        verbose_name='نام دسته‌بندی'
    )

    slug = models.SlugField(
        max_length=180,
        unique=True,
        allow_unicode=True,
        verbose_name='شناسه URL'
    )

    parent = models.ForeignKey(
        'self',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='children',
        verbose_name='دسته‌بندی والد'
    )

    description = models.TextField(
        blank=True,
        verbose_name='توضیحات'
    )

    icon = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='نام آیکون'
    )

    image = models.ImageField(
        upload_to='categories/',
        null=True,
        blank=True,
        verbose_name='تصویر دسته‌بندی'
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name='فعال'
    )

    sort_order = models.PositiveIntegerField(
        default=0,
        verbose_name='ترتیب نمایش'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ ایجاد'
    )

    class Meta:
        verbose_name = 'دسته‌بندی'
        verbose_name_plural = 'دسته‌بندی‌ها'
        ordering = ['sort_order', 'name']

    def __str__(self):
        if self.parent:
            return f'{self.parent.name} ← {self.name}'
        return self.name


class CategoryAttribute(models.Model):

    class FieldType(models.TextChoices):
        TEXT = 'text', 'متن'
        NUMBER = 'number', 'عدد'
        BOOLEAN = 'boolean', 'بله / خیر'
        SELECT = 'select', 'انتخابی'
        MULTISELECT = 'multiselect', 'چند انتخابی'
        DATE = 'date', 'تاریخ'

    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name='attributes',
        verbose_name='دسته‌بندی'
    )

    name = models.CharField(
        max_length=150,
        verbose_name='عنوان ویژگی'
    )

    key = models.SlugField(
        max_length=100,
        allow_unicode=True,
        verbose_name='شناسه ویژگی'
    )

    field_type = models.CharField(
        max_length=20,
        choices=FieldType.choices,
        default=FieldType.TEXT,
        verbose_name='نوع فیلد'
    )

    is_required = models.BooleanField(
        default=False,
        verbose_name='الزامی'
    )

    is_filterable = models.BooleanField(
        default=False,
        verbose_name='قابل فیلتر در جستجو'
    )

    is_searchable = models.BooleanField(
        default=False,
        verbose_name='قابل جستجو'
    )

    unit = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='واحد اندازه‌گیری'
    )

    help_text = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='راهنمای فیلد'
    )

    sort_order = models.PositiveIntegerField(
        default=0,
        verbose_name='ترتیب نمایش'
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name='فعال'
    )

    class Meta:
        verbose_name = 'ویژگی دسته‌بندی'
        verbose_name_plural = 'ویژگی‌های دسته‌بندی'
        ordering = ['sort_order', 'id']
        constraints = [
            models.UniqueConstraint(
                fields=['category', 'key'],
                name='unique_attribute_key_per_category'
            )
        ]

    def __str__(self):
        return f'{self.category.name} - {self.name}'


class CategoryAttributeOption(models.Model):

    attribute = models.ForeignKey(
        CategoryAttribute,
        on_delete=models.CASCADE,
        related_name='options',
        verbose_name='ویژگی'
    )

    label = models.CharField(
        max_length=150,
        verbose_name='عنوان گزینه'
    )

    value = models.CharField(
        max_length=150,
        verbose_name='مقدار گزینه'
    )

    sort_order = models.PositiveIntegerField(
        default=0,
        verbose_name='ترتیب نمایش'
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name='فعال'
    )

    class Meta:
        verbose_name = 'گزینه ویژگی'
        verbose_name_plural = 'گزینه‌های ویژگی'
        ordering = ['sort_order', 'id']
        constraints = [
            models.UniqueConstraint(
                fields=['attribute', 'value'],
                name='unique_option_per_attribute'
            )
        ]

    def __str__(self):
        return f'{self.attribute.name} - {self.label}'
