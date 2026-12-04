# EventEase

EventEase is a server-rendered Django web application for discovering, hosting, and registering for events.

## Current Features

- **Project Foundation (Phase 0):** Django 5.2 LTS monolith (`config`, `accounts`, `events`, `registrations`), environment-driven configuration via `python-decouple`, SQLite database, media/static handling, and responsive base layout with Bootstrap 5.3.

## Tech Stack

- Python 3.14
- Django 5.2.20
- Bootstrap 5.3.3 (CDN)
- SQLite
- Pillow 13.0.0
- python-decouple 3.8

## Local Setup

```bash
# 1. Create and activate virtual environment
python -m venv .venv
.venv\Scripts\activate  # Windows

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
copy .env.example .env
# Edit .env and set SECRET_KEY, DEBUG=True, ALLOWED_HOSTS=127.0.0.1,localhost

# 4. Run migrations and start the development server
python manage.py migrate
python manage.py runserver
```

## Running Tests

```bash
python manage.py test
```

