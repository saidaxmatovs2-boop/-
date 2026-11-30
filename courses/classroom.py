from secrets import compare_digest

from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db import transaction
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .models import Assignment, Attempt, Course, CourseNotice, Enrollment, Stage
from .search import search_words
from .public_ids import people_search
from .views import courses_for, teacher


def student_account(user):
    return user.groups.filter(name="Ученики").exists()


def managed_course(user, pk):
    courses = Course.objects.all() if user.is_superuser else Course.objects.filter(teacher=user, teacher__groups__name="Учителя")
    return get_object_or_404(courses, pk=pk)


@login_required
def members(request, pk):
    course = get_object_or_404(Course if request.user.is_superuser else courses_for(request.user), pk=pk)
    instructor = request.user.is_superuser or course.teacher_id == request.user.pk
    roster = people_search(course.enrollments.select_related("student__portrait","student__public_id"), request.GET.get("q", ""), "student__")
    return render(request, "courses/members.html", {"course":course, "teacher":instructor, "roster":roster,
        "invite_url":request.build_absolute_uri(reverse("join_course", args=[pk]) + "?invite=" + str(course.invite_token))})


@login_required
@require_POST
@transaction.atomic
def change_member(request, pk):
    course = managed_course(request.user, pk)
    if not request.POST.get("student","").isdecimal():
        raise Http404
    if request.POST.get("action") == "remove":
        enrollment = get_object_or_404(course.enrollments, student_id=request.POST["student"])
        CourseNotice.objects.filter(course=course, recipient_id=enrollment.student_id).delete()
        enrollment.delete()
    else:
        person = get_object_or_404(User, pk=request.POST.get("student") or 0, groups__name="Ученики", is_active=True)
        Enrollment.objects.get_or_create(course=course, student=person)
    return redirect("members", pk=pk)


@login_required
@transaction.atomic
def join_course(request, pk):
    if not student_account(request.user):
        raise Http404
    course = get_object_or_404(Course, pk=pk)
    if course.enrollments.filter(student=request.user).exists():
        return redirect("course", pk=pk)
    token = request.GET.get("invite", "")
    if not course.open_enrollment and not compare_digest(str(course.invite_token).encode(), token.encode()):
        raise Http404
    if request.method == "POST":
        Enrollment.objects.get_or_create(student=request.user, course=course)
        return redirect("course", pk=pk)
    return render(request, "courses/join_course.html", {"course":course})


@login_required
def grades(request, pk):
    course = get_object_or_404(courses_for(request.user), pk=pk)
    instructor = teacher(request.user)
    members = course.enrollments.select_related("student").order_by("student__username")
    if not instructor:
        members = members.filter(student=request.user)
    if instructor:
        members = people_search(members, request.GET.get("q",""), "student__")
    page = Paginator(members, 15).get_page(request.GET.get("page"))
    students = [member.student for member in page]
    assignments = list(course.assignments.prefetch_related("stages").order_by("pk"))
    latest = {}
    for answer in Attempt.objects.filter(student__in=students, stage__assignment__course=course).select_related("review").order_by("version"):
        latest[answer.student_id, answer.stage_id] = answer
    rows = []
    for person in students:
        activities = []
        for activity in assignments:
            stages = [(stage, latest.get((person.pk,stage.pk))) for stage in activity.stages.all()]
            activities.append((activity, stages))
        rows.append((person, activities))
    return render(request, "courses/grades.html", {"course":course, "teacher":instructor, "rows":rows, "page":page})


@login_required
def suggestions(request):
    term = request.GET.get("q","").strip()
    if not term:
        return JsonResponse({"items":[]})
    scope = request.GET.get("scope","home")
    pk = request.GET.get("course")
    if pk and not pk.isdecimal():
        raise Http404
    rows = []
    if scope == "admin":
        from django.contrib import admin
        if not (request.user.is_active and request.user.is_staff):
            raise Http404
        model_key = request.GET.get("model")
        for model, panel in admin.site._registry.items():
            if model._meta.label_lower == model_key and panel.has_view_permission(request):
                found, distinct = panel.get_search_results(request, panel.get_queryset(request), term)
                for obj in found.distinct()[:10]:
                    rows.append({"name": str(obj), "detail":str(model._meta.verbose_name), "url":reverse(f"admin:{model._meta.app_label}_{model._meta.model_name}_change",args=[obj.pk])})
                break
    elif scope == "moderation":
        from .course_catalog import moderator
        if not moderator(request.user):
            raise Http404
        for c in search_words(Course.objects.all(),term,["title"])[:10]:
            rows.append({"name":c.title,"detail":c.title,"value":c.pk})
    elif scope in ("candidates","members"):
        course = managed_course(request.user, pk) if scope == "candidates" else get_object_or_404(Course if request.user.is_superuser else courses_for(request.user), pk=pk)
        users = User.objects.filter(groups__name="Ученики", is_active=True)
        ids = course.enrollments.values("student_id")
        users = users.exclude(pk__in=ids) if scope == "candidates" else users.filter(pk__in=ids)
        for u in people_search(users.select_related("public_id").order_by("username"), term)[:10]:
            rows.append({"name":u.get_full_name() or u.username, "detail":f"{u.username} · #{u.public_id.number}", "search":f"#{u.public_id.number}", "value":u.pk})
    else:
        courses = courses_for(request.user)
        if pk:
            courses = courses.filter(pk=pk)
        if scope == "home":
            for c in search_words(courses,term,["title","description"])[:5]:
                rows.append({"name":c.title,"detail":c.teacher.get_username(),"url":reverse("course",args=[c.pk])})
        activities = Assignment.objects.filter(course__in=courses)
        if scope in ("task","project"):
            activities = activities.filter(kind=scope)
        for a in search_words(activities.select_related("course"),term,["title","course__title"])[:8]:
            rows.append({"name":a.title,"detail":a.course.title,"url":reverse("assignment",args=[a.pk])})
        if scope == "home":
            for s in search_words(Stage.objects.filter(assignment__course__in=courses).select_related("assignment"),term,["title"])[:4]:
                rows.append({"name":s.title,"detail":s.assignment.title,"url":reverse("stage",args=[s.pk])})
    return JsonResponse({"items":rows})



