import datetime
from typing import Optional, List

from pydantic import BaseModel, ConfigDict

from models import TenderStatus


class TenderCreate(BaseModel):
    title: str
    description: Optional[str] = None
    # По ТЗ статус при создании обычно "Черновик", но оставим возможность
    # явно задать его (например, сразу "Активен"), если это нужно бизнесу.
    status: TenderStatus = TenderStatus.DRAFT


class TenderStatusUpdate(BaseModel):
    new_status: TenderStatus
    changed_by: str  # кто меняет статус (имя/логин пользователя)
    reason: Optional[str] = None  # почему меняется статус


class TenderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: Optional[str]
    status: TenderStatus
    created_at: datetime.datetime
    updated_at: datetime.datetime


class TenderHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tender_id: int
    old_status: Optional[TenderStatus]
    new_status: TenderStatus
    changed_by: str
    changed_at: datetime.datetime
    reason: Optional[str]


class TenderWithHistoryOut(TenderOut):
    history: List[TenderHistoryOut] = []
