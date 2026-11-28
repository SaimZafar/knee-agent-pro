"""PDF export of an analysis: disclaimer, results table, top evidence slices, report text."""
import io, re
from xml.sax.saxutils import escape
import numpy as np
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from ..ml.common import PLANES, TASKS
from . import storage
from .images import png_bytes

LABEL = {"abnormal": "Abnormal", "acl": "ACL tear", "meniscus": "Meniscal tear"}


def _md(line: str) -> str:
    t = escape(line)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<!\w)_(.+?)_(?!\w)", r"<i>\1</i>", t)
    return t


def build_pdf(exam, analysis) -> bytes:
    r, ss = analysis.result or {}, getSampleStyleSheet()
    buf = io.BytesIO(); doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
                                                title=f"Knee MRI evidence report - exam {exam.id}")
    el = [Paragraph("Knee MRI evidence report", ss["Title"]),
          Paragraph("<b>Research prototype. Not a medical device. Not for diagnosis or treatment decisions. A qualified radiologist must review any real exam.</b>", ss["Normal"]), Spacer(1, 4 * mm)]
    if analysis.demo:
        el += [Paragraph("<font color='#b00020'><b>DEMO MODE: the numbers below are placeholders, not model output.</b></font>", ss["Normal"]), Spacer(1, 3 * mm)]
    if exam.source == "sample":
        el += [Paragraph("<i>This exam is a synthetic sample, not a real MRI.</i>", ss["Normal"]), Spacer(1, 3 * mm)]
    el.append(Paragraph(f"Exam: {escape(exam.title)} (id {exam.id}) | Patient ref: {escape(exam.patient_ref or '-')} | Mode: {analysis.mode} | "
                        f"Backend: {escape(analysis.backend)} | Run: {analysis.created_at:%Y-%m-%d %H:%M} UTC", ss["Normal"]))
    el.append(Spacer(1, 4 * mm))
    rows = [["Label", "Probability", "Threshold", "Call (full mode)", "Uncertain", "Fold spread"]]
    for t in TASKS:
        call = ("positive" if r["calls"][t] else "negative") if r.get("calls_reliable") else "full mode only"
        rows.append([LABEL[t], f"{r['probabilities'][t]:.3f}", f"{r['thresholds'][t]:.2f}", call, "yes" if r["uncertain"][t] else "no", f"{r['fold_spread'][t]:.3f}"])
    tb = Table(rows, hAlign="LEFT"); tb.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef7")), ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                                                              ("FONTSIZE", (0, 0), (-1, -1), 9), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]))
    el += [tb, Spacer(1, 5 * mm), Paragraph("Top-contributing slice per plane", ss["Heading3"])]
    for t in TASKS:
        cells = []
        for p in PLANES:
            c = np.array(r["contributions"][t][p]); k = int(np.argmax(c)); s = r["slices_used"][p][k]
            try:
                img = Image(io.BytesIO(png_bytes(storage.slice_of(exam.id, p, s), 220)), width=38 * mm, height=38 * mm)
            except Exception:
                img = Paragraph("(slice unavailable)", ss["Normal"])
            cells.append([img, Paragraph(f"{p}, slice {s}<br/>{c[k]:+.2f}", ss["Normal"])])
        row = Table([[LABEL[t]] + [x for pair in cells for x in (pair[0],)], [""] + [pair[1] for pair in cells]], colWidths=[28 * mm] + [44 * mm] * 3)
        row.setStyle(TableStyle([("FONTSIZE", (0, 0), (-1, -1), 8), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        el += [row, Spacer(1, 2 * mm)]
    el += [Spacer(1, 3 * mm), Paragraph("Report", ss["Heading3"])]
    for line in (analysis.report_text or "").splitlines():
        if not line.strip():
            el.append(Spacer(1, 2 * mm)); continue
        bullet = line.lstrip().startswith("- ")
        el.append(Paragraph(("&bull; " if bullet else "") + _md(line.lstrip()[2:] if bullet else line), ss["Normal"]))
    doc.build(el)
    return buf.getvalue()
