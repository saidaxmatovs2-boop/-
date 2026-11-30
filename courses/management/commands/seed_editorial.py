from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from courses.models import Assignment, Course, Enrollment, Stage

LESSONS = [
    ("entry", "Эмблема кружка", """Входная работа, 10 минут. Школьной редакции нужна эмблема на зелёной странице размером до 250 КБ.
Учебный черновик ИИ (авторская адаптация): «Сохраните эмблему в JPEG, чтобы зелёный фон просвечивал сквозь пустые участки».
Учебный протокол: JPEG — 105 КБ, вокруг эмблемы виден белый прямоугольник. PNG с прозрачностью — 140 КБ, в пустых участках виден фон страницы. Ширина одинакова.
Выберите спорный фрагмент. Сопоставьте оба условия с наблюдениями, напишите рекомендацию редактору и объясните свою правку.""", ""),
    ("practice", "Фото для репортажа", """Редактор просит снимок до 300 КБ с хорошо различимыми лицами.
Учебная адаптация ответа ИИ: «Всегда выбирайте самый маленький файл. Затем проверьте качество при размере показа».
Учебный протокол одной фотографии: А — 740 КБ, лица чёткие. Б — 215 КБ, лица чёткие. В — 42 КБ, на лицах крупные блоки.
Сохраните первую попытку. Откройте подсказку и отправьте уточнение отдельной попыткой. Укажите, какой совет вы приняли и какой исправили.""",
     "Сначала отбросьте файлы, превышающие лимит. Затем сравните лица на оставшихся снимках. Запишите конкретное наблюдение, которое меняет ваш выбор."),
    ("final", "Афиша выставки", """Итоговая работа, 10 минут. Для школьного сайта нужна афиша до 250 КБ с читаемым мелким текстом.
Учебный черновик ИИ (авторская адаптация): «Выбирайте JPEG для любой афиши: он всегда легче PNG при такой же читаемости».
Учебный протокол одной афиши при ширине 800 пикселей: JPEG — 190 КБ, помехи вокруг мелких букв. PNG — 170 КБ, буквы чёткие.
Самостоятельно выделите фрагмент, сопоставьте его с наблюдениями и обоими требованиями, дайте совет редактору и объясните решение.""", ""),
    ("memo", "Памятка для школьного редактора", """Соберите рекомендации для эмблемы, фотографии и афиши. В поле исправленного результата появятся последние сохранённые советы. Отредактируйте их в единую памятку для школьной редакции. Добавьте, что проверить перед публикацией. В остальных полях укажите исходное утверждение, самое важное наблюдение и причину своей главной правки.""", "")
]


class Command(BaseCommand):
    help = "Подготовить курс школьной редакции для указанного учителя"

    def add_arguments(self, parser):
        parser.add_argument("--teacher", default="teacher_demo")

    @transaction.atomic
    def handle(self, *args, **options):
        teacher = User.objects.filter(username=options["teacher"], groups__name="Учителя").first()
        if not teacher:
            raise CommandError("Укажите учителя через --teacher ЛОГИН или сначала выполните seed_demo.")
        course, _ = Course.objects.get_or_create(teacher=teacher, editorial=True, defaults={
            "title": "Памятка для школьной редакции", "open_enrollment": True,
            "description": "Проект для 9 класса. Проверьте учебные черновики ИИ и составьте памятку по выбору изображений."})
        project, _ = Assignment.objects.get_or_create(course=course, title="Изображения для школьного сайта", defaults={
            "kind": "project", "image_lab": True})
        for number, (role, title, instruction, hint) in enumerate(LESSONS, 1):
            Stage.objects.get_or_create(assignment=project, number=number, defaults={
                "lesson_type": role, "title": title, "instruction": instruction, "hint": hint})
        if teacher.username == "teacher_demo":
            student = User.objects.filter(username="student_demo", groups__name="Ученики").first()
            if student:
                Enrollment.objects.get_or_create(course=course, student=student)
        self.stdout.write(f"Курс готов: {course.title} (№ {course.pk}).")
