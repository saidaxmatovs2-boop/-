from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods
from .models import CourseNotice

TITLES = {
    "task": ("Новое задание","New assignment"), "project": ("Новый проект","New project"),
    "stage": ("Добавлен этап","New stage"), "stage_edit": ("Условия этапа изменены","Stage updated"),
    "activity_edit": ("Учебный материал изменён","Activity updated"), "course_edit": ("Курс обновлён","Course updated"),
    "review": ("Учитель оставил отзыв","Teacher feedback"), "review_edit": ("Оценка или отзыв обновлены","Feedback updated"),
    "submission": ("Получена версия работы","New submission"), "submission_edit": ("Работа обновлена","Submission updated"),
}


def inbox(user):
    return CourseNotice.objects.filter(recipient=user).filter(Q(course__teacher=user) | Q(course__enrollments__student=user)).distinct()


@login_required
@require_http_methods(["GET","POST"])
def feed(request):
    items = inbox(request.user)
    if request.method == "POST":
        action = request.POST.get("action")
        ids = [int(value) for value in request.POST.getlist("ids") if value.isascii() and value.isdigit() and len(value)<19]
        if action == "seen":
            items.filter(pk__in=ids,seen=False).update(seen=True)
            return JsonResponse({"unread":items.filter(seen=False).count()})
        if action == "delete_selected":
            items.filter(pk__in=ids).delete()
        elif action in ("read_all","delete_all") and request.POST.get("confirm") == "yes":
            if action == "read_all":
                items.filter(seen=False).update(seen=True)
            else:
                items.delete()
        elif action == "toggle":
            profile = request.user.public_id
            profile.notices_enabled = request.POST.get("enable") == "1"
            profile.save(update_fields=["notices_enabled"])
        else:
            return HttpResponseBadRequest()
        return redirect("notices")
    before = request.GET.get("before","")
    if before and not (before.isascii() and before.isdigit() and len(before)<19):
        return HttpResponseBadRequest()
    query = items.filter(pk__lt=int(before)) if before else items
    batch = list(query.select_related("stage","course","assignment").order_by("-pk")[:21])
    rows = batch[:20]
    for n in rows:
        n.heading = TITLES.get(n.event, ("Обновление","Update"))[request.LANGUAGE_CODE == "en"]
    context = {"rows":rows,"next_cursor":rows[-1].pk if len(batch)>20 else None,
               "enabled":request.user.public_id.notices_enabled}
    return render(request, "courses/partials/notice_batch.html" if request.GET.get("fragment") else "courses/notices.html",context)
