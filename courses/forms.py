from django import forms
from django.forms import modelform_factory
from .models import Assignment, Attempt, Course, Enrollment, Review, Stage

CourseForm = modelform_factory(Course, fields=["title", "description", "open_enrollment"])
EnrollmentForm = modelform_factory(Enrollment, fields=["student"])
AssignmentForm = modelform_factory(Assignment, fields=["title", "kind", "cover", "image_lab"])
StageForm = modelform_factory(Stage, fields=["number", "title", "instruction", "hint"])
AttemptForm = modelform_factory(Attempt, fields=["draft", "evidence", "result", "reasoning"])
ReviewForm = modelform_factory(Review, fields=["error", "proof", "revision", "explanation", "comment", "decision"])

