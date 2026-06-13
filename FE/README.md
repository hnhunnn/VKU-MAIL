# VKU Auto Email — Frontend

Vue 3 SPA (Vite) for the VKU Student Assistant dashboard.

## Requirements

- Node.js 18+
- Backend API running at `http://127.0.0.1:8000` (see `../BE/README.md`)

## Setup

```bash
cd FE
cp .env.example .env
npm install
```

## Development

```bash
npm run dev
```

Open [http://127.0.0.1:8001](http://127.0.0.1:8001).

## Production build

```bash
npm run build
npm run preview
```

Static assets are emitted to `dist/`. Serve that folder with any static file server, or proxy it behind Nginx.

## Environment

| Variable | Default | Description |
| -------- | ------- | ----------- |
| `VITE_BACKEND_API_URL` | `http://127.0.0.1:8000/api` | FastAPI backend base URL |
