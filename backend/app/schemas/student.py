from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import date

class StudentBase(BaseModel):
    student_id: str
    name: Optional[str] = None
    email: Optional[str] = None
    department: Optional[str] = None
    batch_year: Optional[str] = None

class StudentResponse(StudentBase):
    registered_courses: List[str] = []
    is_active: Optional[bool] = True
    
    class Config:
        from_attributes = True

class StudentScheduleResponse(BaseModel):
    student_id: str
    course_code: str
    date: date
    slot: str
    hall_id: str
    seat_number: Optional[str] = None
    invigilator: Optional[str] = None
    
    class Config:
        from_attributes = True