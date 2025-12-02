from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, Enum, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import DealStage, DealStatus


class Deal(Base):
    __tablename__ = "deals"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    contact_id: Mapped[int] = mapped_column(
        ForeignKey("contacts.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    amount: Mapped[Decimal] = mapped_column(
        Numeric(precision=15, scale=2), nullable=False, default=Decimal("0.00")
    )
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    status: Mapped[DealStatus] = mapped_column(
        Enum(DealStatus, native_enum=False, length=50),
        nullable=False,
        default=DealStatus.NEW,
        index=True,
    )
    stage: Mapped[DealStage] = mapped_column(
        Enum(DealStage, native_enum=False, length=50),
        nullable=False,
        default=DealStage.QUALIFICATION,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )

    organization: Mapped["Organization"] = relationship(
        "Organization", back_populates="deals"
    )
    contact: Mapped["Contact"] = relationship("Contact", back_populates="deals")
    owner: Mapped["User"] = relationship(
        "User", back_populates="owned_deals", foreign_keys=[owner_id]
    )
    tasks: Mapped[list["Task"]] = relationship(
        "Task", back_populates="deal", cascade="all, delete-orphan"
    )
    activities: Mapped[list["Activity"]] = relationship(
        "Activity", back_populates="deal", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return (
            f"<Deal(id={self.id}, title='{self.title}', "
            f"amount={self.amount}, status='{self.status}')>"
        )
