from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import subprocess, shutil, math, textwrap

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
]

def get_font(size):
    for candidate in FONT_CANDIDATES:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()

def split_scenes(prompt, count):
    clean = " ".join(prompt.strip().split())
    parts = [p.strip(" .,!?:;") for p in clean.replace(" and ", ". ").split(".") if p.strip()]
    if not parts:
        parts = [clean]
    while len(parts) < count:
        parts.append(parts[-1])
    return parts[:count]

def draw_frame(prompt, scene, scene_index, scene_count, frame_in_scene, frames_per_scene, width, height, video_type):
    # A lightweight procedural motion-graphics renderer. This is not a generative video model.
    t = frame_in_scene / max(1, frames_per_scene - 1)
    if video_type == "cinematic":
        c1, c2 = (12, 18, 38), (76, 34, 91)
        accent = (242, 167, 87)
    else:
        c1, c2 = (12, 28, 48), (20, 91, 105)
        accent = (88, 214, 190)

    im = Image.new("RGB", (width, height))
    px = im.load()
    for y in range(height):
        ratio = y / max(1, height - 1)
        col = tuple(int(c1[k] * (1-ratio) + c2[k] * ratio) for k in range(3))
        for x in range(width):
            px[x, y] = col

    draw = ImageDraw.Draw(im, "RGBA")
    # Moving decorative rings and glow-like circles
    cx = int(width * (0.72 + 0.04 * math.sin(t * math.pi * 2)))
    cy = int(height * (0.27 + 0.025 * math.cos(t * math.pi * 2)))
    radius = int(min(width, height) * (0.18 + 0.025 * math.sin(t * math.pi)))
    draw.ellipse((cx-radius, cy-radius, cx+radius, cy+radius), outline=(*accent, 95), width=max(2, width//180))
    draw.ellipse((cx-radius//2, cy-radius//2, cx+radius//2, cy+radius//2), fill=(*accent, 28))

    small = get_font(max(18, width // 28))
    title = get_font(max(30, width // 13))
    label = "VIRALFORGE  /  CINEMATIC" if video_type == "cinematic" else "VIRALFORGE  /  EXPLAINER"
    draw.text((int(width*.08), int(height*.09)), label, font=small, fill=(235, 238, 248, 220))
    draw.rounded_rectangle((int(width*.08), int(height*.17), int(width*.24), int(height*.178)), radius=8, fill=(*accent, 255))

    wrapped = textwrap.wrap(scene, width=18 if width < height else 34)
    max_lines = 5
    wrapped = wrapped[:max_lines]
    line_heights = []
    for line in wrapped:
        box = draw.textbbox((0,0), line, font=title)
        line_heights.append(box[3]-box[1])
    total = sum(line_heights) + max(10, width//35) * max(0, len(wrapped)-1)
    y = int(height*.48 - total/2)
    x = int(width*.08)
    for line, line_h in zip(wrapped, line_heights):
        draw.text((x+2, y+3), line, font=title, fill=(0,0,0,120))
        draw.text((x, y), line, font=title, fill=(255,255,255,255))
        y += line_h + max(10, width//35)

    footer = f"SCENE {scene_index+1:02d}  /  {scene_count:02d}"
    draw.text((int(width*.08), int(height*.88)), footer, font=small, fill=(225,230,242,210))
    # Progress bar
    progress = (scene_index + t) / scene_count
    draw.rounded_rectangle((int(width*.08), int(height*.93), int(width*.92), int(height*.94)), radius=6, fill=(255,255,255,55))
    draw.rounded_rectangle((int(width*.08), int(height*.93), int(width*(.08 + .84*progress)), int(height*.94)), radius=6, fill=(*accent,255))
    return im

def srt_time(seconds):
    ms = int(seconds * 1000)
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"

def render_video(job_id, prompt, video_type, aspect_ratio, duration, captions, output_dir):
    if not shutil.which("ffmpeg"):
        raise RuntimeError("FFmpeg is not installed on this server. Install FFmpeg to render MP4 videos.")

    dimensions = {"9:16": (720,1280), "16:9": (1280,720), "1:1": (900,900)}
    width, height = dimensions[aspect_ratio]
    fps = 12
    scene_count = max(3, min(6, duration // 4))
    frames_per_scene = max(1, (duration * fps) // scene_count)
    scenes = split_scenes(prompt, scene_count)
    frames_dir = output_dir / f"{job_id}_frames"
    frames_dir.mkdir(exist_ok=True)

    for scene_i, scene in enumerate(scenes):
        for frame_i in range(frames_per_scene):
            frame = draw_frame(prompt, scene, scene_i, scene_count, frame_i, frames_per_scene, width, height, video_type)
            frame.save(frames_dir / f"frame_{scene_i*frames_per_scene+frame_i:05d}.png")

    mp4 = output_dir / f"{job_id}.mp4"
    command = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-framerate", str(fps),
        "-i", str(frames_dir / "frame_%05d.png"),
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(mp4)
    ]
    subprocess.run(command, check=True, timeout=240)
    shutil.rmtree(frames_dir, ignore_errors=True)

    srt_path = output_dir / f"{job_id}.srt"
    scene_duration = duration / scene_count
    with srt_path.open("w", encoding="utf-8") as f:
        for i, scene in enumerate(scenes):
            f.write(f"{i+1}\n{srt_time(i*scene_duration)} --> {srt_time((i+1)*scene_duration)}\n{scene}\n\n")

    return {"note": "This first version renders animated motion-graphics scenes and an SRT caption file. Connect a hosted generative video model and speech service for realistic footage and narration."}
