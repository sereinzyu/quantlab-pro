"""绩效分析接口。"""
from __future__ import annotations
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse, Response
from app.analytics import performance

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/metrics/{run_id}")
def get_metrics(run_id: str):
    try:
        return performance.metrics(run_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e


@router.get("/report/{run_id}")
def get_report(run_id: str, format: str = "csv"):
    try:
        if format == "html":
            return HTMLResponse(performance.report_html(run_id))
        return Response(performance.report_csv(run_id), media_type="text/csv",
                        headers={"Content-Disposition": f"attachment; filename={run_id}.csv"})
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
