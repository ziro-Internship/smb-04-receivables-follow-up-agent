# Day 16 - Deployment Guide

This guide covers running the **Receivables Follow-up Agent** in Docker locally and deploying it to a public demo server (Render Free Tier).

## 1. Local Docker Deployment

From the project root:

```bash
docker compose up --build -d
```

Verify the container is healthy:

```bash
docker compose ps
curl http://localhost:8000/health
```

Expected response:

```json
{"ok":true}
```

Open the web chat demo UI at:

```text
http://localhost:8000
```

Stop the container:

```bash
docker compose down
```

### Notes

- `.dockerignore` excludes `.env`, `.git`, `.venv`, caches, tests, and local backup files from the image.
- The container runs as non-root user `appuser`.
- `docker-compose.yml` mounts `./data:/app/data` so logged payment promises persist across restarts.
- `env_file` uses `required: false`, so the container starts cleanly in offline demo mode even without a `.env` file.

## 2. Public Demo Deployment on Render (Docker)

1. Sign in at [render.com](https://render.com) with GitHub.
2. Click **New** -> **Blueprint** (or **Web Service** -> select `ziro-Internship/smb-04-receivables-follow-up-agent` -> Runtime: **Docker**).
3. Render automatically reads `render.yaml` and builds `./Dockerfile`.
4. (Optional) Add environment variables in Render Dashboard:
   - `LLM_MODEL` (e.g. `google_genai:gemini-2.5-flash`)
   - `GOOGLE_API_KEY`
   - `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY`
   - Leave `LLM_MODEL` unset to run in deterministic offline demo mode.
5. Wait for the build to complete and health check `/health` to pass.
6. Verify your live demo URL:
   - `https://<your-service>.onrender.com/health` -> `{"ok":true}`
   - `https://<your-service>.onrender.com/` -> Web chat demo UI
