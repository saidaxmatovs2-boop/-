from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from .models import Attempt, Course, Enrollment


class EditorialTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner")
        self.owner.groups.add(Group.objects.create(name="Учителя"))
        self.student = User.objects.create_user("pupil")
        self.student.groups.add(Group.objects.create(name="Ученики"))
        call_command("seed_editorial", teacher="owner", verbosity=0)
        call_command("seed_editorial", teacher="owner", verbosity=0)
        self.course = Course.objects.get(editorial=True)
        Enrollment.objects.create(course=self.course, student=self.student)
        self.stages = list(self.course.assignments.get().stages.all())
        self.client.force_login(self.student)

    def submit(self, i, version=0):
        return self.client.post(reverse("stage", args=[self.stages[i].pk]), {
            "draft": "Цитата", "evidence": "Протокол", "result": f"Совет {i}-{version}",
            "reasoning": "Обоснование", "previous_version": version})

    def test_lesson_to_report(self):
        entry, practice, final, memo = self.stages
        self.assertEqual(self.submit(3).status_code, 404)
        url = reverse("stage", args=[practice.pk])
        self.assertNotContains(self.client.get(url), practice.hint)
        self.submit(0)
        self.submit(1)
        self.assertContains(self.client.get(url), practice.hint)
        self.submit(1)
        self.assertEqual(practice.attempts.count(), 1)
        self.submit(1, 1)
        self.submit(2)
        self.assertContains(self.client.get(reverse("stage", args=[memo.pk])), "Совет 1-1")
        self.submit(3)
        self.assertEqual(Attempt.objects.count(), 5)
        self.client.force_login(self.owner)
        for stage, val in [(entry, 1), (final, 2)]:
            attempt = stage.attempts.get()
            review_url = reverse("edit", args=["review", attempt.pk])
            data = dict(error=val, proof=val, explanation=val, comment="Отзыв", decision="accepted")
            self.client.post(review_url, data)
            self.assertFalse(hasattr(stage.attempts.get(), "review"))
            self.client.post(review_url, {**data, "revision": val})
            self.assertEqual(stage.attempts.get().review.total, val * 4)
        report_url = reverse("pilot_report", args=[self.course.pk])
        report = self.client.get(report_url)
        self.assertEqual(report.context["report"]["average"], 4)
        self.assertContains(self.client.get(report_url, {"format": "csv"}), "Итог — Исправление")
        outsider = User.objects.create_user("outsider")
        self.client.force_login(outsider)
        self.assertEqual(self.client.get(url).status_code, 404)
