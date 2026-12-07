# handson9

A simple FastAPI employee CRUD API backed by MySQL/MariaDB and protected with
HTTP Basic authentication. Every employee endpoint checks the supplied
username and plaintext password against the database `users` table.

## Setup

1. Create a MySQL database and a `users` table:

   ```sql
   CREATE DATABASE simpleemployee;
   USE simpleemployee;
   CREATE TABLE users (
       username VARCHAR(255) PRIMARY KEY,
       password VARCHAR(255) NOT NULL
   );
   ```

2. Add a database user to `users`, and set the matching connection values in
   the local `.env` file. Do not commit `.env`.
3. Install and run the API:

   ```bash
   python -m venv .venv
   .venv/bin/pip install -r requirements.txt
   .venv/bin/uvicorn main:app --reload
   ```

   The API creates the `employees` table at startup.

Open [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) to use the API.
In Swagger UI, click **Authorize** and enter a database `users` username and
password.
