from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.interview import Interview


class Candidate(Base):
    __tablename__ = "candidates"

    # ==========================================================
    # PRIMARY KEY
    # PostgreSQL: UUID
    # ==========================================================

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    # ==========================================================
    # EMAIL
    # ==========================================================

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )

    # ==========================================================
    # PASSWORD
    # Nullable because Google-only accounts do not have one.
    # ==========================================================

    password_hash: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    # ==========================================================
    # CANDIDATE PROFILE
    # ==========================================================

    full_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    phone_number: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    district: Mapped[str] = mapped_column(
        String(120),
        nullable=False,
    )

    preferred_language: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    skill_category: Mapped[str] = mapped_column(
        String(120),
        nullable=False,
    )

    # ==========================================================
    # ACCOUNT STATUS
    # ==========================================================

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        server_default="true",
    )

    is_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        server_default="false",
    )

    # ==========================================================
    # AUTH PROVIDER
    # ==========================================================

    auth_provider: Mapped[str] = mapped_column(
        String(50),
        default="local",
        nullable=False,
        server_default="local",
    )

    # ==========================================================
    # CREATED AT
    # ==========================================================

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    # ==========================================================
    # GOOGLE ID
    # ==========================================================

    google_id: Mapped[str | None] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=True,
    )

    # ==========================================================
    # RELATIONSHIPS
    # ==========================================================

    interviews: Mapped[list[Interview]] = relationship(
        "Interview",
        back_populates="candidate",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
