from fastapi import APIRouter, Depends
from ..auth.deps import get_current_faculty

router = APIRouter()

@router.get("/duties/{faculty_id}")
def get_duties(faculty_id: str, user=Depends(get_current_faculty)):
    return [{"exam": "CS301", "hall": "LH101", "date": "2025-12-10", "slot": "FN"}]
