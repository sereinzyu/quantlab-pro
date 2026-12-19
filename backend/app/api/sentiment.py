"""市场情绪接口。"""
from __future__ import annotations
from fastapi import APIRouter
from app.services import sentiment

router = APIRouter(prefix="/api/sentiment", tags=["sentiment"])


@router.get("/overview")
def sentiment_overview():
    return sentiment.overview()
