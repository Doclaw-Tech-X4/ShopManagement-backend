from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db, get_supabase_client
from app.core.security import get_current_user, hash_pin
from app.models.user import UserProfile
from app.schemas.auth import (
    ConfirmEmailRequest,
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    SessionResponse,
    UserProfileOut,
)
from app.tasks.email_tasks import send_password_reset_task, send_signup_confirmation_task

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
def register_user(
    payload: RegisterRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    existing = db.query(UserProfile).filter(UserProfile.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

    supabase = get_supabase_client()
    try:
        auth_res = supabase.auth.sign_up(
            {
                "email": payload.email.lower(),
                "password": payload.password,
                "options": {"data": {"full_name": payload.full_name, "role": payload.role}},
            }
        )
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    user_obj = getattr(auth_res, "user", None)
    session_obj = getattr(auth_res, "session", None)
    auth_user_id = getattr(user_obj, "id", None) or f"local-{payload.email.lower()}"
    confirmed = bool(getattr(user_obj, "email_confirmed_at", None))

    profile = UserProfile(
        auth_user_id=str(auth_user_id),
        full_name=payload.full_name.strip(),
        email=payload.email.lower(),
        role=payload.role,
        pin_hash=hash_pin(payload.pin) if payload.pin else None,
        email_confirmed=confirmed,
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)

    if not confirmed:
        background_tasks.add_task(send_signup_confirmation_task, profile.email)

    return SessionResponse(
        access_token=getattr(session_obj, "access_token", None),
        refresh_token=getattr(session_obj, "refresh_token", None),
        message="Account created. Check your email to confirm your address before signing in.",
        user=UserProfileOut.model_validate(profile),
    )


@router.post("/confirm-email", response_model=SessionResponse)
def confirm_email(payload: ConfirmEmailRequest, db: Session = Depends(get_db)):
    supabase = get_supabase_client()
    try:
        auth_res = supabase.auth.verify_otp(
            {
                "email": payload.email.lower(),
                "token": payload.token.strip(),
                "type": payload.type,
            }
        )
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    profile = db.query(UserProfile).filter(UserProfile.email == payload.email.lower()).first()
    if profile:
        profile.email_confirmed = True
        db.add(profile)
        db.commit()
        db.refresh(profile)

    session_obj = getattr(auth_res, "session", None)
    return SessionResponse(
        access_token=getattr(session_obj, "access_token", None),
        refresh_token=getattr(session_obj, "refresh_token", None),
        message="Email confirmed successfully.",
        user=UserProfileOut.model_validate(profile) if profile else None,
    )


@router.post("/login", response_model=SessionResponse)
def login_user(payload: LoginRequest, db: Session = Depends(get_db)):
    supabase = get_supabase_client()
    try:
        auth_res = supabase.auth.sign_in_with_password(
            {
                "email": payload.email.lower(),
                "password": payload.password,
            }
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        ) from exc

    session_obj = getattr(auth_res, "session", None)
    user_obj = getattr(auth_res, "user", None)
    if not session_obj or not session_obj.access_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email not confirmed or session unavailable",
        )

    profile = db.query(UserProfile).filter(UserProfile.email == payload.email.lower()).first()
    if not profile and user_obj:
        profile = UserProfile(
            auth_user_id=str(user_obj.id),
            full_name=(user_obj.user_metadata or {}).get("full_name", payload.email.split("@")[0]),
            email=payload.email.lower(),
            role=(user_obj.user_metadata or {}).get("role", "Admin"),
            email_confirmed=bool(getattr(user_obj, "email_confirmed_at", True)),
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)
    elif profile and not profile.email_confirmed:
        profile.email_confirmed = True
        db.add(profile)
        db.commit()
        db.refresh(profile)

    return SessionResponse(
        access_token=session_obj.access_token,
        refresh_token=session_obj.refresh_token,
        message="Signed in successfully.",
        user=UserProfileOut.model_validate(profile) if profile else None,
    )


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, background_tasks: BackgroundTasks):
    background_tasks.add_task(send_password_reset_task, payload.email.lower())
    return {"message": "If that email is registered, a password reset link has been queued."}


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest):
    supabase = get_supabase_client()
    try:
        supabase.auth.set_session(payload.access_token, payload.access_token)
        supabase.auth.update_user({"password": payload.new_password})
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return {"message": "Password updated successfully."}


@router.get("/me", response_model=UserProfileOut)
def get_me(current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(UserProfile).filter(UserProfile.auth_user_id == str(current_user.id)).first()
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    return profile