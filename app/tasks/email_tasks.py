import logging
from app.core.config import settings
from app.core.database import get_supabase_client

logger = logging.getLogger("duka.tasks.email")


def send_signup_confirmation_task(email: str, redirect_to: str | None = None) -> None:
    try:
        supabase = get_supabase_client()
        options = {"email_redirect_to": redirect_to or f"{settings.FRONTEND_URL}/confirm"}
        supabase.auth.resend({"type": "signup", "email": email, "options": options})
        logger.info("Dispatched Supabase signup confirmation email to %s", email)
    except Exception as exc:
        logger.warning("Signup confirmation background task note for %s: %s", email, exc)


def send_password_reset_task(email: str, redirect_to: str | None = None) -> None:
    try:
        supabase = get_supabase_client()
        options = {"redirect_to": redirect_to or f"{settings.FRONTEND_URL}/reset-password"}
        supabase.auth.reset_password_for_email(email, options)
        logger.info("Dispatched Supabase password reset email to %s", email)
    except Exception as exc:
        logger.warning("Password reset background task note for %s: %s", email, exc)