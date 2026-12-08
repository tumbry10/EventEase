# EventEase

[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-5.2%20LTS-092E20?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-7952B3?logo=bootstrap&logoColor=white)](https://getbootstrap.com/)
[![Tests](https://img.shields.io/badge/Tests-148%20passing-2ea44f)](#running-tests)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**EventEase** is a full-stack, server-rendered Django web application that helps small community event organisers publish events and manage attendance without spreadsheets, while giving attendees a fast, reliable way to discover events and reserve or cancel places online.

> **Live Demo:** https://tumbry10.pythonanywhere.com/  
> **Demo Organiser Login:** `tariro@eventease.local` / `DemoPassword123!`

---

## Features

### Visitors & Attendees
- **Discover & Filter:** Browse upcoming events (paginated at 9 per page, soonest first), search across title, description, and location, and filter by on-or-after date.
- **Event Details:** View full event metadata, organiser details, live capacity progress bar, placeholder image fallback, and closed status for past events.
- **One-Click Registration & Cancellation:** Register for open events with automatic capacity enforcement, cancel via a confirmation step to immediately release a space, and re-register later if space remains.
- **My Registrations:** View active upcoming and past registrations in one place with quick cancellation links.
- **Email-Based Accounts:** Sign up as an attendee or organiser using an email address (case-insensitive) with Django password validation.

### Organisers
- **Organiser Dashboard:** Overview cards for total events, active registrations, remaining spaces, and overall fill rate, plus a management table for all owned events.
- **Event Management (CRUD):** Create, edit, and confirmation-delete owned events with separate date/time inputs, optional JPEG/PNG uploads (≤ 2 MB, ≤ 4096×4096 px), and live capacity-floor protection (capacity cannot drop below active registrations).
- **Attendee List & Statistics:** Owner-only per-event breakdown showing Registered, Capacity, Remaining, Cancelled, and Fill Rate, a paginated active attendees table (20 per page), and a separate cancelled registrations log.

---

## Architecture & Engineering Highlights

- **Clean Modular Monolith:** Three focused Django apps with one-way dependency boundaries (`accounts` ← `events` ← `registrations`). Views stay thin and delegate business logic to services and selectors.
- **Concurrency-Safe Capacity Enforcement:** Registration and cancellation run inside `transaction.atomic()` with `Event.objects.select_for_update()` in `registrations/services.py`, preventing overbooking, duplicate active registrations, self-registration by organisers, and post-start changes. Cancelled rows are retained (`status='cancelled'`) for accurate analytics and reactivated on re-registration.
- **Zero N+1 Queries:** List, detail, dashboard, edit, delete, and statistics views use annotated querysets (`events/selectors.py`) and `select_related`, verified with `assertNumQueries` assertions in the test suite.
- **System-Wide Server-Side Validation:** Strict validation across sign-up names, login email syntax, event text/date/capacity/image bounds, and GET search filters (`EventFilterForm`), paired with HTML5 constraints and accessible inline feedback.
- **Security & Accessibility:** Role-based `@organiser_required` decorator, owner-only 404 isolation, POST-only CSRF-protected mutations, safe `next`-URL redirect checks, custom `403`/`404` pages, skip link, `aria-current="page"`, `aria-invalid="true"`, and `:focus-visible` outlines.
- **Automated Test Suite:** 148 tests covering models, forms, views, permissions matrix (visitor / attendee / non-owner organiser / owner), query counts, and full end-to-end user journeys.

---

## Project Structure

```text
EventEase/
├── config/           # Project settings, URLs, WSGI/ASGI
├── accounts/         # Profile model, email auth/sign-up forms, role permissions & redirects
├── events/           # Event model, forms, annotated selectors, public & organiser dashboard views
├── registrations/    # Registration model, transactional service layer, attendee booking views
├── templates/        # Base layout, shared partials, auth/events/registrations & 403/404 templates
├── static/           # Custom CSS overrides, SVG favicon, placeholder event image
├── DEPLOYMENT.md     # Step-by-step PythonAnywhere deployment runbook
└── requirements.txt  # Pinned Python dependencies
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12+, Django 5.2 LTS |
| Frontend | Django Templates, Bootstrap 5.3 (CDN), custom CSS |
| Database | SQLite (transactional ORM queries) |
| Media | Pillow 13.0 (JPEG/PNG validation & image handling) |
| Config | `python-decouple` with `.env` |
| Hosting | PythonAnywhere (HTTPS, persistent SQLite & media storage) |

---

## Local Setup

```bash
# 1. Clone the repository
git clone https://github.com/tumbry10/EventEase.git
cd EventEase

# 2. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate      # Windows
# source .venv/bin/activate # macOS / Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment variables
cp .env.example .env        # or `copy .env.example .env` on Windows
# Edit .env: set SECRET_KEY, DEBUG=True, ALLOWED_HOSTS=127.0.0.1,localhost

# 5. Apply migrations, seed demo data, and run the dev server
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Demo organiser credentials created by `seed_demo`: **`tariro@eventease.local`** / **`DemoPassword123!`**.  
Run `python manage.py seed_demo --refresh-dates` anytime to keep demo event dates current without duplicating records.

---

## Running Tests

```bash
python -W always manage.py test
```

---

## Deployment

EventEase is deployed on **PythonAnywhere** at https://tumbry10.pythonanywhere.com/.  
For full production configuration, WSGI setup, static/media mappings, and redeploy commands, see **[DEPLOYMENT.md](DEPLOYMENT.md)**.

---

## License

This project is licensed under the [MIT License](LICENSE).
