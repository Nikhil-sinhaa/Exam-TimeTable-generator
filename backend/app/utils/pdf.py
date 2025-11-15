from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib import colors
import pandas as pd
import os

def export_timetable_pdf(df: pd.DataFrame, filename: str = "timetable.pdf"):
    os.makedirs("static", exist_ok=True)
    full_path = f"static/{filename}"
    doc = SimpleDocTemplate(full_path, pagesize=A4)
    elements = []

    data = [['Date', 'Day', 'FN (9:30–12:30)', 'AN (2:00–5:00)']]
    for _, row in df.iterrows():
        fn_courses = "<br/>".join(row['FN'].split(', ')) if pd.notna(row['FN']) else ""
        an_courses = "<br/>".join(row['AN'].split(', ')) if pd.notna(row['AN']) else ""
        data.append([
            row['date'], row['day'],
            Paragraph(fn_courses),
            Paragraph(an_courses)
        ])

    table = Table(data)
    table.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.5, colors.black),
        ('FONTSIZE', (0,0), (-1,-1), 9),
        ('ALIGN', (2,1), (-1,-1), 'CENTER'),
        ('VALIGN', (2,1), (-1,-1), 'MIDDLE'),
    ]))
    elements.append(table)
    doc.build(elements)
    return full_path
