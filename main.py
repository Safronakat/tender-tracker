import os

from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session
import redis

import models
import schemas
import crud
from database import engine, get_db

# Создаём таблицы при старте (для теста/демо; в проде — Alembic-миграции)
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Tender Status Tracking Service",
    description="Микросервис создания тендеров и трекинга истории изменений их статуса",
    version="1.0.0",
)

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")


@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    """Проверяет доступность самого сервиса, базы данных и брокера очередей."""
    status = {"app": "ok", "database": "unknown", "redis": "unknown"}

    try:
        db.execute(text("SELECT 1"))
        status["database"] = "ok"
    except Exception as exc:  # noqa: BLE001
        status["database"] = f"error: {exc}"

    try:
        redis.from_url(REDIS_URL, socket_connect_timeout=2).ping()
        status["redis"] = "ok"
    except Exception as exc:  # noqa: BLE001
        status["redis"] = f"error: {exc}"

    return status


@app.post("/tenders", response_model=schemas.TenderOut, status_code=201)
def create_tender(payload: schemas.TenderCreate, db: Session = Depends(get_db)):
    return crud.create_tender(db, payload)


@app.get("/tenders", response_model=list[schemas.TenderOut])
def list_tenders(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud.list_tenders(db, skip=skip, limit=limit)


@app.get("/tenders/{tender_id}", response_model=schemas.TenderWithHistoryOut)
def get_tender(tender_id: int, db: Session = Depends(get_db)):
    tender = crud.get_tender(db, tender_id)
    if tender is None:
        raise HTTPException(status_code=404, detail="Тендер не найден")
    return tender


@app.patch("/tenders/{tender_id}/status", response_model=schemas.TenderOut)
def update_tender_status(
    tender_id: int,
    payload: schemas.TenderStatusUpdate,
    db: Session = Depends(get_db),
):
    tender = crud.get_tender(db, tender_id)
    if tender is None:
        raise HTTPException(status_code=404, detail="Тендер не найден")

    try:
        return crud.update_status(db, tender, payload)
    except crud.InvalidTransitionError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/tenders/{tender_id}/history", response_model=list[schemas.TenderHistoryOut])
def get_tender_history(tender_id: int, db: Session = Depends(get_db)):
    tender = crud.get_tender(db, tender_id)
    if tender is None:
        raise HTTPException(status_code=404, detail="Тендер не найден")
    return crud.get_history(db, tender_id)
