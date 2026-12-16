# Okoroma Associates — Django Backend

Production-ready Django REST Framework backend for **Okoroma & Associates**, designed for VPS hosting (PostgreSQL + Redis + Gunicorn + Nginx).

## Quick Start (Local)

```bash
cp .env.example .env
.\.venv\Scripts\python.exe manage.py createcachetable
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver
```

- **Swagger UI:** `http://127.0.0.1:8000/docs/`
- **OpenAPI Schema:** `http://127.0.0.1:8000/schema/`
- **Health Check:** `http://127.0.0.1:8000/healthz`
- **Django Admin:** `http://127.0.0.1:8000/admin/`

## Run Tests

```bash
.\.venv\Scripts\python.exe manage.py test
```
