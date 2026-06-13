## Python Backend (FastAPI)

### 1) Create virtual environment

```bash
python -m venv .venv
```

Activate:

- Windows PowerShell:
```bash
.venv\Scripts\Activate.ps1
```

### 2) Install dependencies

```bash
pip install -r requirements.txt
```

### 3) Configure database (Neon)

1. Create a project at [neon.tech](https://neon.tech).
2. Copy the connection string and add `+psycopg2` after `postgresql`.
3. Put these values in `BE/.env`:

```env
DATABASE_URL=postgresql+psycopg2://user:password@ep-xxx.region.aws.neon.tech/neondb?sslmode=require
SESSION_ENCRYPTION_KEY=<fernet-key>
```

Generate a Fernet key:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Tables are created automatically on backend startup.

### 4) Run server

```bash
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

### 5) Test endpoints

- Health check: `http://localhost:8000/api/health`
- Swagger docs: `http://localhost:8000/docs`
- Templates: `http://localhost:8000/api/templates`

### 6) Chatbot (optional OpenRouter)

Add to `BE/.env`:

```env
OPENROUTER_API_KEY=<your-key>
OPENROUTER_MODEL=google/gemini-2.0-flash-001
```

Get an API key at [openrouter.ai/keys](https://openrouter.ai/keys). You can use any model slug OpenRouter supports (e.g. `openai/gpt-4o-mini`, `anthropic/claude-3.5-sonnet`).

Get a key at [Google AI Studio](https://aistudio.google.com/apikey). Without it, chat still works in metadata summary mode.

### 7) Main APIs migrated from Streamlit

- `POST /api/auth/login`
- `POST /api/emails/fetch`
- `POST /api/compose/preview`
- `POST /api/compose/send`
- `POST /api/chat`
- `GET /api/chat/status`

The backend reads the model from the project root folder: `../model`.
