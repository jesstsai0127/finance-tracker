import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.services import notion

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/accounts", tags=["accounts"])


def _sync_to_notion(account: models.Account, db: Session) -> None:
    try:
        notion.sync_account(account, db)
    except Exception:
        logger.exception("unexpected error syncing account %s to Notion", account.id)


@router.get("", response_model=list[schemas.AccountOut])
def list_accounts(db: Session = Depends(get_db)):
    return db.query(models.Account).all()


@router.post("", response_model=schemas.AccountOut, status_code=201)
def create_account(payload: schemas.AccountCreate, db: Session = Depends(get_db)):
    data = payload.model_dump()
    if data["is_liability"] is None:
        data["is_liability"] = data["type"] in models.LEGACY_LIABILITY_TYPES
    account = models.Account(**data)
    db.add(account)
    db.commit()
    db.refresh(account)
    _sync_to_notion(account, db)
    return account


@router.patch("/{account_id}", response_model=schemas.AccountOut)
def update_account(
    account_id: int, payload: schemas.AccountUpdate, db: Session = Depends(get_db)
):
    account = db.get(models.Account, account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="account not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(account, field, value)
    db.commit()
    db.refresh(account)
    _sync_to_notion(account, db)
    return account


@router.delete("/{account_id}", status_code=204)
def delete_account(account_id: int, db: Session = Depends(get_db)):
    account = db.get(models.Account, account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="account not found")
    try:
        notion.archive_page(account.notion_page_id)
    except Exception:
        logger.exception("unexpected error archiving account %s in Notion", account_id)
    db.delete(account)
    db.commit()
