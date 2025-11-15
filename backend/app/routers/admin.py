
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse, JSONResponse
import pandas as pd
import os
import shutil
from datetime import datetime, timedelta
import logging
from typing import List, Dict, Any
import math
import random

# CP-SAT
try:
    from ortools.sat.python import cp_model
except ImportError as e:
    raise ImportError("ortools not installed") from e

# PDF (reportlab)
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["Admin"])

UPLOAD_DIR = "/app/uploads"
STATIC_DIR = "/app/static"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(STATIC_DIR, exist_ok=True)

DATA = {
    "students": pd.DataFrame(),
    "courses": pd.DataFrame(),
    "faculty": pd.DataFrame(),
    "halls": pd.DataFrame()
}

GENERATED_SCHEDULES = {}

def validate_df(df: pd.DataFrame, required: list, name: str):
    df.columns = df.columns.str.strip()
    missing = [col for col in required if col not in df.columns]
    if missing:
        raise HTTPException(status_code=400, detail=f"{name}: Missing columns: {missing}")

# ----------------------
# Upload endpoints
# ----------------------
@router.post("/upload/students/")
async def upload_students(file: UploadFile = File(...)):
    try:
        if not file.filename.endswith('.xlsx'):
            raise HTTPException(status_code=400, detail="Only .xlsx allowed")
        path = os.path.join(UPLOAD_DIR, f"students_{datetime.now().timestamp()}.xlsx")
        with open(path, "wb") as f:
            shutil.copyfileobj(file.file, f)
        df = pd.read_excel(path)
        validate_df(df, ["Student_ID", "Name", "Registered_Course_Codes"], "Students")
        DATA["students"] = df
        return {"message": "Students uploaded", "rows": len(df)}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@router.post("/upload/courses/")
async def upload_courses(file: UploadFile = File(...)):
    try:
        if not file.filename.endswith('.xlsx'):
            raise HTTPException(status_code=400, detail="Only .xlsx allowed")
        path = os.path.join(UPLOAD_DIR, f"courses_{datetime.now().timestamp()}.xlsx")
        with open(path, "wb") as f:
            shutil.copyfileobj(file.file, f)
        df = pd.read_excel(path)
        validate_df(df, ["Course_Code", "Enrolled_Student_Count"], "Courses")
        DATA["courses"] = df
        return {"message": "Courses uploaded", "rows": len(df)}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@router.post("/upload/faculty/")
async def upload_faculty(file: UploadFile = File(...)):
    try:
        if not file.filename.endswith('.xlsx'):
            raise HTTPException(status_code=400, detail="Only .xlsx allowed")
        path = os.path.join(UPLOAD_DIR, f"faculty_{datetime.now().timestamp()}.xlsx")
        with open(path, "wb") as f:
            shutil.copyfileobj(file.file, f)
        df = pd.read_excel(path)
        validate_df(df, ["Faculty_ID"], "Faculty")
        DATA["faculty"] = df
        return {"message": "Faculty uploaded", "rows": len(df)}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@router.post("/upload/halls/")
async def upload_halls(file: UploadFile = File(...)):
    try:
        if not file.filename.endswith('.xlsx'):
            raise HTTPException(status_code=400, detail="Only .xlsx allowed")
        path = os.path.join(UPLOAD_DIR, f"halls_{datetime.now().timestamp()}.xlsx")
        with open(path, "wb") as f:
            shutil.copyfileobj(file.file, f)
        df = pd.read_excel(path)
        validate_df(df, ["Hall_ID", "Capacity"], "Halls")
        DATA["halls"] = df
        return {"message": "Halls uploaded", "rows": len(df)}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

# ----------------------
# Seating helpers
# ----------------------
def generate_seating_arrangement(hall_id: str, student_ids: List[str], hall_capacity: int) -> Dict[str, Any]:
    """
    Generate seating arrangement.
    3 columns, dynamic rows, 2 students per column per row (6 seats/row).
    Student_ids must be <= hall_capacity.
    """
    shuffled_students = student_ids.copy()
    random.shuffle(shuffled_students)

    total_seats_needed = len(shuffled_students)
    if total_seats_needed > hall_capacity:
        # Trim if too many (should not normally happen because we interleave to capacity)
        shuffled_students = shuffled_students[:hall_capacity]
        total_seats_needed = hall_capacity

    rows_needed = math.ceil(total_seats_needed / 6)
    max_rows = min(rows_needed, 12)

    seating = {
        "hall_id": hall_id,
        "total_students": total_seats_needed,
        "total_seats": hall_capacity,
        "utilization_percentage": round((total_seats_needed / hall_capacity) * 100, 1) if hall_capacity else 0,
        "layout": {
            "columns": 3,
            "rows": max_rows,
            "seats_per_row": 6,
            "total_seats": max_rows * 6
        },
        "arrangement": {},
        "student_positions": {}
    }

    student_index = 0
    for row in range(1, seating["layout"]["rows"] + 1):
        row_arrangement = {}
        for col in range(1, 4):
            col_name = f"COL{col}"
            left_seat = None
            right_seat = None

            if student_index < len(shuffled_students):
                left_seat = shuffled_students[student_index]
                seating["student_positions"][left_seat] = {
                    "row": row,
                    "column": col,
                    "position": "left",
                    "seat_number": f"R{row}C{col}L"
                }
                student_index += 1

            if student_index < len(shuffled_students):
                right_seat = shuffled_students[student_index]
                seating["student_positions"][right_seat] = {
                    "row": row,
                    "column": col,
                    "position": "right",
                    "seat_number": f"R{row}C{col}R"
                }
                student_index += 1

            row_arrangement[col_name] = {"left": left_seat, "right": right_seat}

        seating["arrangement"][f"Row{row}"] = row_arrangement

    return seating

def interleave_students_across_courses(course_list: List[str], students_by_course: Dict[str, List[str]], hall_capacity: int) -> List[str]:
    """
    Round-robin interleave students from multiple courses to mix branches in a hall.
    Returns combined list of student_ids (length <= hall_capacity).
    """
    # Make copies to pop from
    queues = [students_by_course.get(c, []).copy() for c in course_list]
    combined = []
    while any(queues) and len(combined) < hall_capacity:
        for q in queues:
            if q and len(combined) < hall_capacity:
                combined.append(q.pop(0))
    return combined

# ----------------------
# PDF generation (seating & admit)
# ----------------------
def generate_detailed_seating_plan_pdf(seating_data: Dict[str, Any], exam_info: Dict[str, Any]) -> str:
    pdf_filename = f"seating_plan_{exam_info['hall']}_{exam_info['date'].replace('-', '')}_{exam_info['slot'].replace(':','').replace(' ','')}.pdf"
    pdf_path = os.path.join(STATIC_DIR, pdf_filename)

    doc = SimpleDocTemplate(pdf_path, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = []

    title_style = styles['Title']
    title_style.alignment = 1
    elements.append(Paragraph("EXAM SEATING PLAN", title_style))
    elements.append(Spacer(1, 0.1 * inch))

    info_style = styles['Normal']
    info_style.alignment = 1
    elements.append(Paragraph(f"<b>Course:</b> {exam_info['course']}", info_style))
    elements.append(Paragraph(f"<b>Date:</b> {exam_info['date']} | <b>Slot:</b> {exam_info['slot']}", info_style))
    elements.append(Paragraph(f"<b>Hall:</b> {exam_info['hall']} | <b>Invigilator:</b> {exam_info.get('invigilator','')}", info_style))
    elements.append(Paragraph(f"<b>Total Students:</b> {seating_data.get('total_students',0)} | <b>Capacity Utilization:</b> {seating_data.get('utilization_percentage',0)}%", info_style))
    elements.append(Spacer(1, 0.3 * inch))

    elements.append(Paragraph("SEATING ARRANGEMENT LAYOUT", styles['Heading2']))
    elements.append(Spacer(1, 0.2 * inch))

    table_data = []
    header_row = ["Row ↓", "COL1 (Window Side)", "COL2 (Center)", "COL3 (Door Side)"]
    table_data.append(header_row)

    for row_name, row_data in seating_data.get("arrangement", {}).items():
        row_num = row_name.replace("Row", "")
        left_line = [f"Row {row_num}"]
        right_line = [""]
        for col in ["COL1", "COL2", "COL3"]:
            seats = row_data[col]
            left_display = seats["left"] if seats["left"] else "─────"
            right_display = seats["right"] if seats["right"] else "─────"
            left_line.append(left_display)
            right_line.append(right_display)
        table_data.append(left_line)
        table_data.append(right_line)
        table_data.append(["", "─────────", "─────────", "─────────"])

    if table_data and table_data[-1][0] == "":
        table_data.pop()

    table = Table(table_data, colWidths=[1*inch, 2.2*inch, 2.2*inch, 2.2*inch])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#2c3e50")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        ('BACKGROUND', (0, 1), (0, -1), colors.HexColor("#34495e")),
        ('TEXTCOLOR', (0, 1), (0, -1), colors.whitesmoke),
        ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold'),
        ('BACKGROUND', (1, 1), (-1, -1), colors.HexColor("#f8f9fa")),
        ('FONTNAME', (1, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (1, 1), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TEXTCOLOR', (1, 1), (-1, -1), colors.black),
    ]))

    elements.append(table)
    elements.append(Spacer(1, 0.3 * inch))

    elements.append(Paragraph("ROOM ORIENTATION", styles['Heading3']))
    orientation_text = [
        "• COL1: Window Side",
        "• COL2: Center Aisle",
        "• COL3: Door Side",
        "• Each row shows Left (inner) and Right (outer) seating positions",
        "• Empty seats marked with ─────"
    ]
    for text in orientation_text:
        elements.append(Paragraph(text, styles['Normal']))

    elements.append(Spacer(1, 0.2 * inch))

    footer_style = styles['Normal']
    footer_style.alignment = 1
    footer_style.fontSize = 8
    footer_style.textColor = colors.grey
    elements.append(Paragraph("Generated by Automated Exam Timetable & Seating System", footer_style))
    elements.append(Paragraph(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M')}", footer_style))

    doc.build(elements)
    return pdf_filename

def generate_student_admit_card(student_id: str, student_name: str, exam_schedule: List[Dict], seating_data: Dict) -> str:
    pdf_filename = f"admit_card_{student_id}.pdf"
    pdf_path = os.path.join(STATIC_DIR, pdf_filename)

    doc = SimpleDocTemplate(pdf_path, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = []

    title_style = styles['Title']
    title_style.alignment = 1
    elements.append(Paragraph("EXAM ADMIT CARD", title_style))
    elements.append(Spacer(1, 0.2 * inch))

    elements.append(Paragraph("STUDENT INFORMATION", styles['Heading2']))
    info_data = [
        ["Student ID:", student_id],
        ["Student Name:", student_name],
        ["Academic Year:", "2024-2025"],
        ["Generated On:", datetime.now().strftime("%Y-%m-%d %H:%M")]
    ]
    info_table = Table(info_data, colWidths=[2*inch, 4*inch])
    info_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor("#ecf0f1")),
    ]))
    elements.append(info_table)
    elements.append(Spacer(1, 0.3 * inch))

    elements.append(Paragraph("EXAM SCHEDULE", styles['Heading2']))
    schedule_data = [["Date", "Course", "Time", "Hall", "Seat Number"]]
    student_position = seating_data.get("student_positions", {}).get(student_id, {})
    seat_number = student_position.get("seat_number", "Not Assigned")

    for exam in exam_schedule:
        if student_id in seating_data.get("student_positions", {}):
            schedule_data.append([
                exam["date"],
                exam["course"],
                exam["slot"],
                exam["hall"],
                seat_number
            ])

    schedule_table = Table(schedule_data, repeatRows=1)
    schedule_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#2c3e50")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor("#f8f9fa")),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))
    elements.append(schedule_table)

    elements.append(Spacer(1, 0.3 * inch))
    elements.append(Paragraph("EXAMINATION INSTRUCTIONS", styles['Heading2']))
    instructions = [
        "1. Carry this admit card and institute ID to the exam hall",
        "2. Reach the exam hall 30 minutes before the scheduled time",
        "3. Occupy only the assigned seat mentioned above",
        "4. Follow all instructions given by the invigilator",
        "5. Mobile phones and electronic devices are strictly prohibited",
        "6. Any form of malpractice will lead to severe consequences"
    ]
    for instruction in instructions:
        elements.append(Paragraph(instruction, styles['Normal']))

    elements.append(Spacer(1, 0.3 * inch))
    footer_style = styles['Normal']
    footer_style.alignment = 1
    footer_style.fontSize = 8
    elements.append(Paragraph("This is a computer generated document. No signature required.", footer_style))

    doc.build(elements)
    return pdf_filename

# ----------------------
# Main generate-preview endpoint (with improved CP-SAT)
# ----------------------
@router.post("/generate-preview/")
async def generate_preview(start_date: str = Form(...), end_date: str = Form(...)):
    try:
        logger.info(f"Starting timetable generation for {start_date} to {end_date}")

        missing_files = []
        for name, df in DATA.items():
            if df.empty:
                missing_files.append(name)
        if missing_files:
            raise HTTPException(status_code=400, detail=f"Missing uploaded files: {', '.join(missing_files)}")

        # Parse dates
        start = datetime.strptime(start_date, "%Y-%m-%d").date()
        end = datetime.strptime(end_date, "%Y-%m-%d").date()
        if start > end:
            raise HTTPException(status_code=400, detail="Start date must be before end date")

        days = [(start + timedelta(days=i)) for i in range((end - start).days + 1)]
        slots_per_day = 3  # morning, afternoon, evening

        courses_df = DATA["courses"]
        courses = courses_df["Course_Code"].astype(str).tolist()
        students_per_course = dict(zip(
            courses_df["Course_Code"].astype(str),
            courses_df["Enrolled_Student_Count"].fillna(0).astype(int)
        ))

        halls_df = DATA["halls"]
        halls = halls_df["Hall_ID"].astype(str).tolist()
        hall_capacities = dict(zip(
            halls_df["Hall_ID"].astype(str),
            halls_df["Capacity"].fillna(0).astype(int)
        ))

        faculty_df = DATA["faculty"]
        faculties = faculty_df["Faculty_ID"].astype(str).tolist()

        students_df = DATA["students"]

        logger.info(f"Courses: {len(courses)}, Halls: {len(halls)}, Faculties: {len(faculties)}, Days: {len(days)}")

        model = cp_model.CpModel()
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = 120.0
        solver.parameters.num_search_workers = 8

        # -------------------------
        # Create assignment variables (c, d, s, h, f)
        # -------------------------
        assignments = {}
        days_shuffled = days.copy()
        random.shuffle(days_shuffled)
        for c in courses:
            for d in days_shuffled:
                for s in range(slots_per_day):
                    for h in halls:
                        for f in faculties:
                            var_name = f"a_{c}_{d}_{s}_{h}_{f}"
                            assignments[(c, d, s, h, f)] = model.NewBoolVar(var_name)

        # Each course scheduled exactly once
        for c in courses:
            course_vars = [
                assignments[(c, d, s, h, f)]
                for d in days for s in range(slots_per_day)
                for h in halls for f in faculties
            ]
            model.Add(sum(course_vars) == 1)

        # Hall capacity (90% buffer)
        for d in days:
            for s in range(slots_per_day):
                for h in halls:
                    expr = []
                    for c in courses:
                        for f in faculties:
                            expr.append(assignments[(c, d, s, h, f)] * students_per_course.get(c, 0))
                    if expr:
                        model.Add(sum(expr) <= int(hall_capacities.get(h, 0) * 0.9))

        # Faculty conflict: one invigilator max per slot
        for d in days:
            for s in range(slots_per_day):
                for f in faculties:
                    faculty_vars = [assignments[(c, d, s, h, f)] for c in courses for h in halls]
                    if faculty_vars:
                        model.Add(sum(faculty_vars) <= 1)

        # Avoid same hall consecutive slots for very large courses (>100)
        large_courses = [c for c in courses if students_per_course.get(c, 0) > 100]
        for c in large_courses:
            for d in days:
                for h in halls:
                    consecutive_vars = [assignments[(c, d, s, h, f)] for s in range(slots_per_day) for f in faculties]
                    if consecutive_vars:
                        model.Add(sum(consecutive_vars) <= 1)

        # -------------------------
        # Prefer 1 exam/day, allow 2 when needed (Option B)
        # Implement via Boolean day_ge_2[d] indicator and minimize sum(day_ge_2)
        # -------------------------
        course_day = {}  # course_day[(c,d)] -> Bool if course c is scheduled on day d
        for c in courses:
            for d in days:
                b = model.NewBoolVar(f"course_{c}_on_{d}")
                # Link with assignments: sum over slots,halls,faculties == b
                model.Add(
                    sum(assignments[(c, d, s, h, f)] for s in range(slots_per_day) for h in halls for f in faculties) == b
                )
                course_day[(c, d)] = b

        exams_on_day = {}
        day_ge_2 = {}
        for d in days:
            # integer var: number of exams on this day
            exams_var = model.NewIntVar(0, len(courses), f"exams_on_{d}")
            model.Add(exams_var == sum(course_day[(c, d)] for c in courses))
            exams_on_day[d] = exams_var

            # boolean indicates whether this day is allowed to have 2 exams (0 -> only 0 or 1 allowed)
            dg2 = model.NewBoolVar(f"day_ge_2_{d}")
            # enforce exams_on_day <= 1 + dg2 * (2 - 1)  => if dg2=0 => <=1 ; if dg2=1 => <=2
            model.Add(exams_var <= 1 + dg2 * 1)
            day_ge_2[d] = dg2

        # Objective: minimize number of days that have 2 exams (prefer 1/exam day)
        model.Minimize(sum(day_ge_2[d] for d in days))

        logger.info("Solving CP-SAT model...")
        status = solver.Solve(model)
        logger.info(f"Solver status: {solver.StatusName(status)}; wall time: {solver.WallTime():.2f}s")

        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            raise HTTPException(status_code=500, detail="No feasible schedule found. Try increasing date range, adding halls, or reducing enrollments.")

        # Build schedule
        schedule = []
        slot_names = {0: "9:00 AM - 12:00 PM", 1: "2:00 PM - 5:00 PM", 2: "6:00 PM - 9:00 PM"}
        scheduled_courses = set()
        for (c, d, s, h, f), var in assignments.items():
            if solver.Value(var):
                schedule.append({
                    "date": str(d),
                    "course": c,
                    "hall": h,
                    "invigilator": f,
                    "slot": slot_names.get(s, f"Slot {s+1}"),
                    "students": students_per_course.get(c, 0),
                    "slot_index": s
                })
                scheduled_courses.add(c)

        unscheduled_courses = set(courses) - scheduled_courses
        if unscheduled_courses:
            raise HTTPException(status_code=500, detail=f"Could not schedule all courses: {', '.join(unscheduled_courses)}")

        logger.info(f"Scheduled {len(schedule)} exams")

        # -------------------------
        # Seating: map students per course and combine per hall+date+slot
        # -------------------------
        students_by_course = {}
        student_details = {}
        for course in courses:
            course_students_df = students_df[students_df['Registered_Course_Codes'].astype(str).str.contains(course, na=False)]
            course_students = course_students_df['Student_ID'].astype(str).tolist()
            students_by_course[course] = course_students
            for _, student in course_students_df.iterrows():
                sid = str(student['Student_ID'])
                student_details[sid] = {'name': student.get('Name', 'Unknown'), 'course': course}

        # Create a mapping hall_slot -> schedule indices
        hall_slot_map: Dict[Any, List[int]] = {}
        for idx, item in enumerate(schedule):
            key = (item["date"], item["slot_index"], item["hall"])
            hall_slot_map.setdefault(key, []).append(idx)

        for key, exam_indices in hall_slot_map.items():
            date, slot_index, hall = key
            hall_capacity = hall_capacities.get(hall, 0)
            courses_in_slot = [schedule[i]["course"] for i in exam_indices]

            # prepare per-course student lists (generate placeholders if required)
            course_students_map = {}
            for c in courses_in_slot:
                lst = students_by_course.get(c, [])
                if not lst:
                    cnt = students_per_course.get(c, 0)
                    lst = [f"{c}_STU{i:03d}" for i in range(1, cnt + 1)]
                    for sid in lst:
                        student_details.setdefault(sid, {'name': f"Student {sid}", 'course': c})
                course_students_map[c] = lst

            # Interleave to fill the hall (mixed seating)
            combined_students = interleave_students_across_courses(courses_in_slot, course_students_map, hall_capacity)

            try:
                combined_seating = generate_seating_arrangement(hall, combined_students, hall_capacity)
            except Exception as e:
                logger.error(f"Failed combined seating for {hall} on {date} slot {slot_index}: {e}")
                combined_seating = None

            # Attach seating to each exam entry (combined seating + per-course filtered positions)
            if combined_seating:
                for i in exam_indices:
                    c = schedule[i]["course"]
                    # filter positions for this course
                    seats_for_course = {
                        'student_positions': {},
                        'arrangement': combined_seating.get('arrangement', {}),
                        'hall_id': hall,
                        'total_students': len([sid for sid in combined_students if (student_details.get(sid,{}).get('course')==c) or sid.startswith(f"{c}_STU")]),
                        'total_seats': hall_capacity,
                        'utilization_percentage': round((len([sid for sid in combined_students if (student_details.get(sid,{}).get('course')==c) or sid.startswith(f"{c}_STU")]) / hall_capacity) * 100, 1) if hall_capacity else 0
                    }
                    for sid, pos in combined_seating.get("student_positions", {}).items():
                        owner_course = student_details.get(sid, {}).get('course')
                        if owner_course == c or sid.startswith(f"{c}_STU"):
                            seats_for_course['student_positions'][sid] = pos
                    schedule[i]['combined_seating'] = combined_seating
                    schedule[i]['seating_arrangement'] = seats_for_course
                    schedule[i]['student_details'] = {sid: student_details.get(sid,{}) for sid in (course_students_map.get(c,[]))}
            else:
                # fallback per-course seating generation
                for i in exam_indices:
                    c = schedule[i]["course"]
                    course_students = course_students_map.get(c, [])
                    try:
                        seating_arrangement = generate_seating_arrangement(hall, course_students, hall_capacity)
                        schedule[i]['seating_arrangement'] = seating_arrangement
                        schedule[i]['student_details'] = {sid: student_details.get(sid, {}) for sid in course_students}
                    except Exception as e:
                        logger.error(f"Failed seating for {c} in fallback: {e}")
                        schedule[i]['seating_arrangement'] = None
                        schedule[i]['student_details'] = {}

        # Store generated schedule
        schedule_id = f"schedule_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        GENERATED_SCHEDULES[schedule_id] = {
            "schedule": schedule,
            "start_date": start_date,
            "end_date": end_date,
            "created_at": datetime.now(),
            "students_by_course": students_by_course,
            "student_details": student_details,
            "statistics": {
                "total_exams": len(schedule),
                "exam_days": len(set(item["date"] for item in schedule)),
                "unique_courses": len(scheduled_courses),
                "total_students": sum(item["students"] for item in schedule),
                "hall_utilization": round((sum(item["students"] for item in schedule) / 
                                         (sum(hall_capacities.values()) * len(days) * slots_per_day)) * 100, 1) if sum(hall_capacities.values())>0 else 0
            }
        }

        return JSONResponse(content={
            "success": True,
            "schedule_id": schedule_id,
            "preview": schedule,
            "statistics": GENERATED_SCHEDULES[schedule_id]["statistics"],
            "message": f"Timetable generated. Minimized days with 2 exams where possible (Option B)."
        })

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to generate preview")
        return JSONResponse(status_code=500, content={"success": False, "message": f"Failed to generate timetable: {str(e)}"})

# ----------------------
# Admit card download
# ----------------------
@router.post("/download-admit-card/")
async def download_admit_card(schedule_id: str = Form(...), student_id: str = Form(...)):
    try:
        if schedule_id not in GENERATED_SCHEDULES:
            raise HTTPException(status_code=404, detail="Schedule not found")
        schedule_data = GENERATED_SCHEDULES[schedule_id]
        schedule = schedule_data["schedule"]
        student_details = schedule_data["student_details"]

        # Find all exams where this student is present (use combined_seating -> student_positions)
        student_exams = []
        seating_for_student = None
        for exam in schedule:
            cs = exam.get("combined_seating") or exam.get("seating_arrangement")
            if cs and student_id in cs.get("student_positions", {}):
                student_exams.append(exam)
                # Use combined seating as the primary seating layout for that exam
                seating_for_student = cs

        if not student_exams:
            raise HTTPException(status_code=404, detail="Student not found in any exam or no seating assigned")

        student_info = student_details.get(student_id, {})
        student_name = student_info.get('name', 'Unknown')

        # Use seating of the first exam where student is present (admit card will list all exams)
        pdf_filename = generate_student_admit_card(student_id, student_name, student_exams, seating_for_student)
        pdf_path = os.path.join(STATIC_DIR, pdf_filename)
        return FileResponse(path=pdf_path, media_type="application/pdf", filename=pdf_filename,
                            headers={"Content-Disposition": f"attachment; filename={pdf_filename}"})
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Admit card generation failed")
        raise HTTPException(status_code=500, detail=str(e))

# ----------------------
# Download seating plan for a specific exam index
# ----------------------
@router.post("/download-seating-plan/")
async def download_seating_plan(schedule_id: str = Form(...), exam_index: int = Form(...)):
    try:
        if schedule_id not in GENERATED_SCHEDULES:
            raise HTTPException(status_code=404, detail="Schedule not found")
        schedule = GENERATED_SCHEDULES[schedule_id]["schedule"]
        if exam_index < 0 or exam_index >= len(schedule):
            raise HTTPException(status_code=400, detail="Invalid exam index")
        exam = schedule[exam_index]
        seating = exam.get("combined_seating") or exam.get("seating_arrangement")
        if not seating:
            raise HTTPException(status_code=400, detail="No seating arrangement available for this exam")
        pdf_filename = generate_detailed_seating_plan_pdf(seating, exam)
        pdf_path = os.path.join(STATIC_DIR, pdf_filename)
        return FileResponse(path=pdf_path, media_type="application/pdf", filename=pdf_filename,
                            headers={"Content-Disposition": f"attachment; filename={pdf_filename}"})
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Seating plan PDF generation failed")
        raise HTTPException(status_code=500, detail=str(e))

# ----------------------
# Stats and utilities
# ----------------------
@router.get("/schedule-stats/{schedule_id}")
async def get_schedule_stats(schedule_id: str):
    if schedule_id not in GENERATED_SCHEDULES:
        raise HTTPException(status_code=404, detail="Schedule not found")
    schedule_data = GENERATED_SCHEDULES[schedule_id]
    return {
        "success": True,
        "schedule_id": schedule_id,
        "statistics": schedule_data.get("statistics", {}),
        "generated_at": schedule_data["created_at"].isoformat(),
        "date_range": {"start": schedule_data["start_date"], "end": schedule_data["end_date"]}
    }

@router.get("/upload-status/")
async def get_upload_status():
    status = {}
    for name, df in DATA.items():
        status[name] = {"uploaded": not df.empty, "rows": len(df) if not df.empty else 0, "columns": list(df.columns) if not df.empty else []}
    return status

@router.get("/debug-data/")
async def debug_data():
    debug_info = {}
    for name, df in DATA.items():
        debug_info[name] = {
            "uploaded": not df.empty,
            "rows": len(df) if not df.empty else 0,
            "columns": list(df.columns) if not df.empty else [],
            "sample_data": df.head(3).to_dict('records') if not df.empty else []
        }
    return debug_info
