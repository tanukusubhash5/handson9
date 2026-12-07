import os
from contextlib import asynccontextmanager
from decimal import Decimal
from typing import Annotated

import pymysql
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Response, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel, Field
from pymysql.cursors import DictCursor

load_dotenv()

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_NAME = os.getenv("DB_NAME", "simpleemployee")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")

basic_auth = HTTPBasic(auto_error=False)


def get_connection():
    return pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        cursorclass=DictCursor,
        autocommit=True,
    )


@asynccontextmanager
async def lifespan(_: FastAPI):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS employees (
                    id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(255) NOT NULL,
                    email VARCHAR(255) NULL,
                    department VARCHAR(255) NULL,
                    salary DECIMAL(12, 2) NULL
                )
                """
            )
    yield


app = FastAPI(title="Employee CRUD API", lifespan=lifespan)


class EmployeeInput(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    email: str | None = Field(default=None, max_length=255)
    department: str | None = Field(default=None, max_length=255)
    salary: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)


class Employee(EmployeeInput):
    id: int


def authenticate(
    credentials: Annotated[HTTPBasicCredentials | None, Depends(basic_auth)],
) -> str:
    if credentials is not None:
        with get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT username FROM users "
                    "WHERE BINARY username = BINARY %s "
                    "AND BINARY password = BINARY %s LIMIT 1",
                    (credentials.username, credentials.password),
                )
                user = cursor.fetchone()
        if user is not None:
            return user["username"]

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="invalid credentials",
        headers={"WWW-Authenticate": "Basic"},
    )


AuthenticatedUser = Annotated[str, Depends(authenticate)]


@app.post("/employees", response_model=Employee, status_code=status.HTTP_201_CREATED)
def create_employee(employee: EmployeeInput, _: AuthenticatedUser):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO employees (name, email, department, salary)
                VALUES (%s, %s, %s, %s)
                """,
                (employee.name, employee.email, employee.department, employee.salary),
            )
            employee_id = cursor.lastrowid
            cursor.execute("SELECT * FROM employees WHERE id = %s", (employee_id,))
            return cursor.fetchone()


@app.get("/employees", response_model=list[Employee])
def list_employees(_: AuthenticatedUser):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM employees ORDER BY id")
            return cursor.fetchall()


@app.get("/employees/{employee_id}", response_model=Employee)
def get_employee(employee_id: int, _: AuthenticatedUser):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM employees WHERE id = %s", (employee_id,))
            employee = cursor.fetchone()
    if employee is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="employee not found")
    return employee


@app.put("/employees/{employee_id}", response_model=Employee)
def update_employee(employee_id: int, employee: EmployeeInput, _: AuthenticatedUser):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE employees
                SET name = %s, email = %s, department = %s, salary = %s
                WHERE id = %s
                """,
                (
                    employee.name,
                    employee.email,
                    employee.department,
                    employee.salary,
                    employee_id,
                ),
            )
            if cursor.rowcount == 0:
                cursor.execute("SELECT id FROM employees WHERE id = %s", (employee_id,))
                if cursor.fetchone() is None:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="employee not found",
                    )
            cursor.execute("SELECT * FROM employees WHERE id = %s", (employee_id,))
            return cursor.fetchone()


@app.delete("/employees/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_employee(employee_id: int, _: AuthenticatedUser):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM employees WHERE id = %s", (employee_id,))
            if cursor.rowcount == 0:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="employee not found",
                )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
