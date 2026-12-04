"""Create a downloadable sales invoice."""

from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle


def can_download_invoice(sale):
    fields = [sale.customer.name, sale.customer.address, sale.customer.pan_vat_number, sale.notes]
    fields.extend(str(line.product) for line in sale.lines.all())
    try:
        for field in fields:
            field.encode("cp1252")
    except UnicodeEncodeError:
        return False
    return True


def invoice_pdf(sale):
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer, pagesize=A4, title=f"Kripa Group {sale.invoice_number}",
        leftMargin=40, rightMargin=40, topMargin=40, bottomMargin=40,
    )
    styles = getSampleStyleSheet()
    text_style = styles["BodyText"]
    right_style = ParagraphStyle("Numeric", parent=text_style, alignment=TA_RIGHT)

    def text(value, style=text_style):
        return Paragraph(escape(str(value)).replace("\n", "<br/>"), style)

    width = document.width
    story = [
        Paragraph("Kripa Group", styles["Title"]),
        Paragraph(f"Sales invoice {sale.invoice_number}", styles["Heading2"]),
        text(f"Date: {sale.sale_date:%d %b %Y}"),
        text(f"Customer: {sale.customer.name}"),
    ]
    if sale.customer.address:
        story.append(text(sale.customer.address))
    if sale.customer.pan_vat_number:
        story.append(text(f"PAN/VAT: {sale.customer.pan_vat_number}"))
    story.append(Spacer(1, 14))

    rows = [["Product", "Pieces", "Price per piece", "Amount"]]
    for line in sale.lines.all():
        rows.append([
            text(line.product), text(line.quantity, right_style),
            text(f"Rs. {line.unit_price:,.2f}", right_style),
            text(f"Rs. {line.line_total:,.2f}", right_style),
        ])
    rows.append(["Total (NPR)", "", "", text(f"Rs. {sale.total:,.2f}", right_style)])
    table = LongTable(rows, colWidths=[width * share for share in (.46, .10, .21, .23)], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e4efea")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ALIGN", (1, 0), (-1, 0), "RIGHT"),
        ("LINEBELOW", (0, 0), (-1, -1), .4, colors.HexColor("#d5ded9")),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(table)
    if sale.notes:
        story.extend([Spacer(1, 10), text(f"Notes: {sale.notes}")])
    document.build(story)
    buffer.seek(0)
    return buffer
