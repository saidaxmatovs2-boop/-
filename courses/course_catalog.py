from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .forms import AssignmentForm, CourseForm, StageForm
from .models import Assignment, Attempt, Course, Stage, UserPortrait
from .search import search_words


def moderator(user):
    return user.is_superuser or user.groups.filter(name="Модераторы").exists()


def editable_courses(user):
    if moderator(user):
        return Course.objects.all()
    return Course.objects.filter(teacher=user, teacher__groups__name="Учителя")


def catalog(request, course, instructor):
    group = request.GET.get("kind", "task")
    kind = group if group in ("task", "project") else "task"
    query = request.GET.get("q", "")
    assignments = search_words(course.assignments.filter(kind=kind), query, ["title"])
    items = list(assignments.prefetch_related("stages"))
    attempts = Attempt.objects.filter(stage__assignment__in=items).select_related("review", "stage").order_by("-version")
    if not instructor:
        attempts = attempts.filter(student=request.user)
    states = {}
    latest = set()
    for attempt in attempts:
        key = (attempt.stage_id, attempt.student_id)
        if key not in latest:
            latest.add(key)
            decision = getattr(getattr(attempt, "review", None), "decision", "waiting")
            states.setdefault(attempt.stage.assignment_id, []).append(decision)
    for item in items:
        values = states.get(item.pk, [])
        item.status = next((s for s in ("waiting", "revise", "accepted") if s in values), "empty")
    sort = request.GET.get("sort", "name")
    desc = request.GET.get("order") == "desc"
    keys = {"name": lambda a: a.title.casefold(), "state": lambda a: (a.status, a.title.casefold()),
            "created": lambda a: a.created_at.timestamp() if a.created_at else 0,
            "modified": lambda a: (a.updated_at or a.created_at).timestamp() if a.updated_at or a.created_at else 0}
    items.sort(key=keys.get(sort, keys["name"]), reverse=desc)
    people = course.enrollments.select_related("student__portrait") if instructor else course.enrollments.none()
    people = search_words(people, request.GET.get("person", ""), ["student__username", "student__first_name", "student__last_name"])
    return render(request, "courses/course_detail.html", {"course": course, "items": items, "teacher": instructor,
        "people": people, "kind": kind, "sort": sort, "query": query, "desc": desc,
        "layout": request.GET.get("layout", "cards")})


@login_required
def moderation(request):
    if not moderator(request.user):
        raise Http404
    courses = search_words(Course.objects.prefetch_related("assignments__stages"), request.GET.get("q", ""), ["title"])
    return render(request, "courses/moderation.html", {"courses": courses})


@login_required
@transaction.atomic
def update_content(request, kind, pk):
    owned = editable_courses(request.user)
    choices = {"course": (owned, CourseForm), "assignment": (Assignment.objects.filter(course__in=owned), AssignmentForm),
               "stage": (Stage.objects.filter(assignment__course__in=owned), StageForm)}
    if kind not in choices:
        raise Http404
    records, form_class = choices[kind]
    item = get_object_or_404(records, pk=pk)
    form = form_class(request.POST if request.method == "POST" else None, request.FILES or None, instance=item)
    if request.method == "POST" and form.is_valid():
        if kind == "stage" and (not item.number or item.assignment.stages.exclude(pk=pk).filter(number=item.number).exists()):
            form.add_error("number", "Укажите свободный положительный номер.")
        else:
            if form.has_changed():
                form.save()
            if moderator(request.user):
                return redirect("moderation")
            return redirect(kind, pk=pk)
    return render(request, "courses/teacher_form.html", {"form": form, "heading": "Редактирование"})


@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def delete_stage(request, pk):
    stage = get_object_or_404(Stage, pk=pk, assignment__course__in=editable_courses(request.user))
    if request.method == "POST":
        assignment_id = stage.assignment_id
        stage.delete()
        return redirect("moderation") if moderator(request.user) else redirect("assignment", pk=assignment_id)
    return render(request, "courses/delete_stage.html", {"stage": stage, "count": stage.attempts.count()})


@login_required
def picture(request, kind, pk):
    if kind == "cover":
        from .views import courses_for
        assignments = Assignment.objects.all() if moderator(request.user) else Assignment.objects.filter(course__in=courses_for(request.user))
        field = get_object_or_404(assignments, pk=pk).cover
    elif kind == "avatar":
        if pk != request.user.pk and not request.user.is_superuser and not Course.objects.filter(teacher=request.user, enrollments__student_id=pk).exists() and not Course.objects.filter(enrollments__student=request.user).filter(enrollments__student_id=pk).exists():
            raise Http404
        field = get_object_or_404(UserPortrait, user_id=pk).avatar
    else:
        raise Http404
    if not field:
        raise Http404
    response = FileResponse(field.open("rb"), content_type="image/webp")
    response["Cache-Control"] = "private, no-store"
    return response

