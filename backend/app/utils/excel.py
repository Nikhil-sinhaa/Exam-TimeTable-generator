import pandas as pd
from fastapi import HTTPException
from typing import List

def read_excel(file) -> pd.DataFrame:
    """
    Read uploaded Excel/CSV file into a pandas DataFrame.
    Supports .xlsx and .csv.
    """
    try:
        if file.filename.endswith('.csv'):
            return pd.read_csv(file.file)
        else:
            return pd.read_excel(file.file, engine='openpyxl')
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read file: {str(e)}")


def _check_columns(df: pd.DataFrame, required: List[str], template_name: str):
    """Helper to validate required columns."""
    missing = [col for col in required if col not in df.columns]
    if missing:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid {template_name} template. Missing columns: {', '.join(missing)}"
        )


def validate_students(df: pd.DataFrame):
    required = ['Student_ID', 'Name', 'Semester', 'Registered_Course_Codes']
    _check_columns(df, required, "student")

    # Basic data validation
    if df['Student_ID'].duplicated().any():
        raise HTTPException(400, "Duplicate Student_ID found")

    if not df['Semester'].between(1, 8).all():
        raise HTTPException(400, "Semester must be between 1 and 8")

    # Ensure course codes are comma-separated strings
    if not df['Registered_Course_Codes'].apply(lambda x: isinstance(x, str)).all():
        raise HTTPException(400, "Registered_Course_Codes must be comma-separated strings")


def validate_courses(df: pd.DataFrame):
    required = [
        'Course_Code', 'Course_Name', 'Type', 'Credits',
        'Enrolled_Student_Count', 'Semester', 'Coordinating_Faculty_ID'
    ]
    _check_columns(df, required, "course")

    if df['Course_Code'].duplicated().any():
        raise HTTPException(400, "Duplicate Course_Code found")

    valid_types = {'Major', 'Minor', 'Elective'}
    if not df['Type'].isin(valid_types).all():
        raise HTTPException(400, f"Course Type must be one of: {', '.join(valid_types)}")

    if not df['Credits'].between(1, 6).all():
        raise HTTPException(400, "Credits must be between 1 and 6")

    if not df['Enrolled_Student_Count'].ge(0).all():
        raise HTTPException(400, "Enrolled_Student_Count cannot be negative")

    if not df['Semester'].between(1, 8).all():
        raise HTTPException(400, "Semester must be between 1 and 8")


def validate_faculty(df: pd.DataFrame):
    required = ['Faculty_ID', 'Name', 'Department', 'Email']
    _check_columns(df, required, "faculty")

    if df['Faculty_ID'].duplicated().any():
        raise HTTPException(400, "Duplicate Faculty_ID found")

    if not df['Email'].str.contains(r'^[^@]+@[^@]+\.[^@]+$', regex=True).all():
        raise HTTPException(400, "Invalid email format in Email column")

    # Optional: validate department names
    # known_depts = {"CSE", "ECE", "Math", "Physics"}
    # if not df['Department'].isin(known_depts).all():
    #     raise HTTPException(400, f"Unknown department. Use: {', '.join(known_depts)}")


def validate_halls(df: pd.DataFrame):
    required = ['Hall_ID', 'Capacity', 'Type', 'Accessibility_Features']
    _check_columns(df, required, "hall")

    if df['Hall_ID'].duplicated().any():
        raise HTTPException(400, "Duplicate Hall_ID found")

    if not df['Capacity'].gt(0).all():
        raise HTTPException(400, "Capacity must be greater than 0")

    valid_types = {'Lecture Hall', 'Lab', 'Auditorium'}
    if not df['Type'].isin(valid_types).all():
        raise HTTPException(400, f"Hall Type must be one of: {', '.join(valid_types)}")

    # Accessibility_Features should be comma-separated
    if not df['Accessibility_Features'].apply(lambda x: isinstance(x, str)).all():
        raise HTTPException(400, "Accessibility_Features must be comma-separated strings")