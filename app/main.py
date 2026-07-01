import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from app.agent import handle_chat
from app.catalog import get_catalog
from app.config import get_settings
from app.models import ChatRequest, ChatResponse, HealthResponse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    catalog = get_catalog()
    logger.info("Loaded %s catalog items from %s", len(catalog.items), settings.catalog_path)
    yield


app = FastAPI(title="SHL Assessment Recommender", version="1.0.0", lifespan=lifespan)


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse()


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    if len(request.messages) > 8:
        raise HTTPException(status_code=400, detail="Conversation exceeds 8-turn limit.")

    roles = [m.role for m in request.messages]
    if roles[-1] != "user":
        raise HTTPException(status_code=400, detail="Last message must be from the user.")

    try:
        return await handle_chat(request.messages)
    except Exception as exc:
        logger.exception("chat failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc
