from pydantic import BaseModel, EmailStr, Field


# ==========================================================
# CANDIDATE SIGNUP
# ==========================================================

class CandidateSignupRequest(BaseModel):

    full_name: str = Field(
        min_length=2,
        max_length=255,
    )

    phone_number: str = Field(
        min_length=10,
        max_length=20,
    )

    email: EmailStr

    district: str = Field(
        min_length=2,
        max_length=120,
    )

    preferred_language: str = Field(
        min_length=2,
        max_length=50,
    )

    skill_category: str = Field(
        min_length=2,
        max_length=120,
    )

    password: str = Field(
        min_length=8,
    )


# ==========================================================
# LOGIN
# ==========================================================

class LoginRequest(BaseModel):

    email: EmailStr

    password: str


class AdminSignupRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=255)
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    # Required only when an administrator already exists.
    registration_key: str | None = Field(default=None, max_length=256)


# ==========================================================
# TOKEN RESPONSE
# ==========================================================

class TokenResponse(BaseModel):

    access_token: str

    refresh_token: str

    token_type: str = "bearer"


# ==========================================================
# USER RESPONSE
# ==========================================================

class UserResponse(BaseModel):

    id: int

    email: EmailStr

    full_name: str

    user_type: str