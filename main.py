from pathlib import Path
from uuid import uuid4
from threading import Thread, Lock
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from app.renderer import render_video

BASE = Path(__file__).resolve().parent.parent
OUTPUTS = BASE / "outputs"
OUTPUTS.mkdir(exist_ok=True)

app = FastAPI(title="ViralForge Engine", version="0.1.0")
# For production, set FRONTEND_ORIGIN to your deployed website URL.
origin = __import__("os").getenv("FRONTEND_ORIGIN", "*")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin] if origin != "*" else ["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

jobs = {}
jobs_lock = Lock()

class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=8, max_length=1200)
    video_type: str = Field(default="explainer", pattern="^(explainer|cinematic)$")
    aspect_ratio: str = Field(default="9:16", pattern="^(9:16|16:9|1:1)$")
    duration_seconds: int = Field(default=20, ge=5, le=60)
    captions: bool = True

def run_job(job_id: str, request: GenerateRequest):
    try:
        with jobs_lock:
            jobs[job_id]["status"] = "rendering"
            jobs[job_id]["message"] = "Building scenes and rendering your video."
        result = render_video(
            job_id=job_id,
            prompt=request.prompt,
            video_type=request.video_type,
            aspect_ratio=request.aspect_ratio,
            duration=request.duration_seconds,
            captions=request.captions,
            output_dir=OUTPUTS,
        )
        with jobs_lock:
            jobs[job_id].update({
                "status": "completed",
                "message": "Your video is ready.",
                "video_url": f"/api/videos/{job_id}.mp4",
                "captions_url": f"/api/captions/{job_id}.srt",
                "demo_mode": True,
                "note": result["note"],
            })
    except Exception as exc:
        with jobs_lock:
            jobs[job_id].update({"status": "failed", "message": str(exc)[:300]})

@app.get("/api/health")
def health():
    return {"ok": True, "service": "ViralForge Engine", "version": "0.1.0"}

@app.post("/api/generate", status_code=202)
def generate(request: GenerateRequest):
    job_id = uuid4().hex[:12]
    with jobs_lock:
        jobs[job_id] = {
            "id": job_id,
            "status": "queued",
            "message": "Your video is queued.",
            "video_url": None,
            "demo_mode": True,
        }
    Thread(target=run_job, args=(job_id, request), daemon=True).start()
    return {"job_id": job_id, "status": "queued"}

@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    with jobs_lock:
        job = jobs.get(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        return dict(job)

@app.get("/api/videos/{filename}")
def get_video(filename: str):
    if "/" in filename or not filename.endswith(".mp4"):
        raise HTTPException(status_code=400, detail="Invalid filename")
    path = OUTPUTS / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Video not found")
    return FileResponse(path, media_type="video/mp4", filename=filename)

@app.get("/api/captions/{filename}")
def get_captions(filename: str):
    if "/" in filename or not filename.endswith(".srt"):
        raise HTTPException(status_code=400, detail="Invalid filename")
    path = OUTPUTS / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Captions not found")
    return FileResponse(path, media_type="application/x-subrip", filename=filename)

app.mount("/", StaticFiles(directory=BASE / "app" / "static", html=True), name="static")
