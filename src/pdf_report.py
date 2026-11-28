from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
    PageBreak,
)


BACKGROUND = colors.HexColor("#0E1117")
PANEL = colors.HexColor("#1B1F2A")
TEXT = colors.HexColor("#FAFAFA")
MUTED = colors.HexColor("#B0B8C4")
ACCENT = colors.HexColor("#4C9BE8")


def create_pdf_report(
    df,
    aggregated_df,
    fig_potential,
    fig_challenge,
    fig_mon,
    fig_dartboard,
):
    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=18 * mm,
        bottomMargin=15 * mm,
        title="MON Attractiveness Analysis",
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=23,
        textColor=TEXT,
        alignment=TA_CENTER,
        spaceAfter=8,
    )

    heading_style = ParagraphStyle(
        "CustomHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=15,
        textColor=ACCENT,
        spaceBefore=12,
        spaceAfter=8,
    )

    body_style = ParagraphStyle(
        "CustomBody",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=9,
        leading=13,
        textColor=TEXT,
    )

    story = []

    def add_background(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(BACKGROUND)
        canvas.rect(
            0,
            0,
            doc.pagesize[0],
            doc.pagesize[1],
            fill=1,
            stroke=0,
        )

        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica", 8)
        canvas.drawRightString(
            doc.pagesize[0] - 15 * mm,
            8 * mm,
            f"Page {doc.page}",
        )
        canvas.restoreState()

    def make_table(data, widths=None):
        table = Table(data, colWidths=widths, repeatRows=1)

        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), PANEL),
            ("TEXTCOLOR", (0, 0), (-1, 0), ACCENT),
            ("BACKGROUND", (0, 1), (-1, -1), BACKGROUND),
            ("TEXTCOLOR", (0, 1), (-1, -1), TEXT),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#343A46")),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ]))

        return table

    def add_graph(figure, width=245 * mm, height=135 * mm):
        image_data = figure.to_image(
            format="png",
            width=1400,
            height=800,
            scale=2,
        )

        image_buffer = BytesIO(image_data)
        return Image(image_buffer, width=width, height=height)

    # Title
    story.append(Paragraph("MON Attractiveness Analysis", title_style))
    story.append(Paragraph(
        "Business Opportunity Evaluation Report",
        ParagraphStyle(
            "Subtitle",
            parent=body_style,
            alignment=TA_CENTER,
            textColor=MUTED,
        ),
    ))
    story.append(Spacer(1, 12 * mm))

    # Aggregated opportunity overview
    story.append(Paragraph("Opportunity Overview", heading_style))

    summary_data = [
        ["Opportunity", "Potential", "Challenge", "Quadrant"]
    ]

    for _, row in aggregated_df.iterrows():
        summary_data.append([
            str(row["Opportunity Name"]),
            str(row["Collapsed Potential"]),
            str(row["Collapsed Challenge"]),
            str(row["Quadrant"]),
        ])

    story.append(make_table(
        summary_data,
        widths=[110 * mm, 35 * mm, 35 * mm, 55 * mm],
    ))

    # Detailed Potential Evaluation
    story.append(Spacer(1, 8 * mm))
    story.append(Paragraph("Potential Evaluation", heading_style))

    potential_columns = [
        "Opportunity Name",
        "P1 - Reason to Buy",
        "P2 - Market Size",
        "P3 - Economic Viability",
    ]

    potential_data = [potential_columns]

    for _, row in df[potential_columns].iterrows():
        potential_data.append([
            "" if value is None else str(value)
            for value in row
        ])

    story.append(make_table(
        potential_data,
        widths=[95 * mm, 55 * mm, 55 * mm, 55 * mm],
    ))

    # Detailed Challenge Evaluation
    story.append(Spacer(1, 8 * mm))
    story.append(Paragraph("Challenge Evaluation", heading_style))

    challenge_columns = [
        "Opportunity Name",
        "C1 - Implementation Difficulty",
        "C2 - Time to Revenue",
        "C3 - External Risks",
    ]

    challenge_data = [challenge_columns]

    for _, row in df[challenge_columns].iterrows():
        challenge_data.append([
            "" if value is None else str(value)
            for value in row
        ])

    story.append(make_table(
        challenge_data,
        widths=[95 * mm, 55 * mm, 55 * mm, 55 * mm],
    ))

    # Potential graph
    story.append(PageBreak())
    story.append(Paragraph("Potential Analysis", heading_style))
    story.append(add_graph(fig_potential))

    # Challenge graph
    story.append(PageBreak())
    story.append(Paragraph("Challenge Analysis", heading_style))
    story.append(add_graph(fig_challenge))

    # MON Attractiveness Map
    story.append(PageBreak())
    story.append(Paragraph("MON Attractiveness Map", heading_style))
    story.append(add_graph(fig_mon))

    # Agile Focus Dartboard
    story.append(PageBreak())
    story.append(Paragraph("Agile Focus Dartboard", heading_style))
    story.append(add_graph(fig_dartboard))

    # Quadrant interpretations
    story.append(PageBreak())
    story.append(Paragraph("Quadrant Interpretations", heading_style))

    interpretations = [
        [
            Paragraph(
                "<b>Gold Mine</b><br/>"
                "High / Super High Potential, Low / Mid Challenge<br/>"
                "High value with relatively low barriers to entry; "
                "ideal as a primary market focus.",
                body_style,
            ),
            Paragraph(
                "<b>Moon Shot</b><br/>"
                "High / Super High Potential, High / Super High Challenge<br/>"
                "Massive upside, but difficult, costly, or slow to capture; "
                "best kept open as a long-term growth option.",
                body_style,
            ),
        ],
        [
            Paragraph(
                "<b>Quick Win</b><br/>"
                "Low / Mid Potential, Low / Mid Challenge<br/>"
                "Smaller upside, but easy and fast to enter; useful for "
                "generating early cash flow or acting as a backup option.",
                body_style,
            ),
            Paragraph(
                "<b>Questionable</b><br/>"
                "Low / Mid Potential, High / Super High Challenge<br/>"
                "Limited reward paired with high difficulty and risk; "
                "typically placed in storage rather than pursued.",
                body_style,
            ),
        ],
    ]

    interpretation_table = Table(
        interpretations,
        colWidths=[125 * mm, 125 * mm],
        rowHeights=[45 * mm, 45 * mm],
    )

    interpretation_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PANEL),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#343A46")),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#343A46")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 12),
    ]))

    story.append(interpretation_table)

    document.build(
        story,
        onFirstPage=add_background,
        onLaterPages=add_background,
    )

    buffer.seek(0)
    return buffer.getvalue()
