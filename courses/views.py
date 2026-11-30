from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from .course_catalog import catalog, moderator
from .dashboard import dashboard
from .forms import AssignmentForm, AttemptForm, CourseForm, EnrollmentForm, ReviewForm, StageForm
from .models import Assignment, Attempt, Course, Review, Stage


def teacher(user):
    return user.groups.filter(name="Учителя").exists()


def courses_for(user):
    if teacher(user):
        return Course.objects.filter(teacher=user)
    return Course.objects.filter(enrollments__student=user, enrollments__student__groups__name="Ученики")


@login_required
def home(request):
    if request.user.is_superuser:
        return redirect("admin:index")
    if moderator(request.user):
        return redirect("moderation")
    return dashboard(request, courses_for(request.user), teacher(request.user))


@login_required
def course(request, pk):
    item = get_object_or_404(courses_for(request.user), pk=pk)
    return catalog(request, item, teacher(request.user))


@login_required
def assignment(request, pk):
    item = get_object_or_404(Assignment, course__in=courses_for(request.user), pk=pk)
    return render(request, "courses/assignment_stages.html", {"assignment": item, "teacher": teacher(request.user)})


@login_required
def stage(request, pk):
    item = get_object_or_404(Stage, assignment__course__in=courses_for(request.user), pk=pk)
    attempts = item.attempts.select_related("review", "student")
    instructor = teacher(request.user)
    if not instructor:
        attempts = attempts.filter(student=request.user)
    with transaction.atomic():
        last = attempts.order_by("-version").first()
        practice_retry = bool(last and item.hint and last.version == 1 and not hasattr(last, "review"))
        allowed = not instructor and (not last or practice_retry or getattr(getattr(last, "review", None), "decision", "") == "revise")
        form = AttemptForm(request.POST if request.method == "POST" else None) if allowed else None
        memo_ready = True
        if item.lesson_type == "memo" and not instructor:
            required = item.assignment.stages.filter(lesson_type__in=["entry", "practice", "final"])
            memo_ready = not required.exclude(attempts__student=request.user).exists()
            if not memo_ready:
                form, allowed = None, False
        if form and not form.is_bound and last:
            form.initial.update({key: getattr(last, key) for key in form.fields})
        if form and not form.is_bound and not last and item.lesson_type == "memo":
            previous = Attempt.objects.filter(student=request.user, stage__assignment=item.assignment,
                stage__number__lt=item.number).select_related("stage").order_by("stage__number", "-version")
            recommendations = {}
            for attempt in previous:
                recommendations.setdefault(attempt.stage.title, attempt.result)
            form.initial["result"] = "\n\n".join(f"{title}\n{text}" for title, text in recommendations.items())
        if request.method == "POST":
            if not allowed:
                raise Http404
            if item.lesson_type and request.POST.get("previous_version", "") != str(last.version if last else 0):
                return redirect("stage", pk=pk)
            if form.is_valid():
                answer = form.save(commit=False)
                answer.stage, answer.student = item, request.user
                answer.version = last.version + 1 if last else 1
                answer.save()
                return redirect("stage", pk=pk)
    return render(request, "courses/stage_submissions.html", {"stage": item, "attempts": attempts, "form": form, "teacher": instructor, "last": last, "memo_ready": memo_ready})


@login_required
@transaction.atomic
def edit(request, kind, pk=0):
    if not teacher(request.user):
        raise Http404
    owned = Course.objects.filter(teacher=request.user)
    data = request.POST if request.method == "POST" else None
    if kind == "course" and not pk:
        form, heading = CourseForm(data), "Новый курс"
        form.instance.teacher = request.user
    elif kind in ("assignment", "enroll"):
        parent = get_object_or_404(owned, pk=pk)
        if kind == "enroll" and request.method == "GET":
            return redirect("members", pk=pk)
        if kind == "assignment":
            form, heading = AssignmentForm(data, request.FILES or None), "Новое задание"
        else:
            form, heading = EnrollmentForm(data), "Зачислить ученика"
            form.fields["student"].label_from_instance = lambda student: f"{student.get_full_name()} ({student.username})".strip()
            form.fields["student"].queryset = User.objects.filter(groups__name="Ученики").exclude(pk__in=parent.enrollments.values("student"))
        form.instance.course = parent
    elif kind == "stage":
        parent = get_object_or_404(Assignment, pk=pk, course__in=owned)
        form, heading = StageForm(data), "Новый этап"
        form.instance.assignment = parent
        form.fields["number"].min_value = 1
    elif kind == "review":
        parent = get_object_or_404(Attempt, pk=pk, stage__assignment__course__in=owned)
        if Review.objects.filter(attempt=parent).exists():
            raise Http404
        form, heading = ReviewForm(data), "Оценить работу"
        if parent.stage.assignment.course.editorial:
            form.fields["revision"].required = True
            form.fields["error"].label = "Соответствие цели и аудитории"
            form.fields["explanation"].label = "Обоснование решения"
        else:
            del form.fields["revision"]
        form.instance.attempt = parent
    else:
        raise Http404
    if form.is_bound and form.is_valid():
        if kind == "stage" and (not form.cleaned_data["number"] or parent.stages.filter(number=form.cleaned_data["number"]).exists()):
            form.add_error("number", "Укажите свободный положительный номер.")
        else:
            saved = form.save()
            if kind == "review":
                return redirect("stage", pk=parent.stage_id)
            if kind in ("assignment", "stage"):
                return redirect("assignment", pk=saved.pk if kind == "assignment" else parent.pk)
            return redirect("course", pk=saved.pk if kind == "course" else parent.pk)
    return render(request, "courses/teacher_form.html", {"form": form, "heading": heading, "attempt": parent if kind == "review" else None})

@login_required
def lab(request):
    return render(request, 'courses/image_format_lab.html', {'formats': ['png', 'jpeg']})


