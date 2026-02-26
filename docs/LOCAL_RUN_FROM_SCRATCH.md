# Frontend_Builder: Run Locally From Scratch (Backend + Frontend)

This doc is the fastest path to get **Frontend_Builder** running locally from a clean machine.

## 0) Prerequisites

- **Python**: 3.12+
- **Node.js**: 18+
- **PostgreSQL**: 14+

Verify:

```bash
python3 --version
node --version
psql --version
```

## 1) Backend setup (FastAPI)

### 1.1 Create the backend `.env`

From the repo root (`Frontend_Builder/`):

```bash
cp .env.example .env
```

Open `.env` and set at minimum:

- `DATABASE_URL`
  - Example format:
    - `postgresql+asyncpg://<user>:<password>@localhost:5432/<db_name>`
- `SECRET_KEY`
  - **Required** and must be **>= 32 chars** (backend hard-fails otherwise)
  - Generate:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

- `GOOGLE_API_KEY`
  - **Required** (the agent hard-fails if missing)

Optional but commonly used:

- `OPENAI_API_KEY` (enables GPT models)
- `ANTHROPIC_API_KEY` (enables Claude)
- `VERCEL_API_TOKEN` (required if you want Vercel deployments)
- `GITHUB_TOKEN` or `GITHUB_PAT` (required if you want GitHub export)
- `EVI_API_BASE_URL` (if you want to point smart-contract pipeline elsewhere)
- `EVI_NETWORK`, `EVI_MAX_ITERS`

Note on E2B:
- The current runtime uses **filesystem sandboxes** (under `/tmp/webbuilder-projects/`).
- `E2B_API_KEY` is **not required** unless you intentionally use older/legacy E2B codepaths.

### 1.2 Install Python deps

If you have `uv`:

```bash
uv sync
```

Or with pip:

```bash
pip3 install -r requirements.txt
```

### 1.3 Create database + run migrations

Create a local DB (name can be anything, must match `DATABASE_URL`):

```bash
createdb webbuilder
```

Run migrations:

```bash
alembic upgrade head
```

### 1.4 Start backend

Recommended dev start (port **8000**):

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Alternative (uses the repo script and runs on **8080**):

```bash
./START_BACKEND.sh
```

Health check:

```bash
curl http://localhost:8000/
# or if using START_BACKEND.sh
curl http://localhost:8080/
```

API docs:

- http://localhost:8000/docs

## 2) Frontend setup (Next.js)

### 2.1 Install frontend deps

```bash
cd frontend
npm install
```

### 2.2 Configure `frontend/.env.local`

Create (or edit) `frontend/.env.local`:

If backend is on port **8000**:

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
```

If backend is on port **8080**:

```bash
NEXT_PUBLIC_API_URL=http://localhost:8080
NEXT_PUBLIC_WS_URL=ws://localhost:8080
```

### 2.3 Start frontend

```bash
npm run dev
```

Frontend:

- http://localhost:3000

## 3) Running both (quick checklist)

- Terminal A (repo root): backend running on **8000** (or **8080**)
- Terminal B (`frontend/`): `npm run dev` on **3000**
- In browser:
  - Frontend opens: http://localhost:3000
  - Backend docs open: http://localhost:8000/docs

## 4) Common issues

### Backend crashes immediately with SECRET_KEY error

- Set `SECRET_KEY` in root `.env`
- Ensure length >= 32 characters

### Backend crashes: `GOOGLE_API_KEY not found in environment variables.`

- Set `GOOGLE_API_KEY` in root `.env`

### DB connection errors

- Confirm Postgres is running
- Confirm DB exists (`createdb ...`)
- Confirm `DATABASE_URL` matches your DB name/user/password

### Ports already in use

- Change backend port and update `frontend/.env.local` accordingly.

### Vercel deploy / GitHub export fails

- These require `VERCEL_API_TOKEN` and `GITHUB_TOKEN`/`GITHUB_PAT` in the backend environment.

## 5) Optional: one-shot setup script

There is also a guided script:

```bash
./setup.sh
```

It will:
- create `.env` (from `.env.example`) if missing
- install Python deps
- run migrations (if you confirm DB exists)
- optionally set up `frontend/.env.local` + install frontend deps
