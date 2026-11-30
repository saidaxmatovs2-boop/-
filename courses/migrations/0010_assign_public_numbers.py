from django.db import migrations


def assign_numbers(apps, schema_editor):
    User = apps.get_model("auth", "User")
    Number = apps.get_model("courses", "AccountNumber")
    Sequence = apps.get_model("courses", "NumberSequence")
    reserved = {"admin_demo":1, "teacher_demo":2, "student_demo":3}
    next_number = 101
    for user in User.objects.order_by("date_joined","pk"):
        number = reserved.get(user.username)
        if number is None:
            number = next_number
            next_number += 1
        Number.objects.create(user=user, number=number)
    Sequence.objects.update_or_create(pk=1, defaults={"next_number":next_number})


class Migration(migrations.Migration):
    dependencies = [("courses","0009_numbersequence_alter_coursenotice_assignment_and_more")]
    operations = [migrations.RunPython(assign_numbers, migrations.RunPython.noop)]
