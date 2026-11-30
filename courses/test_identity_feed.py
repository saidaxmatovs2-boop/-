from django.contrib.auth.models import Group, Permission, User
from django.test import TestCase
from django.urls import reverse
from .models import AccountNumber, Assignment, Course, CourseNotice, Enrollment
from .public_ids import people_search


class IdentityFeedTests(TestCase):
    def test_numbers_and_delegation(self):
        person = User.objects.create_user("alice")
        digits = User.objects.create_user("101")
        self.assertEqual(person.public_id.number,101)
        self.assertEqual(list(people_search(User.objects.all(),"101")), [person,digits])
        self.assertEqual(list(people_search(User.objects.all(),"ID 101")), [person])
        url = reverse("change_number")
        self.client.force_login(digits)
        self.assertEqual(self.client.post(url,{"current":101,"number":200}).status_code,403)
        permission = Permission.objects.get(codename="assign_public_id")
        group = Group.objects.create(name="Редакторы номеров")
        group.permissions.add(permission)
        digits.groups.add(group)
        for number in (1,102):
            self.client.post(url,{"current":101,"number":number})
            self.assertTrue(AccountNumber.objects.filter(user=person,number=101).exists())
        self.client.post(url,{"current":101,"number":200})
        self.assertTrue(AccountNumber.objects.filter(user=person,number=200).exists())
        self.assertEqual(User.objects.create_user("next").public_id.number,103)

    def test_admin_creates_reserved_id_and_group(self):
        admin = User.objects.create_superuser("owner")
        self.client.force_login(admin)
        group = Group.objects.create(name="Группа")
        response = self.client.post(reverse("admin:auth_user_add"),{"username":"chosen","requested_number":"17",
            "groups":[group.pk],"usable_password":"true","password1":"PineBranch!34901","password2":"PineBranch!34901"})
        self.assertEqual(response.status_code,302)
        chosen = User.objects.get(username="chosen")
        self.assertEqual(chosen.public_id.number,17)
        self.assertTrue(chosen.groups.filter(pk=group.pk).exists())

    def test_cursor_mute_and_private_actions(self):
        teacher = User.objects.create_user("teacher")
        me = User.objects.create_user("pupil")
        other = User.objects.create_user("peer")
        course = Course.objects.create(title="Курс",teacher=teacher)
        for user in (me,other):
            Enrollment.objects.create(course=course,student=user)
        for i in range(23):
            Assignment.objects.create(course=course,title=str(i),kind="task")
        self.client.force_login(me)
        url = reverse("notices")
        first = self.client.get(url)
        self.assertEqual(len(first.context["rows"]),20)
        batch = self.client.get(url,{"before":first.context["next_cursor"],"fragment":1})
        self.assertEqual(len(batch.context["rows"]),3)
        ids=[first.context["rows"][0].pk,CourseNotice.objects.filter(recipient=other).first().pk]
        self.assertEqual(self.client.post(url,{"action":"seen","ids":ids}).json()["unread"],22)
        self.client.post(url,{"action":"delete_selected","ids":ids})
        self.assertEqual(CourseNotice.objects.filter(recipient=other,seen=False).count(),23)
        self.assertEqual(self.client.post(url,{"action":"delete_all"}).status_code,400)
        self.client.post(url,{"action":"read_all","confirm":"yes"})
        self.assertFalse(CourseNotice.objects.filter(recipient=me,seen=False).exists())
        self.client.post(url,{"action":"toggle","enable":"0"})
        course.title="Новый курс"
        course.save()
        self.assertFalse(CourseNotice.objects.filter(recipient=me,event="course_edit").exists())
        self.client.post(url,{"action":"delete_all","confirm":"yes"})
        self.assertFalse(CourseNotice.objects.filter(recipient=me).exists())
