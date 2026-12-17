# 🌿 Bagan Bilash

A gardening community and plant marketplace for home gardeners in Bangladesh, made for the
**CSE471 (System Analysis and Design)** group project.

Learn how to grow a plant, get reminders to water it, ask an admin when it looks sick, swap or donate
extras, and buy plants from local growers with live delivery tracking.

![Home page](docs/screenshots/01_home.png)

## Team

| Member | Features |
|---|---|
| **Dania Siddique** (lead) | Accounts and profiles · Live admin chat · Planting guide · Watering reminders · integration |
| **Mahidur Rahman** | Seller listings · Catalogue and checkout |
| **Iftekher Akash** | Community posts and challenges · Payments and transactions · Admin dashboard |
| **Mrittika Devi Mati** | Plant donation · Plant swap · Live delivery tracking |

## Features (3 modules, 12 features)

| Module | Features |
|---|---|
| **1. Accounts & Community** | Register / log in, profiles with photos, member directory · real-time chat with admins (WebSockets) · community posts and gardening challenges |
| **2. Plant Care & Sharing** | Planting guide stored in the database and managed by admins (search in English or Bangla, suggestions, Wikipedia lookup for plants not in the guide, links to the shop) · watering reminders with overdue alerts · plant donations · plant swaps |
| **3. Marketplace** | Sell plants · browse, search and buy · bKash / Nagad / Card / Cash on Delivery (simulated) · transaction history · live courier map (Leaflet) · admin dashboard |

## Run it

Needs Python 3.11 or newer.

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows   (macOS/Linux: source .venv/bin/activate)
pip install -r requirements-dev.txt
python seed.py                    # optional: demo users, plants, posts…
python run.py                     # open http://127.0.0.1:8000
```

Demo logins created by `seed.py`:

| User | Password | What to try |
|---|---|---|
| `dania` | `password123` | Reminders, chat, buying a plant and tracking it |
| `mahidur` | `password123` | Seller dashboard and sales |
| `admin` | `admin123` | Admin dashboard, chat inbox, creating challenges, managing planting guides (search "bougainvillea", then "Create a guide") |

The API documentation is generated automatically at <http://127.0.0.1:8000/docs>.

Set `GUIDE_WEB_LOOKUP=0` to turn off the Wikipedia lookup (for example when offline).

## Tests

```bash
python -m pytest -v
```

37 tests cover every feature, including security checks (password hashing, escaping, upload safety,
permissions). They use a temporary database and fake the Wikipedia answers, so they never touch your data and run offline.

![Tests passing](docs/screenshots/25_tests_verbose.png)

## Project structure (MVC)

```
app/
  main.py            creates the app, connects all routers, turns errors into friendly pages
  config.py          settings (database path, secret key, upload limits)
  database.py        SQLAlchemy engine/session; get_db() dependency
  security.py        password hashing; login_required / admin_required
  templating.py      Jinja2 setup, render(), flash messages
  models/            M: database tables (user, guide, care, community, sharing, marketplace)
  controllers/       C: one router per feature area
  services/          shared logic: plant guide search, Wikipedia lookup, uploads, courier simulation, chat sockets
  templates/         V: Jinja2 HTML pages
  static/            CSS, JavaScript (chat, tracking map), images, uploads
tests/               pytest tests, one file per module
docs/                project plan and screenshots
seed.py              demo data
run.py               starts the server
```

## Documentation

- [Project plan](docs/PROJECT_PLAN.md) ([Word version](docs/PROJECT_PLAN.docx)): goals, requirements, design, schedule, risks, testing
- [Screenshots](docs/screenshots/) of every page and of the test run

## Status

**Final (v2.2, December 2026).** 12 features, 37 tests passing. The final version is tagged `v2.2-final`.

## History

Each member first built their part separately in spring 2025, on separate branches. In December 2026 all
branches were merged into this repository, which keeps everyone's commits, and the project was rebuilt as one
app. To see the original code:

```bash
git checkout v0-original-merged     # the legacy/ folder has each member's original code
git checkout master                 # back to the current version
```
