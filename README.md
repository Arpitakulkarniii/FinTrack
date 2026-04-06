# FinTrack 

**FinTrack** is a role-gated REST API and small web UI for managing financial records, computing dashboard aggregates, and retaining an audit trail. It is built for teams where **admins** manage data and users, **analysts** read everything and use analytics, and **viewers** see only high-level totals.

---

## What you get

| Capability | Admin | Analyst | Viewer |
|------------|:-----:|:-------:|:------:|
| Sign in / JWT | ✓ | ✓ | ✓ |
| Dashboard **summary** (income, expense, net) | ✓ | ✓ | ✓ |
| Dashboard **analytics** (trends, categories, recent activity) | ✓ | ✓ | — |
| **Records** list / detail / filters / pagination | ✓ | ✓ | — |
| **Create / update / soft-delete** records | ✓ | — | — |
| **User** management (create, role, activate/deactivate) | ✓ | — | — |
| **Audit log** | ✓ | — | — |

- **Soft delete** on financial records (`deleted_at`); list endpoints exclude deleted rows by default.
- **Audit logging** for meaningful actions (auth events, user changes, record mutations).
- **OpenAPI (Swagger)** at `/docs` for interactive API use alongside the bundled UI.

---

## Tech stack

| API | [FastAPI](https://fastapi.tiangolo.com/) |
| Database | [PostgreSQL](https://www.postgresql.org/) |
| ORM | [SQLAlchemy](https://www.sqlalchemy.org/) 2.x |
| Migrations | [Alembic](https://alembic.sqlalchemy.org/) |
| Validation | [Pydantic](https://docs.pydantic.dev/) v2 |
| Auth | JWT ([python-jose](https://github.com/mpdavis/python-jose)), passwords [bcrypt](https://passlib.readthedocs.io/) ([passlib](https://passlib.readthedocs.io/)) |
| Frontend | Static HTML/CSS/JS + [Chart.js](https://www.chartjs.org/) (served by FastAPI) |

**Python:** 3.11+ 

---

## Repository layout

```
FinTrack_Zorvyn/
├── main.py                 # FastAPI app, /health, SPA routes, /static mount
├── requirements.txt
├── .env.example
├── alembic.ini
├── alembic/
│   ├── env.py
│   └── versions/           # DB migrations
├── static/                 # Web UI (/, /dashboard)
│   ├── index.html
│   ├── css/app.css
│   └── js/app.js
└── app/
    ├── core/               # Settings, JWT, password hashing, RBAC dependencies
    ├── db/                 # Engine, session, declarative base
    ├── models/             # SQLAlchemy models
    ├── schemas/            # Pydantic request/response models
    ├── services/         # Business logic
    └── api/routes/         # Routers (auth, users, records, dashboard, audit)
```

All HTTP JSON APIs are under **`/api/v1`**.

---

## Setup

### 1. Prerequisites

- **Python** 3.11+
- **PostgreSQL** (local or remote) and a database + user the app can use

### 2. Clone and virtual environment

```bash
cd FinTrack_Zorvyn
python -m venv .venv
```

**Windows (PowerShell):**

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux:**

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Database

Create a database and user (example; adjust names/passwords):

```sql
CREATE USER fintrack WITH PASSWORD 'fintrack';
CREATE DATABASE fintrack OWNER fintrack;
```

### 4. Environment

Copy `.env.example` to `.env` and edit:


| `DATABASE_URL` | SQLAlchemy URL, e.g. `postgresql+psycopg2://user:pass@host:5432/dbname` |
| `SECRET_KEY` | Long random string used to sign JWTs (never commit real secrets) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT lifetime |
| `ALLOW_BOOTSTRAP_REGISTER` | If `true`, **`POST /api/v1/auth/register` is allowed when there are zero users** (first account, typically admin) |
| `ALLOW_PUBLIC_REGISTRATION` | If `true`, extra self-registrations are allowed as **viewer** only (bootstrap rules still apply for the first user) |

### 5. Migrations

From the project root (with `.env` loaded so `DATABASE_URL` is set):

```bash
alembic upgrade head
```

### 6. Run the server

```bash
uvicorn main:app --reload
```

- **Web app:** [http://127.0.0.1:8000/](http://127.0.0.1:8000/) (same as [http://127.0.0.1:8000/dashboard](http://127.0.0.1:8000/dashboard))
- **Swagger UI:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **Health:** [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)

### 7. First user

1. Ensure `ALLOW_BOOTSTRAP_REGISTER=true` and the DB has **no users** yet.
2. Call **`POST /api/v1/auth/register`** (or use the **Register** tab on the web UI) with email, password, and full name. The first user is created with role **admin** if you omit `role` in the JSON body.
3. After onboarding, set `ALLOW_BOOTSTRAP_REGISTER=false` in production so strangers cannot create the “first” user if the table is ever truncated.

---

## API overview

**Base URL:** `/api/v1`

**Authentication:** Protected routes expect:

```http
Authorization: Bearer <access_token>
```

Obtain a token with **`POST /api/v1/auth/login`** (`email`, `password`). Responses use standard HTTP status codes; validation errors follow FastAPI’s shape (`detail` as string or list of objects).

### Endpoints (summary)


| `POST` | `/auth/register` | Public (gated by bootstrap/public flags) | Register |
| `POST` | `/auth/login` | Public | Returns JWT |
| `GET` | `/auth/me` | Authenticated | Current user |
| `POST` | `/auth/logout` | — | Hint only; client discards token |
| `GET` | `/users` | Admin | List users |
| `POST` | `/users` | Admin | Create user |
| `GET` | `/users/{id}` | Admin | Get user |
| `PATCH` | `/users/{id}` | Admin | Update user (role, active, etc.) |
| `GET` | `/records` | Admin, Analyst | List with filters (`date_from`, `date_to`, `category`, `type`, `page`, `page_size`) |
| `GET` | `/records/{id}` | Admin, Analyst | Get one record |
| `POST` | `/records` | Admin | Create |
| `PATCH` | `/records/{id}` | Admin | Update |
| `DELETE` | `/records/{id}` | Admin | Soft delete |
| `GET` | `/dashboard/summary` | All authenticated | Totals only |
| `GET` | `/dashboard/analytics` | Admin, Analyst | Summary + categories + trends + recent activity |
| `GET` | `/audit-logs` | Admin | Paginated audit entries |

For request/response bodies and query parameters, use **Swagger** at `/docs`—it stays in sync with the code.

---

## Assumptions

1. **Single-region / single deployment** — One API instance talking to one Postgres database; no distributed cache or read replicas assumed.
2. **JWT is stateless** — There is no server-side session store or token blocklist; “logout” is enforced by **discarding the token on the client**. Compromised tokens remain valid until expiry unless you add a denylist or shorten TTL.
3. **Currency and locale** — Amounts are stored as numeric decimals; the bundled UI formats money in **INR** for display. The API does not enforce a currency code per record.
4. **Postgres enums** — `userrole` and `recordtype` are PostgreSQL enums with **lowercase** labels (`admin`, `income`, …). SQLAlchemy maps Python `Enum` **values** (not member names) into the DB for consistency.
5. **Bootstrap registration** — First-user flow is intended for **controlled** onboarding; production should disable bootstrap (and usually public registration) once admins exist.
6. **CORS** — The app allows **all origins** by default for API flexibility. For a **browser-only** deployment on the same origin as the API this is harmless; for production you should **restrict `allow_origins`** to your real front-end origin(s).

---

## Tradeoffs

**RBAC** - FastAPI dependencies -  Clear, testable, idiomatic; “middleware-level” enforcement is achieved by **never** attaching privileged routers without the right dependency. 

**Frontend** - Static SPA, no React/Vue build - Zero build step, fast to ship, easy to host behind the same FastAPI process. Less component reuse and tooling than a full SPA framework. 

**Analytics** - SQL aggregates + Chart.js - Simple and sufficient for dashboards; not a substitute for a dedicated BI warehouse or streaming analytics. 

**Audit log** - Append-only table - Good for accountability; no automatic PII redaction—**do not** store secrets in `details`. 

**Soft delete** - `deleted_at` on records - Recoverable mistakes and simpler referential integrity; analysts never see deleted rows in list/detail in the current design. 

**PostgreSQL enums** - Native enums in DB - Strong constraints; changing enum values later requires **migrations** (careful planning). 


