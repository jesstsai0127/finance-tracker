import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.services import notion

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/holdings", tags=["holdings"])


def _sync_to_notion(holding: models.Holding, db: Session) -> None:
    try:
        notion.sync_holding(holding, db)
    except Exception:
        logger.exception("unexpected error syncing holding %s to Notion", holding.id)


@router.get("", response_model=list[schemas.HoldingOut])
def list_holdings(db: Session = Depends(get_db)):
    return db.query(models.Holding).all()


@router.post("", response_model=schemas.HoldingOut, status_code=201)
def create_holding(payload: schemas.HoldingCreate, db: Session = Depends(get_db)):
    holding = models.Holding(**payload.model_dump())
    db.add(holding)
    db.commit()
    db.refresh(holding)
    _sync_to_notion(holding, db)
    return holding


@router.patch("/{holding_id}", response_model=schemas.HoldingOut)
def update_holding(
    holding_id: int, payload: schemas.HoldingUpdate, db: Session = Depends(get_db)
):
    holding = db.get(models.Holding, holding_id)
    if holding is None:
        raise HTTPException(status_code=404, detail="holding not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(holding, field, value)
    db.commit()
    db.refresh(holding)
    _sync_to_notion(holding, db)
    return holding


@router.delete("/{holding_id}", status_code=204)
def delete_holding(holding_id: int, db: Session = Depends(get_db)):
    holding = db.get(models.Holding, holding_id)
    if holding is None:
        raise HTTPException(status_code=404, detail="holding not found")
    try:
        notion.archive_page(holding.notion_page_id)
    except Exception:
        logger.exception("unexpected error archiving holding %s in Notion", holding_id)
    db.delete(holding)
    db.commit()
