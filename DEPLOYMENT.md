# EventEase — PythonAnywhere Deployment Procedure

Target host: **https://tumbry10.pythonanywhere.com**  
GitHub repo: **https://github.com/tumbry10/EventEase.git**  
Branch: **`deploy-pythonanywhere`**

Follow these steps in order from top to bottom.

---

## Step 1: Local Pre-Flight & Push (Your Windows Machine)

Run these commands in PowerShell inside the `EventEase` folder:

```powershell
# 1. Confirm you are on the deployment branch
git branch --show-current
# Expected: deploy-pythonanywhere

# 2. Run the test suite
.\.venv\Scripts\python.exe -W always manage.py test

# 3. Stage, commit, and push your changes
git status
git add config/settings.py .env.example README.md DEPLOYMENT.md events/tests/test_ui_and_errors.py
git commit -m "chore(deploy): configure production settings and PythonAnywhere guide"
git push -u origin deploy-pythonanywhere
```

> **Note:** Never commit `.env`, `db.sqlite3`, `media/`, `staticfiles/`, or `.venv/` (all are in `.gitignore`).

---

## Step 2: Clone & Set Up Virtual Environment (PythonAnywhere Bash Console)

Log in to **https://www.pythonanywhere.com**, open **Consoles → Bash**, and run:

```bash
# 1. Clone the repository
git clone -b deploy-pythonanywhere https://github.com/tumbry10/EventEase.git ~/EventEase
cd ~/EventEase

# 2. Check available Python 3.12 (or 3.10–3.13)
which python3.12 || which python3.11 || which python3.10

# 3. Create and activate the virtual environment (use the Python version available above)
python3.12 -m venv .venv
source .venv/bin/activate

# 4. Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

> If `python3.12` is not installed on your PythonAnywhere system image, use `python3.11` or `python3.10` consistently in both Step 2 and Step 5.

---

## Step 3: Create the Production `.env` File (PythonAnywhere Bash Console)

Still inside `~/EventEase` with `.venv` active:

1. Generate a strong random `SECRET_KEY`:

   ```bash
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```

2. Create `~/EventEase/.env` (using `nano .env` or PythonAnywhere's **Files** tab):

   ```env
   SECRET_KEY=<paste-the-generated-key-here>
   DEBUG=False
   ALLOWED_HOSTS=tumbry10.pythonanywhere.com
   CSRF_TRUSTED_ORIGINS=https://tumbry10.pythonanywhere.com
   ```

3. Lock down `.env` file permissions:

   ```bash
   chmod 600 ~/EventEase/.env
   ```

---

## Step 4: Migrate, Collect Static Files & Seed Demo Data (PythonAnywhere Bash Console)

Still inside `~/EventEase` with `.venv` active:

```bash
# 1. Verify production settings
python manage.py check --deploy

# 2. Create SQLite database tables
python manage.py migrate

# 3. Collect static files into ~/EventEase/staticfiles
python manage.py collectstatic --noinput

# 4. Create the media directory for event uploads
mkdir -p ~/EventEase/media

# 5. Seed demo users and sample events
python manage.py seed_demo

# 6. (Optional) Create an admin superuser for /admin/
python manage.py createsuperuser
```

Demo organiser login created by `seed_demo`:
- **Email:** `tariro@eventease.local`
- **Password:** `DemoPassword123!`

---

## Step 5: Configure the Web App (PythonAnywhere Web Tab)

Open the **Web** tab in the PythonAnywhere dashboard:

1. Click **Add a new web app** → **Next** → **Manual configuration** → select **Python 3.12** (match the version you used in Step 2) → **Next**.
2. In the **Code** section:
   - **Source code:** `/home/tumbry10/EventEase`
   - **Working directory:** `/home/tumbry10/EventEase`
3. In the **Virtualenv** section:
   - Click *Enter path to a virtualenv* and type: `/home/tumbry10/EventEase/.venv`
4. Click the **WSGI configuration file** link (e.g. `/var/www/tumbry10_pythonanywhere_com_wsgi.py`), delete its existing contents, paste the snippet below, and click **Save**:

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

5. In the **Static files** section, add **two** mappings:

   | URL | Directory |
   |---|---|
   | `/static/` | `/home/tumbry10/EventEase/staticfiles` |
   | `/media/` | `/home/tumbry10/EventEase/media` |

6. In the **Security** section:
   - Toggle **Force HTTPS** → **Enabled**.
7. Scroll to the top and click the green **Reload tumbry10.pythonanywhere.com** button.

---

## Step 6: Post-Deployment Verification Checklist

Visit **https://tumbry10.pythonanywhere.com/** and check each item:

- [ ] **HTTPS & Styles:** Page loads over `https://` with custom styling (`site.css`), Bootstrap layout, SVG favicon, and placeholder images (no broken images or 404s in browser DevTools → Network).
- [ ] **Browse & Search:** `/events/` shows upcoming seeded events; keyword search and date filter work.
- [ ] **Log in (CSRF check):** Log in as `tariro@eventease.local` / `DemoPassword123!` → redirects to `/dashboard/`.
- [ ] **Create event & image upload:** Create a test event with a JPEG/PNG image → confirm the uploaded image displays on the event detail page (`/media/events/...`).
- [ ] **Register & Cancel:** Sign up as a new attendee, register for an event, cancel it, and confirm spaces update.
- [ ] **Custom error pages:** Visit `/does-not-exist/` → custom styled 404 page renders (not Django's yellow debug page).
- [ ] **Persistence check:** Click **Reload** on the PythonAnywhere Web tab, then refresh the site → confirm your test event, registrations, and uploaded image are still there.

---

## Step 7: Updating the Live Site Later

Whenever you push new changes to GitHub:

```bash
cd ~/EventEase
source .venv/bin/activate
git pull
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
```

Then click **Reload tumbry10.pythonanywhere.com** in the **Web** tab.

To refresh seeded demo event dates so they stay upcoming:

```bash
cd ~/EventEase && source .venv/bin/activate && python manage.py seed_demo --refresh-dates
```

---

## Troubleshooting

| Symptom | Likely Cause & Fix |
|---|---|
| **500 Error on first load** | Open **Web tab → Error log** (at the bottom). Usually a missing `.env` key, wrong virtualenv path, or wrong `project_home` in the WSGI file. |
| **`DisallowedHost` (400)** | Check `ALLOWED_HOSTS=tumbry10.pythonanywhere.com` in `~/EventEase/.env` (no `https://`, no trailing slash), then **Reload**. |
| **`CSRF verification failed` (403)** | Check `CSRF_TRUSTED_ORIGINS=https://tumbry10.pythonanywhere.com` in `~/EventEase/.env` (must include `https://`), then **Reload**. |
| **Missing CSS or uploaded images** | Re-run `python manage.py collectstatic --noinput` and verify both `/static/` and `/media/` mappings in the **Web** tab, then **Reload**. |
| **Site disabled after 3 months** | Free PythonAnywhere accounts require clicking **Run until 3 months from today** in the **Web** tab once every 3 months. |

