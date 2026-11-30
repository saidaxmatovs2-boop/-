from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import AccountNumber, Assignment, Attempt, Course, CourseNotice, Enrollment, Review, Stage


@receiver(post_save, sender=Course)
@receiver(post_save, sender=Assignment)
@receiver(post_save, sender=Stage)
@receiver(post_save, sender=Review)
@receiver(post_save, sender=Attempt)
def notify_students(sender, instance, created, raw=False, **kwargs):
    if raw:
        return
    stage = assignment = None
    if sender is Course:
        if created:
            return
        course = instance
        event = "course_edit"
    elif sender is Assignment:
        assignment = instance
        course = assignment.course
        event = assignment.kind if created else "activity_edit"
    else:
        stage = instance if sender is Stage else instance.attempt.stage if sender is Review else instance.stage
        assignment = stage.assignment
        course = assignment.course
        if sender is Stage:
            event = "stage" if created else "stage_edit"
        elif sender is Review:
            event = "review" if created else "review_edit"
        else:
            event = "submission" if created else "submission_edit"
    if sender is Attempt:
        recipients = [course.teacher_id]
    else:
        members = Enrollment.objects.filter(course=course)
        if sender is Review:
            members = members.filter(student=instance.attempt.student)
        recipients = members.values_list("student_id", flat=True)
    enabled = AccountNumber.objects.filter(user_id__in=recipients, notices_enabled=True)
    CourseNotice.objects.bulk_create([CourseNotice(recipient_id=pk, course=course, assignment=assignment, stage=stage,event=event)
        for pk in enabled.values_list("user_id",flat=True)])
