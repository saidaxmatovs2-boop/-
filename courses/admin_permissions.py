"""Русские подписи в форме назначения штатных разрешений Django."""
from django import forms
from django.contrib.auth.models import Permission
from django.utils.html import format_html, format_html_join

RESOURCES = {
    "courses.course": ("Курсы", "курсы", "Названия, описания и назначенные учителя."),
    "courses.assignment": ("Задания и проекты", "задания и проекты", "Тип материала, название, курс и обложка."),
    "courses.stage": ("Этапы", "этапы", "Условия, номера этапов и их принадлежность к заданиям."),
    "courses.attempt": ("Сдачи", "версии работ", "Ответы учеников, обоснования и номера версий."),
    "courses.review": ("Отзывы", "отзывы", "Баллы, комментарии и решения учителя."),
    "courses.enrollment": ("Зачисления", "зачисления", "Принадлежность ученика к курсу."),
    "courses.teacherinvite": ("Приглашения", "приглашения учителей", "Регистрационные коды учителей."),
    "courses.userportrait": ("Аватары", "фотографии профиля", "Служебная модель, отдельной страницы в админке нет."),
    "auth.user": ("Пользователи", "пользователей", "Учётные записи, группы и персональные разрешения. Изменение этих данных позволяет менять доступ других людей."),
    "auth.group": ("Группы", "группы пользователей", "Изменение набора прав группы влияет на всех её участников."),
    "auth.permission": ("Справочник прав", "записи разрешений", "Служебная модель, отдельной страницы в админке нет."),
    "admin.logentry": ("Журнал администратора", "записи об операциях", "Служебный журнал; отдельного редактора нет."),
    "sessions.session": ("Сеансы", "сеансы входа", "Служебная модель, отдельной страницы в админке нет."),
    "contenttypes.contenttype": ("Типы объектов", "типы объектов", "Служебная модель, отдельной страницы в админке нет."),
}
ACTIONS = {
    "view": ("Просматривать", "Открывает список и карточку записи."),
    "add": ("Создавать", "Позволяет сохранить новую запись."),
    "change": ("Редактировать", "Позволяет открывать и изменять существующие записи."),
    "delete": ("Удалять", "Разрешает удаление с подтверждением. Для доступа к списку также требуется просмотр или редактирование."),
}


def describe(permission):
    content = permission.content_type
    if permission.codename == "assign_public_id" and content.app_label == "courses" and content.model == "accountnumber":
        return "Публичные ID", "Назначать ID от 101", "В настройках профиля открывается управление свободными номерами. Номера 1–100 зарезервированы для администратора."
    section, noun, detail = RESOURCES.get(f"{content.app_label}.{content.model}", (content.model, content.model, ""))
    action = permission.codename.partition("_")[0]
    if action not in ACTIONS:
        return section, permission.name, f"Дополнительное разрешение приложения {content.app_label}."
    verb, effect = ACTIONS[action]
    if action == "delete" and content.model in ("course", "assignment", "stage"):
        detail += " При удалении также удаляются связанные сдачи и отзывы."
    return section, f"{verb} {noun}", f"{effect} {detail}"


class PermissionCheckboxes(forms.CheckboxSelectMultiple):
    template_name = "admin/widgets/permission_checkboxes.html"

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        sections = {}
        for _, options, _ in context["widget"]["optgroups"]:
            for option in options:
                section, title, explanation = describe(option["value"].instance)
                option.update(title=title, explanation=explanation)
                sections.setdefault(section, []).append(option)
        context["widget"]["sections"] = sorted(sections.items())
        return context


class PermissionSelectorMixin:
    def formfield_for_manytomany(self, db_field, request=None, **kwargs):
        if db_field.name in ("permissions", "user_permissions"):
            kwargs["widget"] = PermissionCheckboxes()
            kwargs["queryset"] = Permission.objects.select_related("content_type").order_by("content_type__model", "codename")
        return super().formfield_for_manytomany(db_field, request, **kwargs)


def inherited_summary(user):
    if user.is_superuser:
        return "У суперпользователя есть все права."
    rows = []
    for group in user.groups.prefetch_related("permissions__content_type").order_by("name"):
        names = sorted(describe(p)[1] for p in group.permissions.all())
        rows.append((group.name, ", ".join(names) or "Дополнительные права админки не назначены"))
    if not rows:
        return "Группы не назначены."
    return format_html("<ul>{}</ul>", format_html_join("", "<li><strong>{}</strong> — {}</li>", rows))


