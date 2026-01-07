"""Particle morphing module using OpenCV and Numpy."""

import cv2
import numpy as np
import random
from pathlib import Path
import base64
import os

# Ensure threading is disabled for subprocess workers
# (env vars set by parent, but reinforce on import in case of direct import)
def _configure_threading():
    """Configure NumPy/OpenCV to use single thread per process."""
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    os.environ.setdefault("MKL_NUM_THREADS", "1")
    os.environ.setdefault("VECLIB_MAXIMUM_THREADS", "1")
    os.environ.setdefault("NUMEXPR_NUM_THREADS", "1")
    # OpenCV threading
    cv2.setNumThreads(1)

_configure_threading()

def _ensure_image(img_or_path: str | Path | np.ndarray) -> np.ndarray:
    """Helper to ensure we have a numpy array image."""
    if isinstance(img_or_path, (str, Path)):
        img = cv2.imread(str(img_or_path))
        if img is None:
            raise ValueError(f"Could not load image from {img_or_path}")
        return img
    elif isinstance(img_or_path, np.ndarray):
        return img_or_path
    else:
        raise ValueError(f"Unsupported image type: {type(img_or_path)}")

def resize_crop_center(img: np.ndarray, target_size: tuple[int, int]) -> np.ndarray:
    """
    Resize and crop image to fill target size while preserving aspect ratio.
    Center crop.
    """
    target_w, target_h = target_size
    h, w = img.shape[:2]
    
    # Calculate scaling factor
    scale_w = target_w / w
    scale_h = target_h / h
    scale = max(scale_w, scale_h)
    
    # Resize
    new_w = int(w * scale)
    new_h = int(h * scale)
    resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_LANCZOS4)
    
    # Center crop
    start_x = (new_w - target_w) // 2
    start_y = (new_h - target_h) // 2
    
    # Ensure indices are valid
    start_x = max(0, start_x)
    start_y = max(0, start_y)
    
    cropped = resized[start_y:start_y+target_h, start_x:start_x+target_w]
    return cropped


def create_particle_system(
    source_img: np.ndarray,
    target_img: np.ndarray,
    num_particles: int = 15000
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Create particle system for morphing.
    
    Args:
        source_img: Source image (BGR)
        target_img: Target image (BGR)
        num_particles: Number of particles to simulate
        
    Returns:
        tuple: (start_positions, target_positions, start_colors, end_colors)
    """
    h, w = target_img.shape[:2]
    
    # 1. Randomly sample positions from source image grid
    # Create grid coordinates
    y_coords, x_coords = np.mgrid[0:h, 0:w]
    coords = np.column_stack((x_coords.ravel(), y_coords.ravel()))
    
    # Randomly select N indices
    try:
        indices = np.random.choice(len(coords), num_particles, replace=False)
    except ValueError:
        # If num_particles > total pixels, act on all pixels
        indices = np.arange(len(coords))
        
    start_pos = coords[indices]
    colors = source_img[start_pos[:, 1], start_pos[:, 0]]
    
    # 2. Assign target positions
    # FAST APPROXIMATION for motion:
    # Just randomly map start indices to target indices.
    
    target_indices = np.random.permutation(len(start_pos))
    target_pos = start_pos[target_indices]
    
    # Color handling:
    target_colors = target_img[target_pos[:, 1], target_pos[:, 0]]
    
    return start_pos, target_pos, colors, target_colors


def ease_in_out_cubic(t):
    """Cubic easing function."""
    return 4 * t * t * t if t < 0.5 else 1 - pow(-2 * t + 2, 3) / 2


def prepare_morph_data(
    source_input: str | Path | np.ndarray,
    target_input: str | Path | np.ndarray,
    num_particles: int = 50000,
    width: int = 800,
    keep_colors: bool = False
) -> dict:
    """
    Prepares the particle system data for stateless rendering.
    """
    # Load target first to get aspect ratio
    target_img_raw = _ensure_image(target_input)
    
    h_raw, w_raw = target_img_raw.shape[:2]
    aspect = h_raw / w_raw
    
    # Calculate render dimensions
    render_w = width
    render_h = int(width * aspect)
    target_size = (render_w, render_h)
    
    # Resize match
    target_img = resize_crop_center(target_img_raw, target_size)
    
    # Load source
    source_img_raw = _ensure_image(source_input)
    source_img = resize_crop_center(source_img_raw, target_size)
    
    # Create system
    
    # Calculate optimal particle size to cover area
    area = render_w * render_h
    optimal_size = int(np.sqrt(2.0 * area / num_particles))
    optimal_size = max(2, optimal_size)  # Minimum size 2
    
    start_pos, target_pos, start_colors, end_colors = create_particle_system(
        source_img, target_img, num_particles=num_particles
    )
    
    # Pre-calculate deltas
    delta_pos = target_pos - start_pos
    delta_col = end_colors.astype(np.float32) - start_colors.astype(np.float32)
    
    return {
        "start_pos": start_pos,
        "delta_pos": delta_pos,
        "start_colors": start_colors,
        "delta_col": delta_col,
        "target_size": target_size,
        "optimal_size": optimal_size,
        "keep_colors": keep_colors,
    }


def render_frame_batch(
    morph_data: dict,
    frame_indices: list[int],
    total_frames: int,
    *,
    jpeg_quality: int = 80,
) -> list[str]:
    """
    Renders a batch of frames and returns them as base64 strings.
    Vectorized for performance.
    """
    
    start_pos = morph_data["start_pos"]
    delta_pos = morph_data["delta_pos"]
    start_colors = morph_data["start_colors"]
    delta_col = morph_data["delta_col"]
    w, h = morph_data["target_size"]
    particle_size = morph_data["optimal_size"]
    keep_colors = morph_data["keep_colors"]
    
    # Precompute offsets for particle shape (vectorization)
    # If particle_size is 3, offsets are (0,0), (0,1), (0,2), (1,0)...
    offset_y, offset_x = np.mgrid[0:particle_size, 0:particle_size]
    # Flatten offsets: shape (size*size, )
    dy = offset_y.ravel()
    dx = offset_x.ravel()
    
    results = []
    
    for i in frame_indices:
        # Progress 0.0 -> 1.0
        t = i / (total_frames - 1)
        
        # Apply easing
        eased_t = ease_in_out_cubic(t)
        
        # Interpolate position
        current_pos = start_pos + (delta_pos * eased_t)
        
        # Interpolate color
        if keep_colors:
            current_col = start_colors
        else:
            current_col = start_colors.astype(np.float32) + (delta_col * t)
            
        # Quantize types
        current_pos_int = current_pos.astype(np.int32) # (N, 2)
        current_col_uint8 = current_col.astype(np.uint8) # (N, 3)
        
        # Render to canvas
        canvas = np.zeros((h, w, 3), dtype=np.uint8)
        canvas[:] = (25, 15, 15) # BG Color
        
        # Vectorized Drawing
        # We want to set canvas[y+dy, x+dx] = color
        # Expand x,y positions by broadcast with offsets
        
        # Shape: (N, 1) + (1, S) -> (N, S) where S = size*size
        all_x = current_pos_int[:, 0].reshape(-1, 1) + dx.reshape(1, -1)
        all_y = current_pos_int[:, 1].reshape(-1, 1) + dy.reshape(1, -1)
        
        # Repeat colors: (N, 3) -> (N, S, 3) -> (N*S, 3)
        # Or just advanced indexing
        
        # Flatten everything to a list of pixels
        all_x_flat = all_x.ravel()
        all_y_flat = all_y.ravel()
        
        # Colors need to be repeated for each sub-pixel of the particle
        # Repeat each row S times
        all_cols_flat = np.repeat(current_col_uint8, len(dx), axis=0) # (N*S, 3)
        
        # Filter valid bounds
        valid_mask = (all_x_flat >= 0) & (all_x_flat < w) & (all_y_flat >= 0) & (all_y_flat < h)
        
        valid_x = all_x_flat[valid_mask]
        valid_y = all_y_flat[valid_mask]
        valid_cols = all_cols_flat[valid_mask]
        
        # Bulk assignment
        # Note: If multiple particles overlap, the last one in the list wins (because valid_x/y respects order)
        # This matches the behavior of the sequential loop.
        canvas[valid_y, valid_x] = valid_cols
        
        # Encode
        # Lower jpeg_quality speeds up encoding on constrained CPUs (e.g., Azure Consumption)
        _, buffer = cv2.imencode(
            ".jpg",
            canvas,
            [int(cv2.IMWRITE_JPEG_QUALITY), int(jpeg_quality)],
        )
        b64_str = base64.b64encode(buffer).decode("utf-8")
        results.append(f"data:image/jpeg;base64,{b64_str}")
        
    return results


def generate_particle_frames(
    source_path: str | Path | np.ndarray,
    target_path: str | Path | np.ndarray,
    num_frames: int = 60,
    width: int = 800,  # Default render width
    keep_colors: bool = False
):
    """
    Generator yielding particle states or frame data.
    Maintained for backward compatibility.
    Yields: (positions, colors, target_size, optimal_size) for usage in GUI
    """
    
    data = prepare_morph_data(
        source_path, target_path, 
        width=width, keep_colors=keep_colors,
        # Default num_particles for local GUI might be lower or same
        num_particles=50000 
    )
    
    start_pos = data["start_pos"]
    delta_pos = data["delta_pos"]
    start_colors = data["start_colors"]
    delta_col = data["delta_col"]
    target_size = data["target_size"]
    optimal_size = data["optimal_size"]
    
    for i in range(num_frames):
        t = i / (num_frames - 1)
        eased_t = ease_in_out_cubic(t)
        
        current_pos = start_pos + (delta_pos * eased_t)
        
        if keep_colors:
            current_col = start_colors
        else:
            current_col = start_colors.astype(np.float32) + (delta_col * t)
            
        yield current_pos.astype(np.int32), current_col.astype(np.uint8), target_size, optimal_size
