# backend/app/routers/__init__.py

from .admin import router as admin_router
from .student import router as student_router
from .faculty import router as faculty_router

__all__ = ["admin_router", "student_router", "faculty_router"]