import secrets

from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from django.db import transaction
from courses.models import Assignment, Attempt, Course, Enrollment, Review, Stage


class Command(BaseCommand):
    help = "Подготовить учебные роли, примеры и демонстрационные версии"

    @transaction.atomic
    def handle(self, *args, **options):
        accounts = {}
        credentials = []
        for name, role in [("admin_demo", None), ("teacher_demo", "Учителя"), ("student_demo", "Ученики")]:
            user = User.objects.filter(username=name).first()
            created = user is None
            if created:
                user = User(username=name)
                user.requested_public_number = {"admin_demo": 1, "teacher_demo": 2, "student_demo": 3}[name]
            accounts[name] = user
            if created:
                password = secrets.token_urlsafe(12)
                user.set_password(password)
                user.is_staff = user.is_superuser = role is None
                user.save()
                if role:
                    group, _ = Group.objects.get_or_create(name=role)
                    user.groups.add(group)
                credentials.append(f"{name}  {password}")
        course, _ = Course.objects.get_or_create(title="ИИ в школьном проекте", teacher=accounts["teacher_demo"])
        student = accounts["student_demo"]
        Enrollment.objects.get_or_create(course=course, student=student)
        activities = [
            ("Входная проверка · порог скидки", "task", [
                ("Проверить условие скидки", "Магазин даёт скидку 10 % от 5 000 ₸. Черновик ИИ применяет её только при сумме больше 5 000 ₸. Подберите три суммы около границы, рассчитайте итог и исправьте правило.")]),
            ("Как выбрать формат изображения для школьного сайта", "project", [
                ("Получить черновик памятки", "Учебный ответ ИИ: «JPEG подходит для логотипа с прозрачным фоном». Выделите спорное утверждение, запишите первый вариант памятки и способ проверки."),
                ("Проверить рекомендации", "Экспортируйте один логотип с прозрачностью в JPEG и PNG. Поместите оба файла на цветной фон. Запишите наблюдения и укажите, какой совет следует исправить."),
                ("Сдать исправленную памятку", "Сформулируйте памятку для редактора школьного сайта. Обоснуйте выбор формата результатом опыта. После отзыва учителя отправьте новую версию.")]),
            ("Итоговая проверка · порог доставки", "task", [
                ("Проверить условие доставки", "Бесплатная доставка действует при сумме от 8 000 ₸. ИИ начисляет плату при сумме меньше или равной 8 000 ₸. Проверьте три заказа около границы и объясните исправление.")])]
        for title, kind, stages in activities:
            task, _ = Assignment.objects.get_or_create(course=course, title=title, defaults={"kind": kind, "image_lab": kind == "project"})
            for number, (name, instruction) in enumerate(stages, 1):
                stage, _ = Stage.objects.get_or_create(assignment=task, number=number, defaults={"title": name, "instruction": instruction})
            if kind == "project":
                for version, evidence, explanation, decision, scores, comment in [
                    (1, "Сравнил два экспорта.", "Выбрал PNG для логотипа.", "revise", (2, 1, 1), "Укажи, что произошло с фоном после экспорта."),
                    (2, "На синей подложке PNG сохранил прозрачные области. У JPEG вокруг знака появился белый прямоугольник.", "У JPEG нет прозрачности. Для логотипа на меняющемся фоне выбираю PNG.", "accepted", (2, 2, 2), "Вывод подтверждён сравнением файлов.")]:
                    attempt, _ = Attempt.objects.get_or_create(stage=stage, student=student, version=version, defaults={"draft": "JPEG подходит для логотипа с прозрачным фоном.", "evidence": evidence, "result": "Используйте PNG." if version == 1 else "Экспортируйте логотип в PNG с прозрачностью и проверьте его на фоне страницы.", "reasoning": explanation})
                    Review.objects.get_or_create(attempt=attempt, defaults=dict(zip(("error", "proof", "explanation"), scores), comment=comment, decision=decision))
        for entry in credentials:
            self.stdout.write(entry)


