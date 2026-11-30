from django.contrib import admin
from django.contrib.auth.admin import GroupAdmin, UserAdmin
from django.contrib.auth.models import Group, User
from .admin_permissions import PermissionSelectorMixin, inherited_summary

from .models import Assignment, Attempt, Course, Enrollment, Review, Stage, TeacherInvite
from .search import search_words


class FlexibleSearch:
    def get_search_results(self, request, queryset, search_term):
        return search_words(queryset, search_term, self.search_fields), False


admin.site.unregister(User)


from .admin_account_form import NumberedUserCreationForm
from .public_ids import people_search


@admin.register(User)
class WorkshopUserAdmin(PermissionSelectorMixin, FlexibleSearch, UserAdmin):
    add_form = NumberedUserCreationForm

    def get_fieldsets(self, request, obj=None):
        fields = super().get_fieldsets(request,obj)
        if obj is None and request.user.is_superuser:
            return (*fields, ("Группа и номер", {"fields": ("groups","requested_number")}))
        return fields

    def get_search_results(self, request, queryset, search_term):
        import re
        if re.fullmatch(r"(#|id)?\s*[0-9]{1,10}", search_term.strip(), re.I):
            return people_search(queryset, search_term), False
        return super().get_search_results(request, queryset, search_term)

    @admin.display(description="ID")
    def public_number(self, obj):
        return format_html('<a href="{}?current={}">#{}</a>', reverse("change_number"), obj.public_id.number, obj.public_id.number)

    list_display = (*UserAdmin.list_display, "public_number")
    filter_horizontal = ("groups",)
    readonly_fields = (*UserAdmin.readonly_fields, "group_rights")
    fieldsets = (*UserAdmin.fieldsets, ("Права через группы", {"fields": ("group_rights",),
        "description": "Персональные права дополняют права групп. Снятие личного флажка сохраняет доступ через группу."}))

    @admin.display(description="Унаследованные права")
    def group_rights(self, obj):
        return inherited_summary(obj)

    search_fields = ("username", "first_name", "last_name", "email")


admin.site.unregister(Group)


@admin.register(Group)
class WorkshopGroupAdmin(PermissionSelectorMixin, GroupAdmin):
    filter_horizontal = ()


from django.urls import reverse
from django.utils.html import format_html


class CourseEnrollmentInline(admin.TabularInline):
    model = Enrollment
    extra = 0
    autocomplete_fields = ("student",)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "student":
            kwargs["queryset"] = User.objects.filter(groups__name="Ученики", is_active=True)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(Course)
class CourseAdmin(FlexibleSearch, admin.ModelAdmin):
    inlines = (CourseEnrollmentInline,)
    list_display = ("title", "teacher", "created_at", "updated_at", "manage_members")

    @admin.display(description="Участники")
    def manage_members(self, obj):
        return format_html('<a href="{}">Список курса</a>', reverse("members", args=[obj.pk]))
    search_fields = ("title", "description", "teacher__username", "teacher__last_name")


@admin.register(Assignment)
class AssignmentAdmin(FlexibleSearch, admin.ModelAdmin):
    list_display = ("title", "kind", "course", "created_at", "updated_at")
    search_fields = ("title", "course__title")
    list_filter = ("kind",)


@admin.register(Stage)
class StageAdmin(FlexibleSearch, admin.ModelAdmin):
    change_list_template = "admin/stage_catalog.html"
    list_display = ("title", "course_name", "assignment", "number", "updated_at")
    list_select_related = ("assignment__course",)
    search_fields = ("title", "assignment__title", "assignment__course__title")

    @admin.display(description="Курс", ordering="assignment__course__title")
    def course_name(self, obj):
        return obj.assignment.course

    def changelist_view(self, request, extra_context=None):
        courses = Course.objects.order_by("title").prefetch_related("assignments__stages")
        return super().changelist_view(request, {"course_tree": courses})


@admin.register(Enrollment)
class EnrollmentAdmin(FlexibleSearch, admin.ModelAdmin):
    list_display = ("course", "student", "created_at")
    search_fields = ("course__title", "student__username", "student__first_name", "student__last_name")


@admin.register(Attempt)
class AttemptAdmin(FlexibleSearch, admin.ModelAdmin):
    list_display = ("student", "stage", "version", "created_at")
    search_fields = ("student__username", "stage__title", "stage__assignment__title", "stage__assignment__course__title")


@admin.register(Review)
class ReviewAdmin(FlexibleSearch, admin.ModelAdmin):
    list_display = ("work", "decision", "points", "comment")
    search_fields = ("comment", "attempt__stage__title", "attempt__student__username")

    @admin.display(description="Баллы")
    def points(self, obj):
        return obj.total

    @admin.display(description="Работа")
    def work(self, obj):
        return f"{obj.attempt.student} · {obj.attempt.stage} · №{obj.attempt.version}"


@admin.register(TeacherInvite)
class TeacherInviteAdmin(admin.ModelAdmin):
    list_display = ("code", "used_at")
    readonly_fields = ("code", "used_at")
    search_fields = ("code",)


admin.site.site_header = "Проектная мастерская · Управление"
admin.site.site_title = "Администрирование мастерской"
admin.site.index_title = "Управление сайтом"



