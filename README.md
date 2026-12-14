# OrderFlow

OrderFlow is a modular E-commerce Order and Inventory Management Backend built with **FastAPI**, **SQLAlchemy ORM**, **Pydantic**, and **MySQL** (`PyMySQL`).

---

## Project Structure

```text
app/
├── __init__.py
├── main.py                  # FastAPI application factory & lifespan setup
├── core/
│   ├── config.py            # Environment-backed settings (pydantic-settings)
│   ├── exceptions.py        # Custom exceptions & centralized error handlers
│   └── logging.py           # Application and framework logging setup
├── database/
│   └── session.py           # SQLAlchemy MySQL engine, SessionLocal, get_db, health check
├── models/                  # SQLAlchemy ORM models (Phase 2)
├── schemas/
│   └── health.py            # Pydantic response schemas for health endpoints
├── api/
│   ├── health.py            # GET /health and GET /health/db
│   └── v1/
│       └── router.py        # API v1 router aggregation (Phase 2)
├── services/                # Business logic layer (Phase 2)
├── repositories/            # Data access layer (Phase 2)
├── middleware/
│   └── cors.py              # CORS middleware configuration
└── utils/                   # Shared helper utilities

tests/
├── unit/                    # Unit tests (no external DB required)
└── integration/             # Integration tests against live MySQL
```

---

## Prerequisites

- **Python** 3.10+ (tested on Python 3.12)
- **MySQL** 8.0+

---

## Installation & Setup

### 1. Create and activate a virtual environment

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Copy `.env.example` to `.env` and update the MySQL credentials:

```powershell
Copy-Item .env.example .env
```

Example `.env` database fields:
```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=orderflow_user
DB_PASSWORD=your_secure_password
DB_NAME=orderflow_db
```

### 4. Create the MySQL database and user

Connect to MySQL as an administrator and run:

```sql
CREATE DATABASE IF NOT EXISTS orderflow_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'orderflow_user'@'localhost'
  IDENTIFIED BY 'your_secure_password';

GRANT ALL PRIVILEGES ON orderflow_db.* TO 'orderflow_user'@'localhost';
FLUSH PRIVILEGES;
```

### 5. Run database migrations (Alembic)

Apply the schema to MySQL before starting the API:

```bash
alembic upgrade head
```

---

## Running the Application

Start the development server with Uvicorn:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Interactive API documentation is available at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

---

## API Endpoints Overview

### Health
- `GET /health` — Application liveness check
- `GET /health/db` — Live MySQL connectivity check

### Users (`/api/v1/users`)
- `POST /api/v1/users` — Create user
- `GET /api/v1/users` — List users (paginated)
- `GET /api/v1/users/{user_id}` — Get user details
- `PATCH /api/v1/users/{user_id}` — Update user

### Products (`/api/v1/products`)
- `POST /api/v1/products` — Create product + initial inventory
- `GET /api/v1/products` — List/search products (paginated)
- `GET /api/v1/products/{product_id}` — Get product with inventory status
- `PATCH /api/v1/products/{product_id}` — Update product
- `DELETE /api/v1/products/{product_id}` — Deactivate product

### Inventory (`/api/v1/inventory`)
- `GET /api/v1/inventory/low-stock` — List low-stock products (`available_quantity <= reorder_level`)
- `GET /api/v1/inventory/{product_id}` — Get inventory levels
- `POST /api/v1/inventory/{product_id}/adjust` — Adjust `quantity_on_hand` by signed `delta`
- `PATCH /api/v1/inventory/{product_id}` — Update `reorder_level`

### Orders (`/api/v1/orders`)
- `POST /api/v1/orders` — Create `PENDING` order and reserve stock atomically
- `GET /api/v1/orders` — List orders (filter by `user_id`, `status`)
- `GET /api/v1/orders/{order_id}` — Get order and line items
- `PATCH /api/v1/orders/{order_id}/status` — Transition status (`PENDING -> CONFIRMED -> SHIPPED -> DELIVERED` or `CANCELLED`)
- `POST /api/v1/orders/{order_id}/cancel` — Cancel `PENDING`/`CONFIRMED` order and release reserved stock

---

## Testing Health Endpoints

### 1. Application Liveness (`GET /health`)

```bash
curl http://localhost:8000/health
```

Expected response (`200 OK`):
```json
{
  "status": "ok",
  "service": "OrderFlow",
  "version": "0.1.0",
  "environment": "development"
}
```

### 2. Database Connectivity (`GET /health/db`)

```bash
curl http://localhost:8000/health/db
```

Expected response when MySQL is configured and reachable (`200 OK`):
```json
{
  "status": "ok",
  "database": "connected",
  "dialect": "mysql+pymysql"
}
```

If MySQL is unreachable or unconfigured, `/health/db` returns `503 Service Unavailable` with a structured error response.

---

## Running Automated Tests

Run unit tests:
```bash
pytest tests/unit -v
```

Run integration tests (requires `.env` / MySQL configured):
```bash
pytest tests/integration -v
```
