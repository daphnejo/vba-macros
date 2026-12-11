"""
Business logic for the multi-step registration / login flow.

The registration state is kept in the session between steps:
email -> name -> password -> e-mail verification -> complete.
"""
import logging
import secrets
from email.utils import parseaddr

import requests
from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.mail import send_mail
from django.utils.translation import gettext as _

from .models import CustomUser

logger = logging.getLogger(__name__)

# Session keys used by the registration flow.
SESSION_EMAIL = "email"
SESSION_FIRST_NAME = "first_name"
SESSION_LAST_NAME = "last_name"
SESSION_PASSWORD_HASH = "password_hash"
SESSION_CODE = "verification_code"
SESSION_CODE_ATTEMPTS = "verification_attempts"
SESSION_EMAIL_VERIFIED = "email_verified"
# Kept only so that a half-finished registration started before this refactoring is cleaned up.
_LEGACY_SESSION_PASSWORD = "password"

REGISTRATION_SESSION_KEYS = (
    SESSION_EMAIL,
    SESSION_FIRST_NAME,
    SESSION_LAST_NAME,
    SESSION_PASSWORD_HASH,
    SESSION_CODE,
    SESSION_CODE_ATTEMPTS,
    SESSION_EMAIL_VERIFIED,
    _LEGACY_SESSION_PASSWORD,
)

MAX_CODE_ATTEMPTS = 5


class VerificationEmailError(Exception):
    """Raised when the verification e-mail could not be sent."""


def generate_code() -> str:
    """Return a cryptographically secure 6-digit verification code."""
    return f"{secrets.randbelow(1_000_000):06d}"


def _send_via_brevo(email: str, subject: str, message: str) -> None:
    sender_name, sender_email = parseaddr(settings.DEFAULT_FROM_EMAIL)
    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={"api-key": settings.BREVO_API_KEY, "Content-Type": "application/json"},
        json={
            "sender": {"name": sender_name or "MacroHub", "email": sender_email or settings.EMAIL_HOST_USER},
            "to": [{"email": email}],
            "subject": subject,
            "textContent": message,
        },
        timeout=settings.EMAIL_TIMEOUT,
    )
    resp.raise_for_status()


def _send_via_resend(email: str, subject: str, message: str) -> None:
    resp = requests.post(
        "https://api.resend.com/emails",
        headers={"Authorization": f"Bearer {settings.RESEND_API_KEY}", "Content-Type": "application/json"},
        json={
            "from": settings.DEFAULT_FROM_EMAIL,
            "to": [email],
            "subject": subject,
            "text": message,
        },
        timeout=settings.EMAIL_TIMEOUT,
    )
    resp.raise_for_status()


def send_verification_code(email: str, code: str) -> None:
    """Send *code* to *email*. Raises :class:`VerificationEmailError` on failure."""
    subject = _("MacroHub verification code")
    message = _("Your verification code: %(code)s") % {"code": code}
    try:
        if getattr(settings, "BREVO_API_KEY", ""):
            _send_via_brevo(email, subject, message)
        elif getattr(settings, "RESEND_API_KEY", ""):
            _send_via_resend(email, subject, message)
        else:
            send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [email], fail_silently=False)
    except Exception as exc:  # SMTP errors, HTTP errors, socket errors, misconfiguration...
        logger.exception("Could not send verification e-mail.")
        raise VerificationEmailError from exc


def issue_verification_code(session, *, force_new: bool = False) -> bool:
    """
    Make sure a verification code exists in the session and has been e-mailed.

    Returns True when a new code was sent. A code is not re-sent on every page
    load; only when none exists yet or when *force_new* is requested.
    """
    if session.get(SESSION_CODE) and not force_new:
        return False
    email = session.get(SESSION_EMAIL)
    code = generate_code()
    send_verification_code(email, code)
    session[SESSION_CODE] = code
    session[SESSION_CODE_ATTEMPTS] = 0
    session[SESSION_EMAIL_VERIFIED] = False
    return True


def check_verification_code(session, code_entered: str) -> bool:
    """Validate the entered code, counting failed attempts."""
    expected = session.get(SESSION_CODE)
    if expected and code_entered and secrets.compare_digest(code_entered.strip(), expected):
        session[SESSION_EMAIL_VERIFIED] = True
        return True
    session[SESSION_CODE_ATTEMPTS] = session.get(SESSION_CODE_ATTEMPTS, 0) + 1
    return False


def too_many_attempts(session) -> bool:
    return session.get(SESSION_CODE_ATTEMPTS, 0) >= MAX_CODE_ATTEMPTS


def store_password(session, raw_password: str) -> None:
    """Store only a password *hash* in the session (never the raw password)."""
    session[SESSION_PASSWORD_HASH] = make_password(raw_password)
    session.pop(_LEGACY_SESSION_PASSWORD, None)


def registration_ready(session) -> bool:
    """True when every registration step was completed, including e-mail verification."""
    return bool(
        session.get(SESSION_EMAIL)
        and session.get(SESSION_PASSWORD_HASH)
        and session.get(SESSION_EMAIL_VERIFIED)
    )


def create_user_from_session(session) -> CustomUser | None:
    """Create the user collected by the registration flow. Returns None if the e-mail is taken."""
    email = session[SESSION_EMAIL]
    if CustomUser.objects.filter(email=email).exists():
        return None
    user = CustomUser.objects.create_user(
        email=email,
        first_name=session.get(SESSION_FIRST_NAME) or "",
        last_name=session.get(SESSION_LAST_NAME) or "",
    )
    user.password = session[SESSION_PASSWORD_HASH]
    user.save(update_fields=["password"])
    logger.info("New user registered (id=%s).", user.pk)
    return user


def clear_registration(session) -> None:
    for key in REGISTRATION_SESSION_KEYS:
        session.pop(key, None)
