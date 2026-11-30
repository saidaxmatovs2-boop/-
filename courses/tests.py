from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse
from .models import Assignment, Attempt, Course, Enrollment, Stage


class WorkshopTest(TestCase):
    def test_course_submission_revision_and_permissions(self):
        teacher = User.objects.create_user("teacher")
        student = User.objects.create_user("student")
        other = User.objects.create_user("other")
        teacher.groups.add(Group.objects.create(name="Учителя"))
        students = Group.objects.create(name="Ученики")
        student.groups.add(students)
        other.groups.add(students)

        self.client.force_login(teacher)
        self.client.post(reverse("new_course"), {"title": "Курс"})
        course = Course.objects.get()
        self.client.post(reverse("edit", args=["enroll", course.pk]), {"student": student.pk})
        self.client.post(reverse("edit", args=["assignment", course.pk]), {"title": "Памятка", "kind": "project"})
        task = Assignment.objects.get()
        self.client.post(reverse("edit", args=["stage", task.pk]), {"number": 1, "title": "Проверка", "instruction": "Сравнить форматы"})
        stage = Stage.objects.get()
        url = reverse("stage", args=[stage.pk])
        response = {"draft": "JPEG", "evidence": "Экспорт", "result": "PNG", "reasoning": "Прозрачность"}
        grade = {"error": 2, "proof": 1, "explanation": 1, "comment": "Добавьте наблюдение", "decision": "revise"}
        self.client.force_login(student)
        self.assertEqual(self.client.post(url, response).status_code, 302)
        first = Attempt.objects.get()
        self.assertEqual(self.client.post(url, response).status_code, 404)
        review = reverse("edit", args=["review", first.pk])
        self.assertEqual(self.client.post(review, grade).status_code, 404)
        self.client.force_login(other)
        self.assertEqual(self.client.get(url).status_code, 404)
        Enrollment.objects.create(student=other, course=course)
        self.assertNotContains(self.client.get(url), "Прозрачность")
        self.client.force_login(teacher)
        self.assertEqual(self.client.post(review, grade).status_code, 302)
        self.client.force_login(student)
        self.assertContains(self.client.get(url), "Добавьте наблюдение")
        response["reasoning"] = "Прозрачность сохранена в PNG"
        self.assertEqual(self.client.post(url, response).status_code, 302)
        second = Attempt.objects.get(version=2)
        self.client.force_login(teacher)
        grade.update(proof=2, explanation=2, decision="accepted")
        self.client.post(reverse("edit", args=["review", second.pk]), grade)
        self.client.force_login(student)
        self.assertContains(self.client.get(url), "6/6")
        self.assertContains(self.client.get(url), "4/6")
        self.assertEqual(self.client.post(url, response).status_code, 404)
