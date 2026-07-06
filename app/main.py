from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, RedirectResponse

from app.database import Base, engine
from app.routers import accounts, holdings, networth

STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="finance-tracker", lifespan=lifespan)

app.include_router(accounts.router, prefix="/v1")
app.include_router(holdings.router, prefix="/v1")
app.include_router(networth.router, prefix="/v1")


@app.get("/health")
def health():
    return {"status": "ok"}


# 兩個獨立頁面（見 assistant/web-ui-style-guide.md 定案的深色版規格）：
# /net_worth 是唯讀總覽（Telegram /net_worth 指令連過來的頁面），
# /net_worth_settings 是新增/修改/刪除帳戶、持股的管理頁面，兩者不混在一起。
@app.get("/")
def root():
    return RedirectResponse(url="/net_worth")


@app.get("/net_worth")
def net_worth_page():
    return FileResponse(STATIC_DIR / "net_worth.html")


@app.get("/net_worth_settings")
def net_worth_settings_page():
    return FileResponse(STATIC_DIR / "net_worth_settings.html")
