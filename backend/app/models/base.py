from sqlalchemy import Column, Integer, String, Boolean, Date, JSON, ForeignKey
from sqlalchemy.orm import relationship
from ..database import Base

class Hall(Base):
    __tablename__ = "halls"
    hall_id = Column(String, primary_key=True)
    capacity = Column(Integer, nullable=False)
    type = Column(String)
    is_accessible = Column(Boolean, default=False)

class Faculty(Base):
    __tablename__ = "faculty"
    faculty_id = Column(String, primary_key=True)
    name = Column(String)
    department = Column(String)
    email = Column(String, unique=True)

class FacultyUnavailability(Base):
    __tablename__ = "faculty_unavailability"
    id = Column(Integer, primary_key=True, autoincrement=True)
    faculty_id = Column(String, ForeignKey("faculty.faculty_id"))
    unavailable_dates = Column(JSON)
    unavailable_slots = Column(JSON)

class Course(Base):
    __tablename__ = "courses"
    course_code = Column(String, primary_key=True)
    name = Column(String)
    type = Column(String)
    credits = Column(Integer)
    student_count = Column(Integer)
    semester = Column(Integer)
    coordinator_id = Column(String, ForeignKey("faculty.faculty_id"))

class Student(Base):
    __tablename__ = "students"
    student_id = Column(String, primary_key=True)
    name = Column(String)
    semester = Column(Integer)

class StudentCourse(Base):
    __tablename__ = "student_courses"
    student_id = Column(String, ForeignKey("students.student_id"), primary_key=True)
    course_code = Column(String, ForeignKey("courses.course_code"), primary_key=True)

class Exam(Base):
    __tablename__ = "exams"
    exam_id = Column(Integer, primary_key=True, autoincrement=True)
    course_code = Column(String, ForeignKey("courses.course_code"))
    exam_date = Column(Date)
    timeslot = Column(String)

class ExamHall(Base):
    __tablename__ = "exam_halls"
    exam_id = Column(Integer, ForeignKey("exams.exam_id"), primary_key=True)
    hall_id = Column(String, ForeignKey("halls.hall_id"), primary_key=True)

class InvigilationDuty(Base):
    __tablename__ = "invigilation_duties"
    duty_id = Column(Integer, primary_key=True, autoincrement=True)
    exam_id = Column(Integer, ForeignKey("exams.exam_id"))
    hall_id = Column(String, ForeignKey("halls.hall_id"))
    faculty_id = Column(String, ForeignKey("faculty.faculty_id"))
