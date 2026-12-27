"""Vercel entrypoint for the web novel notebook and wiki search API."""

import os

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from scripts.serve_viewer import ROOT, answer_wiki, load_local_env


load_local_env()
app = FastAPI(title="괴담출근 웹소설 기록장")


class WikiQuestion(BaseModel):
    question: str = Field(min_length=1, max_length=1000)


@app.get("/api/health")
def health():
    return {
        "ok": True,
        "provider": "upstage",
        "model": os.environ.get("WIKI_MODEL", "solar-mini-4-5"),
    }


@app.post("/api/ask-wiki")
def ask_wiki(request: WikiQuestion):
    status, payload = answer_wiki(request.question.strip())
    if status != 200:
        raise HTTPException(status_code=status, detail=payload["error"])
    return payload


app.mount("/", StaticFiles(directory=str(ROOT / "site"), html=True), name="site")
