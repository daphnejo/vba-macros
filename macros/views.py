import io
import logging
import os

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Avg
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import get_template
from django.utils.http import content_disposition_header
from django.utils.translation import gettext as _
from xhtml2pdf import pisa

from . import services
from .models import (
    AmaliyMavzu,
    AmaliyModul,
    Mavzular,
    Modullar,
    TestModul,
    TestNatija,
    TestSavol,
    Topshiriq,
    YuborilganTopshiriq,
)

logger = logging.getLogger(__name__)

DASHBOARD_VIDEO_LIMIT = 3


def dashboard(request):
    user_progress = None
    if request.user.is_authenticated:
        user_tests = TestNatija.objects.filter(user=request.user)
        avg = user_tests.aggregate(avg_score=Avg("score_percent"))["avg_score"]
        user_progress = {
            "tests_taken": user_tests.count(),
            "avg_score": round(avg or 0),
            "submissions_count": YuborilganTopshiriq.objects.filter(user=request.user).count(),
        }

    return render(request, "macros/index.html", {
        "videos": services.video_lessons(limit=DASHBOARD_VIDEO_LIMIT),
        "stats": {
            "theory_modules": Modullar.objects.count(),
            "theory_lessons": Mavzular.objects.count(),
            "practice_modules": AmaliyModul.objects.count(),
            "practice_lessons": AmaliyMavzu.objects.count(),
            "test_modules": TestModul.objects.count(),
            "test_questions": TestSavol.objects.count(),
            "assignments": Topshiriq.objects.count(),
        },
        "recent_theory": Mavzular.objects.select_related("modul").order_by("modul_id", "order", "pk")[:4],
        "recent_practice": AmaliyMavzu.objects.select_related("modul").order_by("modul_id", "order", "pk")[:4],
        "user_progress": user_progress,
    })


# --- Theory -----------------------------------------------------------------

def nazariy(request):
    return render(request, "macros/nazariy.html", {
        "modullar": services.theory_modules(),
        "first_lesson": Mavzular.objects.order_by("pk").first(),
    })


def mavzu_detail(request, pk):
    mavzu = get_object_or_404(Mavzular.objects.select_related("modul"), pk=pk)
    return render(request, "macros/mavzu_detail.html", {"mavzu": mavzu})


# --- Practice ---------------------------------------------------------------

def amaliy(request):
    return render(request, "macros/amaliy.html", {
        "modullar": services.practice_modules(),
        "first_lesson": AmaliyMavzu.objects.order_by("pk").first(),
    })


def amaliy_mavzu_detail(request, pk):
    mavzu = get_object_or_404(AmaliyMavzu.objects.select_related("modul"), pk=pk)
    return render(request, "macros/amaliy_detail.html", {"mavzu": mavzu})


def amaliy_mavzu_pdf(request, pk):
    mavzu = get_object_or_404(AmaliyMavzu, pk=pk)
    html = get_template("macros/amaliy_pdf.html").render({"mavzu": mavzu}, request)

    buffer = io.BytesIO()
    pisa_status = pisa.CreatePDF(io.StringIO(html), dest=buffer, encoding="utf-8")
    if pisa_status.err:
        logger.error("PDF generation failed for practical lesson %s.", pk)
        return HttpResponse(_("An error occurred while generating the PDF."), status=500)

    response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
    response["Content-Disposition"] = content_disposition_header(True, f"{mavzu.title}.pdf")
    return response


# --- Video ------------------------------------------------------------------

def video_qism(request):
    videos = services.video_lessons()
    return render(request, "macros/video.html", {
        "videos": videos,
        "first_video": videos[0] if videos else None,
    })


def video_detail(request, pk):
    video = get_object_or_404(AmaliyMavzu, pk=pk)
    return render(request, "macros/video_detail.html", {"video": video})


# --- Tests ------------------------------------------------------------------

def test_list(request):
    testlar = TestModul.objects.all()
    return render(request, "macros/test.html", {
        "testlar": testlar,
        "first_test": testlar.first(),
    })


@login_required
def test_detail(request, test_id):
    modul = get_object_or_404(TestModul, id=test_id)
    savollar = modul.savollar.all()

    if request.method == "POST":
        score = services.score_answers(savollar, request.POST)
        if not score.total_questions:
            messages.info(request, _("This test has no questions yet."))
            return redirect("test_list")
        services.save_test_result(request.user, modul, score)
        return render(request, "macros/test_result.html", {
            "modul": modul,
            "total_questions": score.total_questions,
            "correct_answers": score.correct_answers,
            "wrong_answers": score.wrong_answers,
            "score_percent": score.score_percent,
            "grade": score.grade_label,
        })

    return render(request, "macros/test_detail.html", {"modul": modul, "savollar": savollar})


# --- Assignments --------------------------------------------------------------

@login_required
def topshiriq_list(request):
    topshiriqlar = Topshiriq.objects.all().order_by("-created_at")
    return render(request, "macros/topshiriqlar.html", {"topshiriqlar": topshiriqlar})


@login_required
def topshiriq_detail(request, topshiriq_id):
    topshiriq = get_object_or_404(Topshiriq, id=topshiriq_id)
    submission = YuborilganTopshiriq.objects.filter(user=request.user, topshiriq=topshiriq).first()
    can_submit = services.can_submit(submission)

    if request.method == "POST" and can_submit:
        try:
            services.submit_solution(
                request.user, topshiriq, submission,
                request.FILES.get("solution_file"), request.POST.get("comment"),
            )
        except services.SubmissionError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(request, _("The assignment was submitted successfully!"))
            return redirect("topshiriq_detail", topshiriq_id=topshiriq.id)

    return render(request, "macros/topshiriq_detail.html", {
        "topshiriq": topshiriq,
        "submission": submission,
        "can_submit": can_submit,
        "max_upload_mb": settings.SUBMISSION_MAX_UPLOAD_SIZE // (1024 * 1024),
        "allowed_extensions": ", ".join(sorted(services.ALLOWED_SUBMISSION_EXTENSIONS)),
    })


@login_required
def submission_file(request, pk):
    """Serve an uploaded solution only to its owner or to staff (reviewers)."""
    submission = get_object_or_404(YuborilganTopshiriq, pk=pk)
    if not services.user_can_access_submission(request.user, submission):
        raise Http404
    if not submission.solution_file:
        raise Http404
    try:
        handle = submission.solution_file.open("rb")
    except FileNotFoundError:
        raise Http404
    return FileResponse(handle, as_attachment=True, filename=os.path.basename(submission.solution_file.name))
