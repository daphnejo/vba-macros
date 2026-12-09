"""
Business logic for the learning platform (catalog queries, test scoring and
assignment submissions). Views stay thin and templates stay free of logic.
"""
import logging
import os
from dataclasses import dataclass

from django.conf import settings
from django.utils.translation import gettext_lazy as _

from .models import AmaliyMavzu, AmaliyModul, Modullar, TestNatija, YuborilganTopshiriq

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Catalog
# ---------------------------------------------------------------------------

def theory_modules():
    return Modullar.objects.prefetch_related("mavzular_set").all()


def practice_modules():
    return AmaliyModul.objects.prefetch_related("amaliymavzu_set").all()


def video_lessons(limit: int | None = None):
    """
    Practical lessons that have a video, grouped by module order.

    ``limit`` reproduces the original dashboard behaviour: only the first
    *limit* practical lessons (by id) are considered.
    """
    lessons = AmaliyMavzu.objects.select_related("modul").order_by("pk")
    if limit is not None:
        lessons = lessons[:limit]
    return sorted((lesson for lesson in lessons if lesson.video_url), key=lambda l: (l.modul_id, l.pk))


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

# Grade values are stored in the database in Uzbek (existing data); the labels
# below are what users see, translated into the active language.
GRADE_EXCELLENT = "A'lo"
GRADE_GOOD = "Yaxshi"
GRADE_SATISFACTORY = "Qoniqarli"
GRADE_UNSATISFACTORY = "Qoniqarsiz"

GRADE_LABELS = {
    GRADE_EXCELLENT: _("Excellent"),
    GRADE_GOOD: _("Good"),
    GRADE_SATISFACTORY: _("Satisfactory"),
    GRADE_UNSATISFACTORY: _("Unsatisfactory"),
}


def grade_for(score_percent: int) -> str:
    if score_percent >= 90:
        return GRADE_EXCELLENT
    if score_percent >= 75:
        return GRADE_GOOD
    if score_percent >= 60:
        return GRADE_SATISFACTORY
    return GRADE_UNSATISFACTORY


@dataclass(frozen=True)
class TestScore:
    total_questions: int
    correct_answers: int

    @property
    def wrong_answers(self) -> int:
        return self.total_questions - self.correct_answers

    @property
    def score_percent(self) -> int:
        if not self.total_questions:
            return 0
        return round(self.correct_answers / self.total_questions * 100)

    @property
    def grade(self) -> str:
        return grade_for(self.score_percent)

    @property
    def grade_label(self):
        return GRADE_LABELS.get(self.grade, self.grade)


def score_answers(questions, answers) -> TestScore:
    """Score submitted *answers* (a mapping such as ``request.POST``) for *questions*."""
    questions = list(questions)
    correct = 0
    for question in questions:
        user_answer = answers.get(f"savol_{question.id}")
        if user_answer and user_answer.strip().lower() == question.correct_answer.strip().lower():
            correct += 1
    return TestScore(total_questions=len(questions), correct_answers=correct)


def save_test_result(user, modul, score: TestScore) -> TestNatija:
    return TestNatija.objects.create(
        user=user,
        modul=modul,
        correct_answers=score.correct_answers,
        wrong_answers=score.wrong_answers,
        score_percent=score.score_percent,
        grade=score.grade,
    )


# ---------------------------------------------------------------------------
# Assignments
# ---------------------------------------------------------------------------

ALLOWED_SUBMISSION_EXTENSIONS = {
    ".xls", ".xlsx", ".xlsm", ".xlsb", ".csv", ".bas", ".txt",
    ".pdf", ".doc", ".docx", ".zip", ".rar", ".7z", ".png", ".jpg", ".jpeg",
}


class SubmissionError(Exception):
    """Raised with a user-facing (translated) message when a submission is invalid."""


def can_submit(submission: YuborilganTopshiriq | None) -> bool:
    """A user may submit once; re-submission is only allowed after rejection."""
    return submission is None or submission.status == "rejected"


def validate_solution_file(uploaded_file) -> None:
    if not uploaded_file:
        raise SubmissionError(_("Please choose a file to upload."))
    extension = os.path.splitext(uploaded_file.name)[1].lower()
    if extension not in ALLOWED_SUBMISSION_EXTENSIONS:
        raise SubmissionError(_("This file type is not allowed."))
    if uploaded_file.size > settings.SUBMISSION_MAX_UPLOAD_SIZE:
        raise SubmissionError(_("The file is too large (maximum %(size)s MB).") % {
            "size": settings.SUBMISSION_MAX_UPLOAD_SIZE // (1024 * 1024)
        })


def submit_solution(user, topshiriq, existing, uploaded_file, comment) -> YuborilganTopshiriq:
    """Create a submission, or replace a rejected one (status goes back to pending)."""
    validate_solution_file(uploaded_file)
    if existing is not None and existing.status == "rejected":
        existing.solution_file = uploaded_file
        existing.comment = comment
        existing.status = "pending"
        existing.save()
        submission = existing
    else:
        submission = YuborilganTopshiriq.objects.create(
            user=user, topshiriq=topshiriq, solution_file=uploaded_file, comment=comment,
        )
    logger.info("Assignment %s submitted by user %s.", topshiriq.pk, user.pk)
    return submission


def user_can_access_submission(user, submission: YuborilganTopshiriq) -> bool:
    return user.is_authenticated and (user.is_staff or submission.user_id == user.pk)
