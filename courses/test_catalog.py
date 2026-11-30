from contextlib import closing
from io import BytesIO
from tempfile import TemporaryDirectory
from django.contrib.auth.models import Group, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image
from .models import Assignment, Course, Enrollment, Stage


def picture_file():
    buffer = BytesIO()
    Image.new("RGB", (20, 20), "green").save(buffer, "PNG")
    return SimpleUploadedFile("cover.png", buffer.getvalue(), "image/png")


class CatalogTest(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        settings = override_settings(MEDIA_ROOT=directory.name)
        settings.enable()
        self.addCleanup(settings.disable)
        self.teacher = User.objects.create(username="teacher")
        self.teacher.groups.add(Group.objects.get_or_create(name="Учителя")[0])
        self.student = User.objects.create(username="student", first_name="Алия")
        self.student.groups.add(Group.objects.get_or_create(name="Ученики")[0])
        self.course = Course.objects.create(title="Школьный курс", teacher=self.teacher)
        Enrollment.objects.create(course=self.course, student=self.student)
        self.client.force_login(self.teacher)

    def test_cover_search_and_private_pictures(self):
        self.client.post(reverse("edit", args=["assignment", self.course.pk]), {
            "kind": "project", "title": "Школьная газета", "cover": picture_file()})
        item = Assignment.objects.get()
        self.assertTrue(item.cover)
        self.client.force_login(self.student)
        result = self.client.get(reverse("course", args=[self.course.pk]), {"kind":"project","q":"  шКОЛЬНАЯ   гАзЕта  ","layout":"list"})
        self.assertContains(result, item.title)
        address = reverse("picture", args=["cover", item.pk])
        with closing(self.client.get(address)) as response:
            self.assertEqual(response.status_code, 200)
        self.client.post(reverse("profile"), {"first_name":"Алия","last_name":"А.","avatar":picture_file()})
        avatar = reverse("picture", args=["avatar", self.student.pk])
        with closing(self.client.get(avatar)) as response:
            self.assertEqual(response.status_code, 200)
        self.client.force_login(User.objects.create(username="outsider"))
        self.assertEqual(self.client.get(address).status_code, 404)
        self.assertEqual(self.client.get(avatar).status_code, 404)

    def test_stage_permissions_and_moderator(self):
        item = Assignment.objects.create(course=self.course,title="Проект",kind="project")
        stage = Stage.objects.create(assignment=item, number=1, title="Проверка",instruction="Условие")
        url = reverse("delete_stage",args=[stage.pk])
        other = User.objects.create(username="other")
        other.groups.add(Group.objects.get(name="Учителя"))
        self.client.force_login(other)
        self.assertEqual(self.client.post(url).status_code,404)
        mod = User.objects.create(username="moderator")
        mod.groups.add(Group.objects.get(name="Модераторы"))
        self.client.force_login(mod)
        self.client.post(reverse("update_content",args=["course",self.course.pk]),{"title":"Новый курс","description":"Описание"})
        self.course.refresh_from_db()
        self.assertTrue(self.course.updated_at)
        self.assertEqual(self.course.description,"Описание")
        self.assertEqual(self.client.get(reverse("course",args=[self.course.pk])).status_code,404)
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(url).status_code,200)
        self.assertTrue(Stage.objects.filter(pk=stage.pk).exists())
        self.client.post(url)
        self.assertFalse(Stage.objects.filter(pk=stage.pk).exists())


