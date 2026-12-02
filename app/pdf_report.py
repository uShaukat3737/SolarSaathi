"""Generate a downloadable maintenance report from a validated Analysis."""

from __future__ import annotations

from html import escape
from io import BytesIO
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    KeepTogether,
    PageTemplate,
    PageBreak,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
except ImportError:  # pragma: no cover - only used for Urdu PDF rendering
    arabic_reshaper = None
    get_display = None


PAGE_WIDTH, PAGE_HEIGHT = letter
GREEN = colors.HexColor("#0f766e")
INK = colors.HexColor("#18312f")
MUTED = colors.HexColor("#52615f")
PALE = colors.HexColor("#e8f3ef")


def _register_fonts() -> tuple[str, str]:
    candidates = (
        ("SolarSaathiSans", Path("C:/Windows/Fonts/tahoma.ttf"), Path("C:/Windows/Fonts/tahomabd.ttf")),
        ("SolarSaathiSans", Path("C:/Windows/Fonts/arial.ttf"), Path("C:/Windows/Fonts/arialbd.ttf")),
        # macOS fallbacks (only reached when no Windows font exists); both cover Arabic script for Urdu.
        ("SolarSaathiSans", Path("/System/Library/Fonts/Supplemental/Tahoma.ttf"), Path("/System/Library/Fonts/Supplemental/Tahoma Bold.ttf")),
        ("SolarSaathiSans", Path("/System/Library/Fonts/Supplemental/Arial.ttf"), Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf")),
    )
    for name, regular, bold in candidates:
        if regular.is_file() and bold.is_file():
            if name not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(name, str(regular)))
                pdfmetrics.registerFont(TTFont(f"{name}-Bold", str(bold)))
            return name, f"{name}-Bold"
    return "Helvetica", "Helvetica-Bold"


def _urdu_text(value: str, urdu: bool) -> str:
    if not urdu or arabic_reshaper is None or get_display is None:
        return value
    return get_display(arabic_reshaper.reshape(value))


def _p(value: Any, style: ParagraphStyle, *, urdu: bool = False) -> Paragraph:
    text = escape(str(value)).replace("\n", "<br/>")
    return Paragraph(_urdu_text(text, urdu), style)


class _ReportDocTemplate(BaseDocTemplate):
    def __init__(self, stream, *, font: str, **kwargs):
        super().__init__(stream, **kwargs)
        frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="normal")
        self.addPageTemplates([PageTemplate(id="report", frames=frame, onPage=self._page_chrome)])
        self.font = font

    def _page_chrome(self, canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#d6e4df"))
        canvas.line(document.leftMargin, 0.58 * inch, PAGE_WIDTH - document.rightMargin, 0.58 * inch)
        canvas.setFont(self.font, 8)
        canvas.setFillColor(MUTED)
        canvas.drawString(document.leftMargin, 0.36 * inch, "SolarSaathi - maintenance report")
        canvas.drawRightString(PAGE_WIDTH - document.rightMargin, 0.36 * inch, f"Page {document.page}")
        canvas.restoreState()


def build_pdf(analysis, *, sample: bool = False) -> bytes:
    """Return a polished PDF without recalculating any analysis values."""
    buffer = BytesIO()
    font, bold_font = _register_fonts()
    urdu = analysis.report.language == "ur"
    alignment = TA_RIGHT if urdu else TA_LEFT
    styles = getSampleStyleSheet()
    title = ParagraphStyle("ReportTitle", parent=styles["Title"], fontName=bold_font, fontSize=22, leading=27, textColor=INK, alignment=alignment, spaceAfter=8)
    subtitle = ParagraphStyle("Subtitle", parent=styles["Normal"], fontName=font, fontSize=10, leading=14, textColor=MUTED, alignment=alignment, spaceAfter=16)
    heading = ParagraphStyle("Heading", parent=styles["Heading2"], fontName=bold_font, fontSize=13, leading=16, textColor=GREEN, alignment=alignment, spaceBefore=12, spaceAfter=6)
    body = ParagraphStyle("Body", parent=styles["BodyText"], fontName=font, fontSize=9.5, leading=14, textColor=INK, alignment=alignment, spaceAfter=6)
    small = ParagraphStyle("Small", parent=body, fontSize=8, leading=11, textColor=MUTED)
    table_body = ParagraphStyle("TableBody", parent=body, fontSize=8, leading=10, alignment=TA_LEFT)
    table_header = ParagraphStyle("TableHeader", parent=table_body, textColor=colors.white)
    doc = _ReportDocTemplate(buffer, font=font, pagesize=letter, rightMargin=0.62 * inch, leftMargin=0.62 * inch, topMargin=0.62 * inch, bottomMargin=0.78 * inch, title="SolarSaathi maintenance report")
    story = []

    story.append(_p("SolarSaathi", title, urdu=False))
    story.append(_p("Panel health and inverter review", subtitle, urdu=False))
    if sample:
        story.append(_p("Sample report using simulated inverter readings.", body, urdu=False))

    story.append(_p("Maintenance report", heading, urdu=False))
    if analysis.report.narrative:
        narrative = analysis.report.narrative
        story.append(_p("What we found: " + narrative.finding, body, urdu=urdu))
        story.append(_p("Why it matters: " + narrative.why_it_matters, body, urdu=urdu))
        story.append(_p("Next steps", heading, urdu=False))
        for index, step in enumerate(narrative.recommended_steps, 1):
            story.append(_p(f"{index}. {step}", body, urdu=urdu))
        story.append(_p(f"Urgency: {narrative.urgency}", body, urdu=False))
        story.append(_p("Escalation: " + narrative.escalation, body, urdu=urdu))
        story.append(_p(analysis.report.narrative.summary, body, urdu=urdu))
    story.append(_p(analysis.report.recommendation, body, urdu=urdu))

    metrics = []
    if analysis.report.label is not None and analysis.report.confidence is not None:
        metrics.append([_p("Photo result", small), _p(f"{analysis.report.label} ({analysis.report.confidence:.1%})", body)])
    if analysis.loss.months:
        metrics.append([_p("Estimated loss", small), _p(f"PKR {analysis.loss.total_pkr:,.2f}", body)])
    metrics.append([_p("Guidance mode", small), _p(analysis.report.guidance_mode, body)])
    metric_table = Table(metrics, colWidths=[1.65 * inch, 4.75 * inch], hAlign="LEFT")
    metric_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PALE),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#b9d8ce")),
        ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#d6e4df")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(metric_table)

    if analysis.vlm_observation:
        observation = analysis.vlm_observation
        story.append(_p("VLM photo cross-check", heading, urdu=False))
        story.append(_p(f"Possible condition: {getattr(observation, 'possible_condition', 'uncertain')}; model agreement: {getattr(observation, 'agreement', 'uncertain')}.", body, urdu=False))
        for item in getattr(observation, "visible_observations", ()):
            story.append(_p(f"- {item}", body, urdu=False))
        limitations = getattr(observation, "limitations", ())
        if limitations:
            story.append(_p("Limitations: " + "; ".join(limitations), small, urdu=False))

    story.append(_p("Output and loss", heading, urdu=False))
    if analysis.loss.months:
        rows = [[_p("Month", table_header), _p("Gap (kWh)", table_header), _p("Loss (PKR)", table_header)]]
        rows.extend([[_p(month, table_body), _p(f"{item.gap_kwh:,.2f}", table_body), _p(f"{item.loss_pkr:,.2f}", table_body)] for month, item in analysis.loss.months.items()])
        table = Table(rows, colWidths=[2.1 * inch, 1.7 * inch, 1.7 * inch], repeatRows=1, hAlign="LEFT")
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), GREEN), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#b9d8ce")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f8f6")]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(table)
    else:
        story.append(_p("No inverter readings were available; this report contains visual findings only.", body, urdu=False))
    if analysis.days:
        rows = [[_p("Date", table_header), _p("Actual kWh", table_header), _p("Expected kWh", table_header), _p("Status", table_header)]]
        outages = set(analysis.assessment.outage_days)
        rows.extend([[_p(item.day.isoformat(), table_body), _p(f"{item.actual_kwh:.2f}", table_body), _p(f"{item.expected_kwh:.2f}", table_body), _p("Zero output" if item.day in outages else "OK", table_body)] for item in analysis.days])
        story.append(Spacer(1, 8))
        story.append(Table(rows, colWidths=[1.35 * inch, 1.35 * inch, 1.45 * inch, 1.4 * inch], repeatRows=1, hAlign="LEFT", style=TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), GREEN), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#d6e4df")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fbfa")]),
            ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ])))

    story.append(_p("Maintenance sources", heading, urdu=False))
    for source in analysis.report.guidance:
        story.append(KeepTogether([_p(source.title, body, urdu=False), _p(source.text, small, urdu=False), _p(source.source_url, small, urdu=False)]))
    story.append(Spacer(1, 10))
    story.append(_p("Safety: a phone photo covers visible surface conditions only. It cannot verify electrical faults. Do not climb onto the roof or handle live electrical equipment; use a qualified technician.", small, urdu=False))
    doc.build(story)
    return buffer.getvalue()
