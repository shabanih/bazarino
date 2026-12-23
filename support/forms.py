
from django import forms

from .models import SupportTicket, SupportMessage


class SupportTicketCreateForm(forms.Form):
    subject = forms.CharField(
        max_length=200,
        label='موضوع درخواست',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'موضوع درخواست خود را وارد کنید',
        })
    )

    topic = forms.ChoiceField(
        choices=SupportTicket.Topic.choices,
        label='دسته‌بندی',
        widget=forms.Select(attrs={
            'class': 'form-select',
        })
    )

    message = forms.CharField(
        label='شرح درخواست',
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 5,
            'placeholder': 'مشکل یا درخواست خود را شرح دهید...',
        })
    )

    attachment = forms.ImageField(
        required=False,
        label='تصویر پیوست',
        widget=forms.ClearableFileInput(attrs={
            'class': 'form-control',
            'accept': 'image/jpeg,image/png,image/webp',
        })
    )

    def clean_attachment(self):
        attachment = self.cleaned_data.get('attachment')

        if attachment:
            if attachment.size > 5 * 1024 * 1024:
                raise forms.ValidationError(
                    'حجم تصویر نباید بیشتر از ۵ مگابایت باشد.'
                )

            extension = attachment.name.rsplit('.', 1)[-1].lower()

            if extension not in ['jpg', 'jpeg', 'png', 'webp']:
                raise forms.ValidationError(
                    'فرمت تصویر باید JPG، PNG یا WEBP باشد.'
                )

        return attachment

class SupportReplyForm(forms.Form):

    message = forms.CharField(
        label='متن پاسخ',
        required=True,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': 'پیام خود را بنویسید...',
        })
    )

    attachment = forms.FileField(
        required=False,
        label='فایل یا تصویر پیوست',
        widget=forms.ClearableFileInput(attrs={
            'class': 'form-control',
            'accept': '.jpg,.jpeg,.png,.webp,.pdf,.doc,.docx,.xls,.xlsx',
        })
    )

    def clean_attachment(self):
        attachment = self.cleaned_data.get('attachment')

        if attachment:
            allowed_extensions = [
                'jpg', 'jpeg', 'png', 'webp',
                'pdf', 'doc', 'docx', 'xls', 'xlsx'
            ]

            extension = attachment.name.rsplit('.', 1)[-1].lower()

            if extension not in allowed_extensions:
                raise forms.ValidationError(
                    'فرمت فایل انتخاب‌شده مجاز نیست.'
                )

            if attachment.size > 10 * 1024 * 1024:
                raise forms.ValidationError(
                    'حجم فایل نباید بیشتر از ۱۰ مگابایت باشد.'
                )

        return attachment
