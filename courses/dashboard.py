from django.core.paginator import Paginator
from django.db.models import OuterRef, Subquery
from django.shortcuts import render

from .search import search_words
from .models import Course, Assignment, Attempt, Stage


def dashboard(request, courses, instructor):
    public_courses = Course.objects.filter(open_enrollment=True).exclude(pk__in=courses) if not instructor else Course.objects.none()
    stages = Stage.objects.filter(assignment__course__in=courses).select_related("assignment__course")
    if instructor:
        pending = Attempt.objects.filter(stage__in=stages, review__isnull=True).select_related("stage", "student")
    else:
        latest = Attempt.objects.filter(stage_id=OuterRef("pk"), student=request.user).order_by("-version")
        stages = stages.annotate(last_version=Subquery(latest.values("version")[:1]),
                                 decision=Subquery(latest.values("review__decision")[:1]))
        pending = stages.filter(decision="revise")
    query = request.GET.get("q", "")
    matches = search_words(stages, query, ["title", "assignment__title", "assignment__course__title"])[:40] if query.strip() else []
    activities = search_words(Assignment.objects.filter(course__in=courses), query, ["title", "course__title"])[:40] if query.strip() else []
    courses = search_words(courses, query, ["title", "description", "teacher__username", "teacher__first_name", "teacher__last_name"])
    return render(request, "courses/dashboard.html", {
        "public_courses": search_words(public_courses, query, ["title"]), "activities": activities, "matches": matches, "courses": courses.order_by("-editorial", "pk"), "teacher": instructor, "pending": Paginator(pending.order_by("pk"), 8).get_page(request.GET.get("page")),
        "upcoming": [] if instructor else stages.filter(last_version__isnull=True).order_by("assignment_id", "number")[:4],
    })
