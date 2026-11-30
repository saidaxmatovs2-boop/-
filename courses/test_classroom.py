from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse
from .models import Assignment, Attempt, Course, CourseNotice, Enrollment, Review, Stage


class ClassroomTests(TestCase):
    def setUp(self):
        self.teacher = User.objects.create(username="teacher")
        self.teacher.groups.add(Group.objects.create(name="Учителя"))
        self.student = User.objects.create(username="anna")
        self.peer = User.objects.create(username="other")
        pupils = Group.objects.create(name="Ученики")
        pupils.user_set.add(self.student,self.peer)
        self.course = Course.objects.create(teacher=self.teacher,title="Курс")
        self.client.force_login(self.student)

    def test_join_remove_and_suggestions(self):
        join = reverse("join_course", args=[self.course.pk])
        self.assertEqual(self.client.post(join).status_code,404)
        self.assertEqual(self.client.post(join+"?invite="+str(self.course.invite_token)).status_code,302)
        self.assertEqual(self.client.post(reverse("change_member",args=[self.course.pk]), {"student":self.peer.pk}).status_code,404)
        self.assertEqual(self.client.get(reverse("suggestions"),{"scope":"candidates","course":self.course.pk,"q":"other"}).status_code,404)
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse("suggestions"),{"scope":"candidates","course":self.course.pk,"q":" Oth "}).json()["items"][0]["value"],self.peer.pk)
        self.client.post(reverse("change_member",args=[self.course.pk]),{"action":"remove","student":self.student.pk})
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse("grades",args=[self.course.pk])).status_code,404)
        self.course.open_enrollment=True
        self.course.save()
        self.assertEqual(self.client.post(join).status_code,302)

    def test_gradebook_and_notifications(self):
        for student in (self.student,self.peer):
            Enrollment.objects.create(student=student,course=self.course)
        activity=Assignment.objects.create(course=self.course,title="Проект",kind="project")
        stage=Stage.objects.create(assignment=activity,title="Этап",number=1)
        attempt=Attempt.objects.create(stage=stage,student=self.student,version=1)
        Review.objects.create(attempt=attempt,error=2,proof=2,explanation=1,decision="accepted",comment="Исправлено")
        self.assertEqual(CourseNotice.objects.filter(recipient=self.student).count(),3)
        self.assertEqual(CourseNotice.objects.filter(recipient=self.peer).count(),2)
        url=reverse("grades",args=[self.course.pk])
        self.assertContains(self.client.get(url),"5/6")
        self.client.force_login(self.peer)
        self.assertNotContains(self.client.get(url),"5/6")
        self.assertContains(self.client.get(url),"Не сдано")
        self.client.force_login(self.teacher)
        self.assertContains(self.client.get(url),"Не сдано")
        self.assertContains(self.client.get(url),"5/6")
