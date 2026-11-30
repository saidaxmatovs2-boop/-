import uuid
from .pictures import PictureField
from django.conf import settings
from django.db import models

User = settings.AUTH_USER_MODEL


class DatedRecord(models.Model):
    created_at = models.DateTimeField("Создано", null=True, editable=False)
    updated_at = models.DateTimeField("Изменено", null=True, editable=False)

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        from django.utils import timezone
        if self._state.adding:
            self.created_at = timezone.now()
        else:
            self.updated_at = timezone.now()
        super().save(*args, **kwargs)


class Course(DatedRecord):
    class Meta:
        verbose_name = "курс"
        verbose_name_plural = "Курсы"

    editorial = models.BooleanField("Проект школьной редакции", default=False, editable=False)
    open_enrollment = models.BooleanField("Свободное вступление", default=False)
    invite_token = models.UUIDField(default=uuid.uuid4, editable=False)
    description = models.TextField("Описание курса", blank=True)
    title = models.CharField("Название курса", max_length=180)
    teacher = models.ForeignKey(User, on_delete=models.PROTECT, verbose_name="Учитель")

    def __str__(self):
        return self.title


class Enrollment(DatedRecord):
    course = models.ForeignKey(Course, verbose_name="Курс", on_delete=models.CASCADE, related_name="enrollments")
    student = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Ученик")

    class Meta:
        verbose_name = "зачисление"
        verbose_name_plural = "Зачисления"
        unique_together = ("course", "student")


class Assignment(DatedRecord):
    class Meta:
        verbose_name = "задание или проект"
        verbose_name_plural = "Задания и проекты"

    image_lab = models.BooleanField("Практикум JPEG и PNG", default=False)
    cover = PictureField('Обложка', upload_to='covers/', blank=True)
    course = models.ForeignKey(Course, verbose_name="Курс", on_delete=models.CASCADE, related_name="assignments")
    title = models.CharField("Название задания", max_length=200)
    kind = models.CharField("Тип", max_length=10, choices=[("task", "Задание"), ("project", "Проект")])

    def __str__(self):
        return self.title


class Stage(DatedRecord):
    assignment = models.ForeignKey(Assignment, verbose_name="Задание или проект", on_delete=models.CASCADE, related_name="stages")
    number = models.PositiveSmallIntegerField("Номер этапа")
    title = models.CharField("Название этапа", max_length=200)
    lesson_type = models.CharField("Назначение этапа", max_length=12, blank=True, editable=False)
    hint = models.TextField("Подсказка после первой попытки", blank=True)
    instruction = models.TextField("Инструкция и учебный черновик")

    class Meta:
        verbose_name = "этап"
        verbose_name_plural = "Этапы"
        ordering = ["number"]
        unique_together = ("assignment", "number")

    def __str__(self):
        return self.title


class Attempt(DatedRecord):
    stage = models.ForeignKey(Stage, verbose_name="Этап", on_delete=models.CASCADE, related_name="attempts")
    student = models.ForeignKey(User, verbose_name="Ученик", on_delete=models.PROTECT)
    version = models.PositiveIntegerField("Версия")
    draft = models.TextField("Исходный ответ ИИ")
    evidence = models.TextField("Источник или описание проверки")
    result = models.TextField("Исправленный результат")
    reasoning = models.TextField("Что изменилось и почему")

    class Meta:
        verbose_name = "версия работы"
        verbose_name_plural = "Версии работ"
        ordering = ["student__username", "version"]
        unique_together = ("stage", "student", "version")


class Review(DatedRecord):
    class Meta:
        verbose_name = "отзыв"
        verbose_name_plural = "Отзывы"

    attempt = models.OneToOneField(Attempt, verbose_name="Версия работы", on_delete=models.CASCADE, related_name="review")
    scores = [(0, "0 — отсутствует"), (1, "1 — частично"), (2, "2 — полностью")]
    error = models.PositiveSmallIntegerField("Нашёл ошибку", choices=scores)
    proof = models.PositiveSmallIntegerField("Подтвердил проверкой", choices=scores)
    explanation = models.PositiveSmallIntegerField("Объяснил исправление", choices=scores)
    revision = models.PositiveSmallIntegerField("Качество исправления", choices=scores, null=True, blank=True)
    comment = models.TextField("Комментарий учителя")
    decision = models.CharField("Решение", max_length=8, choices=[("revise", "На доработку"), ("accepted", "Принято")])

    @property
    def total(self):
        return self.error + self.proof + self.explanation + (self.revision or 0)

    @property
    def maximum(self):
        return 6 if self.revision is None else 8

import secrets


def invitation_code():
    return secrets.token_urlsafe(16)


class TeacherInvite(models.Model):
    code = models.CharField("Код приглашения", max_length=80, unique=True, default=invitation_code)
    used_at = models.DateTimeField("Использован", null=True, blank=True, editable=False)

    class Meta:
        verbose_name = "приглашение учителя"
        verbose_name_plural = "Приглашения учителей"

    def __str__(self):
        return self.code

class UserPortrait(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="portrait")
    avatar = PictureField("Фото профиля", upload_to="avatars/", blank=True)


class CourseNotice(models.Model):
    recipient = models.ForeignKey(User, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    assignment = models.ForeignKey(Assignment, null=True, on_delete=models.CASCADE)
    stage = models.ForeignKey(Stage, null=True, on_delete=models.CASCADE)
    event = models.CharField(max_length=16)
    created_at = models.DateTimeField(auto_now_add=True)
    seen = models.BooleanField(default=False)

    class Meta:
        ordering = ["-pk"]
        indexes = [models.Index(fields=["recipient", "seen"])]


class AccountNumber(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="public_id")
    number = models.PositiveIntegerField("Публичный ID", unique=True)
    notices_enabled = models.BooleanField("Получать уведомления", default=True)

    class Meta:
        default_permissions = ()
        permissions = [("assign_public_id", "Назначать свободные публичные ID от 101")]


class NumberSequence(models.Model):
    next_number = models.PositiveIntegerField(default=101)

    class Meta:
        default_permissions = ()

