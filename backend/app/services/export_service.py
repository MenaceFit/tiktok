"""CSV / JSON / Excel / PDF export of a niche report (spec section 45)."""
from __future__ import annotations

import csv
import io
import json

from openpyxl import Workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def export_report_json(report: dict) -> bytes:
    return json.dumps(report, indent=2, default=str).encode("utf-8")


def export_report_csv(report: dict) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["Niche", report["niche"]["name"]])
    writer.writerow(["Opportunity Score", report["opportunity_score"]])
    writer.writerow([])
    writer.writerow(["Component", "Value", "Weight"])
    for name, comp in report["opportunity_components"]["components"].items():
        writer.writerow([name, comp["value"], comp["weight"]])
    writer.writerow([])
    writer.writerow(["Metric", "Value"])
    for key, value in report["virality"].items():
        writer.writerow([f"virality.{key}", value])
    writer.writerow([])
    writer.writerow(["username", "followers", "median_views", "p90_views", "viral_video_rate",
                      "million_view_rate", "small_creator_virality_score", "is_hidden_winner"])
    for c in report["small_creator_success"]["proof"]:
        writer.writerow([c["username"], c["followers"], c["median_views"], c["p90_views"],
                          c["viral_video_rate"], c["million_view_rate"],
                          c["small_creator_virality_score"], c["is_hidden_winner"]])
    return buffer.getvalue().encode("utf-8")


def export_report_excel(report: dict) -> bytes:
    wb = Workbook()

    overview = wb.active
    overview.title = "Overview"
    overview.append(["Niche", report["niche"]["name"]])
    overview.append(["Category", report["niche"]["category"]])
    overview.append(["Opportunity Score", report["opportunity_score"]])
    overview.append(["Confidence", f"{report['confidence']['score']}% ({report['confidence']['label']})"])
    overview.append([])
    overview.append(["Component", "Value", "Weight"])
    for name, comp in report["opportunity_components"]["components"].items():
        overview.append([name, comp["value"], comp["weight"]])
    overview.append([])
    overview.append(["Virality metric", "Value"])
    for key, value in report["virality"].items():
        overview.append([key, value])

    proof_sheet = wb.create_sheet("Small Creator Proof")
    proof_sheet.append(["username", "followers", "median_views", "p90_views", "viral_video_rate",
                         "million_view_rate", "small_creator_virality_score", "is_hidden_winner"])
    for c in report["small_creator_success"]["proof"]:
        proof_sheet.append([c["username"], c["followers"], c["median_views"], c["p90_views"],
                             c["viral_video_rate"], c["million_view_rate"],
                             c["small_creator_virality_score"], c["is_hidden_winner"]])

    monetization_sheet = wb.create_sheet("Monetization")
    monetization_sheet.append(["model_type", "fit_score", "certainty", "rationale"])
    for m in report["monetization"]["models"]:
        monetization_sheet.append([m["model_type"], m["fit_score"], m["certainty"], m["rationale"]])

    formats_sheet = wb.create_sheet("Formats & Hooks")
    formats_sheet.append(["Best Formats"])
    formats_sheet.append(["name", "count", "median_views"])
    for f in report["best_formats"]:
        formats_sheet.append([f["name"], f["count"], f["median_views"]])
    formats_sheet.append([])
    formats_sheet.append(["Best Hooks"])
    formats_sheet.append(["name", "count", "median_views"])
    for h in report["best_hooks"]:
        formats_sheet.append([h["name"], h["count"], h["median_views"]])

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def export_report_pdf(report: dict) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    story = [
        Paragraph(f"Niche Report — {report['niche']['name']}", styles["Title"]),
        Paragraph(f"Opportunity Score: {report['opportunity_score']}/100", styles["Heading2"]),
        Paragraph(
            f"Confidence: {report['confidence']['score']}% ({report['confidence']['label']}) — "
            f"based on {report['dataset']['creators_analyzed']:,} creators, "
            f"{report['dataset']['videos_analyzed']:,} videos.",
            styles["Normal"],
        ),
        Spacer(1, 12),
        Paragraph("Opportunity components", styles["Heading3"]),
    ]

    component_rows = [["Component", "Value", "Weight"]] + [
        [name, str(comp["value"]), str(comp["weight"])]
        for name, comp in report["opportunity_components"]["components"].items()
    ]
    story.append(_styled_table(component_rows))
    story.append(Spacer(1, 12))

    story.append(Paragraph("Virality", styles["Heading3"]))
    virality_rows = [["Metric", "Value"]] + [[k, str(v)] for k, v in report["virality"].items()]
    story.append(_styled_table(virality_rows))
    story.append(Spacer(1, 12))

    story.append(Paragraph("Small creator proof (10k-50k followers)", styles["Heading3"]))
    proof_rows = [["Username", "Followers", "Median Views", "P90", "Score"]] + [
        [c["username"], f"{c['followers']:,}", f"{c['median_views']:,}", f"{c['p90_views']:,}",
         c["small_creator_virality_score"]]
        for c in report["small_creator_success"]["proof"][:15]
    ]
    story.append(_styled_table(proof_rows))
    story.append(Spacer(1, 12))

    story.append(Paragraph("Monetization fit", styles["Heading3"]))
    mon_rows = [["Model", "Fit score", "Certainty"]] + [
        [m["model_type"], str(m["fit_score"]), m["certainty"]] for m in report["monetization"]["models"]
    ]
    story.append(_styled_table(mon_rows))

    for flag in report.get("warnings", []):
        story.append(Spacer(1, 8))
        story.append(Paragraph(f"⚠ {flag['message']}", styles["Normal"]))

    doc.build(story)
    return buffer.getvalue()


def _styled_table(rows: list[list]) -> Table:
    table = Table(rows, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f4f6")]),
    ]))
    return table
