from django.db import models


class Exam(models.Model):
    """Optional marking guide that can be attached to an upload."""
    title = models.CharField(max_length=200)
    marking_guide = models.TextField(
        blank=True,
        help_text="Optional: correct answers or marking notes for the AI to use.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'marking guide'
        verbose_name_plural = 'marking guides'

    def total_marks(self):
        return sum(q.marks for q in self.questions.all())

    def __str__(self):
        return self.title


class Question(models.Model):
    """Optional answer key for objective questions (e.g. Q1 = B)."""
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='questions')
    number = models.PositiveIntegerField()
    correct_answer = models.CharField(max_length=255)
    marks = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ['number']
        unique_together = ('exam', 'number')

    def __str__(self):
        return f"{self.exam.title} - Q{self.number}"


class Submission(models.Model):
    exam = models.ForeignKey(
        Exam, on_delete=models.SET_NULL, null=True, blank=True, related_name='submissions'
    )
    subject = models.CharField(max_length=100, blank=True)
    subject_confident = models.BooleanField(default=False)
    student_name = models.CharField(max_length=200, blank=True)
    paper = models.FileField(upload_to='submissions/')
    score = models.FloatField(default=0)
    total = models.FloatField(default=0)
    marked_paper = models.FileField(upload_to='marked/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'marked paper'
        verbose_name_plural = 'marked papers'
        ordering = ['-created_at']

    def percentage(self):
        return round(self.score / self.total * 100) if self.total else 0

    def __str__(self):
        return f"{self.student_name or 'Student'} - {self.subject or 'Unknown subject'}"


class SubmissionAnswer(models.Model):
    submission = models.ForeignKey(Submission, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(Question, on_delete=models.SET_NULL, null=True, blank=True)
    question_number = models.PositiveIntegerField(default=0)
    question_text = models.TextField(blank=True)
    student_answer = models.TextField(blank=True)
    is_correct = models.BooleanField(default=False)
    marks_awarded = models.FloatField(default=0)
    marks_available = models.FloatField(default=1)
    feedback = models.TextField(blank=True)
    # Where the answer sits on the page, 0.0 (top) to 1.0 (bottom). Used to place ticks.
    y_position = models.FloatField(null=True, blank=True)

    class Meta:
        ordering = ['question_number', 'id']

    def __str__(self):
        return f"Q{self.question_number}: {'correct' if self.is_correct else 'wrong'}"