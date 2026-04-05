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

### 3) Run server

```bash
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

### 4) Test endpoints

- Health check: `http://localhost:8000/api/health`
- Swagger docs: `http://localhost:8000/docs`
- Templates: `http://localhost:8000/api/templates`

### 5) Main APIs migrated from Streamlit

- `POST /api/auth/login`
- `POST /api/emails/fetch`
- `POST /api/compose/preview`
- `POST /api/compose/send`

The backend reads the model from the project root folder: `../model`.
