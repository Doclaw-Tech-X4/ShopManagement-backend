from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=1, max_length=150)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    role: str = Field(default="Admin", pattern="^(Admin|Cashier)$")
    pin: str | None = Field(default=None, min_length=4, max_length=8)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class ConfirmEmailRequest(BaseModel):
    email: EmailStr
    token: str = Field(min_length=1)
    type: str = Field(default="signup")


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    access_token: str = Field(min_length=1)
    new_password: str = Field(min_length=6, max_length=128)


class UserProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    auth_user_id: str
    full_name: str
    email: EmailStr
    role: str
    email_confirmed: bool


class SessionResponse(BaseModel):
    access_token: str | None = None
    refresh_token: str | None = None
    token_type: str = "bearer"
    message: str
    user: UserProfileOut | None = None