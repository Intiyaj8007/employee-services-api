from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field, EmailStr

from database import engine, SessionLocal
from models import EmployeeDB, UserDB, Base
from audit import log_activity

from auth import (
    get_password_hash,
    verify_password,
    create_access_token,
    get_current_user,
    get_current_admin
)
app = FastAPI()
Base.metadata.create_all(bind=engine)
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class Employee(BaseModel):
    name: str
    email: EmailStr
    age: int = Field(gt=18)
    department: str

class UserCreate(BaseModel):
    username: str
    password: str = Field(min_length=8)

class ChangePassword(BaseModel):
    old_password: str
    new_password: str = Field(min_length=8)

@app.post("/employees", status_code=201)
def create_employees(
    employee: list[Employee],
    db=Depends(get_db),
    current_user: str = Depends(get_current_user)
):
    seen_emails = set()

    for emp in employee:
        email = str(emp.email).lower()

        if email in seen_emails:
            raise HTTPException(
                status_code=409,
                detail="Duplicate email in request"
            )

        seen_emails.add(email)

        existing = db.query(EmployeeDB).filter(
            EmployeeDB.email == email
        ).first()

        if existing:
            raise HTTPException(
                status_code=409,
                detail="Employee email already exists"
            )

    try:
        created_emails = []

        for emp in employee:
            email = str(emp.email).lower()

            db.add(EmployeeDB(
                name=emp.name,
                email=email,
                age=emp.age,
                department=emp.department
            ))

            created_emails.append(email)

        db.commit()

        # Log only after successful database commit
        for email in created_emails:
            log_activity("CREATE", email)

    except Exception:
        db.rollback()
        raise
    return {
        "message": "Employees saved successfully",
        "total": len(employee)
    }

@app.get("/employees")
def get_employees(
    db=Depends(get_db),
    current_user: str = Depends(get_current_user)
):
    employees = db.query(EmployeeDB).all()

    return {
        "logged_in_user": current_user,
        "employees": employees
    }

@app.get("/employees/{email}")
def get_employee(email: str, db=Depends(get_db), current_user: str = Depends(get_current_user)):

    employee = db.query(EmployeeDB).filter(
        EmployeeDB.email == email
    ).first()

    if employee is None:
        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    return employee

@app.put("/employees/{email}")
def update_employee(
    email: str,
    updated_employee: Employee,
    db=Depends(get_db),
    current_user: str = Depends(get_current_user)
):

    employee = db.query(EmployeeDB).filter(
        EmployeeDB.email == email
    ).first()

    if employee is None:
        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    employee.name = updated_employee.name
    employee.email = updated_employee.email
    employee.age = updated_employee.age
    employee.department = updated_employee.department

    db.commit()
    log_activity("UPDATE", employee.email)
    db.refresh(employee)

    return {
        "message": "Employee updated successfully",
        "employee": employee
    }

@app.delete("/employees/{email}")
def delete_employee(email: str, db=Depends(get_db), current_user: str = Depends(get_current_user)):

    employee = db.query(EmployeeDB).filter(
        EmployeeDB.email == email
    ).first()

    if employee is None:
        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    db.delete(employee)
    db.commit()
    log_activity("DELETE", employee.email)

    return {
        "message": "Employee deleted successfully"
    }

@app.get("/db-test")
def test_database(db = Depends(get_db), current_user: str = Depends(get_current_user)):
    return {"message": "Database connected successfully"}

@app.post("/register", status_code=201)
def register_user(user: UserCreate, db=Depends(get_db), current_user: str = Depends(get_current_admin)):

    existing_user = db.query(UserDB).filter(
        UserDB.username == user.username
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Username already exists"
        )

    hashed_password = get_password_hash(user.password)

    new_user = UserDB(
        username=user.username,
        hashed_password=hashed_password
    )

    db.add(new_user)
    db.commit()

    return {
        "message": "User registered successfully",
        "username": user.username
    }


@app.post("/login")
def login_user(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db=Depends(get_db)
):
    existing_user = db.query(UserDB).filter(
        UserDB.username == form_data.username
    ).first()

    if not existing_user:
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )

    if not verify_password(
        form_data.password,
        existing_user.hashed_password
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )

    access_token = create_access_token(
        data={"sub": existing_user.username}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


@app.put("/change-password")
def change_password(
    data: ChangePassword,
    db=Depends(get_db),
    current_user: str = Depends(get_current_user)
):
    user = db.query(UserDB).filter(
        UserDB.username == current_user
    ).first()

    if not verify_password(
        data.old_password,
        user.hashed_password
    ):
        raise HTTPException(
            status_code=400,
            detail="Old password is incorrect"
        )

    user.hashed_password = get_password_hash(data.new_password)

    db.commit()

    return {"message": "Password changed successfully"}