"""Build the downloadable PDF report from an analysis result.

The report is generated from the same AnalysisResponse the screen shows,
so every number in it comes from the one analysis pipeline.
"""

import re
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.reporting import charts
from app.schemas.responses import AnalysisResponse

FONTS = Path(__file__).parent / "fonts"
_fonts_registered = False

INK = colors.HexColor("#16181b")
INK_2 = colors.HexColor("#4a4f57")
HAIRLINE = colors.HexColor("#c9ccd1")
SIGNAL = colors.HexColor("#d4441c")
WARNING = colors.HexColor("#8a5a00")
ERROR = colors.HexColor("#b42318")

STATUS_TEXT = {
    "completed": "Completed",
    "completed_with_warnings": "Completed with warnings",
    "fit_rejected": "Fit rejected",
}


def _register_fonts() -> None:
    # IBM Plex (SIL Open Font License, see fonts/OFL-IBM-Plex.txt). Unlike the
    # PDF base fonts it includes the symbols an engineering report needs: Δ, μ, ², −.
    global _fonts_registered
    if _fonts_registered:
        return
    pdfmetrics.registerFont(TTFont("Plex", FONTS / "IBMPlexSans-Regular.ttf"))
    pdfmetrics.registerFont(TTFont("PlexBold", FONTS / "IBMPlexSans-SemiBold.ttf"))
    pdfmetrics.registerFont(TTFont("PlexMono", FONTS / "IBMPlexMono-Regular.ttf"))
    pdfmetrics.registerFontFamily("Plex", normal="Plex", bold="PlexBold", italic="Plex", boldItalic="PlexBold")
    _fonts_registered = True


def _styles() -> dict[str, ParagraphStyle]:
    base = ParagraphStyle("base", fontName="Plex", fontSize=8.5, leading=11.5, textColor=INK)
    return {
        "base": base,
        "small": ParagraphStyle("small", parent=base, fontSize=7.5, leading=10, textColor=INK_2),
        "title": ParagraphStyle("title", parent=base, fontName="PlexBold", fontSize=14, leading=17),
        "h2": ParagraphStyle("h2", parent=base, fontName="PlexBold", fontSize=10.5, leading=13, spaceBefore=10, spaceAfter=5),
        "label": ParagraphStyle("label", parent=base, fontSize=6.5, leading=8, textColor=INK_2),
        "value": ParagraphStyle("value", parent=base, fontName="PlexMono", fontSize=9, leading=11.5),
        "big": ParagraphStyle("big", parent=base, fontName="PlexMono", fontSize=14, leading=17),
        "cell": ParagraphStyle("cell", parent=base, fontName="PlexMono", fontSize=7.5, leading=9.5, alignment=TA_RIGHT),
        "head": ParagraphStyle("head", parent=base, fontSize=6.5, leading=8, textColor=INK_2, alignment=TA_RIGHT),
    }


def report_filename(result: AnalysisResponse) -> str:
    """Safe file name such as KAL-12_deliverability_2026-12-17.pdf."""
    well = re.sub(r"[^A-Za-z0-9._-]+", "_", result.summary.well.well_name).strip("._") or "well"
    return f"{well[:60]}_deliverability_{result.summary.well.analysis_date.isoformat()}.pdf"


def _num(value: float, decimals: int = 0) -> str:
    text = f"{abs(value):,.{decimals}f}"
    return f"\u2212{text}" if value < 0 and float(text.replace(",", "")) != 0 else text


def _signed(value: float, decimals: int) -> str:
    text = _num(value, decimals)
    return text if text.startswith("\u2212") or float(text.replace(",", "")) == 0 else f"+{text}"


def _sci(value: float) -> str:
    mantissa, exponent = f"{value:.3e}".split("e")
    return f"{mantissa} \u00d7 10<super>{int(exponent)}</super>"


def _ruled_table(rows, widths, header_rows=1, align_right_from=1) -> Table:
    table = Table(rows, colWidths=widths, repeatRows=header_rows)
    table.setStyle(
        TableStyle(
            [
                ("LINEABOVE", (0, 0), (-1, 0), 0.9, INK),
                ("LINEBELOW", (0, header_rows - 1), (-1, header_rows - 1), 0.9, INK),
                ("LINEBELOW", (0, header_rows), (-1, -1), 0.4, HAIRLINE),
                ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return table


def build_report(result: AnalysisResponse, generated_at: datetime | None = None) -> bytes:
    _register_fonts()
    s = _styles()
    generated_at = generated_at or datetime.now(timezone.utc)
    summary, params, stats = result.summary, result.parameters, result.fit_statistics
    well = summary.well
    page_width = A4[0] - 36 * mm

    story = []

    # Title block
    def cell(label: str, value: str):
        return [Paragraph(label.upper(), s["label"]), Paragraph(value or "\u2014", s["value"])]

    title = Table(
        [
            [
                [Paragraph("Gas well deliverability", s["title"]), Paragraph("Rawlins\u2013Schellhardt back-pressure analysis report", s["small"])],
                cell("Well", well.well_name),
                cell("Field", well.field_name or ""),
                cell("Zone", well.reservoir_zone or ""),
                cell("Analysis date", well.analysis_date.isoformat()),
            ]
        ],
        colWidths=[page_width * 0.32] + [page_width * 0.17] * 4,
    )
    title.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.9, INK),
                ("LINEBEFORE", (1, 0), (-1, 0), 0.5, INK),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story += [title, Spacer(1, 8)]

    # Summary and parameters
    status_colour = {"completed": "#1f6b3a", "completed_with_warnings": "#8a5a00", "fit_rejected": "#b42318"}[result.status]
    lo, hi = params.n_confidence_95
    aof_text = f"{_num(result.aof.aof_mscf_d)} Mscf/d" if result.aof else "\u2014 (fit rejected)"
    coverage = f"{result.aof.drawdown_coverage * 100:.0f}% of Pr\u00b2" if result.aof else "\u2014"
    key_values = [
        [Paragraph("Status", s["label"]), Paragraph(f'<font color="{status_colour}">{STATUS_TEXT[result.status]}</font>', s["value"]),
         Paragraph("Reservoir pressure, Pr", s["label"]), Paragraph(f"{_num(summary.reservoir_pressure_psia, 1)} psia", s["value"])],
        [Paragraph("Exponent n", s["label"]), Paragraph(f"{params.n:.4f}  (95% CI {lo:.3f}\u2013{hi:.3f}, SE {params.n_standard_error:.4f})", s["value"]),
         Paragraph("Observations used", s["label"]), Paragraph(f"{summary.observations_used} of {summary.observations_supplied}", s["value"])],
        [Paragraph("Coefficient C", s["label"]), Paragraph(f"{_sci(params.c)}  Mscf/d \u00f7 (psia\u00b2)<super>{params.n:.4f}</super>", s["value"]),
         Paragraph("R\u00b2, log scale", s["label"]), Paragraph(f"{stats.r_squared_log:.5f}", s["value"])],
        [Paragraph("AOF, theoretical", s["label"]), Paragraph(f'<font color="#d4441c">{aof_text}</font>', s["value"]),
         Paragraph("RMSE, log scale (ln q)", s["label"]), Paragraph(f"{stats.rmse_log:.5f}", s["value"])],
        [Paragraph("Drawdown coverage", s["label"]), Paragraph(coverage, s["value"]),
         Paragraph("Degrees of freedom", s["label"]), Paragraph(str(stats.degrees_of_freedom), s["value"])],
    ]
    kv = Table(key_values, colWidths=[page_width * 0.17, page_width * 0.43, page_width * 0.2, page_width * 0.2])
    kv.setStyle(
        TableStyle(
            [
                ("LINEABOVE", (0, 0), (-1, 0), 0.9, INK),
                ("LINEBELOW", (0, 0), (-1, -1), 0.4, HAIRLINE),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story += [Paragraph("Deliverability", s["h2"]), kv]
    story.append(Paragraph("AOF is a theoretical extrapolation to Pwf = 0 psia, not an achievable or safe operating rate.", s["small"]))

    # Charts
    chart_w = page_width / 2 - 4
    chart_h = 62 * mm
    charts_table = Table(
        [
            [Paragraph("Deliverability curve", s["label"]), Paragraph("Back-pressure plot, log\u2013log", s["label"])],
            [charts.deliverability_curve(result, chart_w, chart_h), charts.back_pressure_plot(result, chart_w, chart_h)],
        ],
        colWidths=[page_width / 2] * 2,
    )
    charts_table.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 1), (-1, 1), 4)]))
    story += [
        Paragraph("Curves", s["h2"]),
        charts_table,
        Paragraph("Solid: tested pressure range. Dashed: extrapolated. Filled points: used in fit. Hollow: excluded.", s["small"]),
    ]

    # Test data and fit
    header = [Paragraph(t, s["head"]) for t in ["Test", "Fit", "Pwf<br/>psia", "q measured<br/>Mscf/d", "\u0394p\u00b2<br/>psia\u00b2", "q predicted<br/>Mscf/d", "Residual<br/>ln q", "Residual<br/>%"]]
    rows = [header]
    for o in result.observations:
        rows.append(
            [
                Paragraph(o.test_id, s["cell"]),
                Paragraph("yes" if o.use_in_fit else "excluded", s["cell"]),
                Paragraph(_num(o.flowing_bhp_psia, 1), s["cell"]),
                Paragraph(_num(o.gas_rate_mscf_d, 1), s["cell"]),
                Paragraph(_num(o.delta_p_squared_psia2), s["cell"]),
                Paragraph(_num(o.predicted_rate_mscf_d, 1), s["cell"]),
                Paragraph(_signed(o.residual_log, 4), s["cell"]),
                Paragraph(_signed(o.residual_percent, 2), s["cell"]),
            ]
        )
    widths = [0.09, 0.11, 0.11, 0.13, 0.15, 0.14, 0.14, 0.13]
    story += [Paragraph("Test data and fit", s["h2"]), _ruled_table(rows, [w * page_width for w in widths])]

    # Warnings
    story.append(Paragraph("Warnings", s["h2"]))
    if result.issues:
        for issue in result.issues:
            colour = "#b42318" if issue.severity == "error" else "#8a5a00"
            tag = "ERR" if issue.severity == "error" else "WARN"
            story.append(Paragraph(f'<font name="PlexMono" color="{colour}">{tag}</font>  {_escape(issue.message)}', s["base"]))
    else:
        story.append(Paragraph("None.", s["base"]))

    # Method and limitations
    method = [
        Paragraph("Method", s["h2"]),
        Paragraph(f"{_escape(result.method.equation)}. {_escape(result.method.regression)}.", s["base"]),
        Paragraph("Limitations", s["h2"]),
    ] + [Paragraph(f"\u2022 {_escape(text)}", s["base"]) for text in result.limitations]
    story.append(KeepTogether(method))

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Plex", 6.5)
        canvas.setFillColor(INK_2)
        canvas.drawString(18 * mm, 10 * mm, f"gas-deliverability \u00b7 generated {generated_at:%Y-%m-%d %H:%M} UTC")
        canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
        canvas.restoreState()

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=18 * mm,
        title=f"Deliverability analysis, {well.well_name}",
        author="gas-deliverability",
    )
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
