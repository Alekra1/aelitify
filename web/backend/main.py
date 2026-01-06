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
from typing import List, Optional

# Import our morphing library
import sys
sys.path.append(str(Path(__file__).parent.parent.parent))

from ascii_morph.pixel_morpher import generate_particle_frames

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

@app.post("/api/morph")
async def morph_image(
    file: UploadFile = File(...),
    fps: int = Form(30),
    frames_count: int = Form(60),
    width: int = Form(100),
    keep_colors: bool = Form(False)
):
    # Save uploaded file temporarily
    temp_input = Path("temp_input.jpg")
    with open(temp_input, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    response_data = {
        "style": "pixel",
        "frames": [],
        "fps": fps,
        "width": width,
        "height": 0 # Will be updated
    }

    try:
        # Pixel Morphing
        # We need to render the frames to images in memory
        
        gen = generate_particle_frames(
            temp_input,
            TARGET_IMAGE_PATH,
            num_frames=frames_count,
            width=800, # Fixed width for pixel morph? Or dynamic?
            keep_colors=keep_colors
        )
        
        images_b64 = []
        
        for positions, colors, size, particle_size in gen:
            # Render to numpy array
            w, h = size
            canvas = np.zeros((h, w, 3), dtype=np.uint8)
            canvas[:] = (25, 15, 15) # BG Color (matches web dark theme approx)
            
            # Draw particles
            # Optimized drawing?
            # colors is BGR (from opencv)
            
            for i in range(len(positions)):
                x, y = positions[i]
                if 0 <= x < w and 0 <= y < h:
                    # Draw rectangle
                    cv2.rectangle(
                        canvas, 
                        (x, y), 
                        (x+particle_size, y+particle_size), 
                        colors[i].tolist(), 
                        -1
                    )
            
            # Encode to jpg base64
            _, buffer = cv2.imencode(".jpg", canvas, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
            b64_str = base64.b64encode(buffer).decode("utf-8")
            images_b64.append(f"data:image/jpeg;base64,{b64_str}")
        
        response_data["frames"] = images_b64
            
    finally:
        if temp_input.exists():
            os.remove(temp_input)
            
    return response_data

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)
