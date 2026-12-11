import hmac

from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.oauth import oauth
from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    get_password_hash,
    verify_password,
)
from app.models.candidate import Candidate
from app.models.admin import Admin
from app.schemas.auth import (
    AdminSignupRequest,
    CandidateSignupRequest,
    LoginRequest,
    TokenResponse,
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.get("/admin/signup-availability")
async def admin_signup_availability(
    db: AsyncSession = Depends(get_db),
):
    count = await db.scalar(select(func.count()).select_from(Admin))
    key_configured = bool(settings.admin_registration_key)
    return {
        # Open for the first admin, or for more admins when a key is set.
        "available": count == 0 or key_configured,
        "requires_key": count > 0,
    }


@router.post(
    "/admin/signup",
    response_model=TokenResponse,
)
async def admin_signup(
    payload: AdminSignupRequest,
    db: AsyncSession = Depends(get_db),
):
    full_name = payload.full_name.strip()
    if len(full_name) < 2:
        raise HTTPException(
            status_code=422,
            detail="Full name must contain at least two non-space characters.",
        )

    # Serialize first-admin creation so concurrent signup attempts cannot
    # bootstrap multiple administrator accounts.
    if db.bind is not None and db.bind.dialect.name == "postgresql":
        await db.execute(text("SELECT pg_advisory_xact_lock(735192604)"))

    count = await db.scalar(select(func.count()).select_from(Admin))
    if count:
        expected_key = settings.admin_registration_key
        provided_key = payload.registration_key or ""
        if not expected_key:
            raise HTTPException(
                status_code=403,
                detail="Admin registration is closed. Contact an existing administrator.",
            )
        if not hmac.compare_digest(
            provided_key.encode("utf-8"),
            expected_key.encode("utf-8"),
        ):
            raise HTTPException(
                status_code=403,
                detail="Invalid admin registration key.",
            )

    email = str(payload.email).lower()
    existing = await db.scalar(
        select(Admin).where(func.lower(Admin.email) == email)
    )
    if existing:
        raise HTTPException(
            status_code=409,
            detail="An administrator with this email already exists.",
        )
    admin = Admin(
        full_name=full_name,
        email=email,
        password_hash=get_password_hash(payload.password),
    )
    db.add(admin)
    await db.commit()
    await db.refresh(admin)

    claims = {
        "sub": str(admin.id),
        "email": admin.email,
        "full_name": admin.full_name,
        "user_type": "admin",
    }
    return TokenResponse(
        access_token=create_access_token(claims),
        refresh_token=create_refresh_token(claims),
        token_type="bearer",
    )


@router.post(
    "/admin/login",
    response_model=TokenResponse,
)
async def admin_login(
    payload: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Admin).where(
            func.lower(Admin.email) == str(payload.email).lower()
        )
    )
    admin = result.scalar_one_or_none()

    if admin is None or not admin.is_active:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password.",
        )

    if not verify_password(payload.password, admin.password_hash):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password.",
        )

    access_token = create_access_token(
        {
            "sub": str(admin.id),
            "email": admin.email,
            "full_name": admin.full_name,
            "user_type": "admin",
        }
    )
    refresh_token = create_refresh_token(
        {
            "sub": str(admin.id),
            "email": admin.email,
            "full_name": admin.full_name,
            "user_type": "admin",
        }
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
    )


# ==========================================================
# CANDIDATE SIGNUP
# ==========================================================

@router.post(
    "/candidate/signup",
    response_model=TokenResponse,
)
async def candidate_signup(
    payload: CandidateSignupRequest,
    db: AsyncSession = Depends(get_db),
):
    # ------------------------------------------------------
    # CHECK EXISTING EMAIL
    # ------------------------------------------------------

    result = await db.execute(
        select(Candidate).where(
            Candidate.email == payload.email
        )
    )

    existing_candidate = result.scalar_one_or_none()

    if existing_candidate:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists.",
        )

    # ------------------------------------------------------
    # CREATE CANDIDATE
    # ------------------------------------------------------

    candidate = Candidate(
        email=payload.email,
        password_hash=get_password_hash(
            payload.password
        ),
        full_name=payload.full_name,
        phone_number=payload.phone_number,
        district=payload.district,
        preferred_language=payload.preferred_language,
        skill_category=payload.skill_category,
        is_active=True,
        is_verified=False,
        auth_provider="local",
    )

    db.add(candidate)

    await db.commit()

    await db.refresh(candidate)

    # ------------------------------------------------------
    # CREATE JWT TOKENS
    # ------------------------------------------------------

    access_token = create_access_token(
        {
            "sub": str(candidate.id),
            "email": candidate.email,
            "user_type": "candidate",
        }
    )

    refresh_token = create_refresh_token(
        {
            "sub": str(candidate.id),
            "email": candidate.email,
            "user_type": "candidate",
        }
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
    )


# ==========================================================
# CANDIDATE LOGIN
# ==========================================================

@router.post(
    "/candidate/login",
    response_model=TokenResponse,
)
async def candidate_login(
    payload: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    # ------------------------------------------------------
    # FIND CANDIDATE
    # ------------------------------------------------------

    result = await db.execute(
        select(Candidate).where(
            Candidate.email == payload.email
        )
    )

    candidate = result.scalar_one_or_none()

    if not candidate:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password.",
        )

    # ------------------------------------------------------
    # CHECK ACCOUNT STATUS
    # ------------------------------------------------------

    if not candidate.is_active:
        raise HTTPException(
            status_code=403,
            detail="Your account is inactive.",
        )

    # ------------------------------------------------------
    # GOOGLE-ONLY ACCOUNT
    # ------------------------------------------------------

    if not candidate.password_hash:
        raise HTTPException(
            status_code=400,
            detail=(
                "This account uses Google Sign-In. "
                "Please continue with Google."
            ),
        )

    # ------------------------------------------------------
    # VERIFY PASSWORD
    # ------------------------------------------------------

    if not verify_password(
        payload.password,
        candidate.password_hash,
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password.",
        )

    # ------------------------------------------------------
    # CREATE JWT TOKENS
    # ------------------------------------------------------

    access_token = create_access_token(
        {
            "sub": str(candidate.id),
            "email": candidate.email,
            "user_type": "candidate",
        }
    )

    refresh_token = create_refresh_token(
        {
            "sub": str(candidate.id),
            "email": candidate.email,
            "user_type": "candidate",
        }
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
    )


# ==========================================================
# GOOGLE LOGIN
# ==========================================================

@router.get(
    "/candidate/google"
)
async def candidate_google_login(
    request: Request,
):
    google = oauth.create_client("google")

    return await google.authorize_redirect(
        request,
        settings.google_redirect_uri,
    )


# ==========================================================
# GOOGLE CALLBACK
# ==========================================================

@router.get(
    "/candidate/google/callback"
)
async def candidate_google_callback(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    google = oauth.create_client("google")

    # ------------------------------------------------------
    # HANDLE USER CANCELLATION / GOOGLE ERROR
    # ------------------------------------------------------

    google_error = request.query_params.get(
        "error"
    )

    if google_error:
        frontend_url = (
            f"{settings.frontend_url}"
            f"/auth/google/callback"
            f"?error=google_auth_cancelled"
        )

        return RedirectResponse(
            url=frontend_url
        )

    # ------------------------------------------------------
    # EXCHANGE CODE FOR GOOGLE TOKEN
    # ------------------------------------------------------

    try:
        token = await google.authorize_access_token(
            request
        )
    except Exception:
        frontend_url = (
            f"{settings.frontend_url}"
            f"/auth/google/callback"
            f"?error=google_auth_failed"
        )

        return RedirectResponse(
            url=frontend_url
        )

    # ------------------------------------------------------
    # GET USER INFO
    # ------------------------------------------------------

    userinfo = token.get("userinfo")

    if not userinfo:
        try:
            userinfo = await google.userinfo(
                token=token
            )
        except Exception:
            userinfo = None

    if not userinfo:
        frontend_url = (
            f"{settings.frontend_url}"
            f"/auth/google/callback"
            f"?error=google_profile_incomplete"
        )

        return RedirectResponse(
            url=frontend_url
        )

    # ------------------------------------------------------
    # GET GOOGLE DATA
    # ------------------------------------------------------

    google_id = userinfo.get("sub")
    email = userinfo.get("email")
    name = (
        userinfo.get("name")
        or userinfo.get("given_name")
        or "Google Candidate"
    )

    email_verified = userinfo.get(
        "email_verified",
        False,
    )


    if not google_id or not email:
        frontend_url = (
            f"{settings.frontend_url}"
            f"/auth/google/callback"
            f"?error=google_profile_incomplete"
        )

        return RedirectResponse(
            url=frontend_url
        )


    if not email_verified:
        frontend_url = (
            f"{settings.frontend_url}"
            f"/auth/google/callback"
            f"?error=google_email_not_verified"
        )

        return RedirectResponse(
            url=frontend_url
        )

    # ------------------------------------------------------
    # FIND BY GOOGLE ID
    # ------------------------------------------------------

    result = await db.execute(
        select(Candidate).where(
            Candidate.google_id == google_id
        )
    )

    candidate = result.scalar_one_or_none()

    # ------------------------------------------------------
    # FALL BACK TO EMAIL
    # ------------------------------------------------------

    if not candidate:

        result = await db.execute(
            select(Candidate).where(
                Candidate.email == email
            )
        )

        candidate = result.scalar_one_or_none()

    # ------------------------------------------------------
    # CREATE OR UPDATE CANDIDATE
    # ------------------------------------------------------

    if candidate:

        if not candidate.is_active:
            frontend_url = (
                f"{settings.frontend_url}"
                f"/auth/google/callback"
                f"?error=account_inactive"
            )

            return RedirectResponse(
                url=frontend_url
            )

        # Link Google identity to account
        candidate.google_id = google_id

        candidate.is_verified = True

        if candidate.auth_provider == "local":
            # Keep local login available when the
            # candidate originally registered locally.
            pass
        else:
            candidate.auth_provider = "google"

        await db.commit()
        await db.refresh(candidate)

    else:

        candidate = Candidate(
            email=email,
            password_hash=None,
            full_name=name,
            phone_number="0000000000",
            district="Not Provided",
            preferred_language="English",
            skill_category="Not Specified",
            is_active=True,
            is_verified=True,
            auth_provider="google",
            google_id=google_id,
        )

        db.add(candidate)

        await db.commit()

        await db.refresh(candidate)

    # ------------------------------------------------------
    # CREATE SKILLFIT JWT
    # ------------------------------------------------------

    access_token = create_access_token(
        {
            "sub": str(candidate.id),
            "email": candidate.email,
            "user_type": "candidate",
        }
    )

    refresh_token = create_refresh_token(
        {
            "sub": str(candidate.id),
            "email": candidate.email,
            "user_type": "candidate",
        }
    )

    # ------------------------------------------------------
    # SEND TOKENS TO FRONTEND
    # ------------------------------------------------------

    frontend_callback = (
        f"{settings.frontend_url}"
        f"/auth/google/callback"
    )

    redirect_url = (
        f"{frontend_callback}"
        f"#access_token={quote(access_token)}"
        f"&refresh_token={quote(refresh_token)}"
        f"&token_type=bearer"
    )

    return RedirectResponse(
        url=redirect_url
    )