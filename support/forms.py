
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
