import enum
import datetime

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship

from database import Base


class TenderStatus(str, enum.Enum):
    DRAFT = "Черновик"
    ACTIVE = "Активен"
    WON = "Выигран"
    LOST = "Проигран"


# Разрешённые переходы между статусами.
# Ключ — текущий статус, значение — множество статусов, в которые можно перейти.
ALLOWED_TRANSITIONS = {
    TenderStatus.DRAFT: {TenderStatus.ACTIVE},
    TenderStatus.ACTIVE: {TenderStatus.WON, TenderStatus.LOST},
    TenderStatus.WON: set(),
    TenderStatus.LOST: set(),
}


class Tender(Base):
    __tablename__ = "tenders"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(Enum(TenderStatus), nullable=False, default=TenderStatus.DRAFT)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(
        DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow
    )

    history = relationship(
        "TenderStatusHistory",
        back_populates="tender",
        order_by="TenderStatusHistory.changed_at",
        cascade="all, delete-orphan",
    )


class TenderStatusHistory(Base):
    __tablename__ = "tender_status_history"

    id = Column(Integer, primary_key=True, index=True)
    tender_id = Column(Integer, ForeignKey("tenders.id"), nullable=False)

    old_status = Column(Enum(TenderStatus), nullable=True)
    new_status = Column(Enum(TenderStatus), nullable=False)

    changed_by = Column(String(255), nullable=False)  # кто изменил
    changed_at = Column(DateTime, default=datetime.datetime.utcnow)  # когда
    reason = Column(Text, nullable=True)  # почему

    tender = relationship("Tender", back_populates="history")
