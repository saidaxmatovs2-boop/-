from django.db import migrations


def create_group(apps, schema_editor):
    apps.get_model("auth", "Group").objects.get_or_create(name="Модераторы")


class Migration(migrations.Migration):
    dependencies = [("courses", "0003_alter_assignment_options_alter_attempt_options_and_more")]
    operations = [migrations.RunPython(create_group, migrations.RunPython.noop)]
