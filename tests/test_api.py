
import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from fastapi.testclient import TestClient
from pydantic import ValidationError

from main import app, get_db, Employee
from models import Base, UserDB
from auth import get_password_hash
from config import ADMIN_USERNAME


# --------------------------------------------------
# 1. TEST DATABASE CONFIGURATION
# --------------------------------------------------

SQLALCHEMY_DATABASE_URL = "sqlite://"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)



@pytest.fixture
def client():
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)



def create_user_and_token(
    client,
    username,
    password="TestPass123"
):
    db = TestingSessionLocal()

    user = UserDB(
        username=username,
        hashed_password=get_password_hash(password)
    )

    db.add(user)
    db.commit()
    db.close()

    response = client.post(
        "/login",
        data={
            "username": username,
            "password": password
        }
    )

    assert response.status_code == 200

    return response.json()["access_token"]




def test_api_is_running(client):
    response = client.get("/docs")
    assert response.status_code == 200


def test_employees_without_token(client):
    response = client.get("/employees")
    assert response.status_code == 401


def test_login_with_invalid_credentials(client):
    response = client.post(
        "/login",
        data={
            "username": "unknown_test_user_123",
            "password": "WrongPassword123"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid username or password"


def test_create_employee_invalid_age(client):
    response = client.post(
        "/employees",
        json=[{
            "name": "Test Employee",
            "email": "invalid.age@example.com",
            "age": 16,
            "department": "IT"
        }]
    )

    assert response.status_code == 401


def test_employee_invalid_age_validation():
    with pytest.raises(ValidationError):
        Employee(
            name="Test Employee",
            email="invalid.age@example.com",
            age=16,
            department="IT"
        )



def test_login_success(client):
    token = create_user_and_token(
        client,
        "pytest_user"
    )

    assert token
    assert isinstance(token, str)


def test_login_wrong_password(client):
    create_user_and_token(
        client,
        "wrong_password_user"
    )

    response = client.post(
        "/login",
        data={
            "username": "wrong_password_user",
            "password": "IncorrectPassword123"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid username or password"




def test_create_employee_success(client):
    token = create_user_and_token(
        client,
        "employee_test_user"
    )

    response = client.post(
        "/employees",
        headers={"Authorization": f"Bearer {token}"},
        json=[{
            "name": "Test Rahul",
            "email": "rahul.pytest@example.com",
            "age": 25,
            "department": "IT"
        }]
    )

    assert response.status_code == 201
    assert response.json()["total"] == 1


def test_duplicate_employee_email(client):
    token = create_user_and_token(
        client,
        "duplicate_test_user"
    )

    headers = {"Authorization": f"Bearer {token}"}

    employee_data = [{
        "name": "Rahul",
        "email": "duplicate@example.com",
        "age": 25,
        "department": "IT"
    }]

    first_response = client.post(
        "/employees",
        headers=headers,
        json=employee_data
    )

    assert first_response.status_code == 201

    second_response = client.post(
        "/employees",
        headers=headers,
        json=employee_data
    )

    assert second_response.status_code == 409
    assert second_response.json()["detail"] == "Employee email already exists"


def test_duplicate_email_in_same_request(client):
    token = create_user_and_token(
        client,
        "duplicate_request_user"
    )

    response = client.post(
        "/employees",
        headers={"Authorization": f"Bearer {token}"},
        json=[
            {
                "name": "Rahul",
                "email": "same@example.com",
                "age": 25,
                "department": "IT"
            },
            {
                "name": "Amit",
                "email": "same@example.com",
                "age": 26,
                "department": "HR"
            }
        ]
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Duplicate email in request"


def test_employee_invalid_age_api(client):
    token = create_user_and_token(
        client,
        "invalid_age_user"
    )

    response = client.post(
        "/employees",
        headers={"Authorization": f"Bearer {token}"},
        json=[{
            "name": "Rahul",
            "email": "age.test@example.com",
            "age": 16,
            "department": "IT"
        }]
    )

    assert response.status_code == 422




def test_get_employees_success(client):
    token = create_user_and_token(
        client,
        "get_test_user"
    )

    headers = {"Authorization": f"Bearer {token}"}

    client.post(
        "/employees",
        headers=headers,
        json=[{
            "name": "Rahul",
            "email": "rahul.get@example.com",
            "age": 25,
            "department": "IT"
        }]
    )

    response = client.get(
        "/employees",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["logged_in_user"] == "get_test_user"
    assert len(response.json()["employees"]) == 1
    assert response.json()["employees"][0]["email"] == "rahul.get@example.com"


def test_get_single_employee_success(client):
    token = create_user_and_token(
        client,
        "single_get_user"
    )

    headers = {"Authorization": f"Bearer {token}"}

    client.post(
        "/employees",
        headers=headers,
        json=[{
            "name": "Amit",
            "email": "amit.single@example.com",
            "age": 25,
            "department": "IT"
        }]
    )

    response = client.get(
        "/employees/amit.single@example.com",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Amit"
    assert response.json()["email"] == "amit.single@example.com"


def test_get_employee_not_found(client):
    token = create_user_and_token(
        client,
        "missing_employee_user"
    )

    response = client.get(
        "/employees/notfound@example.com",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Employee not found"



def test_update_employee_success(client):
    token = create_user_and_token(
        client,
        "update_test_user"
    )

    headers = {"Authorization": f"Bearer {token}"}

    client.post(
        "/employees",
        headers=headers,
        json=[{
            "name": "Rahul",
            "email": "rahul.update@example.com",
            "age": 25,
            "department": "IT"
        }]
    )

    response = client.put(
        "/employees/rahul.update@example.com",
        headers=headers,
        json={
            "name": "Rahul Shaikh",
            "email": "rahul.update@example.com",
            "age": 26,
            "department": "AI"
        }
    )

    assert response.status_code == 200
    assert response.json()["employee"]["name"] == "Rahul Shaikh"
    assert response.json()["employee"]["department"] == "AI"


def test_update_employee_not_found(client):
    token = create_user_and_token(
        client,
        "update_missing_user"
    )

    response = client.put(
        "/employees/missing@example.com",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "Updated Employee",
            "email": "missing@example.com",
            "age": 25,
            "department": "IT"
        }
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Employee not found"



def test_delete_employee_success(client):
    token = create_user_and_token(
        client,
        "delete_test_user"
    )

    headers = {"Authorization": f"Bearer {token}"}

    client.post(
        "/employees",
        headers=headers,
        json=[{
            "name": "Rahul",
            "email": "rahul.delete@example.com",
            "age": 25,
            "department": "IT"
        }]
    )

    response = client.delete(
        "/employees/rahul.delete@example.com",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Employee deleted successfully"

    get_response = client.get(
        "/employees/rahul.delete@example.com",
        headers=headers
    )

    assert get_response.status_code == 404


def test_delete_employee_not_found(client):
    token = create_user_and_token(
        client,
        "delete_missing_user"
    )

    response = client.delete(
        "/employees/missing@example.com",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Employee not found"



def test_database_connection(client):
    token = create_user_and_token(
        client,
        "db_test_user"
    )

    response = client.get(
        "/db-test",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Database connected successfully"



def test_admin_register_user(client):
    token = create_user_and_token(
        client,
        ADMIN_USERNAME
    )

    response = client.post(
        "/register",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "username": "new_registered_user",
            "password": "NewPass123"
        }
    )

    assert response.status_code == 201
    assert response.json()["username"] == "new_registered_user"


def test_duplicate_username_registration(client):
    token = create_user_and_token(
        client,
        ADMIN_USERNAME
    )

    user_data = {
        "username": "duplicate_username",
        "password": "TestPass123"
    }

    first_response = client.post(
        "/register",
        headers={"Authorization": f"Bearer {token}"},
        json=user_data
    )

    assert first_response.status_code == 201

    second_response = client.post(
        "/register",
        headers={"Authorization": f"Bearer {token}"},
        json=user_data
    )

    assert second_response.status_code == 409


def test_normal_user_cannot_register(client):
    token = create_user_and_token(
        client,
        "normal_registration_user"
    )

    response = client.post(
        "/register",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "username": "unauthorized_new_user",
            "password": "TestPass123"
        }
    )

    assert response.status_code == 403



def test_change_password_success(client):
    token = create_user_and_token(
        client,
        "change_password_user"
    )

    response = client.put(
        "/change-password",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "old_password": "TestPass123",
            "new_password": "NewSecurePass123"
        }
    )

    assert response.status_code == 200

    login_response = client.post(
        "/login",
        data={
            "username": "change_password_user",
            "password": "NewSecurePass123"
        }
    )

    assert login_response.status_code == 200
    assert "access_token" in login_response.json()


def test_change_password_wrong_old_password(client):
    token = create_user_and_token(
        client,
        "wrong_old_password_user"
    )

    response = client.put(
        "/change-password",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "old_password": "WrongOldPassword123",
            "new_password": "NewSecurePass123"
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Old password is incorrect"

def test_audit_failure_does_not_undo_committed_employee(client, monkeypatch):
    from main import get_db
    from models import EmployeeDB

    token = create_user_and_token(client, ADMIN_USERNAME)

    def failing_log_activity(action, email):
        raise Exception("Simulated audit logging failure")

    monkeypatch.setattr("main.log_activity", failing_log_activity)

    # The endpoint raises the simulated exception.
    with pytest.raises(Exception, match="Simulated audit logging failure"):
        client.post(
            "/employees",
            headers={"Authorization": f"Bearer {token}"},
            json=[
                {
                    "name": "Rollback Test",
                    "email": "rollback@example.com",
                    "age": 25,
                    "department": "IT"
                }
            ]
        )

    # Check whether the employee was already committed.
    db_generator = app.dependency_overrides[get_db]()
    db = next(db_generator)

    try:
        employee = db.query(EmployeeDB).filter(
            EmployeeDB.email == "rollback@example.com"
        ).first()

        assert employee is not None
    finally:
        db_generator.close()

def test_get_db_closes_session(monkeypatch):
    from main import get_db
    from unittest.mock import MagicMock

    mock_db = MagicMock()

    monkeypatch.setattr(
        "main.SessionLocal",
        lambda: mock_db
    )

    generator = get_db()

    session = next(generator)

    assert session is mock_db

    generator.close()

    mock_db.close.assert_called_once()