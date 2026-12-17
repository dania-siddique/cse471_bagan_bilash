# Bagan Bilash: Project Plan

| | |
|---|---|
| **Course** | CSE471 – System Analysis and Design |
| **Project** | Bagan Bilash: a gardening community and plant marketplace |
| **Team** | Dania Siddique (lead, integration) · Mahidur Rahman · Iftekher Akash · Mrittika Devi Mati |
| **Repository** | github.com/dania-siddique/cse471_bagan_bilash |
| **Document version** | 2.2 FINAL, 18 December 2026 (2.0 = rebuild; 2.1 = planting guide moved to the database; 2.2 = final release) |
| **Status** | **Final.** Accepted by the team lead. All 12 features working, 37 automated tests passing, released as git tag `v2.2-final` |

---

## 1. Summary

Bagan Bilash ("garden joy") is a website for home gardeners in Bangladesh. Members can learn how to grow
plants, get reminders to water them, ask an admin for help, share and swap plants, and buy and sell plants with
tracked delivery.

The project was first built in spring 2025 as four separate pieces of code, one per team member. Each piece had
its own database, its own idea of a "user", and in some cases its own technology. The pieces were never
joined: the home page linked to three of them on GitHub instead of running them. In December 2026 the work was
**merged into one repository (keeping everyone's commit history), re-planned, and rebuilt as one application**
with one database, one login system and a shared look. This document is the plan for that application.

## 2. Problem statement

Urban gardeners in Dhaka grow plants on balconies and rooftops but have no single place to:

1. find simple, local care instructions (when to plant, how much sun and water);
2. remember watering schedules for many plants;
3. ask someone knowledgeable when a plant looks sick;
4. pass on extra plants or swap cuttings with neighbours;
5. buy plants from local growers with familiar payment methods (bKash, Nagad, cash) and see where the delivery is.

## 3. Objectives

| # | Objective | Measure of success |
|---|---|---|
| O1 | One integrated web app instead of four separate programs | All features reachable from one site, one login |
| O2 | Secure accounts | Passwords hashed; pages check who is logged in; users cannot change other users' data |
| O3 | Cover the full gardener journey: learn → care → share → buy | 12 features across 3 modules (section 6) |
| O4 | Maintainable code | MVC structure; every feature has automated tests |
| O5 | Easy to run and demonstrate | Two commands to run; demo data script; screenshots in `docs/` |

## 4. Scope

**In scope**
- Registration, login, profiles with photos, member directory
- Planting guide stored in the database (12 starter plants, English and Bangla names), managed by admins, with a Wikipedia lookup for plants we don't have yet
- Personal watering reminders with due and overdue status
- Real-time chat between members and admins
- Community posts and admin-run gardening challenges
- Plant donations (claimable) and plant swaps (with "I'm interested" messages)
- Marketplace: seller listings, catalogue with search, checkout
- Simulated payments (bKash / Nagad / Card / Cash on Delivery) and transaction history
- Simulated live delivery tracking on a real map of Dhaka
- Admin dashboard (statistics, members, roles, transactions)

**Out of scope** (possible future work, section 16)
- Real payment gateway integration (real money)
- Real courier GPS (positions are simulated)
- Email or SMS notifications
- Copying care instructions automatically from websites (the Wikipedia summary is shown, but an admin writes the care details)
- Mobile app; production hosting

## 5. Stakeholders and team roles

| Person | Role | Owns (features) | Original contribution (2025) |
|---|---|---|---|
| **Dania Siddique** | Team lead, integrator, back-end | F1 Accounts and profiles · F2 Live admin chat · F4 Planting guide · F5 Watering reminders | Profile creation, planting guide, WebSocket chatbox, reminders, the combined home page |
| **Mahidur Rahman** | Marketplace developer | F8 Seller listings · F9 Catalogue and checkout (with Akash) | Buyer page, seller "add plant" page, account update page |
| **Iftekher Akash** | Community and payments developer | F3 Posts and challenges · F10 Payments and transactions · F12 Admin dashboard | Gardening challenges, posts, admin panel, transactions API |
| **Mrittika Devi Mati** | Sharing and delivery developer | F6 Donations · F7 Swaps · F11 Delivery tracking | Plant swap, plant donation, Leaflet parcel tracking, a JWT login API and a Next.js front end |
| Course instructor / TA | Reviewer | — | Evaluates the modules and features |
| Gardeners (end users) | Users | — | Members, sellers, buyers |
| Admins | Moderators | — | Answer chats, run challenges, manage roles |

**Who does what (R = responsible, A = accountable, C = consulted)**

| Activity | Dania | Mahidur | Akash | Mrittika |
|---|---|---|---|---|
| Overall plan and integration | A/R | C | C | C |
| Shared models and database | A/R | C | C | C |
| Module 1 features | R (F1, F2) | C (account update) | R (F3) | — |
| Module 2 features | R (F4, F5) | — | — | R (F6, F7) |
| Module 3 features | C | R (F8, F9) | R (F9, F10, F12) | R (F11) |
| Testing | A/R | R (own features) | R (own features) | R (own features) |
| Documentation | A/R | C | C | C |

## 6. Requirements

### 6.1 Modules and features

| Module | Feature | Owner |
|---|---|---|
| **1. Accounts & Community** | F1 Accounts and profiles | Dania (+ Mahidur's account update) |
| | F2 Live chat with admin | Dania |
| | F3 Community posts and gardening challenges | Akash |
| **2. Plant Care & Sharing** | F4 Planting guide | Dania |
| | F5 Watering reminders | Dania |
| | F6 Plant donation | Mrittika |
| | F7 Plant swap | Mrittika |
| **3. Marketplace** | F8 Seller listings | Mahidur |
| | F9 Catalogue and checkout | Mahidur, Akash |
| | F10 Payments and transaction history | Akash |
| | F11 Live delivery tracking | Mrittika |
| | F12 Admin dashboard | Akash |

### 6.2 Functional requirements

Priority uses MoSCoW: **M**ust, **S**hould, **C**ould.

| ID | Requirement | Feature | Priority |
|---|---|---|---|
| FR-1.1 | A visitor can register with username, email and password (validated, no duplicates) | F1 | M |
| FR-1.2 | A member can log in with username or email, and log out | F1 | M |
| FR-1.3 | A member can edit their name, email, bio and profile photo, and change their password (needs the current password) | F1 | M |
| FR-1.4 | Anyone can view a member's public profile and the member directory | F1 | S |
| FR-2.1 | A member can send messages to admins and see replies instantly, without reloading | F2 | M |
| FR-2.2 | Admins see an inbox of all conversations and can reply to each one | F2 | M |
| FR-2.3 | Chat history is saved and shown when the page opens | F2 | S |
| FR-3.1 | Members can write posts; authors and admins can delete them | F3 | M |
| FR-3.2 | Admins create challenges; members join and leave (at most once each) | F3 | M |
| FR-4.1 | Anyone can search the guide by English or Bangla name and see season, sun, water, soil, spacing and tips | F4 | M |
| FR-4.2 | Misspelled searches get "did you mean" suggestions | F4 | S |
| FR-4.3 | Guides are stored in the database; admins can add, edit and delete them without changing code | F4 | M |
| FR-4.4 | Names and alternative names must be unique, so every search has one answer | F4 | M |
| FR-4.5 | If we have no guide, show a summary and photo from Wikipedia (plant articles only) with a link to the article; admins can turn it into a guide in one click | F4 | S |
| FR-4.6 | A guide page shows the matching plants for sale in the shop, and every shop card links to its guide | F4 | S |
| FR-5.1 | A member can add a reminder (plant, every N days, last watered) | F5 | M |
| FR-5.2 | Reminders show the next due date and are marked "Water today" or "Overdue" | F5 | M |
| FR-5.3 | "Watered" resets the schedule; reminders are private to their owner | F5 | M |
| FR-6.1 | A member can list a donation (plant, quantity, pickup area, note) | F6 | M |
| FR-6.2 | Another member can claim a donation once and then sees the donor's contact | F6 | S |
| FR-7.1 | A member can post a swap offer (have / want / photo) | F7 | M |
| FR-7.2 | Other members can send an "I'm interested" message; the owner sees all messages and can close the offer | F7 | M |
| FR-8.1 | A member can list plants for sale (name, price, stock, photo, description) | F8 | M |
| FR-8.2 | A seller can change price and stock and delete listings (listings with orders are hidden, not deleted) | F8 | S |
| FR-8.3 | A seller sees the orders placed for their plants | F8 | S |
| FR-9.1 | Anyone can browse and search plants in stock | F9 | M |
| FR-9.2 | A member can order a quantity up to the stock, with address, phone and payment method; stock goes down | F9 | M |
| FR-9.3 | Members cannot buy their own plants | F9 | M |
| FR-10.1 | Each order creates a transaction with a reference number (BB-YYYYMMDD-NNNN) | F10 | M |
| FR-10.2 | Online payments are marked Paid; Cash on Delivery stays Pending until delivered | F10 | M |
| FR-10.3 | A member sees their transaction history with totals | F10 | M |
| FR-11.1 | The buyer, the seller and admins can watch the courier move on a map from the hub to the address | F11 | M |
| FR-11.2 | The order status moves from Processing to On the way to Delivered | F11 | M |
| FR-12.1 | Admins see site statistics, revenue, members and the latest transactions | F12 | M |
| FR-12.2 | Admins can grant or remove admin rights (but not remove their own) | F12 | S |

### 6.3 Non-functional requirements

| ID | Category | Requirement |
|---|---|---|
| NFR-1 | Security | Passwords stored as salted PBKDF2-SHA256 hashes, never as plain text |
| NFR-2 | Security | Login state in a signed session cookie; protected pages redirect to login; admin pages return 403 to non-admins |
| NFR-3 | Security | All user text is HTML-escaped (no cross-site scripting); uploads only accept images of 2 MB or less and are saved under random names |
| NFR-4 | Security | Users can only change their own reminders, listings, posts and swaps |
| NFR-5 | Maintainability | MVC layout: models / controllers / templates, plus services for shared logic |
| NFR-6 | Reliability | One database; related changes (order + transaction + stock) are saved together in one commit |
| NFR-7 | Usability | One shared layout and navigation; flash messages after every action; works on phone widths |
| NFR-8 | Testability | Automated tests for every feature; tests use a throw-away database |
| NFR-9 | Portability | Runs on Windows, macOS and Linux with Python 3.11 or newer; settings come from environment variables |
| NFR-10 | Reliability | Wikipedia lookups make one request per search, are cached, time out after 6 seconds and show a friendly message when Wikipedia is busy or the computer is offline; they can be turned off with `GUIDE_WEB_LOOKUP=0` |

## 7. System design

### 7.1 Architecture (MVC)

![System architecture](architecture.png)

A request goes from the browser to the FastAPI app, which hands it to a **controller**. The controller uses **services** for shared logic, reads and writes data through the **models**, and renders a **view** (an HTML template) that goes back to the browser. External services: OpenStreetMap (map tiles) and Wikipedia (only for plants that are not in our guide).

### 7.2 Technology choices

| Layer | Choice | Why |
|---|---|---|
| Language | Python 3.13 | Everyone on the team already used it |
| Web framework | FastAPI | Already used by all four members; supports WebSockets; documents itself at `/docs` |
| Templates | Jinja2 (server-rendered HTML) | Simple; no separate front-end build. Mrittika's Next.js front end was dropped so the app uses one stack |
| Database | SQLite via SQLAlchemy 2 ORM | No server to install; one file; easy to switch to PostgreSQL later |
| Sessions | Starlette SessionMiddleware (signed cookie) | Simpler than JWT for a server-rendered site |
| Maps | Leaflet + OpenStreetMap | Free, no API key (already used by Mrittika) |
| Tests | pytest + FastAPI TestClient | Fast tests that need no running server |

### 7.3 Data model

| Table | Key fields | Relations | Feature |
|---|---|---|---|
| `users` | username, email, password_hash, profile_picture, is_admin | — | F1 |
| `chat_messages` | user_id (conversation), from_admin, content | → users | F2 |
| `posts` | title, body | → users (author) | F3 |
| `challenges` | title, description | → users (creator) | F3 |
| `challenge_participants` | unique (challenge_id, user_id) | → challenges, users | F3 |
| `plant_guides` | name (unique), aliases, kind, season, sunlight, water, soil, spacing, tips, source_url | → users (last editor) | F4 |
| `reminders` | plant_name, every_days, last_watered | → users | F5 |
| `donations` | plant_type, quantity, location, claimed_by_id | → users (donor, claimer) | F6 |
| `swap_requests` | plant_name, wants, picture, is_open | → users (owner) | F7 |
| `swap_interests` | message | → swap_requests, users | F7 |
| `plant_listings` | name, price, stock, image | → users (seller) | F8 |
| `orders` | quantity, unit_price, total, address, status, dest_lat/lng | → users (buyer), plant_listings | F9, F11 |
| `transactions` | amount, method, status, reference | → orders (one-to-one), users | F10 |

### 7.4 Main URLs

| Area | URLs |
|---|---|
| Accounts | `/register`, `/login`, `/logout`, `/profile/edit`, `/profile/{username}`, `/members` |
| Chat | `/chat`, `/admin/chat`, WebSocket `/ws/chat` |
| Community | `/community`, `/community/posts`, `/challenges`, `/challenges/{id}/join` and `/leave` |
| Plant care | `/guide?plant=`, `/guide/manage`, `/guide/new`, `/guide/{id}/edit`, `/guide/{id}/delete`, `/reminders`, `/reminders/{id}/watered` |
| Sharing | `/donations`, `/donations/{id}/claim`, `/swaps`, `/swaps/{id}/interest`, `/swaps/{id}/close` |
| Marketplace | `/shop?q=`, `/shop/{id}/buy`, `/sell`, `/sell/{id}/update`, `/sell/{id}/delete` |
| Orders | `/orders`, `/orders/{id}`, `/orders/{id}/track`, `/api/orders/{id}/location`, `/transactions` |
| Admin | `/admin`, `/admin/users/{id}/toggle-admin` |

## 8. Work breakdown structure

| WBS ID | Phase | Work package | Owner |
|---|---|---|---|
| 1.1 | Project management | Collect every member's code | Dania |
| 1.2 | Project management | Merge the branches | Dania |
| 1.3 | Project management | Write this plan | Dania |
| 2.1 | Foundation | Config and database | Dania |
| 2.2 | Foundation | Password hashing and login checks | Dania |
| 2.3 | Foundation | Base layout, CSS, flash messages | Dania |
| 2.4 | Foundation | Error pages | Dania |
| 3.1 | Module 1: Accounts & Community | F1 Accounts and profiles | Dania |
| 3.2 | Module 1: Accounts & Community | F2 WebSocket chat and admin inbox | Dania |
| 3.3 | Module 1: Accounts & Community | F3 Posts and challenges | Akash |
| 4.1 | Module 2: Plant Care & Sharing | F4 Guide table, admin management, search, Wikipedia lookup, shop links | Dania |
| 4.2 | Module 2: Plant Care & Sharing | F5 Reminders | Dania |
| 4.3 | Module 2: Plant Care & Sharing | F6 Donations | Mrittika |
| 4.4 | Module 2: Plant Care & Sharing | F7 Swaps and safe uploads | Mrittika |
| 5.1 | Module 3: Marketplace | F8 Listings | Mahidur |
| 5.2 | Module 3: Marketplace | F9 Checkout | Mahidur, Akash |
| 5.3 | Module 3: Marketplace | F10 Transactions | Akash |
| 5.4 | Module 3: Marketplace | F11 Tracking simulation and map | Mrittika |
| 5.5 | Module 3: Marketplace | F12 Admin dashboard | Akash |
| 6.1 | Quality | Automated tests per module | All |
| 6.2 | Quality | Manual run-through and screenshots | All |
| 7.1 | Delivery | README and plan | Dania |
| 7.2 | Delivery | Study guide | Dania |
| 7.3 | Delivery | Publish to GitHub; archive the old repository | Dania |

## 9. Schedule and milestones

**Phase 1: original course work (2025)**, from the git history and file dates

| Period | Milestone | Status |
|---|---|---|
| Mar 2025 | Flask/FastAPI lab template; project idea chosen | Done |
| 9–10 Apr 2025 | First feature: profile creation (`Cse471` repo) | Done |
| 17 Apr 2025 | Module 2: planting guide | Done |
| 24–28 Apr 2025 | Module 3: chatbox and reminders | Done |
| 7–8 May 2025 | Combined home page; teammates upload to their own branches | Done, but never integrated |

**Phase 2: merge and rebuild (December 2026)**

| Step | Milestone | Output | Status |
|---|---|---|---|
| M1 | Audit all code and branches | List of problems (section 13) | Done |
| M2 | Merge everyone's branches, keeping history | Tag `v0-original-merged` | Done |
| M3 | Plan approved | This document | Done |
| M4 | Foundation + Module 1 | Accounts, chat, community | Done |
| M5 | Module 2 | Guide, reminders, donations, swaps | Done |
| M6 | Module 3 | Shop, checkout, payments, tracking, admin | Done |
| M7 | Tests and screenshots | 29 tests passing; 24 page screenshots | Done |
| M8 | Publish | `cse471_bagan_bilash` on GitHub; old repository archived | Done |
| M9 | Version 2.1: guide in the database | Admin guide management, Wikipedia lookup, guide and shop linked; 37 tests | Done |
| M10 | Final release (v2.2) | Layout tidied, screenshots retaken, documents finalised, tag `v2.2-final` pushed | Done |

## 10. Risk register

| # | Risk | Likelihood | Impact | Response |
|---|---|---|---|---|
| R1 | Members' code cannot be combined (different stacks and databases) | High (it happened) | High | Shared models and one database; each feature rewritten as a router; originals kept in git history |
| R2 | Losing teammates' credit during the merge | Medium | High | Subtree merge keeps their commits; ownership listed in the code and in this plan |
| R3 | Secrets (API keys) committed to git | Medium | High | `.gitignore` excludes `.env` and databases; the history was scanned before publishing; the HuggingFace key dependency was removed |
| R4 | Security holes (plain-text passwords, XSS, unsafe uploads) | High (they existed) | High | Hashing, template auto-escaping, upload checks, permission checks, all covered by tests |
| R5 | External services fail during the demo | Medium | Medium | Our own guides work offline; the Wikipedia lookup fails politely; payments and courier are simulated; only map tiles and Wikipedia need internet |
| R6 | Library upgrades break the app | Medium | Medium | Exact versions pinned in `requirements.txt` |
| R7 | Not enough time before the viva | Medium | Medium | Features prioritised with MoSCoW; demo data script ready |
| R8 | Wikipedia blocks us for too many requests (HTTP 429) | Low | Low | One request per search, results cached, polite User-Agent, friendly message instead of an error |

## 11. Testing plan

- **Automated:** `pytest` runs 37 tests on a temporary database. Wikipedia is never called by the tests; its answers are faked, so the tests run offline. Each test file covers one module:

| File | What it checks |
|---|---|
| `tests/test_module1_accounts.py` | FR-1.x, FR-2.x, FR-3.x: registration rules, password hashing, safe login redirect, profile and photo upload, chat in both directions over WebSockets, login required for chat, escaping in posts, post-delete permissions, joining a challenge once |
| `tests/test_module2_plant_care.py` | FR-4.x to FR-7.x: starter guides in the database, guide search with Bangla names and suggestions, whole-word matching, admin add/edit/delete, duplicate names rejected, admin-only management, guide-to-shop links, Wikipedia result filtering, caching and error messages, reminder dates and privacy, donation claiming, swap interest and closing, upload path attack blocked |
| `tests/test_module3_marketplace.py` | FR-8.x to FR-12.x: search, owner-only editing, order + transaction + stock, overbuying and buying your own plant blocked, delete-with-orders hides the listing, tracking progress and paying cash on delivery, order privacy, admin access and role toggling, every public page loads |

- **Manual:** a full walk-through with demo data, using three accounts (member, seller, admin), recorded as
  screenshots in `docs/screenshots/`.
- **Pass rule:** every test passes and every screenshot step works before a release is tagged.

## 12. Definition of done

A feature is done when: (1) its requirements in section 6.2 work in the browser; (2) it uses the shared
`User` and database; (3) it checks who is logged in and who owns the data; (4) it has passing automated tests;
(5) it is linked from the navigation; (6) it is explained in the study guide.

## 13. Problems found in the original code, and how they were fixed

| Area (owner) | Problem in 2025 code | Fix in version 2.0 |
|---|---|---|
| Whole project | 4 separate apps, 5 SQLite files, 3 different `users` tables; home page linked to GitHub branches | One app, one database, one `User` model, every feature routed in `app/main.py` |
| Profiles (Dania) | Plain-text passwords; photos stored as bytes in the database; default photo file missing | PBKDF2 hashing; photos saved as files with random names; SVG default avatar |
| Planting guide (Dania) | `@app.get` used before `app` was created (crash on start); integrated copy had `{ ... }` placeholders; used a summarisation model to "answer" questions, which needed a secret key; adding a plant meant editing code | Database table managed by admins (12 starter plants), Bangla names, suggestions, free Wikipedia lookup instead of the summarisation model |
| Chat (Dania) | Random user ids made in the browser; anyone could open `/admin`; messages inserted with `innerHTML` (XSS); `ws://` hard-coded | Identity from the login cookie; admin-only inbox; `textContent`; `ws`/`wss` chosen automatically |
| Reminders (Dania) | One `reminders.json` shared by every visitor; no due dates | Per-user database table; next-due, overdue and "watered" |
| Marketplace (Mahidur) | "Update profile" always edited the first user in the database; plain-text passwords; buying not possible | Shared profile editing; seller dashboard; real checkout |
| Transactions (Akash) | `/transactions/view` could never be reached (`/transactions/{username}` matched first); templates were debug dumps; posts page showed transactions | Separate `/transactions` page; transactions created automatically at checkout |
| Admin panel (Akash) | No login check; template used undefined variables | Admin-only dashboard with statistics and role management |
| Swap and donation (Mrittika) | HTML built with f-strings (XSS); uploaded file saved under the user's own file name (could overwrite code); anonymous entries; separate `database.db` | Jinja escaping; safe uploads; entries linked to accounts; claim, interest and close |
| Tracking (Mrittika) | One global location that moved randomly for everyone | A separate route for each order, worked out from the order time; status and cash payment updated on delivery |
| Repository | `__pycache__`, `.db` files and a venv committed; no README | `.gitignore`; README; plan; tests |

## 14. Deliverables

| Deliverable | Location |
|---|---|
| Source code | `app/`, `run.py`, `seed.py` |
| Automated tests | `tests/` |
| README (setup and usage) | `README.md` |
| Project plan (this document) | `docs/PROJECT_PLAN.md` and `docs/PROJECT_PLAN.docx` |
| Screenshots of the app and tests | `docs/screenshots/` (30 images) |
| Original code of every member | git tag `v0-original-merged` (folder `legacy/`) |

## 15. Sign-off

| Item | Result |
|---|---|
| All requirements in section 6.2 working in the browser | Yes |
| Automated tests | 37 / 37 passing |
| Screenshots of every page and the test run | `docs/screenshots/` (30 images) |
| Everyone's original code preserved | Tag `v0-original-merged` |
| Final version | Tag `v2.2-final` on `master` |
| Accepted by | Dania Siddique (team lead), 18 December 2026 |

## 16. Future work

- Real bKash/Nagad sandbox payments; email receipts
- Members suggest guide edits; admins approve them
- Sellers pick a guide when listing a plant, so every listing links to exact care instructions
- Push or email reminders when watering is due
- Ratings and reviews for sellers
- Real courier location from a delivery app
- Deploy online (for example Render or Railway) with PostgreSQL
