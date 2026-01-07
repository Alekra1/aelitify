from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import uvicorn
import shutil
import os
from pathlib import Path
import numpy as np
import cv2
import time
from typing import List, Optional

# Import our morphing library
import sys
sys.path.append(str(Path(__file__).parent.parent.parent))

from ascii_morph.pixel_morpher import prepare_morph_data, render_frame_batch

app = FastAPI()

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/assets", StaticFiles(directory=Path(__file__).parent.parent / "frontend/dist/assets"), name="assets")

@app.get("/")
async def read_root():
    return FileResponse(Path(__file__).parent.parent / "frontend/dist/index.html")

# Constants and runtime tuning knobs
TARGET_IMAGE_PATH = Path("aelita.jpg")
DEFAULT_RENDER_WIDTH = int(os.getenv("RENDER_WIDTH", "640"))
DEFAULT_NUM_PARTICLES = int(os.getenv("NUM_PARTICLES", "35000"))
DEFAULT_JPEG_QUALITY = int(os.getenv("JPEG_QUALITY", "80"))
FRAME_BATCH = int(os.getenv("FRAME_BATCH", "20"))

@app.post("/api/morph")
async def morph_image(
    file: UploadFile = File(...),
    fps: int = Form(30),
    frames_count: int = Form(60),
    width: int = Form(100),
    keep_colors: bool = Form(False)
):
    t_total_start = time.perf_counter()
    
    # Save uploaded file temporarily
    temp_input = Path("temp_input.jpg")
    with open(temp_input, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    response_data = {
        "style": "pixel",
        "frames": [],
        "fps": fps,
        "width": width,
        "height": 0
    }

    try:
        print(f"[PERF] Starting render: {frames_count} frames")
        t_render_start = time.perf_counter()

        # Use an Azure-friendly preset by default, but allow env overrides.
        render_width = max(width, DEFAULT_RENDER_WIDTH)
        num_particles = DEFAULT_NUM_PARTICLES
        jpeg_quality = DEFAULT_JPEG_QUALITY
        batch_size = max(1, FRAME_BATCH)

        morph_data = prepare_morph_data(
            temp_input,
            TARGET_IMAGE_PATH,
            num_particles=num_particles,
            width=render_width,
            keep_colors=keep_colors
        )

        images_b64 = []
        frame_indices = list(range(frames_count))

        for start in range(0, frames_count, batch_size):
            chunk = frame_indices[start:start + batch_size]
            images_b64.extend(
                render_frame_batch(
                    morph_data,
                    chunk,
                    frames_count,
                    jpeg_quality=jpeg_quality,
                )
            )

        print(f"[PERF] Rendering took {time.perf_counter() - t_render_start:.2f}s")
        response_data["frames"] = images_b64

    finally:
        if temp_input.exists():
            os.remove(temp_input)
    
    print(f"[PERF] TOTAL request time: {time.perf_counter() - t_total_start:.2f}s")
    return response_data

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)
