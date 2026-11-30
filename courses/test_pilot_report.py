import csv

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Assignment, Attempt, Course, Enrollment, Review, Stage


class PilotReportTests(TestCase):
    def setUp(self):
        users = get_user_model().objects
        self.owner = users.create_user("owner")
        self.course = Course.objects.create(title="Информатика", teacher=self.owner)
        work = Assignment.objects.create(course=self.course, title="Диагностика", kind="task")
        self.entry, self.final = [Stage.objects.create(assignment=work, title=str(i), number=i) for i in (1, 2)]
        self.students = [users.create_user(name) for name in ("first_student", "second_student", "third_student")]
        for student in self.students:
            Enrollment.objects.create(course=self.course, student=student)
        self.url = reverse("pilot_report", args=[self.course.pk])
        self.params = {"entry": self.entry.pk, "final": self.final.pk}
        self.client.force_login(self.owner)

    def submit(self, index, stage, marks, version=1):
        attempt = Attempt.objects.create(student=self.students[index], stage=stage, version=version)
        if marks:
            Review.objects.create(attempt=attempt, error=marks[0], proof=marks[1], explanation=marks[2], decision="accepted")

    def test_paired_results_and_export(self):
        self.submit(0, self.entry, (0, 1, 1))
        self.submit(0, self.entry, (2, 2, 2), version=2)
        self.submit(0, self.final, (1, 2, 2))
        self.submit(1, self.entry, (2, 1, 1))
        self.submit(1, self.final, (1, 2, 1))
        self.submit(2, self.entry, (1, 1, 1))
        self.submit(2, self.final, None)
        page = self.client.get(self.url, self.params)
        result = page.context["report"]
        self.assertEqual((result["paired"], result["total"], result["average"]), (2, 3, 1.5))
        self.assertEqual(result["full_marks"], [[1, 0], [0, 2], [0, 1]])
        content = self.client.get(self.url, {**self.params, "format": "csv"}).content.decode("utf-8-sig")
        self.assertNotIn("first_student", content)
        rows = list(csv.reader(content.splitlines(), delimiter=";"))
        self.assertEqual([row[-1] for row in rows[1:]], ["3", "0", ""])
        self.assertIn("На проверке", rows[-1])

    def test_missing_and_zero(self):
        self.submit(0, self.entry, (0, 0, 0))
        result = self.client.get(self.url, self.params).context["report"]
        self.assertIsNone(result["average"])
        self.assertEqual(result["rows"][0]["scores"], [0, None])

    def test_course_scope(self):
        other = Course.objects.create(title="Другой курс", teacher=self.owner)
        work = Assignment.objects.create(course=other, title="Другое задание", kind="task")
        foreign = Stage.objects.create(assignment=work, title="Другой этап", number=1)
        for stage in (self.entry, foreign):
            page = self.client.get(self.url, {**self.params, "final": stage.pk, "format": "csv"})
            self.assertNotIn("Content-Disposition", page)
        self.client.force_login(self.students[0])
        self.assertEqual(self.client.get(self.url, {**self.params, "format": "csv"}).status_code, 404)
