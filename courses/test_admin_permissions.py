from django.contrib.auth.models import Group, Permission, User
from django.test import TestCase
from django.urls import reverse


class PermissionEditorTests(TestCase):
    def test_grant_and_revoke_through_group_and_user_forms(self):
        admin = User.objects.create_superuser("owner")
        staff = User.objects.create_user("staff", is_staff=True)
        group = Group.objects.create(name="Читатели")
        staff.groups.add(group)
        permission = Permission.objects.get(content_type__app_label="courses", codename="view_course")
        self.client.force_login(admin)
        group_url = reverse("admin:auth_group_change", args=[group.pk])
        user_url = reverse("admin:auth_user_change", args=[staff.pk])
        page = self.client.get(group_url)
        self.assertContains(page, "Что разрешает?")
        self.assertContains(page, 'type="checkbox"')
        self.assertEqual(self.client.post(group_url, {"name": group.name, "permissions": [permission.pk]}).status_code, 302)
        self.assertContains(self.client.get(user_url), "Просматривать курсы")
        change = {"username": staff.username, "groups":[group.pk], "is_staff":"on", "is_active":"on",
                  "date_joined_0":"2026-01-01", "date_joined_1":"12:00:00"}
        self.assertEqual(self.client.post(user_url, {**change, "user_permissions":[permission.pk]}).status_code, 302)
        self.assertTrue(staff.user_permissions.filter(pk=permission.pk).exists())
        self.assertEqual(self.client.post(user_url, change).status_code, 302)
        self.assertFalse(staff.user_permissions.filter(pk=permission.pk).exists())
        self.client.force_login(staff)
        courses = reverse("admin:courses_course_changelist")
        self.assertEqual(self.client.get(courses).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin:courses_course_add")).status_code, 403)
        self.client.force_login(admin)
        self.assertEqual(self.client.post(group_url, {"name":group.name}).status_code, 302)
        self.client.force_login(staff)
        self.assertEqual(self.client.get(courses).status_code, 403)
