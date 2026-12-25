# aiChat

An opinionated minimal AI chat demo application with a TypeScript + React frontend (Vite) and a lightweight Python backend. This repository contains the web client in `src/` and a small Flask-like backend in `backend/` that exposes the API used by the frontend.

**Status:** Development (local dev ready)

**Contents:** frontend (Vite + React + TypeScript) and backend (Python)



**Table of contents**

- [Project Overview](#project-overview)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Sample Images](#sample-images)
- [Prerequisites](#prerequisites)
- [Local Setup](#local-setup)
  - [Frontend (client)](#frontend-client)
  - [Backend (server)](#backend-server)
- [Running the App](#running-the-app)
- [API Endpoints](#api-endpoints)
- [Project Structure](#project-structure)
- [Development Tips](#development-tips)
- [Contributing](#contributing)
- [Troubleshooting](#troubleshooting)
- [License](#license)

---

## Project Overview

`aiChat` is a small demo chat application meant to show an integration between a modern TypeScript React single-page app (built with Vite) and a simple Python backend. The frontend handles the UI and talks to the backend's API, which can be extended to call an LLM service or any chat processing logic.

This repository is useful as a starter kit for building conversational UI prototypes.

## Features

- Minimal, responsive chat UI built with React + TypeScript.
- Simple backend API to receive and respond to messages.
- Clear separation between frontend and backend for easy extension.

## Tech Stack

- Frontend: Vite, React, TypeScript, CSS
- Backend: Python (Flask or similar), requirements managed in `backend/requirements.txt`
- Tooling: npm/yarn for frontend, python3/venv for backend

## Sample Images

<img width="857" height="121" alt="image" src="https://github.com/user-attachments/assets/8b7b42aa-f6a5-4869-8f14-7607dd9ae55c" />

<img width="845" height="598" alt="image" src="https://github.com/user-attachments/assets/4ca6ac4f-ad79-47c3-ad6d-7199eb944bdf" />

<img width="925" height="927" alt="image" src="https://github.com/user-attachments/assets/2a360eda-74d2-4b21-8ea4-d3a0e89d7e1c" />

## Prerequisites

- Node.js (14+ recommended) and npm (or yarn)
- Python 3.8+ and `pip`

## Local Setup

Follow these steps to get both frontend and backend running locally.

### Frontend (client)

1. Open a terminal at the project root (where `package.json` lives).

```bash
cd /path/to/aiChat
npm install
```

2. Start the dev server:

```bash
npm run dev
```

3. The Vite dev server usually opens at `http://localhost:5173` (or a similar port shown in the terminal).

Common scripts (in `package.json`):

- `npm run dev` — start Vite development server
- `npm run build` — build production frontend
- `npm run preview` — preview the production build

### Backend (server)

1. Create and activate a Python virtual environment in the `backend/` folder, then install dependencies:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Run the server (the project includes `app.py` in `backend/`):

```bash
python app.py
```

3. By default the backend may listen on `http://127.0.0.1:5000` (check `app.py` for exact settings).

Notes:

- If you used `pip freeze > requirements.txt` already, ensure the `requirements.txt` contains all needed packages (Flask, etc.).
- If the backend uses a different framework or additional environment variables, check `backend/app.py` and `backend/setup.txt` for clues.

## Running the App

1. Start the backend first so the API is available:

```bash
cd backend
source .venv/bin/activate
python app.py
```

2. Start the frontend in another terminal:

```bash
cd /path/to/aiChat
npm run dev
```

3. Open the URL printed by the Vite server in your browser and use the chat interface.

## API Endpoints

All routes are in `backend/app.py`; the frontend calls them from `src/api/api.ts`.

- `GET /api/messages`: every message, oldest first.
- `POST /api/messages` with `{ "message": "..." }`: saves the message, asks Gemini on the server, saves the reply and
  returns `{ "user": {...}, "bot": {...} }`. Messages are 1 to 2,000 characters.
- `DELETE /api/messages`: clears the chat.

Writes (`POST`, `DELETE`) are limited to 10 per visitor per day, and the bot answers at most 200 messages a day in
total. Over a limit the API returns `429` with `{ "error": "..." }` and a `Retry-After` header (seconds until
midnight UTC). Counts live in the `rate_limits` table, keyed by a salted hash of the visitor's IP.

## Environment variables

Backend (`backend/.env` locally, project settings on Vercel):

- `DATABASE_URL`: Postgres connection string (set automatically when a Neon database is connected on Vercel).
  `DB_URI` still works locally.
- `GEMINI_API_KEY`: Google Gemini key. Server only: never put it in a `VITE_` variable, those end up in the browser.
- `FRONTEND_ORIGIN`: the frontend's URL, allowed by CORS (`http://localhost:5173` is always allowed).
- `RATE_LIMIT_SALT`: any random string; salts the IP hashes.
- Optional: `RATE_LIMIT_PER_DAY` (default 10), `CHAT_GLOBAL_PER_DAY` (default 200), `GEMINI_MODEL` (default `gemini-3.5-flash-lite`).

Frontend (`frontend/.env` locally):

- `VITE_API_URL`: the backend's URL, e.g. `http://localhost:5000`.

Backend tests: `pip install pytest`, then `pytest` in `backend/` (uses a temporary SQLite file and a fake Gemini).

## Deploy on Vercel

Two Vercel projects from this repo:

- **Backend**: root directory `backend`, framework Flask (found from `app.py`). Connect a Neon database
  (Storage → Neon) and add `GEMINI_API_KEY`, `FRONTEND_ORIGIN` and `RATE_LIMIT_SALT`. Tables are created on start-up.
- **Frontend**: root directory `frontend`, framework Vite, with `VITE_API_URL` set to the backend's URL.

Pushing to `main` deploys both.

## Project Structure

Top-level:

- `index.html` — Vite entry
- `package.json`, `tsconfig.json`, `vite.config.ts` — frontend tooling
- `src/` — React + TypeScript source
  - `main.tsx`, `App.tsx` — app entry and top-level component
  - `components/` — UI components (`InputForm`, `Message`, etc.)
  - `api/api.ts` — small client wrapper for backend API calls
- `public/` — static public assets
- `backend/` — Python service
  - `app.py` — server application
  - `requirements.txt` — Python dependencies

## Development Tips

- Hot reload: Vite dev server provides fast HMR for the frontend.
- Backend changes: if using Flask, enable `FLASK_ENV=development` or use `--reload` so code changes auto-restart the server.
- Cross-origin requests: if you run frontend and backend on different origins during dev, enable CORS in the backend or configure a proxy in Vite.

To add a new feature:

1. Add/update API route in `backend/app.py`.
2. Extend `src/api/api.ts` with a helper for the new endpoint.
3. Create UI components under `src/components/` and update `App.tsx`.

## Contributing

Contributions are welcome. Suggested workflow:

1. Fork the repo and create a feature branch.
2. Implement features or fixes with small, focused commits.
3. Open a pull request with a clear description of changes.

If you plan to add third-party services (LLM providers, etc.), do not commit API keys—use environment variables instead and document them here.

## Troubleshooting

- If `npm run dev` shows port conflicts, stop other servers or change the Vite port in `vite.config.ts`.
- If the frontend fails to call the backend, check the backend URL used in `src/api/api.ts` and ensure CORS is enabled on the backend.
- For missing Python packages, re-run `pip install -r requirements.txt` inside the virtualenv.

## License

This repository does not include a license file by default. Add a `LICENSE` if you intend to open-source the code, or include a short license statement here.

---

