from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from supabase import create_client, Client
from pydantic import BaseModel
import bcrypt
import jwt
import datetime
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")



supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

SECRET_KEY = "mysecret"


# ---------------- Models ---------------- #

class RegisterModel(BaseModel):
    name: str
    email: str
    password: str


class LoginModel(BaseModel):
    email: str
    password: str


class StudentModel(BaseModel):
    student_name: str
    course_name: str
    image_url: str
    project_link: str
    issue_date: str
    certificate_id: str


# ---------------- Register ---------------- #

@app.post("/register")
def register(data: RegisterModel):
    hashed = bcrypt.hashpw(data.password.encode(), bcrypt.gensalt()).decode()

    user = {
        "name": data.name,
        "email": data.email,
        "password": hashed
    }

    supabase.table("users").insert(user).execute()

    return {"message": "User Registered Successfully"}


# ---------------- Login ---------------- #

@app.post("/login")
def login(data: LoginModel):
    response = supabase.table("users").select("*").eq("email", data.email).execute()

    if not response.data:
        raise HTTPException(status_code=400, detail="User not found")

    user = response.data[0]

    if not bcrypt.checkpw(data.password.encode(), user["password"].encode()):
        raise HTTPException(status_code=400, detail="Invalid Password")

    token = jwt.encode({
        "email": user["email"],
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=2)
    }, SECRET_KEY, algorithm="HS256")

    return {
        "message": "Login success",
        "token": token,
        "user": user
    }


# ---------------- Add Student ---------------- #

@app.post("/students")
def add_student(data: StudentModel):
    supabase.table("students").insert(data.dict()).execute()
    return {"message": "Student Added"}


# ---------------- Get Students ---------------- #

@app.get("/students")
def get_students():
    response = supabase.table("students").select("*").execute()
    return response.data


# ---------------- Search ---------------- #

@app.get("/search/{keyword}")
def search_student(keyword: str):
    response = supabase.table("students").select("*").or_(
        f"student_name.ilike.%{keyword}%,certificate_id.ilike.%{keyword}%"
    ).execute()

    return response.data


# ---------------- Update Student ---------------- #

@app.put("/students/{id}")
def update_student(id: int, data: StudentModel):
    supabase.table("students").update(data.dict()).eq("id", id).execute()
    return {"message": "Updated"}


# ---------------- Delete Student ---------------- #

@app.delete("/students/{id}")
def delete_student(id: int):
    supabase.table("students").delete().eq("id", id).execute()
    return {"message": "Deleted"}