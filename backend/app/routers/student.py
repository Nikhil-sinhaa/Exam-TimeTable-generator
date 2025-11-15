from fastapi import APIRouter, Depends
from ..auth.deps import get_current_student

router = APIRouter()

@router.get("/timetable/{student_id}")
def get_student_timetable(student_id: str, user=Depends(get_current_student)):
    return [
        {"course": "CS301", "date": "2025-12-10", "slot": "FN", "hall": "LH101"},
        {"course": "MA301", "date": "2025-12-10", "slot": "AN", "hall": "LH102"}
    ]
