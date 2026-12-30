
from django import forms

from apps.categories.models import Category, CategoryAttribute
from apps.locations.models import Province, City, Neighborhood

class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    widget = MultipleFileInput

    def clean(self, data, initial=None):
        single_file_clean = super().clean

        if isinstance(data, (list, tuple)):
            return [single_file_clean(file, initial) for file in data]

        return [single_file_clean(data, initial)] if data else []
class ListingCategoryForm(forms.Form):

    category = forms.ModelChoiceField(
        queryset=Category.objects.none(),
        label='دسته‌بندی',
        empty_label='انتخاب دسته‌بندی',
        widget=forms.Select(attrs={
            'class': 'form-select',
        })
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['category'].queryset = (
            Category.objects
            .filter(is_active=True)
            .order_by('sort_order', 'name')
        )


class ListingDetailsForm(forms.Form):

    title = forms.CharField(
        label='عنوان آگهی',
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'عنوان آگهی را وارد کنید',
        })
    )

    description = forms.CharField(
        label='توضیحات',
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 5,
            'placeholder': 'توضیحات کامل آگهی را وارد کنید',
        })
    )
    contact_method = forms.ChoiceField(
        label='روش ارتباط با فروشنده',
        choices=[
            ('chat', 'گفت‌وگو در چت'),
            ('phone', 'تماس تلفنی'),
            ('both', 'چت و تماس تلفنی'),
        ],
        initial='chat',
        widget=forms.RadioSelect(attrs={
            'class': 'form-check-input',
        })
    )

    transaction_type = forms.ChoiceField(
        label='نوع معامله',
        choices=[
            ('sale', 'فروش'),
            ('free', 'رایگان'),
            ('buy', 'خرید'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-select',
        })
    )

    price = forms.DecimalField(
        label='قیمت (تومان)',
        required=False,
        min_value=1,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'قیمت را وارد کنید',
        })
    )

    is_negotiable = forms.BooleanField(
        label='قیمت توافقی است',
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input',
        })
    )

    condition = forms.ChoiceField(
        label='وضعیت کالا',
        choices=[
            ('new', 'نو'),
            ('used', 'کارکرده'),
            ('refurbished', 'بازسازی‌شده'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-select',
        })
    )

    def clean(self):
        cleaned_data = super().clean()

        transaction_type = cleaned_data.get('transaction_type')
        price = cleaned_data.get('price')
        is_negotiable = cleaned_data.get('is_negotiable')

        if transaction_type in ['buy', 'sale']:

            if price is None and not is_negotiable:
                self.add_error(
                    'price',
                    'لطفاً قیمت را وارد کنید یا گزینه توافقی را فعال کنید.'
                )

        if transaction_type == 'free':
            cleaned_data['price'] = None
            cleaned_data['is_negotiable'] = False

        return cleaned_data


class ListingLocationImageForm(forms.Form):

    province = forms.ModelChoiceField(
        queryset=Province.objects.filter(is_active=True),
        label='استان',
        empty_label='انتخاب استان',
        widget=forms.Select(attrs={
            'class': 'form-select',
        })
    )

    city = forms.ModelChoiceField(
        queryset=City.objects.none(),
        label='شهر',
        empty_label='ابتدا استان را انتخاب کنید',
        widget=forms.Select(attrs={
            'class': 'form-select',
        })
    )

    neighborhood = forms.ModelChoiceField(
        queryset=Neighborhood.objects.none(),
        label='محله',
        required=False,
        empty_label='انتخاب محله (اختیاری)',
        widget=forms.Select(attrs={
            'class': 'form-select',
        })
    )

    images = MultipleFileField(
        label='تصاویر آگهی',
        required=False,
        widget=MultipleFileInput(attrs={
            'class': 'form-control',
            'accept': 'image/*',
        })
    )


    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        province_id = self.data.get('province') or self.initial.get('province')
        city_id = self.data.get('city') or self.initial.get('city')

        if province_id:
            self.fields['city'].queryset = City.objects.filter(
                province_id=province_id,
                is_active=True
            )

        if city_id:
            self.fields['neighborhood'].queryset = Neighborhood.objects.filter(
                city_id=city_id,
                is_active=True
            )


class ListingReviewForm(forms.Form):

    confirm = forms.BooleanField(
        label='اطلاعات آگهی را بررسی کرده‌ام و تأیید می‌کنم.',
        required=True,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input',
        })
    )


class DynamicListingAttributesForm(forms.Form):

    def __init__(self, *args, category=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.attributes = []

        if not category:
            return

        # دریافت دسته انتخاب‌شده و تمام والدهای آن
        categories = []
        current_category = category

        while current_category:
            categories.append(current_category)
            current_category = current_category.parent

        # ترتیب از والد اصلی به دسته نهایی
        categories.reverse()

        category_order = {
            item.id: index
            for index, item in enumerate(categories)
        }

        # دریافت ویژگی‌های تمام سطوح دسته‌بندی
        self.attributes = list(
            CategoryAttribute.objects.filter(
                category_id__in=category_order.keys(),
                is_active=True
            )
            .prefetch_related('options')
            .order_by('sort_order', 'id')
        )

        # مرتب‌سازی بر اساس سطح دسته‌بندی
        self.attributes.sort(
            key=lambda attribute: (
                category_order[attribute.category_id],
                attribute.sort_order,
                attribute.id
            )
        )

        for attribute in self.attributes:

            field_name = f'attribute_{attribute.id}'

            common = {
                'label': attribute.name,
                'required': attribute.is_required,
                'help_text': attribute.help_text,
            }

            if attribute.field_type == 'text':

                field = forms.CharField(
                    max_length=500,
                    widget=forms.TextInput(
                        attrs={'class': 'form-control'}
                    ),
                    **common
                )

            elif attribute.field_type == 'number':

                field = forms.DecimalField(
                    widget=forms.NumberInput(
                        attrs={'class': 'form-control'}
                    ),
                    **common
                )

            elif attribute.field_type == 'boolean':

                field = forms.BooleanField(
                    required=False,
                    label=attribute.name,
                    widget=forms.CheckboxInput(
                        attrs={'class': 'form-check-input'}
                    )
                )

            elif attribute.field_type == 'select':

                choices = [('', 'انتخاب کنید')]

                choices += [
                    (option.value, option.label)
                    for option in attribute.options.filter(is_active=True)
                ]

                field = forms.ChoiceField(
                    choices=choices,
                    widget=forms.Select(
                        attrs={'class': 'form-select'}
                    ),
                    **common
                )

            elif attribute.field_type == 'multiselect':

                choices = [
                    (option.value, option.label)
                    for option in attribute.options.filter(is_active=True)
                ]

                field = forms.MultipleChoiceField(
                    choices=choices,
                    widget=forms.SelectMultiple(
                        attrs={'class': 'form-select'}
                    ),
                    **common
                )

            elif attribute.field_type == 'date':

                field = forms.DateField(
                    widget=forms.DateInput(
                        attrs={
                            'class': 'form-control',
                            'type': 'date',
                        }
                    ),
                    **common
                )

            else:
                continue

            self.fields[field_name] = field

    def get_attribute_values(self):
        values = {}

        for attribute in self.attributes:

            field_name = f'attribute_{attribute.id}'

            if field_name in self.cleaned_data:
                values[attribute.id] = self.cleaned_data[field_name]

        return values
