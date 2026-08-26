from sqlalchemy.orm import Session

from models import Tender, TenderStatusHistory, ALLOWED_TRANSITIONS
from schemas import TenderCreate, TenderStatusUpdate


class InvalidTransitionError(Exception):
    """Переход между статусами запрещён бизнес-логикой."""


def create_tender(db: Session, data: TenderCreate) -> Tender:
    tender = Tender(
        title=data.title,
        description=data.description,
        status=data.status,
    )
    db.add(tender)
    db.commit()
    db.refresh(tender)

    # Фиксируем в истории и сам факт создания тендера с начальным статусом.
    history_entry = TenderStatusHistory(
        tender_id=tender.id,
        old_status=None,
        new_status=tender.status,
        changed_by="system",
        reason="Тендер создан",
    )
    db.add(history_entry)
    db.commit()

    return tender


def get_tender(db: Session, tender_id: int) -> Tender | None:
    return db.query(Tender).filter(Tender.id == tender_id).first()


def list_tenders(db: Session, skip: int = 0, limit: int = 100) -> list[Tender]:
    return db.query(Tender).offset(skip).limit(limit).all()


def get_history(db: Session, tender_id: int) -> list[TenderStatusHistory]:
    return (
        db.query(TenderStatusHistory)
        .filter(TenderStatusHistory.tender_id == tender_id)
        .order_by(TenderStatusHistory.changed_at)
        .all()
    )


def update_status(db: Session, tender: Tender, data: TenderStatusUpdate) -> Tender:
    old_status = tender.status
    new_status = data.new_status

    if new_status != old_status and new_status not in ALLOWED_TRANSITIONS[old_status]:
        raise InvalidTransitionError(
            f"Переход из '{old_status.value}' в '{new_status.value}' недопустим"
        )

    tender.status = new_status
    db.add(tender)

    history_entry = TenderStatusHistory(
        tender_id=tender.id,
        old_status=old_status,
        new_status=new_status,
        changed_by=data.changed_by,
        reason=data.reason,
    )
    db.add(history_entry)

    db.commit()
    db.refresh(tender)
    return tender
