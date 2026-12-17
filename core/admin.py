from django.contrib import admin
from django.contrib.auth.models import Group

from .models import Exam, Question, Submission, SubmissionAnswer

# Groups are not used in this project, so remove them from the menu.
admin.site.unregister(Group)


class QuestionInline(admin.TabularInline):
    model = Question
    extra = 3


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ('title', 'created_at')
    search_fields = ('title',)
    inlines = [QuestionInline]


class SubmissionAnswerInline(admin.TabularInline):
    model = SubmissionAnswer
    extra = 0
    fields = ('question_number', 'question_text', 'student_answer',
              'is_correct', 'marks_awarded', 'marks_available', 'feedback')


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ('student_label', 'subject', 'score_display', 'created_at')
    list_filter = ('subject', 'subject_confident')
    search_fields = ('student_name', 'subject')
    inlines = [SubmissionAnswerInline]

    @admin.display(description='Student')
    def student_label(self, obj):
        return obj.student_name or 'Student'

    @admin.display(description='Score')
    def score_display(self, obj):
        return f"{obj.score:g}/{obj.total:g}"