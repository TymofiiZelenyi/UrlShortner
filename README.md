# 🔗 SnapLink

> A clean, minimal URL shortener with a real-time click analytics dashboard.

Built with Django 5, HTMX, and Chart.js — no JavaScript framework required.

---

## Screenshots

> Save screenshot files into `docs/screenshots/` using the exact filenames below.
> Recommended width: **1440px** (desktop) / **390px** (mobile). PNG preferred.

### Landing page

**Home page** 


![Home page](docs/screenshots/home.png)

**Shortened link result!** 

![Shortened link result](docs/screenshots/homeresult.png)

---

### Dashboard


**Statistic** 

![Dashboard overview](docs/screenshots/charts.png)

**Analytics chart**

![Analytics charts](docs/screenshots/roundtable.png)



---

## Tech Stack

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.x-092E20?logo=django&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![HTMX](https://img.shields.io/badge/HTMX-1.9-36C?logo=htmx&logoColor=white)
![Chart.js](https://img.shields.io/badge/Chart.js-4.4-FF6384?logo=chartdotjs&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-CDN-06B6D4?logo=tailwindcss&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

---

## Features

- **Shorten any URL** — generates a unique 6-character code instantly
- **No-reload form** — HTMX posts the form and swaps in the result without a page refresh
- **Click analytics** — every redirect records IP, browser, device type, country, and city
- **Non-blocking GeoIP** — geo lookup runs in a background thread; redirects are never delayed
- **Live click table** — auto-refreshes every 10 seconds via HTMX polling
- **Charts** — clicks by day (line), by country (pie), by device (doughnut) using Chart.js
- **Docker ready** — single `docker compose up --build` gets everything running

---

## Quick Start (local)

**Requirements:** Python 3.12+, PostgreSQL (or use SQLite for development)

```bash
# 1. Clone and enter the project
git clone https://github.com/your-username/snaplink.git
cd snaplink

# 2. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env — set DATABASE_URL, SECRET_KEY

# 5. Run migrations
python manage.py migrate

# 6. Start the development server
python manage.py runserver
```

Open http://localhost:8000/

**SQLite shortcut** (no Postgres needed):

```bash
DATABASE_URL=sqlite:///db.sqlite3 python manage.py migrate
DATABASE_URL=sqlite:///db.sqlite3 python manage.py runserver
```

---

## Docker

```bash
# 1. Start all services (PostgreSQL + Django)
docker compose up --build

# 2. Open the app
open http://localhost:8000
```

The `web` container automatically runs `migrate` on startup.
Environment variables are loaded from `.env.docker` (copy from `.env.docker` and edit `SECRET_KEY` for production).

**Stop everything:**

```bash
docker compose down          # keep database volume
docker compose down -v       # also delete database volume
```

---

## Running Tests

```bash
python manage.py test apps.shortener -v 2
```

16 tests covering models, views, HTMX behaviour, and redirect logic. External API calls are mocked.

---

## Project Structure

```
snaplink/
├── apps/
│   └── shortener/          # Main application
│       ├── models.py        # Link, Click models
│       ├── views.py         # FBV: home, redirect, dashboard, click_table
│       ├── services.py      # User-agent parsing, GeoIP, click recording
│       ├── forms.py         # LinkForm (ModelForm)
│       ├── urls.py          # URL patterns
│       └── tests.py         # 16 test methods
├── config/
│   ├── settings.py          # django-environ configuration
│   ├── urls.py              # Root URL conf
│   └── wsgi.py
├── templates/
│   ├── base.html            # Tailwind + HTMX + Chart.js CDN
│   ├── home.html            # HTMX form
│   ├── dashboard.html       # Charts + auto-refresh table
│   └── partials/
│       ├── link_created.html
│       └── click_table.html
├── static/
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── .env.docker              # Docker-specific env vars
└── requirements.txt
```

---

## License

MIT © 2026
