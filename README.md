# 🌿 Bagan Bilash

A gardening community and plant marketplace for home gardeners in Bangladesh, made for the
**CSE471 (System Analysis and Design)** group project.

Learn how to grow a plant, get reminders to water it, ask an admin when it looks sick, swap or donate
extras, and buy plants from local growers with live delivery tracking.

**The focus is CRUD.** Every one of the 12 features lets you **create, read, update and delete** its data,
using real HTTP methods: `GET`, `POST`, `PUT` and `DELETE` (see the table below and the live list at `/docs`).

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

## CRUD for every feature

| # | Feature | Create (`POST`) | Read (`GET`) | Update (`PUT`) | Delete (`DELETE`) |
|---|---|---|---|---|---|
| F1 | Accounts and profiles | `/register` | `/members`, `/profile/{username}` | `/profile` | `/profile` (needs your password) |
| F2 | Live admin chat | `/api/chat/messages` or the WebSocket `/ws/chat` | `/chat`, `/admin/chat` | `/api/chat/messages/{id}` | `/api/chat/messages/{id}` |
| F3 | Posts and challenges | `/community/posts`, `/challenges`, join: `/challenges/{id}/participants` | `/community`, `/challenges` | `/community/posts/{id}`, `/challenges/{id}` | the same URLs; leave: `/challenges/{id}/participants` |
| F4 | Planting guide | `/guide` | `/guide?plant=`, `/guide/manage` | `/guide/{id}` | `/guide/{id}` |
| F5 | Watering reminders | `/reminders` | `/reminders` | `/reminders/{id}`, `/reminders/{id}/watered` | `/reminders/{id}` |
| F6 | Plant donations | `/donations` | `/donations` | `/donations/{id}`, claim: `/donations/{id}/claim` | `/donations/{id}` |
| F7 | Plant swaps | `/swaps`, interest: `/swaps/{id}/interests` | `/swaps` | `/swaps/{id}`, `/swaps/{id}/close` | `/swaps/{id}` |
| F8 | Seller listings | `/sell` | `/shop`, `/sell` | `/sell/{id}` | `/sell/{id}` |
| F9 | Checkout and orders | `/shop/{id}/buy` | `/orders`, `/orders/{id}` | `/orders/{id}` (address, phone) | `/orders/{id}` (cancel: stock back, refund) |
| F10 | Payments and transactions | with every order | `/transactions` | `/transactions/{id}` (pay a cash order online) | kept as records: a cancelled order marks its payment Refunded |
| F11 | Delivery tracking | with every order | `/orders/{id}/track`, `/api/orders/{id}/location` | `/orders/{id}` (new address) | `/orders/{id}` (the courier stops) |
| F12 | Admin dashboard | `/admin/users` | `/admin` | `/admin/users/{id}/role` | `/admin/users/{id}` |

HTML forms can only send GET and POST, so the pages post to for example `/reminders/5?_method=PUT` and a
small middleware ([app/middleware.py](app/middleware.py)) turns that into a real `PUT` before the route is picked.
API clients (Postman, `fetch`, the tests) call `PUT` and `DELETE` directly.

| Edit a post | Cancel an order (refund) | Admin: create, change role, delete |
|---|---|---|
| ![](docs/screenshots/31_post_edit_open.png) | ![](docs/screenshots/38_order_cancelled.png) | ![](docs/screenshots/46_admin_members_actions.png) |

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

Every route, grouped by feature and coloured by method (GET / POST / PUT / DELETE), is listed automatically at
<http://127.0.0.1:8000/docs>, where you can also try them.

Set `GUIDE_WEB_LOOKUP=0` to turn off the Wikipedia lookup (for example when offline).

## Tests

```bash
python -m pytest -v
```

51 tests cover create, read, update and delete for every feature, plus who is allowed to do each one
(only the owner can edit, only admins can manage guides, and so on) and security checks (password hashing,
escaping, upload safety). They use a temporary database and fake the Wikipedia answers, so they never touch your data and run offline.

![Tests passing](docs/screenshots/25_tests_verbose.png)

## Project structure

```
app/
  main.py            creates the app, connects all routers, turns errors into friendly pages
  middleware.py      lets HTML forms send PUT and DELETE (?_method=...)
  config.py          settings (database path, secret key, upload limits)
  database.py        SQLAlchemy engine/session; get_db() dependency
  security.py        password hashing; login_required / admin_required
  templating.py      Jinja2 setup, render(), flash messages
  models/            database tables (user, guide, care, community, sharing, marketplace)
  controllers/       the routes: one router per feature area, each with its GET/POST/PUT/DELETE
  services/          shared logic: account deletion, plant guide search, Wikipedia lookup, uploads, courier, chat sockets
  templates/         Jinja2 HTML pages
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

**Final (v3.0, December 2026).** 12 features, each with full CRUD; 51 tests passing. Tagged `v3.0-final`.
The earlier version without full CRUD is tagged `v2.2-final`.

## History

Each member first built their part separately in spring 2025, on separate branches. In December 2026 all
branches were merged into this repository, which keeps everyone's commits, and the project was rebuilt as one
app. To see the original code:

```bash
git checkout v0-original-merged     # the legacy/ folder has each member's original code
git checkout master                 # back to the current version
```
