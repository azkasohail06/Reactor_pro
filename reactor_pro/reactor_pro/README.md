# Reactor Optimizer (React + FastAPI + PostgreSQL + Docker)
Surrogate-assisted optimization of a **simulated** reactor with illustrative parameters.

## Run without Docker (Python only)
    python -m pip install -r requirements.txt
    python run.py
Open http://localhost:8000. Runs are saved in `runs.db` (SQLite).
The React app is already built in `frontend/dist`. After editing `frontend/src`,
rebuild it with Node: `cd frontend && npm install && npm run build`.

## Run with Docker (optional, uses PostgreSQL)
1. Install Docker Desktop and start it.
2. Copy `.env.example` to `.env` and set your own password.
3. `docker compose up --build`
4. Open http://localhost:8000 (API docs: http://localhost:8000/docs)

Stop with Ctrl+C, then `docker compose down`. Saved runs stay in the database volume.
`docker compose down -v` deletes them. The database password is set on first start only.

## Layout
    reactor_opt/   optimization and ML code
    backend/       main.py (API), service.py (logic), db.py (SQLite or PostgreSQL)
    frontend/      React app (Vite)
    tests/         core, service and API tests
    main.py        the original offline study

## Tests
    pip install -r requirements.txt
    python -m pytest -q

## Not covered
Local use only: no logins, HTTPS or cloud deployment. No real data or safety limits.
Dependency versions are not pinned and there is no lock file yet.
