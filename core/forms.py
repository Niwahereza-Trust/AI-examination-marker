from django import forms
from .models import Exam, Submission

ALLOWED_EXTENSIONS = ('.jpg', '.jpeg', '.png', '.webp')


class ExamForm(forms.ModelForm):
    class Meta:
        model = Exam
        fields = ['title', 'marking_guide']
        labels = {
            'title': 'Guide name',
            'marking_guide': 'Marking guide',
        }
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'e.g. P.5 Mathematics, Term 1'}),
            'marking_guide': forms.Textarea(attrs={
                'rows': 8,
                'placeholder': 'Correct answers or marking notes, e.g.\n1. Hill Primary School\n2. P.6\n3. 40 children',
            }),
        }


class UploadForm(forms.ModelForm):
    guide = forms.ModelChoiceField(
        queryset=Exam.objects.all(),
        required=False,
        empty_label='None (the AI works out the answers itself)',
        label='Marking guide (optional)',
    )

    class Meta:
        model = Submission
        fields = ['student_name', 'paper']
        labels = {
            'student_name': 'Student name (optional)',
            'paper': 'Answered exam (photo or scan)',
        }

    def clean_paper(self):
        paper = self.cleaned_data['paper']
        if not paper.name.lower().endswith(ALLOWED_EXTENSIONS):
            raise forms.ValidationError('Please upload an image (JPG, PNG or WEBP).')
        return paper


class SubmissionEditForm(forms.ModelForm):
    class Meta:
        model = Submission
        fields = ['student_name', 'subject']
        labels = {
            'student_name': 'Student name',
            'subject': 'Subject',
        }
        widgets = {
            'student_name': forms.TextInput(attrs={'placeholder': 'e.g. Allen'}),
            'subject': forms.TextInput(attrs={'placeholder': 'e.g. Mathematics'}),
        }