# ViralForge Engine 1.0 — starter implementation

A cloud-deployable FastAPI starter for ViralForge. It currently creates short animated motion-graphics videos, SRT subtitle files, and downloadable MP4s. It supports explainer and cinematic *styles* using procedural graphics.

**Honest limitation:** this first implementation is not a trained generative video model. It does not create photorealistic AI footage or narration. The code is structured so a hosted video-model provider and a speech provider can be added without rebuilding the studio UI.

## Features in this first version
- Dark responsive browser interface
- Explainer and cinematic modes
- 9:16, 16:9, and 1:1 output
- 10–60 second output
- MP4 rendering through FFmpeg
- SRT subtitle download
- Background job status polling
- Docker deployment support

## Run locally
Requires Python 3.11+ and FFmpeg.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000

## Deploy in the cloud
The included Dockerfile can be deployed to a container host. Choose a service that supports background processing, persistent storage, and sufficient memory. A free tier may sleep, limit CPU/RAM, or have ephemeral storage; generated videos may disappear after restarts unless persistent storage is configured.

Set `FRONTEND_ORIGIN` to the exact deployed frontend origin if the frontend is hosted separately. Do not expose provider API keys in browser JavaScript. Store secrets as server-side environment variables.

## API
- `GET /api/health`
- `POST /api/generate`
- `GET /api/jobs/{job_id}`
- `GET /api/videos/{job_id}.mp4`
- `GET /api/captions/{job_id}.srt`

Example request:

```json
{
  "prompt": "Explain why the ocean has tides. Start with a surprising fact.",
  "video_type": "explainer",
  "aspect_ratio": "9:16",
  "duration_seconds": 20,
  "captions": true
}
```

## Next engineering milestones
1. Add persistent job storage and a queue (Redis + worker) for multi-user production.
2. Add authentication, rate limits, quotas, and private per-user file storage.
3. Add a provider adapter for a hosted text-to-video model. Keep provider credentials server-side.
4. Add speech generation and word-level timing for synchronized captions.
5. Add a real timeline/compositor and safe asset licensing checks.
6. Add cleanup/retention policies and monitoring.

## Production security checklist
This is a prototype, not production-ready. Before public launch, add user authentication, per-user authorization for job and file access, request limits, input validation, persistent queue/storage, HTTPS, logging, and abuse controls. Restrict CORS to your actual frontend domain.
