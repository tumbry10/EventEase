# EventEase

EventEase is a server-rendered Django web application for discovering, hosting, and registering for events.

## Current Features

- **Project Foundation (Phase 0):** Django 5.2 LTS monolith (`config`, `accounts`, `events`, `registrations`), environment-driven configuration via `python-decouple`, SQLite database, media/static handling, and responsive base layout with Bootstrap 5.3.
- **Accounts and Roles (Phase 1):**
  - Sign up with first name, last name, email, password (with confirmation) and a role: *attend events* or *host events*.
  - Log in with your email address (case-insensitive); log out via a secure POST button.
  - Unique emails enforced; passwords checked by Django's password validators.
  - Role-aware navbar (visitor: Events, Log in, Sign up; logged in: Events, name, Organiser badge for hosts, Log out).
  - `organiser_required` access control for organiser-only pages (visitors are sent to log in, attendees get 403).
  - User profiles and roles manageable in the Django admin.
- **Event Model and Public Pages (Phase 2):**
  - `Event` model with organiser, title, description, location, timezone-aware start date/time, fixed capacity (`>= 1`), optional image upload, and derived capacity/past-status properties.
  - Public homepage (`/`) with hero search bar, three soonest upcoming events, and "How it works" overview.
  - Paginated upcoming events listing (`/events/`, 9 per page) with keyword search across title, description and location, plus an on-or-after date filter.
  - Event details page (`/events/<id>/`) with full metadata, organiser name, capacity progress bar, placeholder image fallback when no image is uploaded, and closed notice for past events.
  - Idempotent `python manage.py seed_demo` command to populate a demo organiser, sample attendees, 11 upcoming events, and 2 past events.
- **Organiser Event Management (Phase 3):**
  - Organiser dashboard (`/dashboard/`) listing the organiser's own events with date, registered/capacity counts, upcoming/past status, and Edit/Delete actions.
  - Create and edit event forms (`/dashboard/events/new/`, `/dashboard/events/<id>/edit/`) with separate date and time inputs, future-date validation on create, capacity floor validation on edit, and optional JPEG/PNG image uploads up to 2 MB.
  - Confirmation-gated, POST-only event deletion (`/dashboard/events/<id>/delete/`).
  - Strict access control: visitors redirect to login, attendees receive 403, and non-owning organisers receive 404.
  - Organiser sign-up/login redirects to `/dashboard/`, with Dashboard and Create event links in the navbar.
- **Registration and Capacity (Phase 4):**
  - `Registration` model with `active`/`cancelled` status, timestamps, and a database-level unique `(user, event)` constraint.
  - Transactional registration service (`registrations/services.py`) enforcing fixed capacity, blocking duplicate active registrations, reactivating cancelled registrations on re-register, closing past events, and preventing organisers from registering for their own events (BR-09).
  - POST-only registration (`/events/<id>/register/`), confirmation-gated cancellation (`/events/<id>/cancel/`), and **My registrations** (`/my-registrations/`) listing active upcoming and past events.
  - Full event details registration panel handling all states (logged out, available, already registered, full, past, and own event) and **My registrations** navbar link.
- **Dashboard, Attendees and Statistics (Phase 5):**
  - Annotated read selectors (`events/selectors.py`) for per-event statistics (`event_stats`) and organiser-wide summaries (`organiser_summary`) without per-row N+1 queries.
  - Organiser dashboard summary cards showing total events, active registrations, spaces remaining, and overall fill rate, plus an **Attendees** action for each event.
  - Owner-only attendee list and statistics page (`/dashboard/events/<id>/attendees/`) with Registered, Capacity, Remaining, and Cancelled cards, fill-rate progress bar, paginated active attendees table (20 per page), and a separate cancelled registrations list.
- **UI Polish and Accessibility (Phase 6):**
  - Custom `403.html` and `404.html` error pages extending `base.html`.
  - SVG favicon, skip-to-main-content link, visible `:focus-visible` keyboard outlines, and active navbar `aria-current="page"` indicators.
  - Accessible form fields (`aria-invalid="true"`, required markers, `role="alert"` error feedback) and responsive long-text / file-input wrapping across phone, tablet, and desktop widths.
- **Hardening and Quality (Phase 7):**
  - Annotated active-count fetches on event detail, edit, and delete views with query-count assertions (`assertNumQueries`) and zero N+1 queries across the application.
  - End-to-end integration tests for all four core journeys (publish, register, cancel & reactivate, monitor) plus full view-level coverage of BR-01 to BR-09 (133 passing tests).
  - `python manage.py seed_demo --refresh-dates` option to keep demo event dates current without duplicating data.
  - Test-only fast password hasher and `.gitattributes` line-ending normalisation.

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

# 4. Run migrations, optionally seed demo data, and start the development server
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Demo organiser credentials created by `seed_demo`: `tariro@eventease.local` / `DemoPassword123!`. Run `python manage.py seed_demo --refresh-dates` anytime to reset demo event dates relative to today.

To use the Django admin, create a superuser with `python manage.py createsuperuser` and visit `/admin/`.

## Running Tests

```bash
python manage.py test
```

## Deploying to PythonAnywhere

PythonAnywhere provides a persistent filesystem (so `db.sqlite3` and uploaded `media/` images persist across reloads) and native WSGI + static file serving, so `gunicorn` and `whitenoise` are not required.

### 1. Clone and set up the virtual environment (PythonAnywhere Bash console)

```bash
git clone -b deploy-pythonanywhere https://github.com/tumbry10/EventEase.git ~/EventEase
cd ~/EventEase
python3.12 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Create `.env` in `~/EventEase/.env`

Generate a production `SECRET_KEY`:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Create `~/EventEase/.env` with that key:

```env
SECRET_KEY=<paste-generated-secret-key>
DEBUG=False
ALLOWED_HOSTS=tumbry10.pythonanywhere.com
CSRF_TRUSTED_ORIGINS=https://tumbry10.pythonanywhere.com
```

### 3. Migrate, collect static files, and seed demo data

```bash
python manage.py check --deploy
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py seed_demo
```

### 4. Configure the Web tab on PythonAnywhere

1. Open the **Web** tab → **Add a new web app** → **Manual configuration** → **Python 3.12**.
2. **Code** section:
   - Source code: `/home/tumbry10/EventEase`
   - Working directory: `/home/tumbry10/EventEase`
3. **Virtualenv** section:
   - Enter `/home/tumbry10/EventEase/.venv`
4. **WSGI configuration file** (click the link in the Code section and replace its contents with):

   ```python
   import os
   import sys

   project_home = '/home/tumbry10/EventEase'
   if project_home not in sys.path:
       sys.path.insert(0, project_home)

   os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'

   from django.core.wsgi import get_wsgi_application
   application = get_wsgi_application()
   ```

5. **Static files** section — add two mappings:
   - URL: `/static/` → Directory: `/home/tumbry10/EventEase/staticfiles`
   - URL: `/media/` → Directory: `/home/tumbry10/EventEase/media`
6. **Security** section: enable **Force HTTPS**.
7. Click **Reload tumbry10.pythonanywhere.com** and visit `https://tumbry10.pythonanywhere.com/`.


