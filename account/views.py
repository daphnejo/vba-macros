"""Views for the multi-step e-mail based registration and login flow."""
import logging

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db.models import Avg, Max
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _

from macros.models import TestNatija, YuborilganTopshiriq
from macros.services import GRADE_LABELS

from . import services
from .models import CustomUser

logger = logging.getLogger(__name__)


def _require_email(request):
    """Redirect to the first step when the registration session has expired."""
    if not request.session.get(services.SESSION_EMAIL):
        messages.error(request, _("Your session has expired. Please enter your e-mail again."))
        return redirect("register_email")
    return None


def register_email(request):
    if request.method == "GET" and request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":
        email = BaseUserManager.normalize_email((request.POST.get("email") or "").strip())
        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, _("Please enter a valid e-mail address."))
            return render(request, "account/email.html", {"email": email})

        # Start a fresh flow whenever an e-mail is submitted.
        services.clear_registration(request.session)
        request.session[services.SESSION_EMAIL] = email
        if CustomUser.objects.filter(email=email).exists():
            return redirect("login_password")
        return redirect("register_name")

    return render(request, "account/email.html")


def login_password(request):
    if (response := _require_email(request)) is not None:
        return response

    if request.method == "POST":
        email = request.session.get(services.SESSION_EMAIL)
        user = authenticate(request, email=email, password=request.POST.get("password1"))
        if user is not None:
            login(request, user)
            services.clear_registration(request.session)
            return redirect("home")
        messages.error(request, _("Incorrect password. Please try again."))

    return render(request, "account/login_password.html")


def register_name(request):
    if (response := _require_email(request)) is not None:
        return response

    if request.method == "POST":
        first_name = (request.POST.get("first_name") or "").strip()
        last_name = (request.POST.get("last_name") or "").strip()
        if not first_name or not last_name:
            messages.error(request, _("Please enter your first and last name."))
            return render(request, "account/name.html")
        request.session[services.SESSION_FIRST_NAME] = first_name[:150]
        request.session[services.SESSION_LAST_NAME] = last_name[:150]
        return redirect("register_password")

    return render(request, "account/name.html")


def register_password(request):
    if (response := _require_email(request)) is not None:
        return response

    if request.method == "POST":
        password1 = request.POST.get("password1") or ""
        password2 = request.POST.get("password2") or ""

        if password1 != password2:
            messages.error(request, _("The passwords do not match."))
            return render(request, "account/password.html")

        candidate = CustomUser(
            email=request.session.get(services.SESSION_EMAIL),
            first_name=request.session.get(services.SESSION_FIRST_NAME) or "",
            last_name=request.session.get(services.SESSION_LAST_NAME) or "",
        )
        try:
            validate_password(password1, user=candidate)
        except ValidationError as exc:
            for error in exc.messages:
                messages.error(request, error)
            return render(request, "account/password.html")

        services.store_password(request.session, password1)
        # A new password always requires (re-)verification of the e-mail.
        request.session.pop(services.SESSION_CODE, None)
        request.session[services.SESSION_EMAIL_VERIFIED] = False
        return redirect("register_verify")

    return render(request, "account/password.html")


def register_verify(request):
    if (response := _require_email(request)) is not None:
        return response
    if not request.session.get(services.SESSION_PASSWORD_HASH):
        return redirect("register_password")

    if request.method == "POST":
        if services.check_verification_code(request.session, request.POST.get("code", "")):
            return redirect("register_complete")
        if services.too_many_attempts(request.session):
            messages.error(request, _("Too many incorrect attempts."))
            request.session.pop(services.SESSION_CODE, None)
            return redirect("register_verify")
        messages.error(request, _("The code is incorrect."))
        return render(request, "account/verify.html", {"email": request.session[services.SESSION_EMAIL]})

    force_new = request.GET.get("resend") == "1"
    try:
        if services.issue_verification_code(request.session, force_new=force_new):
            messages.info(request, _("A verification code has been sent to your e-mail."))
    except services.VerificationEmailError:
        messages.error(request, _("We could not send the verification e-mail. Please try again later."))

    return render(request, "account/verify.html", {"email": request.session[services.SESSION_EMAIL]})


def register_complete(request):
    if not services.registration_ready(request.session):
        if request.user.is_authenticated:
            return redirect("home")
        messages.error(request, _("Please complete the registration steps first."))
        return redirect("register_email")

    user = services.create_user_from_session(request.session)
    services.clear_registration(request.session)
    if user is None:
        messages.info(request, _("An account with this e-mail already exists. Please log in."))
        return redirect("register_email")

    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    return render(request, "account/complete.html")


def log_out(request):
    if request.user.is_authenticated:
        logout(request)
    return redirect("register_email")


def _user_initials(user) -> str:
    parts = [p for p in (user.first_name, user.last_name) if p]
    if parts:
        return "".join(p[0].upper() for p in parts[:2])
    return (user.email[:2] if user.email else "U").upper()


@login_required
def profile(request):
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "update_profile":
            first_name = (request.POST.get("first_name") or "").strip()
            last_name = (request.POST.get("last_name") or "").strip()
            if not first_name or not last_name:
                messages.error(request, _("Please enter your first and last name."))
            else:
                request.user.first_name = first_name[:150]
                request.user.last_name = last_name[:150]
                request.user.save(update_fields=["first_name", "last_name", "updated_at"])
                messages.success(request, _("Profile updated successfully."))
                return redirect("profile")
        elif action == "change_password":
            current_password = request.POST.get("current_password") or ""
            new_password1 = request.POST.get("new_password1") or ""
            new_password2 = request.POST.get("new_password2") or ""
            if not request.user.check_password(current_password):
                messages.error(request, _("Current password is incorrect."))
            elif new_password1 != new_password2:
                messages.error(request, _("The passwords do not match."))
            else:
                try:
                    validate_password(new_password1, user=request.user)
                except ValidationError as exc:
                    for error in exc.messages:
                        messages.error(request, error)
                else:
                    request.user.set_password(new_password1)
                    request.user.save(update_fields=["password", "updated_at"])
                    update_session_auth_hash(request, request.user)
                    messages.success(request, _("Password changed successfully."))
                    return redirect("profile")

    test_results_qs = (
        TestNatija.objects.filter(user=request.user)
        .select_related("modul")
        .order_by("-created_at")
    )
    stats = test_results_qs.aggregate(avg_score=Avg("score_percent"), best_score=Max("score_percent"))
    test_results = [
        {
            "modul": r.modul,
            "correct_answers": r.correct_answers,
            "wrong_answers": r.wrong_answers,
            "score_percent": r.score_percent,
            "grade_label": GRADE_LABELS.get(r.grade, r.grade),
            "grade_raw": r.grade,
            "created_at": r.created_at,
        }
        for r in test_results_qs[:10]
    ]
    submissions = list(
        YuborilganTopshiriq.objects.filter(user=request.user)
        .select_related("topshiriq", "topshiriq__modul")
        .order_by("-submitted_at")[:10]
    )

    return render(request, "account/profile.html", {
        "initials": _user_initials(request.user),
        "test_results": test_results,
        "tests_count": test_results_qs.count(),
        "avg_score": round(stats["avg_score"] or 0),
        "best_score": stats["best_score"] or 0,
        "submissions": submissions,
        "submissions_count": YuborilganTopshiriq.objects.filter(user=request.user).count(),
    })
