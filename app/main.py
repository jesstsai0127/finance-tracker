from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import Base, engine
from app.routers import accounts, holdings, networth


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
