# Vantage FX — Currency Exchange Tracker

A premium, fintech-styled currency exchange tracker built with **Django** and
two free, keyless exchange-rate APIs (**open.er-api.com** for live rates and
**frankfurter.app** for historical data). Real-time conversion, live rate ticker,
historical trend charts (Chart.js), authentication, conversion history,
favorite pairs, and personalized rate alerts — wrapped in a glassmorphic,
dark/light, fully responsive UI.

![stack](https://img.shields.io/badge/Django-5.x-0b1020) ![stack](https://img.shields.io/badge/Chart.js-4.x-8b6bff) ![stack](https://img.shields.io/badge/status-portfolio--ready-14e8b0)

## Features

- **Real-time conversion** between any two of 50+ currencies, with an AJAX-powered
  live result panel (debounced, no page reload) and a searchable currency
  picker showing flags and country names.
- **Live rate ticker** — a stock-exchange-style scrolling tape of popular pairs
  that refreshes every 60 seconds, with up/down deltas.
- **Historical charts** (Chart.js) with 7D / 30D / 90D / 1Y range tabs, themed
  to match dark/light mode.
- **Authentication**: registration (with a preferred base currency), login,
  logout, password change, and a profile page with account + preference forms.
- **Conversion history** — every conversion (guest or logged-in) is logged;
  logged-in users get a personal, paginated-ready history table.
- **Favorite pairs** — star currency pairs for one-click access from the
  dashboard and a dedicated favorites page showing live rates.
- **Rate alerts & notifications** — set a target rate and condition
  (rises above / falls below); alerts are checked on page visits and via a
  `check_alerts` management command you can schedule with cron/Celery beat.
  Triggered alerts create in-app notifications (badge count in the navbar).
- **Country flags & currency search** — bundled metadata
  (`converter/data/currencies.json`) provides flag emoji, full names and
  country names without extra API calls; a `/api/search-currencies/` endpoint
  powers the search box.
- **Light & dark mode** — instant client-side toggle (no flash on reload),
  persisted to `localStorage` for guests and to the user's `Profile` when
  logged in.
- **Graceful offline/demo fallback** — if `EXCHANGE_API_KEY` isn't set or the
  API is briefly unreachable, every view falls back to bundled illustrative
  rates so the app still runs end-to-end for local review (clearly labeled
  "Demo" in the UI instead of "Live").

## Architecture

```
currency_tracker/
├── currency_tracker/        # Project settings, root URLconf
├── accounts/                 # Auth: Profile model, register/login/profile views
├── converter/                 # Core app
│   ├── services.py            # ExchangeRate.host client (cached, with fallback)
│   ├── currency_data.py       # Flag/name/symbol metadata helpers
│   ├── models.py               # ConversionHistory, FavoritePair, RateAlert, Notification
│   ├── views.py                 # Pages + JSON API endpoints (convert/rates/timeseries/search)
│   ├── management/commands/
│   │   └── check_alerts.py      # Scheduled job to evaluate alerts
│   └── data/currencies.json     # Bundled currency metadata
├── templates/                 # Django templates (base.html + app templates)
└── static/
    ├── css/style.css            # Design system: glassmorphism, gradients, themes
    └── js/                       # theme.js, ticker.js, converter.js, charts.js
```

### Why a service layer + caching?

`converter/services.py` is the only place that talks to the exchange rate
API. Every call goes through Django's cache framework (5 minute default,
`EXCHANGE_RATE_CACHE_SECONDS`) so the live ticker, dashboard, and chart pages
don't hammer a third-party API on every request, and so the free API tier's
rate limits aren't a problem in practice.

## Setup

1. **Clone & create a virtualenv**

   ```bash
   python -m venv venv
   source venv/bin/activate   # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Configure environment**

   ```bash
   cp .env.example .env
   ```

   No API key is required — the app talks to two free, keyless providers
   (open.er-api.com for live rates, frankfurter.app for historical charts)
   out of the box. `.env` is loaded automatically by
   `currency_tracker/settings.py` via `python-dotenv`, so you only need to
   touch it if you want to point at a different base URL.

3. **Migrate & create an admin user**

   ```bash
   python manage.py makemigrations accounts converter
   python manage.py migrate
   python manage.py createsuperuser
   ```

4. **Run it**

   ```bash
   python manage.py runserver
   ```

   Visit `http://127.0.0.1:8000/`.

5. **(Optional) Schedule alert checks**

   ```bash
   python manage.py check_alerts
   ```

   Wire this into cron (e.g. every 15 minutes) or a Celery beat schedule in
   production so alerts fire even when nobody has the alerts page open.

## Deploying

- Set `DJANGO_DEBUG=False` and a real `DJANGO_SECRET_KEY` / `DJANGO_ALLOWED_HOSTS`.
- `python manage.py collectstatic` — WhiteNoise serves compressed, hashed
  static files directly from the app in production, no separate static host
  required.
- Swap `DATABASES` for Postgres in production (SQLite is fine for local dev
  and demoing).

## Tech notes

- **Frontend**: no build step — vanilla JS + Chart.js (via CDN) + hand-written
  CSS custom properties for theming (`data-theme="dark|light"` on `<html>`).
- **Design language**: near-black navy background, violet→mint gradient
  accents, JetBrains Mono for every numeric/rate value (keeps tabular figures
  aligned), and a looping ticker tape as the signature visual element.
- **Accessibility**: focus states inherit from `.form-control`/`.btn` borders,
  `prefers-reduced-motion` disables animation, and every icon-only control
  has an `aria-label` or visible text alternative.
