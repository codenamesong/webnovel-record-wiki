"""Standalone FastAPI backend for the 괴담출근 wiki search."""

from contextlib import asynccontextmanager
from pathlib import Path
from secrets import compare_digest
from typing import Annotated
import os

from fastapi import Depends, FastAPI, HTTPException, Request, Security
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field, StringConstraints

from wiki_search import Passage, load_passages, search_passages


ROOT = Path(__file__).resolve().parent
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


class SearchRequest(BaseModel):
    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)] = Field(
        examples=["소원권"],
    )


class SearchResponse(BaseModel):
    query: str
    results: list[Passage]


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.passages = load_passages(ROOT)
    yield


app = FastAPI(title="괴담출근 위키 검색", lifespan=lifespan)


def require_service_key(key: Annotated[str | None, Security(api_key_header)]) -> None:
    if not key:
        raise HTTPException(status_code=401, detail="서비스 API 키가 필요합니다.")
    expected = os.environ.get("SERVICE_API_KEY")
    if not expected:
        raise HTTPException(status_code=503, detail="검색 서비스 설정을 확인해 주세요.")
    if not compare_digest(key.encode("utf-8"), expected.encode("utf-8")):
        raise HTTPException(status_code=401, detail="서비스 API 키가 필요합니다.")


@app.get("/health")
def health() -> dict[str, bool]:
    return {"ok": True}


@app.post("/api/search", dependencies=[Depends(require_service_key)])
def search(payload: SearchRequest, request: Request) -> SearchResponse:
    return SearchResponse(query=payload.query, results=search_passages(payload.query, request.app.state.passages))
