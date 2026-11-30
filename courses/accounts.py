from django import forms
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group, User
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.translation import get_language

from .models import TeacherInvite, UserPortrait


def label(ru, en):
    return en if get_language() == "en" else ru


class Signup(UserCreationForm):
    invite = forms.CharField(required=False, max_length=80)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name", "invite")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["invite"].label = label("Код учителя (для учеников оставить пустым)", "Teacher invitation (leave blank for student accounts)")
        for key in ("first_name", "last_name"):
            self.fields[key].required = True


@transaction.atomic
def signup(request):
    if request.user.is_authenticated:
        return redirect("profile")
    form = Signup(request.POST or None)
    if request.method == "POST" and form.is_valid():
        token = form.cleaned_data["invite"]
        invite = TeacherInvite.objects.filter(code=token, used_at__isnull=True).first() if token else None
        if token and not invite:
            form.add_error("invite", label("Код неверен или уже использован.", "Invalid or used invitation."))
        else:
            user = form.save()
            group, _ = Group.objects.get_or_create(name="Учителя" if invite else "Ученики")
            user.groups.add(group)
            if invite:
                invite.used_at = timezone.now()
                invite.save(update_fields=["used_at"])
            login(request, user)
            return redirect("profile")
    return render(request, "registration/signup.html", {"form": form})


@login_required
def profile(request):
    form_class = forms.modelform_factory(User, fields=["first_name", "last_name"])
    form = form_class(request.POST or None, instance=request.user)
    portrait = UserPortrait.objects.filter(user=request.user).first() or UserPortrait(user=request.user)
    picture_form = forms.modelform_factory(UserPortrait, fields=["avatar"])(request.POST or None, request.FILES or None, instance=portrait)
    if request.method == "POST" and form.is_valid() and picture_form.is_valid():
        picture_form.save()
        form.save()
        return redirect("profile")
    role = label("Администратор", "Administrator") if request.user.is_superuser else (
        label("Учитель", "Teacher") if request.user.groups.filter(name="Учителя").exists() else label("Ученик", "Student"))
    return render(request, "registration/profile.html", {"form": form, "picture_form": picture_form, "role": label("Модератор", "Moderator") if request.user.groups.filter(name="Модераторы").exists() else role})
