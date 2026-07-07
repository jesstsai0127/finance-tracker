import logging
import os

import httpx
from sqlalchemy.orm import Session

from app.models import Account, Holding, Market

logger = logging.getLogger(__name__)

NOTION_API_BASE = "https://api.notion.com/v1"
NOTION_VERSION = "2022-06-28"


def _headers() -> dict[str, str] | None:
    api_key = os.environ.get("NOTION_API_KEY")
    if not api_key:
        return None
    return {
        "Authorization": f"Bearer {api_key}",
        "Notion-Version": NOTION_VERSION,
        "Content-Type": "application/json",
    }


def _upsert_page(page_id: str | None, database_id: str, properties: dict) -> str | None:
    headers = _headers()
    if headers is None:
        logger.warning("NOTION_API_KEY not set, skipping Notion sync")
        return None
    def _create() -> httpx.Response:
        return client.post(
            f"{NOTION_API_BASE}/pages",
            headers=headers,
            json={
                "parent": {"type": "database_id", "database_id": database_id},
                "properties": properties,
            },
        )

    try:
        with httpx.Client(timeout=10) as client:
            if page_id:
                resp = client.patch(
                    f"{NOTION_API_BASE}/pages/{page_id}",
                    headers=headers,
                    json={"properties": properties},
                )
                if resp.status_code == 404:
                    # 頁面在 Notion 那邊被刪掉了，直接建一頁新的，讓呼叫端拿到
                    # 新 page_id 覆蓋掉舊的失效 id，而不是每次都對著死掉的 id 重試
                    logger.warning("Notion page %s no longer exists, recreating", page_id)
                    resp = _create()
            else:
                resp = _create()
            resp.raise_for_status()
            return resp.json()["id"]
    except (httpx.HTTPError, KeyError) as exc:
        logger.warning("Notion sync failed: %s", exc)
        return page_id


def archive_page(page_id: str | None) -> None:
    if not page_id:
        return
    headers = _headers()
    if headers is None:
        logger.warning("NOTION_API_KEY not set, skipping Notion archive")
        return
    try:
        with httpx.Client(timeout=10) as client:
            resp = client.patch(
                f"{NOTION_API_BASE}/pages/{page_id}",
                headers=headers,
                json={"archived": True},
            )
            resp.raise_for_status()
    except httpx.HTTPError as exc:
        logger.warning("Notion archive failed: %s", exc)


def sync_account(account: Account, db: Session) -> None:
    database_id = os.environ.get("NOTION_ACCOUNTS_DB_ID")
    if not database_id:
        logger.warning("NOTION_ACCOUNTS_DB_ID not set, skipping Notion sync")
        return
    properties = {
        "Name": {"title": [{"text": {"content": account.name}}]},
        "Institution": {"rich_text": [{"text": {"content": account.institution}}]},
        "Type": {"select": {"name": account.type}},
        "Is Liability": {"checkbox": account.is_liability},
        "Balance": {"number": account.balance},
        "Currency": {"select": {"name": account.currency}},
        "Updated At": {"date": {"start": account.updated_at.isoformat()}},
    }
    new_page_id = _upsert_page(account.notion_page_id, database_id, properties)
    if new_page_id and new_page_id != account.notion_page_id:
        account.notion_page_id = new_page_id
        db.commit()


def sync_holding(holding: Holding, db: Session) -> None:
    database_id = os.environ.get("NOTION_HOLDINGS_DB_ID")
    if not database_id:
        logger.warning("NOTION_HOLDINGS_DB_ID not set, skipping Notion sync")
        return
    properties = {
        "Symbol": {"title": [{"text": {"content": holding.symbol}}]},
        "Market": {"select": {"name": Market(holding.market).value}},
        "Quantity": {"number": holding.quantity},
        "Updated At": {"date": {"start": holding.updated_at.isoformat()}},
    }
    new_page_id = _upsert_page(holding.notion_page_id, database_id, properties)
    if new_page_id and new_page_id != holding.notion_page_id:
        holding.notion_page_id = new_page_id
        db.commit()
