import csv
import io
import uuid
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session

from app.core.csv_safety import sanitize_csv_cell
from app.core.rbac import (
    ALL_ROLES,
    get_client_ip,
    require_roles,
    resolve_jurisdiction_scope,
    verify_record_jurisdiction,
)
from app.database import get_db
from app.models.domain import (
    DataAvailabilityMatrix,
    GeneratedReport,
    LGDVillage,
    MMUMission,
    User,
    VulnerabilityScore,
)
from app.services.audit_service import AuditLogger

router = APIRouter(prefix="/reports", tags=["Executive Reports"])

VALID_REPORT_TYPES = {
    "DISTRICT_HEALTH_REPORT",
    "HIGH_RISK_REGISTER",
    "MMU_MISSION_LOG",
    "DATA_PROVENANCE_MATRIX",
}


class ReportRequest(BaseModel):
    report_type: str  # DISTRICT_HEALTH_REPORT, HIGH_RISK_REGISTER, MMU_MISSION_LOG, DATA_PROVENANCE_MATRIX
    district_code: Optional[int] = None
    format: str = "PDF"  # PDF or CSV


def _rows_to_csv_text(headers: list[str], data_rows: list[list[object]]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    for row in data_rows:
        writer.writerow([sanitize_csv_cell(cell) for cell in row])
    return buf.getvalue().rstrip("\r\n")


@router.post("/generate")
def generate_report(
    req: ReportRequest,
    request: Request,
    current_user: User = Depends(require_roles(ALL_ROLES)),
    db: Session = Depends(get_db),
):
    eff_dist, eff_taluk = resolve_jurisdiction_scope(current_user, req.district_code, None, db=db, request=request)
    fmt = req.format.strip().upper()
    if fmt == "EXCEL":
        # Maintain API compatibility while accurately declaring CSV output (no binary .xlsx generation)
        fmt = "CSV"
    if fmt not in ("PDF", "CSV"):
        raise HTTPException(status_code=400, detail="Unsupported report format. Use 'PDF' or 'CSV'.")
    rtype = req.report_type.strip().upper()
    if rtype not in VALID_REPORT_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported report_type '{rtype}'. Allowed: {', '.join(sorted(VALID_REPORT_TYPES))}.",
        )
    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
    now_str = now_utc.strftime("%Y-%m-%d %H:%M:%S UTC")

    lines = []
    csv_text: Optional[str] = None
    count = 0

    if rtype == "MMU_MISSION_LOG":
        q = db.query(MMUMission, LGDVillage).join(LGDVillage, MMUMission.village_code == LGDVillage.village_code)
        if eff_dist is not None:
            q = q.filter(LGDVillage.district_code == eff_dist)
        if eff_taluk is not None:
            q = q.filter(LGDVillage.taluk_code == eff_taluk)
        rows = q.order_by(MMUMission.id.desc()).limit(100).all()
        count = len(rows)
        if fmt == "CSV":
            csv_text = _rows_to_csv_text(
                ["Mission ID", "MMU ID", "Village Code", "Village Name", "Mission Name", "Scheduled Date", "Status", "Priority", "Targeted", "Served", "Assigned By"],
                [
                    [m.id, m.mmu_id, m.village_code, v.village_name, m.mission_name, m.scheduled_date, m.status, m.priority, m.beneficiaries_targeted, m.beneficiaries_served, m.assigned_by]
                    for m, v in rows
                ],
            )
        else:
            lines.extend([
                "KARNATAKA RURAL HEALTHCARE INTELLIGENCE & SPATIAL DECISION SUPPORT",
                f"OFFICIAL REPORT: {rtype}",
                f"Generated On: {now_str} | Officer: {current_user.full_name} ({current_user.role})",
                f"Jurisdiction Scope: District={eff_dist or 'Statewide'} | Taluk={eff_taluk or 'All'}",
                "=" * 78,
            ])
            for m, v in rows:
                lines.append(f"• Mission #{m.id} [{m.status}] — {m.mission_name}")
                lines.append(f"  MMU: {m.mmu_id} | Village: {v.village_name} ({m.village_code}) | Date: {m.scheduled_date}")
                lines.append(f"  Targeted: {m.beneficiaries_targeted} | Served: {m.beneficiaries_served} | Authorized By: {m.assigned_by}")
                lines.append("")
    elif rtype == "DATA_PROVENANCE_MATRIX":
        rows = db.query(DataAvailabilityMatrix).all()
        count = len(rows)
        if fmt == "CSV":
            csv_text = _rows_to_csv_text(
                ["Dataset", "Field", "Organization", "Granularity", "Frequency", "Publicly Accessible", "Missingness"],
                [
                    [d.dataset, d.field, d.source_organization, d.geographic_granularity, d.update_frequency, d.publicly_accessible, d.missingness]
                    for d in rows
                ],
            )
        else:
            lines.extend([
                "RURALPULSE DATA PROVENANCE & AVAILABILITY AUDIT REPORT",
                f"Generated On: {now_str} | Officer: {current_user.full_name} ({current_user.role})",
                "=" * 78,
            ])
            for d in rows:
                lines.append(f"• {d.dataset} [{d.source_organization}]")
                lines.append(f"  Granularity: {d.geographic_granularity} | Public: {d.publicly_accessible} | Missingness: {d.missingness}")
                lines.append(f"  Requirements: {d.access_requirements}")
                lines.append("")
    else:
        q = db.query(LGDVillage, VulnerabilityScore).join(VulnerabilityScore, LGDVillage.village_code == VulnerabilityScore.village_code)
        if eff_dist is not None:
            q = q.filter(LGDVillage.district_code == eff_dist)
        if eff_taluk is not None:
            q = q.filter(LGDVillage.taluk_code == eff_taluk)
        top_villages = q.order_by(VulnerabilityScore.score.desc()).limit(75).all()
        count = len(top_villages)
        if fmt == "CSV":
            csv_text = _rows_to_csv_text(
                ["Village Code", "Village Name", "District Name", "Taluk Name", "Vulnerability Score", "Risk Level", "7-Day Forecast Score", "Healthcare Access Subscore", "Maternal Care Subscore", "Completeness %"],
                [
                    [v.village_code, v.village_name, v.district_name, v.taluk_name, s.score, s.risk_level, s.predicted_score_7d, s.healthcare_access_subscore, s.maternal_child_subscore, s.data_completeness_pct]
                    for v, s in top_villages
                ],
            )
        else:
            lines.extend([
                "KARNATAKA RURAL HEALTHCARE INTELLIGENCE & SPATIAL DECISION SUPPORT",
                f"OFFICIAL REPORT: {rtype}",
                f"Generated On: {now_str} | Officer: {current_user.full_name} ({current_user.role})",
                f"Jurisdiction Scope: District={eff_dist or 'Statewide'} | Taluk={eff_taluk or 'All'}",
                "DISCLAIMER: Vulnerability scores support administrative planning only, not clinical diagnosis.",
                "=" * 78,
            ])
            for v, s in top_villages:
                lines.append(f"• Village: {v.village_name} (LGD: {v.village_code}) | Taluk: {v.taluk_name} | Dist: {v.district_name}")
                lines.append(f"  Score: {s.score}/100 [{s.risk_level}] | Data Completeness: {s.data_completeness_pct}% | 7d Projection: {s.predicted_score_7d}")
                lines.append(f"  Access Subscore: {s.healthcare_access_subscore} | Maternal Subscore: {s.maternal_child_subscore}")
                lines.append("")

    report_text = csv_text if csv_text is not None else "\n".join(lines)
    report_id = f"REP-KAR-{eff_dist or 'ALL'}-{int(now_utc.timestamp())}-{uuid.uuid4().hex[:6].upper()}"
    summary = f"Official {fmt} report generated containing {count} records."

    db.add(GeneratedReport(
        report_id=report_id,
        report_type=rtype,
        district_code=eff_dist,
        taluk_code=eff_taluk,
        format=fmt,
        generated_by=current_user.full_name,
        generated_by_role=current_user.role,
        summary=summary,
        content_text=report_text,
    ))
    db.commit()

    AuditLogger.log_action(
        db=db,
        user_id=current_user.email,
        user_role=current_user.role,
        action="REPORT_GENERATION",
        resource=rtype,
        target_record=report_id,
        outcome="SUCCESS",
        details={"district_code": eff_dist, "format": fmt, "records": count},
        ip_address=get_client_ip(request),
        request_method=request.method,
        request_path=request.url.path,
    )

    return {
        "report_id": report_id,
        "report_type": rtype,
        "format": fmt,
        "generated_by": current_user.full_name,
        "generated_at": now_utc.isoformat(),
        "summary": summary,
        "content_text": report_text,
        "download_url": f"/api/v1/reports/{report_id}/download",
    }


@router.get("/{report_id}/download")
def download_report(
    report_id: str,
    request: Request,
    current_user: User = Depends(require_roles(ALL_ROLES)),
    db: Session = Depends(get_db),
):
    rep = db.query(GeneratedReport).filter(GeneratedReport.report_id == report_id).first()
    if not rep:
        raise HTTPException(status_code=404, detail="Generated report not found.")

    verify_record_jurisdiction(
        current_user=current_user,
        record_district_code=rep.district_code,
        record_taluk_code=rep.taluk_code,
        db=db,
        request=request,
        resource_label=report_id,
    )

    AuditLogger.log_action(
        db=db,
        user_id=current_user.email,
        user_role=current_user.role,
        action="REPORT_DOWNLOADED",
        resource=rep.report_type,
        target_record=report_id,
        outcome="SUCCESS",
        ip_address=get_client_ip(request),
        request_method=request.method,
        request_path=request.url.path,
    )

    if rep.format in ("CSV", "EXCEL"):
        return StreamingResponse(
            iter([rep.content_text]),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{report_id}.csv"'},
        )

    # Render genuine binary PDF via ReportLab
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4
    y = height - 42
    c.setFont("Helvetica-Bold", 11)
    c.drawString(40, y, f"RuralPulse Official Report — {rep.report_type}")
    y -= 18
    c.setFont("Helvetica", 8)
    for line in rep.content_text.splitlines():
        if y < 48:
            c.showPage()
            y = height - 42
            c.setFont("Helvetica", 8)
        c.drawString(40, y, line[:105])
        y -= 12
    c.save()
    buf.seek(0)

    return StreamingResponse(
        buf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{report_id}.pdf"'},
    )
