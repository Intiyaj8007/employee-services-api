# Employee Services API

## 1. Project Overview

The Employee Services API is a backend application built using Python and FastAPI. It provides secure employee management operations through REST APIs.

The application supports employee creation, retrieval, updating, and deletion. It also includes user authentication, JWT-based authorization, password hashing, database integration, and audit logging.

## 2. Technologies Used

- **Python** – Backend programming language
- **FastAPI** – REST API development
- **Pydantic** – Request validation
- **SQLAlchemy** – Database ORM
- **SQLite** – Database storage
- **JWT** – Authentication and authorization
- **Argon2** – Password hashing
- **Pytest** – Automated testing
- **Pytest-Cov** – Code coverage measurement

## 3. Project Structure

```text
employee_api/
│
├── main.py
├── database.py
├── models.py
├── auth.py
├── config.py
├── audit.py
├── requirements.txt
├── .gitignore
├── README.md
├── GAP_REMEDIATION_PLAN.md
│
└── tests/
    └── test_api.py
```

The following files are generated or maintained locally and should not be committed to Git:

- `.env`
- `employees.db`
- `audit.log`
- `venv/`

## 4. Installation

Navigate to the project directory:

```bash
cd employee_api
```

Create a virtual environment:

```bash
python3 -m venv venv
```

Activate it:

```bash
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## 5. Environment Configuration

Create a `.env` file in the project root:

```env
SECRET_KEY=your_secret_key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
ADMIN_USERNAME=your_admin_username
```

Generate a secure secret key and keep it private.

Never commit the `.env` file to Git or share your secret key.

The initial administrator account must be provisioned before using the admin-only registration endpoint.

## 6. Run the Application

Start the FastAPI server:

```bash
uvicorn main:app --reload
```

Open Swagger documentation:

http://127.0.0.1:8000/docs

## 7. API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/register` | Register a user (admin only) |
| POST | `/login` | Authenticate and generate JWT |
| POST | `/employees` | Create employees |
| GET | `/employees` | Retrieve employees |
| GET | `/employees/{email}` | Retrieve one employee |
| PUT | `/employees/{email}` | Update employee |
| DELETE | `/employees/{email}` | Delete employee |
| PUT | `/change-password` | Change password |
| GET | `/db-test` | Check database connectivity |

## 8. Authentication and Security

The application implements:

- JWT-based authentication.
- Protected employee endpoints.
- Admin-only user registration.
- Argon2 password hashing.
- JWT token expiration.
- Password verification.
- Pydantic request validation.
- Environment-based secret configuration.

Authenticated API requests require a Bearer token.

## 9. Database

SQLite is used for data persistence.

SQLAlchemy manages database operations and employee/user models.

The application creates database tables using SQLAlchemy metadata.

## 10. Audit Logging

The application records employee operations:

- CREATE
- UPDATE
- DELETE

Audit entries are stored in `audit.log` with timestamps and employee email addresses.

## 11. Error Handling

The API handles common errors, including:

- 401 – Unauthorized
- 403 – Forbidden
- 404 – Employee not found
- 409 – Duplicate employee email or username
- 422 – Request validation failure

## 12. Automated Testing

The project uses Pytest for automated API testing.

Run all tests:

```bash
PYTHONPATH=. pytest -v
```

Run tests with code coverage:

```bash
PYTHONPATH=. pytest --cov=main --cov-report=term-missing
```

Latest test results:

- Total tests: 26
- Passed: 26
- Failed: 0
- `main.py` statement coverage: 100%

Note: 100% coverage applies to `main.py`, not necessarily every project module.

## 13. Current Project Status

**Implemented:**

- Employee CRUD operations.
- SQLite database integration.
- Pydantic validation.
- JWT authentication.
- Admin authorization.
- Password hashing.
- Password change endpoint.
- Employee audit logging.
- Duplicate email validation.
- Automated API tests.
- 100% statement coverage for `main.py`.

**Pending improvements:**

- API pagination.
- Structured application monitoring.
- Additional performance improvements.
- Secure password reset workflow.
- Further security and failure-handling tests.

## 14. Future Improvements

- Add pagination to employee retrieval.
- Improve application monitoring and observability.
- Improve database performance.
- Implement a secure password reset workflow.
- Expand testing across authentication, database, and audit modules.
