from django import forms
from django.contrib.auth.forms import AdminUserCreationForm
from .models import AccountNumber


class NumberedUserCreationForm(AdminUserCreationForm):
    requested_number = forms.IntegerField(label="Публичный ID", required=False, min_value=1, max_value=2147483647,
        help_text="Оставьте пустым для автоматической нумерации от 101.")

    def clean_requested_number(self):
        number = self.cleaned_data.get("requested_number")
        if number and AccountNumber.objects.filter(number=number).exists():
            raise forms.ValidationError("Этот ID уже занят.")
        return number

    def save(self, commit=True):
        self.instance.requested_public_number = self.cleaned_data.get("requested_number")
        return super().save(commit=commit)
