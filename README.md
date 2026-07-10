# SDM Hospital AI Receptionist

An AI-powered hospital receptionist that handles **voice calls**, **text chat**, and **appointment scheduling** — built with a local LLM stack (no cloud API keys required).

Patients can speak naturally to book appointments, get doctor recommendations by symptoms, look up departments, and ask hospital FAQs. Staff manage doctors, availability, and view call analytics through a protected admin portal.

## Features

- **Real-time voice calls** — browser-based voice via [LiveKit](https://livekit.io) WebRTC with local STT, LLM, and TTS
- **Text chat** — LangGraph agent over REST (`POST /api/v1/chat`)
- **Appointment management** — 30-minute slot booking, reschedule, and cancel with confirmation IDs
- **Symptom-based routing** — recommends the right specialist from described symptoms
- **Hospital catalog** — doctors, departments, and FAQ backed by SQLite + JSON
- **Admin dashboard** — JWT-protected portal for CRUD, slot views, and call/session logs
- **Fully local AI** — Ollama (Qwen), Faster-Whisper, and Kokoro-82M run on your machine

## Architecture

```mermaid
flowchart LR
    subgraph Client
        Vue["Vue 3 Frontend"]
        LKClient["livekit-client"]
    end

    subgraph Infra
        LKServer["LiveKit Server Docker"]
    end

    subgraph Backend
        REST["FastAPI REST + token API"]
        Worker["LiveKit Agent Worker"]
    end

    subgraph AI["Local Models"]
        Ollama["Ollama / Qwen 2.5"]
        Whisper["Faster-Whisper"]
        Kokoro["Kokoro-82M TTS"]
    end

    subgraph Data
        Catalog["catalog.db"]
        Appts["appointments.db"]
        FAQ["hospital_faq.json"]
    end

    Vue --> LKClient
    Vue --> REST
    LKClient -->|"WebRTC"| LKServer
    REST -->|"POST /livekit/token"| LKClient
    Worker --> LKServer
    Worker --> Whisper
    Worker --> Ollama
    Worker --> Kokoro
    REST -->|"POST /chat"| Ollama
    Worker --> Catalog
    Worker --> Appts
    Worker --> FAQ
```

**Voice call flow:** Browser fetches a LiveKit token → joins a WebRTC room → agent worker connects → Silero VAD → Whisper STT → Ollama LLM (with tool calls) → Kokoro TTS → audio streams back over WebRTC. Transcripts appear via LiveKit transcription events.

## Tech stack

| Layer | Technology |
|-------|------------|
| Backend | Python 3.12, FastAPI, Uvicorn |
| Voice transport | [LiveKit](https://livekit.io) (self-hosted) |
| Voice agent | LiveKit Agents, Silero VAD |
| Text chat agent | LangGraph, LangChain, Ollama (`qwen2.5:7b`) |
| Speech-to-text | [faster-whisper](https://github.com/SYSTRAN/faster-whisper) |
| Text-to-speech | [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) |
| Database | SQLite |
| Auth | PyJWT (admin portal) |
| Frontend | Vue 3, TypeScript, Vite, livekit-client |

## Prerequisites

| Requirement | Notes |
|-------------|-------|
| Python 3.12+ | Backend and agent worker |
| Node.js 18+ | Frontend dev server and build |
| Docker | LiveKit server (`docker compose`) |
| [Ollama](https://ollama.com) | Local LLM runtime |
| `espeak` or `espeak-ng` | Required by Kokoro TTS |

**Install system dependencies:**

```bash
# macOS
brew install espeak
ollama pull qwen2.5:7b

# Ubuntu / Debian
sudo apt install espeak-ng
ollama pull qwen2.5:7b
```

> Kokoro weights download automatically from Hugging Face on first run. For offline use, place models under `models/kokoro-82M/`.

## Quick start

### 1. Clone and configure

```bash
git clone <your-repo-url>
cd receptionist

python -m venv env
source env/bin/activate        # Windows: env\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Ensure Ollama is running (`ollama serve`) and the model is pulled.

### 2. Start LiveKit

```bash
docker compose up -d livekit
```

LiveKit WebSocket: **ws://localhost:7880**

### 3. Start the backend

```bash
python app.py
```

Backend: **http://localhost:8000**  
API docs: **http://localhost:8000/docs**

On first boot the server seeds the hospital catalog and creates a default admin user (see [Admin portal](#admin-portal)).

### 4. Start the voice agent worker

```bash
python app.py agent
```

The worker loads Whisper, Kokoro, and Silero VAD on first job. Keep this running alongside the backend for voice calls.

### 5. Start the frontend

```bash
cd frontend
npm install
cp .env.example .env.development
npm run dev
```

Frontend: **http://localhost:5173**

Vite proxies `/api` to the backend — no extra CORS setup needed in development.

### 6. Try it

| URL | What to do |
|-----|------------|
| [localhost:5173/demo](http://localhost:5173/demo) | Start a live voice call |
| [localhost:5173/chat](http://localhost:5173/chat) | Text chat with the agent |
| [localhost:5173/admin/login](http://localhost:5173/admin/login) | Admin dashboard |

## Project structure

```
receptionist/
├── app.py                    # Entry: serve (default) or agent worker
├── docker-compose.yml        # LiveKit server
├── livekit/livekit.yaml      # LiveKit dev config
├── audio/                    # STT and TTS engines (used by voice worker)
├── configs/
│   ├── system_prompt.txt     # Agent persona and booking rules
│   └── hospital_faq.json     # FAQ entries (also injected into prompt)
├── frontend/                 # Vue 3 SPA
│   └── src/
│       ├── composables/      # useVoiceCall — LiveKit WebRTC
│       ├── services/         # REST API client
│       └── views/            # Public pages + admin portal
├── src/
│   ├── agent.py              # LangGraph ReAct agent (text chat)
│   ├── api/                  # REST routes under /api/v1
│   ├── config.py             # Settings from .env
│   ├── store/                # SQLite: catalog, appointments, call logs
│   ├── tools/                # LangChain tools for text chat
│   ├── voice_worker/         # LiveKit agent worker + plugins
│   └── web/server.py         # FastAPI app
└── data/                     # SQLite databases (created at runtime)
```

## How the agent works

**Voice (LiveKit):** The agent worker uses LiveKit Agents with Ollama for tool-calling. The same system prompt and booking tools power voice conversations.

**Text chat (REST):** A **LangGraph ReAct agent** handles `/api/v1/chat` — it reasons, calls tools, observes results, and responds. Conversation memory is keyed by `session_id`.

**Tools available to both agents:**

| Tool | Purpose |
|------|---------|
| `recommend_doctor` | Match symptoms to a specialist |
| `search_doctor` | Find doctors by name, specialty, or department |
| `get_available_slots` | List open 30-minute slots for a date |
| `book_appointment` | Book after patient picks a time |
| `reschedule_appointment` / `cancel_appointment` | Modify existing bookings |
| `hospital_faq` | Answer parking, hours, insurance, etc. |
| `department_information` / `doctor_information` | Lookup details |
| `get_current_datetime` | Resolve "today", "tomorrow", weekdays (IST) |

Booking rules are enforced in the system prompt: the agent must present available slots and wait for the patient to choose before calling `book_appointment`.

Edit the agent behavior in `configs/system_prompt.txt` and FAQ data in `configs/hospital_faq.json`.

## API reference

Base path: `/api/v1`  
Interactive docs: **http://localhost:8000/docs**

### Public

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check |
| `GET` | `/config` | Hospital name, greeting, timezone |
| `GET` | `/catalog/doctors` | List or search doctors |
| `GET` | `/catalog/doctors/{id}` | Doctor details |
| `GET` | `/catalog/departments` | List departments |
| `GET` | `/catalog/departments/{name}` | Department details |
| `GET` | `/catalog/faq` | Hospital FAQ |
| `GET` | `/appointments` | List appointments |
| `GET` | `/appointments/slots` | Available slots (`doctor_id`, `date`) |
| `GET` | `/appointments/availability` | Doctor availability summary |
| `POST` | `/appointments` | Book appointment |
| `POST` | `/appointments/{id}/reschedule` | Reschedule |
| `POST` | `/appointments/{id}/cancel` | Cancel |
| `POST` | `/chat` | Text chat (`message`, optional `session_id`) |
| `POST` | `/livekit/token` | LiveKit room token for voice demo |

**LiveKit token response:** `{ token, url, room_name, session_id }`

### Admin (Bearer JWT required)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/auth/login` | Login → JWT |
| `GET` | `/auth/me` | Current admin profile |
| `PUT` | `/auth/me` | Update profile |
| `POST` | `/auth/change-password` | Change password |
| `GET` | `/admin/stats` | Dashboard stats |
| `GET` | `/admin/appointments` | All appointments |
| `GET` | `/admin/slots` | Slot schedule with booked/available |
| `GET` | `/admin/calls` | Call sessions and turns |
| `GET/POST/PUT/DELETE` | `/admin/doctors` | Doctor CRUD |
| `PATCH` | `/admin/doctors/{id}/availability` | Set days and hours |
| `GET/POST/PUT/DELETE` | `/admin/departments` | Department CRUD |
| `POST` | `/admin/seed?force=true` | Re-seed catalog database |

## Frontend routes

| Route | Description |
|-------|-------------|
| `/` | Home dashboard |
| `/demo` | Standalone voice call UI |
| `/chat` | Text chat |
| `/doctors` | Browse doctors |
| `/departments` | Browse departments |
| `/appointments` | View appointments |
| `/admin/login` | Admin sign-in |
| `/admin/overview` | Stats and call logs |
| `/admin/doctors` | Manage doctors |
| `/admin/departments` | Manage departments |
| `/admin/availability` | Doctor available days |
| `/admin/slots` | Time slot calendar |
| `/admin/profile` | Account and password |

## Configuration

Copy `.env.example` to `.env` and adjust as needed.

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_MODEL` | `qwen2.5:7b` | LLM model name |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama API URL |
| `WHISPER_MODEL` | `base.en` | STT model size |
| `KOKORO_VOICE` | `af_heart` | TTS voice |
| `LIVEKIT_URL` | `ws://localhost:7880` | LiveKit server WebSocket URL |
| `LIVEKIT_API_KEY` | `devkey` | LiveKit API key (match `livekit.yaml`) |
| `LIVEKIT_API_SECRET` | `secret` | LiveKit API secret |
| `WEB_PORT` | `8000` | Backend port |
| `CORS_ORIGINS` | `http://localhost:5173,...` | Allowed frontend origins |
| `TIMEZONE` | `Asia/Kolkata` | Hospital timezone (IST) |
| `JWT_SECRET` | `change-me-in-production` | **Change before deploy** |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` | See `.env.example` | Bootstrap admin credentials |

Frontend env (`frontend/.env.development`):

| Variable | Dev value | Description |
|----------|-----------|-------------|
| `VITE_API_BASE_URL` | *(empty)* | REST base URL; empty uses Vite proxy |

For production builds, set `VITE_API_BASE_URL` to your backend URL (e.g. `https://api.example.com`).

## Admin portal

Default bootstrap credentials (override in `.env` before production):

| Field | Value |
|-------|-------|
| Email | `admin@sdmhospital.com` |
| Password | `admin123` |

Login at `/admin/login`. All `/admin/*` API routes require `Authorization: Bearer <token>`.

## Data and catalog

| Store | Path | Contents |
|-------|------|----------|
| Catalog | `data/catalog.db` | Doctors and departments |
| Appointments | `data/appointments.db` | Bookings and call session logs |
| FAQ | `configs/hospital_faq.json` | Static FAQ (also searchable by agent) |

The catalog is auto-seeded on first startup if empty. Reset to defaults:

```bash
python -m src.store.catalog_db --force
```

Or via API: `POST /api/v1/admin/seed?force=true` (admin JWT required).

## Production deployment

### LiveKit

Run the LiveKit server on a reachable host with TLS (`wss://`). Update `LIVEKIT_URL`, `LIVEKIT_API_KEY`, and `LIVEKIT_API_SECRET` in `.env`.

### Backend

```bash
source env/bin/activate
uvicorn src.web.server:app --host 0.0.0.0 --port 8000
```

### Agent worker

```bash
source env/bin/activate
python app.py agent start
```

Set in `.env`:

- `JWT_SECRET` — strong random secret
- `ADMIN_EMAIL` / `ADMIN_PASSWORD` — secure credentials
- `CORS_ORIGINS` — your frontend domain(s)
- `LIVEKIT_*` — production LiveKit credentials

### Frontend

```bash
cd frontend
export VITE_API_BASE_URL=https://your-api.example.com
npm run build
```

Serve `frontend/dist/` with nginx, Caddy, or any static host.

### HTTPS note

Browser microphone access requires **HTTPS** or **localhost**. Use TLS in production for the voice demo.

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `Agent not ready` on `/chat` | Wait for backend startup (agent loads in `lifespan`) |
| Voice call won't connect | Confirm LiveKit (`docker compose up -d livekit`), backend, and agent worker are all running |
| No agent in room | Ensure `python app.py agent` is running and `LIVEKIT_*` env vars match `livekit.yaml` |
| Kokoro fails to load | Install `espeak` / `espeak-ng`; check Hugging Face access |
| Ollama errors | Run `ollama serve` and `ollama pull qwen2.5:7b` |
| Mic blocked in browser | Use HTTPS or localhost; grant microphone permission |

## Development commands

```bash
# LiveKit server
docker compose up -d livekit

# Backend (REST + LiveKit tokens)
python app.py
python app.py serve          # explicit

# LiveKit voice agent worker
python app.py agent

# Frontend
cd frontend && npm run dev
cd frontend && npm run build
cd frontend && npm run preview
```

## License

Add your license here.
