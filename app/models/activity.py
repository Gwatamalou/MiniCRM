from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Enum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import ActivityType


class Activity(Base):
    __tablename__ = "activities"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    deal_id: Mapped[int] = mapped_column(
        ForeignKey("deals.id", ondelete="CASCADE"), nullable=False, index=True
    )
    author_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    type: Mapped[ActivityType] = mapped_column(
        Enum(ActivityType, native_enum=False, length=50), nullable=False, index=True
    )
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, nullable=False, index=True
    )
    deal: Mapped["Deal"] = relationship("Deal", back_populates="activities")
    author: Mapped["User | None"] = relationship(
        "User", back_populates="activities", foreign_keys=[author_id]
    )

    def __repr__(self) -> str:
        return f"<Activity(id={self.id}, deal_id={self.deal_id}, type='{self.type}')>"
