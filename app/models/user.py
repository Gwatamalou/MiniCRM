from datetime import datetime

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    email: Mapped[str] = mapped_column(
        String(255), unique=True, index=True, nullable=False
    )
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, nullable=False
    )

    organization_memberships: Mapped[list["OrganizationMember"]] = relationship(
        "OrganizationMember", back_populates="user", cascade="all, delete-orphan"
    )
    owned_contacts: Mapped[list["Contact"]] = relationship(
        "Contact", back_populates="owner", foreign_keys="Contact.owner_id"
    )
    owned_deals: Mapped[list["Deal"]] = relationship(
        "Deal", back_populates="owner", foreign_keys="Deal.owner_id"
    )
    activities: Mapped[list["Activity"]] = relationship(
        "Activity", back_populates="author", foreign_keys="Activity.author_id"
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email='{self.email}', name='{self.name}')>"
