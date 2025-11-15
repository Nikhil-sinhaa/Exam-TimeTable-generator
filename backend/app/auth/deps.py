from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

def get_current_admin() -> dict:
    return {"role": "admin", "id": "admin1"}

def get_current_student() -> dict:
    return {"role": "student", "id": "21BCS001"}

def get_current_faculty() -> dict:
    return {"role": "faculty", "id": "F001"}
