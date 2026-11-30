"""Парная диагностика по первым версиям работ текущих участников курса."""
import csv
from statistics import mean, median

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils.crypto import salted_hmac

from .models import Attempt, Course, Stage

CRITERIA = ("error", "proof", "explanation")


def criteria(course):
    return (*CRITERIA, "revision") if course.editorial else CRITERIA


def build_report(course, entry, final):
    students = [member.student for member in course.enrollments.select_related("student").order_by("student_id")]
    attempts = Attempt.objects.filter(
        student_id__in=[student.pk for student in students], stage_id__in=[entry.pk, final.pk]
    ).select_related("review").defer("draft", "result", "evidence", "reasoning").order_by("version")
    first = {}
    for attempt in attempts:
        first.setdefault((attempt.student_id, attempt.stage_id), attempt)

    rows, gains = [], []
    full_marks = [[0, 0] for _ in criteria(course)]
    for student in students:
        pair = [first.get((student.pk, stage.pk)) for stage in (entry, final)]
        reviews = [getattr(attempt, "review", None) for attempt in pair]
        scores = [review.total if review else None for review in reviews]
        gain = None
        if all(reviews):
            gain = scores[1] - scores[0]
            gains.append(gain)
            for i, field in enumerate(criteria(course)):
                for j, review in enumerate(reviews):
                    full_marks[i][j] += getattr(review, field) == 2
        code = salted_hmac("pilot-participant", f"{course.pk}/{student.pk}").hexdigest()[:12]
        rows.append(dict(student=student, code=code, attempts=pair, reviews=reviews, scores=scores, gain=gain))
    paired = len(gains)
    return dict(rows=rows, paired=paired, total=len(rows), improved=sum(x > 0 for x in gains),
                unchanged=gains.count(0), declined=sum(x < 0 for x in gains),
                average=mean(gains) if paired else None, median=median(gains) if paired else None,
                full_marks=full_marks)


def export_report(course, entry, final, rows):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="pilot-{course.pk}-{entry.pk}-{final.pk}.csv"'
    response.write("\ufeff")
    writer = csv.writer(response, delimiter=";")
    headers = ["Код участника"]
    names = ["Соответствие задаче" if course.editorial else "Нашёл ошибку", "Проверка", "Объяснение"]
    if course.editorial:
        names.append("Исправление")
    for label in ("Вход", "Итог"):
        headers.extend(f"{label} — {name}" for name in ("Этап №", "Статус", *names, "Сумма"))
    writer.writerow([*headers, "Изменение"])
    for row in rows:
        values = ["P-" + row["code"]]
        for stage, attempt, review in zip((entry, final), row["attempts"], row["reviews"]):
            status = "Оценено" if review else ("На проверке" if attempt else "Нет сдачи")
            marks = [getattr(review, field) for field in criteria(course)] + [review.total] if review else [None] * (len(criteria(course)) + 1)
            values.extend([stage.pk, status, *marks])
        writer.writerow([*values, row["gain"]])
    return response


@login_required
def pilot_report(request, pk):
    courses = Course.objects.all() if request.user.is_superuser else Course.objects.filter(teacher=request.user)
    course = get_object_or_404(courses, pk=pk)
    stages = list(Stage.objects.filter(assignment__course=course).select_related("assignment").order_by("assignment_id", "number"))
    options = {str(stage.pk): stage for stage in stages}

    def selected(key, prefix):
        if key in request.GET:
            return options.get(request.GET[key])
        if course.editorial:
            return next((s for s in stages if s.lesson_type == key), None)
        return next((s for s in stages if s.assignment.title.startswith(prefix)), None)

    entry = selected("entry", "Входная работа · скорость набора")
    final = selected("final", "Итоговая работа · скорость передачи")
    context = dict(course=course, teacher=True, stages=stages, entry=entry, final=final)
    if entry and final and entry != final:
        report = build_report(course, entry, final)
        if request.GET.get("format") == "csv":
            return export_report(course, entry, final, report["rows"])
        context["report"] = report
    return render(request, "courses/pilot_report.html", context)
