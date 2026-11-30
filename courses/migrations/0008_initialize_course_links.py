import uuid
from django.db import migrations


def prepare(apps, schema_editor):
    Course = apps.get_model("courses","Course")
    for pk in Course.objects.values_list("pk",flat=True):
        Course.objects.filter(pk=pk).update(invite_token=uuid.uuid4())
    apps.get_model("courses","Assignment").objects.filter(title="Как выбрать формат изображения для школьного сайта",course__teacher__username="teacher_demo").update(image_lab=True)


class Migration(migrations.Migration):
    dependencies = [("courses","0007_assignment_image_lab")]
    operations = [migrations.RunPython(prepare,migrations.RunPython.noop)]
