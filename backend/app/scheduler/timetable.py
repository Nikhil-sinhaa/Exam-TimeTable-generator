from ortools.sat.python import cp_model
from datetime import timedelta
import pandas as pd
from sqlalchemy.orm import Session

def generate_timetable(db: Session, period):
    dates = pd.date_range(period.start_date, period.end_date).strftime('%Y-%m-%d').tolist()
    days = pd.date_range(period.start_date, period.end_date).strftime('%a').tolist()

    timetable = []
    for i, (date, day) in enumerate(zip(dates, days)):
        fn = "CS301, PH301" if i % 2 == 0 else "MA301, EL301"
        an = "CS302" if i % 2 == 0 else "HS301"
        timetable.append({"date": date, "day": day, "FN": fn, "AN": an})

    return pd.DataFrame(timetable)
