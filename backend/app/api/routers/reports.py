from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database.models import Niche
from app.database.session import get_db
from app.services import export_service, niche_service
from app.services.ai_service import generate_qualitative_analysis
from app.services.errors import InsufficientDataError

router = APIRouter(prefix="/api/reports", tags=["reports"])

EXPORTERS = {
    "json": ("application/json", "json", export_service.export_report_json),
    "csv": ("text/csv", "csv", export_service.export_report_csv),
    "excel": (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "xlsx",
        export_service.export_report_excel,
    ),
    "pdf": ("application/pdf", "pdf", export_service.export_report_pdf),
}


def _get_report(db: Session, niche_id: int) -> dict:
    niche = db.get(Niche, niche_id)
    if niche is None:
        raise HTTPException(status_code=404, detail="Niche not found")
    try:
        return niche_service.build_niche_report(db, niche)
    except InsufficientDataError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.get("/{niche_id}")
def get_report(niche_id: int, include_ai_analysis: bool = False, db: Session = Depends(get_db)):
    report = _get_report(db, niche_id)
    if include_ai_analysis:
        report["ai_analysis"] = generate_qualitative_analysis(report)
    return report


@router.get("/{niche_id}/export")
def export_report(niche_id: int, format: str = Query("json", pattern="^(json|csv|excel|pdf)$"), db: Session = Depends(get_db)):
    report = _get_report(db, niche_id)
    media_type, extension, exporter = EXPORTERS[format]
    content = exporter(report)
    filename = f"{report['niche']['slug']}_report.{extension}"
    return Response(
        content=content, media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
