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
import base64
import io
import concurrent.futures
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

# Constants
TARGET_IMAGE_PATH = Path("aelita.jpg")

# Load target image once
# Ensure we map the path correctly relative to execution or file location
# If running via `uv run python web/backend/main.py` from root, "aelita.jpg" is in root.
# Construct absolute path to be safe.
ROOT_DIR = Path(__file__).parent.parent.parent
TARGET_IMG_FULL_PATH = ROOT_DIR / "aelita.jpg"

if not TARGET_IMG_FULL_PATH.exists():
    # Fallback to local if running in different context
    TARGET_IMG_FULL_PATH = Path("aelita.jpg")

TARGET_IMG_CACHE = None

def get_target_image():
    global TARGET_IMG_CACHE
    if TARGET_IMG_CACHE is None:
        if not TARGET_IMG_FULL_PATH.exists():
             print(f"Warning: Target image not found at {TARGET_IMG_FULL_PATH}")
             # Return a black placeholder or error
             return np.zeros((100, 100, 3), dtype=np.uint8)
        TARGET_IMG_CACHE = cv2.imread(str(TARGET_IMG_FULL_PATH))
    return TARGET_IMG_CACHE


@app.post("/api/morph")
async def morph_image(
    file: UploadFile = File(...),
    fps: int = Form(30),
    frames_count: int = Form(60),
    width: int = Form(100), # This is passed but often ignored by pixel morph depending on implementation
    keep_colors: bool = Form(False)
):
    # Read uploaded file to memory
    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    source_img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    if source_img is None:
        return {"error": "Invalid image"}

    response_data = {
        "style": "pixel",
        "frames": [],
        "fps": fps,
        "width": width,
        "height": 0 
    }

    # Prepare data for rendering
    target_img = get_target_image()
    
    # Pixel morph usually uses a fixed width or adapts.
    # The pixel_morpher.py uses 'width' param to determine render size.
    # Fixed width of 800 is good for quality, but let's respect request or default to 800 if too small from ASCII logic
    render_width = width if width > 200 else 800
    
    morph_data = prepare_morph_data(
        source_img,
        target_img,
        num_particles=50000, 
        width=render_width, 
        keep_colors=keep_colors
    )
    
    # Parallel Rendering
    # Determine CPUs
    # Azure Container Apps often report total host CPUs but enforce quota.
    # os.cpu_count() might return host CPUs (e.g. 2 or 4) even if limited.
    # We should try to use 2-4 workers.
    max_workers = os.cpu_count()
    if max_workers is None:
        max_workers = 2
        
    # Limit workers to avoid OOM if memory is tight, though 4GB is plenty for this.
    max_workers = min(max_workers, 8) 
    
    chunk_size = (frames_count + max_workers - 1) // max_workers
    futures = []
    
    # Use ProcessPoolExecutor
    with concurrent.futures.ProcessPoolExecutor(max_workers=max_workers) as executor:
        for i in range(0, frames_count, chunk_size):
            indices = list(range(i, min(i + chunk_size, frames_count)))
            # Submit batch
            futures.append(executor.submit(render_frame_batch, morph_data, indices, frames_count))
            
        # Collect results in order
        images_b64 = []
        for f in futures:
            images_b64.extend(f.result())
            
    response_data["frames"] = images_b64
            
    return response_data

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    # Workers for uvicorn vs workers for processing. 
    # Uvicorn workers=1 is fine, we use multiprocessing for the heavy lifting.
    uvicorn.run(app, host="0.0.0.0", port=port)
