from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from .models import TeacherInvite


class AccountTests(TestCase):
    def test_student_account_preferences_and_password(self):
        signup = {"username": "sample", "first_name": "Аня", "last_name": "Р.", "password1": "MangoRiver#5378", "password2": "MangoRiver#5378"}
        self.client.post(reverse("signup"), signup)
        self.assertTrue(User.objects.get(username="sample").groups.filter(name="Ученики").exists())
        self.assertContains(self.client.get(reverse("profile")), "Настройки профиля")
        self.client.post(reverse("set_language"), {"language": "en", "next": "/profile/"})
        self.assertContains(self.client.get(reverse("profile")), "Profile settings")
        self.client.post(reverse("profile"), {"first_name": "Anna", "last_name": "R"})
        self.assertEqual(User.objects.get(username="sample").first_name, "Anna")
        self.client.post(reverse("password_change"), {"old_password": signup["password1"], "new_password1": "Juniper#8273river", "new_password2": "Juniper#8273river"})
        self.assertTrue(User.objects.get(username="sample").check_password("Juniper#8273river"))
        self.assertContains(self.client.get(reverse("profile")), "sample")

    def test_invitation_only_works_once(self):
        token = TeacherInvite.objects.create()
        fields = dict(username="testteacher", first_name="Test", last_name="Teacher", invite=token.code, password1="MangoRiver#5378", password2="MangoRiver#5378")
        self.client.post(reverse("signup"), fields)
        self.assertTrue(User.objects.get(username="testteacher").groups.filter(name="Учителя").exists())
        self.client.logout()
        fields["username"] = "second"
        self.client.post(reverse("signup"), fields)
        self.assertFalse(User.objects.filter(username="second").exists())

