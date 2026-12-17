from django.contrib import messages
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .ai_marker import mark_paper
from .forms import ExamForm, SubmissionEditForm, UploadForm
from .marked_image import create_marked_paper
from .models import Exam, Submission, SubmissionAnswer


def build_guide(exam):
    """Combine the written marking guide and any saved answer key for the AI."""
    parts = []
    if exam.marking_guide.strip():
        parts.append(exam.marking_guide.strip())
    keys = [f"Q{q.number}: {q.correct_answer} ({q.marks} mark(s))" for q in exam.questions.all()]
    if keys:
        parts.append("Answer key:\n" + "\n".join(keys))
    return "\n\n".join(parts)


def go_back(request, default='results'):
    """Send the user back to the page they came from, if it is safe."""
    target = request.POST.get('next') or request.GET.get('next')
    if target and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}):
        return redirect(target)
    return redirect(default)


def home(request):
    submissions = Submission.objects.select_related('exam')
    graded = [s for s in submissions if s.total]
    average = round(sum(s.percentage() for s in graded) / len(graded)) if graded else None
    context = {
        'guide_count': Exam.objects.count(),
        'submission_count': submissions.count(),
        'average': average,
        'recent': submissions.order_by('-created_at')[:8],
    }
    return render(request, 'core/home.html', context)


def exam_list(request):
    exams = Exam.objects.annotate(paper_count=Count('submissions')).order_by('-created_at')
    return render(request, 'core/exams.html', {'exams': exams})


def exam_create(request):
    form = ExamForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Marking guide created.')
        return redirect('exams')
    return render(request, 'core/exam_form.html', {'form': form, 'exam': None})


def exam_edit(request, exam_id):
    exam = get_object_or_404(Exam, pk=exam_id)
    form = ExamForm(request.POST or None, instance=exam)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Marking guide updated.')
        return redirect('exams')
    return render(request, 'core/exam_form.html', {'form': form, 'exam': exam})


@require_POST
def exam_delete(request, exam_id):
    exam = get_object_or_404(Exam, pk=exam_id)
    exam.delete()
    messages.success(request, 'Marking guide deleted.')
    return redirect('exams')


def results(request):
    submissions = Submission.objects.select_related('exam').order_by('-created_at')
    return render(request, 'core/results.html', {'submissions': submissions})


@require_POST
def submission_delete(request, pk):
    submission = get_object_or_404(Submission, pk=pk)
    submission.delete()
    messages.success(request, 'Result deleted.')
    return go_back(request)


def submission_edit(request, pk):
    submission = get_object_or_404(Submission, pk=pk)
    form = SubmissionEditForm(request.POST or None, instance=submission)
    if request.method == 'POST' and form.is_valid():
        edited = form.save(commit=False)
        edited.subject = edited.subject.strip()
        edited.subject_confident = bool(edited.subject)
        edited.save()
        messages.success(request, 'Result updated.')
        return go_back(request, default='results')
    next_url = request.GET.get('next', '')
    return render(request, 'core/submission_edit.html',
                  {'form': form, 'submission': submission, 'next_url': next_url})


def upload(request):
    if request.method == 'POST':
        form = UploadForm(request.POST, request.FILES)
        if form.is_valid():
            submission = form.save(commit=False)
            submission.exam = form.cleaned_data['guide']
            submission.save()

            guide_text = build_guide(submission.exam) if submission.exam else ''

            try:
                marked = mark_paper(submission.paper.path, guide_text)
            except Exception as error:
                submission.delete()
                form.add_error(None, f'Marking failed: {error}')
            else:
                score = 0
                total = 0
                for item in marked['answers']:
                    awarded = float(item.get('marks_awarded', 0))
                    available = float(item.get('marks_available', 1))
                    SubmissionAnswer.objects.create(
                        submission=submission,
                        question_number=item.get('number', 0),
                        question_text=item.get('question', ''),
                        student_answer=item.get('student_answer', ''),
                        is_correct=bool(item.get('is_correct', False)),
                        marks_awarded=awarded,
                        marks_available=available,
                        feedback=item.get('feedback', ''),
                        y_position=item.get('y_position'),
                    )
                    score += awarded
                    total += available

                submission.subject = (marked.get('subject') or '')[:100]
                submission.subject_confident = bool(marked.get('subject_confident')) and bool(submission.subject)
                submission.score = score
                submission.total = total
                submission.save()
                create_marked_paper(submission)
                return redirect('result', pk=submission.pk)
    else:
        initial = {}
        guide_id = request.GET.get('guide')
        if guide_id and guide_id.isdigit() and Exam.objects.filter(pk=guide_id).exists():
            initial['guide'] = int(guide_id)
        form = UploadForm(initial=initial)

    return render(request, 'core/upload.html', {'form': form})


def result(request, pk):
    submission = get_object_or_404(Submission, pk=pk)
    return render(request, 'core/result.html', {'submission': submission})


@require_POST
def set_subject(request, pk):
    submission = get_object_or_404(Submission, pk=pk)
    subject = request.POST.get('subject', '').strip()[:100]
    if subject:
        submission.subject = subject
        submission.subject_confident = True
        submission.save()
        messages.success(request, 'Subject saved.')
    return redirect('result', pk=pk)