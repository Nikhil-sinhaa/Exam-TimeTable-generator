from pydantic import BaseModel
from typing import List
from datetime import date

class ExamPeriod(BaseModel):
    start_date: date
    end_date: date
