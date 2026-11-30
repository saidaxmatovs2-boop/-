import re

from django import forms
from django.contrib.auth.decorators import permission_required
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Case, IntegerField, Value, When
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.shortcuts import render

from .models import AccountNumber, NumberSequence
from .search import search_words


@receiver(post_save, sender=User)
def allocate_number(sender, instance, created, raw=False, **kwargs):
    if not created or raw:
        return
    with transaction.atomic():
        requested = getattr(instance, "requested_public_number", None)
        if requested is not None:
            AccountNumber.objects.create(user=instance, number=requested)
            return
        sequence, _ = NumberSequence.objects.select_for_update().get_or_create(pk=1)
        number = sequence.next_number
        while AccountNumber.objects.filter(number=number).exists():
            number += 1
        AccountNumber.objects.create(user=instance, number=number)
        sequence.next_number = number + 1
        sequence.save(update_fields=["next_number"])


def people_search(queryset, query, prefix=""):
    words = [prefix + f for f in ("username", "first_name", "last_name")]
    match = re.fullmatch(r"(#|id)?\s*([0-9]{1,10})", query.strip(), re.I)
    if not match:
        return search_words(queryset, query, words)
    field = prefix + "public_id__number"
    exact = {field: int(match[2])}
    if match[1]:
        return queryset.filter(**exact)
    combined = queryset.filter(**exact) | search_words(queryset, query, words)
    return combined.annotate(id_priority=Case(When(**exact, then=Value(0)), default=Value(1),
                             output_field=IntegerField())).order_by("id_priority", prefix+"username")


class ChangeNumber(forms.Form):
    current = forms.IntegerField(label="Текущий ID", min_value=1, max_value=2147483647)
    number = forms.IntegerField(label="Новый ID", min_value=1, max_value=2147483647)

    def __init__(self, *args, actor, **kwargs):
        super().__init__(*args, **kwargs)
        self.actor = actor

    def clean(self):
        data = super().clean()
        current, number = data.get("current"), data.get("number")
        if current is None or number is None:
            return data
        self.record = AccountNumber.objects.filter(number=current).first()
        if not self.record:
            self.add_error("current", "Аккаунт с таким ID не найден.")
        elif not self.actor.is_superuser and (min(current, number) <= 100 or self.record.user.is_superuser):
            self.add_error("number", "Этот ID может менять только администратор.")
        elif AccountNumber.objects.exclude(pk=self.record.pk).filter(number=number).exists():
            self.add_error("number", "Этот ID уже занят.")
        return data


@permission_required("courses.assign_public_id", raise_exception=True)
@transaction.atomic
def change_number(request):
    form = ChangeNumber(request.POST or None, actor=request.user, initial={"current":request.GET.get("current")})
    saved = None
    if request.method == "POST" and form.is_valid():
        record = form.record
        record.number = form.cleaned_data["number"]
        record.save(update_fields=["number"])
        saved = record
    return render(request,"registration/change_number.html",{"form":form,"saved":saved})

