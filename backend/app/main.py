# backend/app/main.py

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from app.routers import admin, student, faculty    # ✅ REAL routers that exist

app = FastAPI(
    title="AETIS Exam Scheduling System",
    description="API for exam timetables, seating, admin tools",
    version="1.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files folder
STATIC_DIR = "/app/static"
os.makedirs(STATIC_DIR, exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# Routers
app.include_router(admin.router)
app.include_router(student.router)
app.include_router(faculty.router)

@app.get("/")
async def root():
    return {"status": "running", "docs": "/docs"}

