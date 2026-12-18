# ProjectFlow

ProjectFlow is a multi-tenant project management SaaS platform built with Django,
Django REST Framework, React, and Vite.

## Prerequisites

- Python 3.12+
- Node.js 20+
- PostgreSQL
- Redis for Channels and Celery

## Backend setup

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py check
python manage.py runserver
```

The backend health endpoint is:

```text
http://localhost:8000/api/v1/health/
```

## Frontend setup

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

The frontend development server uses Vite and is available at:

```text
http://localhost:5173
```

## Validation

```powershell
cd backend
python manage.py check
python manage.py check --settings=config.settings.production

cd ..\frontend
npm run build
```

Never commit `.env` files or credentials. Use `.env.example` as the template.
