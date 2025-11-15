from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import date, time

class FacultyBase(BaseModel):
    faculty_id: str
    name: Optional[str] = None
    email: Optional[str] = None
    department: Optional[str] = None
    designation: Optional[str] = None

class FacultyResponse(FacultyBase):
    total_invigilations: Optional[int] = 0
    is_active: Optional[bool] = True
    
    class Config:
        from_attributes = True

class FacultyScheduleResponse(BaseModel):
    faculty_id: str
    date: date
    slot: str
    course_code: str
    hall_id: str
    student_count: int
    
    class Config:
        from_attributes = True