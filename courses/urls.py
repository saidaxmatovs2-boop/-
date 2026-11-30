from django.urls import path
from . import views, accounts
from django.contrib.auth.views import PasswordChangeView, PasswordChangeDoneView
from django.views.i18n import set_language
from django.urls import reverse_lazy

from . import course_catalog, pilot_report

from . import classroom, notice_feed

from .public_ids import change_number

urlpatterns = [
    path("courses/<int:pk>/pilot/", pilot_report.pilot_report, name="pilot_report"),
    path("profile/public-id/", change_number, name="change_number"),
    path("courses/<int:pk>/members/", classroom.members, name="members"),
    path("courses/<int:pk>/members/change/", classroom.change_member, name="change_member"),
    path("courses/<int:pk>/join/", classroom.join_course, name="join_course"),
    path("courses/<int:pk>/grades/", classroom.grades, name="grades"),
    path("notices/", notice_feed.feed, name="notices"),
    path("suggestions/", classroom.suggestions, name="suggestions"),
    path("moderation/", course_catalog.moderation, name="moderation"),
    path("content/<str:kind>/<int:pk>/edit/", course_catalog.update_content, name="update_content"),
    path("stages/<int:pk>/delete/", course_catalog.delete_stage, name="delete_stage"),
    path("pictures/<str:kind>/<int:pk>/", course_catalog.picture, name="picture"),
    path("language/", set_language, name="set_language"),
    path("profile/", accounts.profile, name="profile"),
    path("register/", accounts.signup, name="signup"),
    path("profile/password/", PasswordChangeView.as_view(template_name="registration/password.html", success_url=reverse_lazy("password_done")), name="password_change"),
    path("profile/password/done/", PasswordChangeDoneView.as_view(template_name="registration/password_done.html"), name="password_done"),
    path('lab/', views.lab, name='lab'),
    path("", views.home, name="home"),
    path("courses/<int:pk>/", views.course, name="course"),
    path("assignments/<int:pk>/", views.assignment, name="assignment"),
    path("stages/<int:pk>/", views.stage, name="stage"),
    path("create/course/", views.edit, {"kind": "course"}, name="new_course"),
    path("edit/<str:kind>/<int:pk>/", views.edit, name="edit"),
]


