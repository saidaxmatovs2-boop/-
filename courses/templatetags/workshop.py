from django import template
from django.utils.translation import get_language

register = template.Library()


@register.simple_tag
def ui(ru, en):
    return en if get_language() == "en" else ru

ENGLISH_LABELS = {
    "Название курса": "Course title", "Название задания": "Assignment title", "Тип": "Type",
    "Номер этапа": "Stage number", "Название этапа": "Stage title", "Инструкция и учебный черновик": "Instructions and sample draft",
    "Исходный ответ ИИ": "Original AI response", "Источник или описание проверки": "Source or verification method",
    "Исправленный результат": "Revised result", "Что изменилось и почему": "What changed and why",
    "Нашёл ошибку": "Identified the error", "Подтвердил проверкой": "Verified the claim",
    "Объяснил исправление": "Explained the revision", "Комментарий учителя": "Teacher feedback", "Решение": "Decision",
    "Ученик": "Student", "Задание": "Assignment", "Проект": "Project", "На доработку": "Needs revision", "Принято": "Accepted",
    "0 — отсутствует": "0 — missing", "1 — выполнено частично": "1 — partial", "1 — частично": "1 — partial",
    "2 — полностью": "2 — complete", "Новый курс": "New course", "Новое задание": "New assignment",
    "Зачислить ученика": "Enrol student", "Новый этап": "New stage", "Оценить работу": "Review submission",
}


@register.filter
def interface_label(value):
    return ENGLISH_LABELS.get(str(value), value) if get_language() == "en" else value


@register.simple_tag
def workshop_form(form):
    from django.forms import ChoiceField, ModelChoiceField
    if get_language() == "en":
        for field in form.fields.values():
            field.label = interface_label(field.label)
            if isinstance(field, ChoiceField) and not isinstance(field, ModelChoiceField):
                field.choices = [(key, interface_label(value)) for key, value in field.choices]
    return form.as_p()

@register.simple_tag
def unread_notices(user):
    from courses.notice_feed import inbox
    return inbox(user).filter(seen=False).count()

