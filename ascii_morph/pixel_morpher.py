"""Particle morphing module using OpenCV and Numpy."""

import cv2
import numpy as np
import random
from pathlib import Path


def resize_crop_center(img: np.ndarray, target_size: tuple[int, int]) -> np.ndarray:
    """
    Resize and crop image to fill target size while preserving aspect ratio.
    Center crop.
    """
    target_w, target_h = target_size
    h, w = img.shape[:2]
    
    # Calculate scaling factor
    # We want to cover the target area, so use max scale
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
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Create particle system for morphing.
    
    Args:
        source_img: Source image (BGR)
        target_img: Target image (BGR)
        num_particles: Number of particles to simulate
        
    Returns:
        tuple: (start_positions, target_positions, colors)
        All are shape (N, 2) or (N, 3) numpy arrays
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
    # Simple strategy: Map to same generic spatial area but with jitter
    # For a true "morph" matching colors would be better, but computationally expensive
    # Let's try a shuffled grid strategy for "reassembling" effect
    
    # We want the particles to form the target image at the end
    # So we need to end up at positions that form the target image
    # But we want to carry the SOURCE colors?
    # Wait, morphing implies source transforms INTO target.
    # Usually this means particles change color OR position.
    # If we want "pixels moving", we usually mean moving to form the new shape.
    # But if colors are different, we need to blend colors too.
    
    # Let's assign target positions based on a random shuffle of the target grid
    # This creates a "reassembling" effect
    target_pos = start_pos.copy()
    
    # But wait, to see the TARGET image at the end, the particles at target_pos
    # must have the color of TARGET image at target_pos.
    # If we keep source colors, we'll just see a rearranged source image.
    
    # Strategy: Particles carry BOTH source and target info
    # Their position moves from start_pos -> end_pos (same spatial location ideally for recognition)
    # BUT, to make it look like "movement", we can add a swirl or explosion effect.
    # OR, we can map source pixels to target pixels based on color similarity (best for morphing)
    
    # SIMPLIFIED "UNSCRAMBLE" EFFECT:
    # 1. Start with source image pixels at their correct positions
    # 2. End with target image pixels at their correct positions
    # 3. But we can't map 1:1 if images are different
    
    # CORRECT APPROACH for "Moving Pixels":
    # 1. Particles start at grid positions (forming source image)
    # 2. Particles end at grid positions (forming target image)
    # 3. We randomly shuffle the mapping so particles fly across screen to their new spot
    # 4. We blend the color of the particle from source->target during flight
    
    # Let's define target positions as the same grid points (to form the image)
    # But we want the particle that STARTS at (0,0) to END at (random, random)
    # No, that would scramble the image.
    
    # We want the particle that ENDS at (x,y) to have come from some random start (sx, sy).
    # So:
    # Target Config: Particles at grid `indices` with colors `target_img[indices]`
    # Source Config: Those same particles started at `start_pos` with colors `source_img[start_pos]`
    # 
    # To minimize color shift (and make it look like the same pixel moved),
    # we should try to match source particle to target particle by color.
    # But that's O(N^2) or O(N log N). Too slow for python without optimization.
    
    # FAST APPROXIMATION:
    # Just randomly map start indices to target indices.
    # The particle will change color from SourcePixel to TargetPixel as it moves.
    # Movement: Start(x1,y1) -> End(x2,y2).
    # Color: SourceColor -> TargetColor.
    # Visual: "Pixel flies to new position and changes color".
    
    target_indices = np.random.permutation(len(start_pos))
    target_pos = start_pos[target_indices]
    
    # Wait, if we shuffle target_pos, then the particle starting at (0,0)
    # might fly to (100, 100). That's good movement!
    
    # Color handling:
    # The particle at `start_pos[i]` has `source_color[i]`
    # It moves to `target_pos[i]`.
    # At the end, it should have the color of the target image at `target_pos[i]`.
    
    # So for each particle `i`:
    # Start: pos=start_pos[i], color=source_img[start_pos[i]]
    # End:   pos=target_pos[i], color=target_img[target_pos[i]]
    
    target_colors = target_img[target_pos[:, 1], target_pos[:, 0]]
    
    return start_pos, target_pos, colors, target_colors


def ease_in_out_cubic(t):
    """Cubic easing function."""
    return 4 * t * t * t if t < 0.5 else 1 - pow(-2 * t + 2, 3) / 2


def generate_particle_frames(
    source_path: str | Path,
    target_path: str | Path,
    num_frames: int = 60,
    width: int = 800,  # Default render width
    keep_colors: bool = False
):
    """
    Generator yielding particle states for animation.
    Yields: (positions, colors) for each frame
    """
    # Load target first to get aspect ratio
    target_img_raw = cv2.imread(str(target_path))
    if target_img_raw is None:
        raise ValueError(f"Could not load target {target_path}")
    
    h_raw, w_raw = target_img_raw.shape[:2]
    aspect = h_raw / w_raw
    
    # Calculate render dimensions
    render_w = width
    render_h = int(width * aspect)
    target_size = (render_w, render_h)
    
    # Resize match
    target_img = resize_crop_center(target_img_raw, target_size)
    
    # Load source
    source_img_raw = cv2.imread(str(source_path))
    if source_img_raw is None:
        raise ValueError(f"Could not load source {source_path}")
        
    source_img = resize_crop_center(source_img_raw, target_size)
    
    # Create system
    # INCREASED PARTICLE COUNT for better detail
    # Calculate count based on density (e.g. 1 particle per 4-9 pixels)
    total_pixels = render_w * render_h
    # Aim for overlapping coverage.
    # If particle_size is dynamic, we need to know it.
    
    # Let's target 50,000 particles
    num_particles = 50000 
    
    # Calculate optimal particle size to cover area
    # Area = W * H
    # Total Particle Area = N * size^2
    # We want Total Particle Area >= 1.5 * Area (for overlap)
    # size^2 = (1.5 * Area) / N
    # size = sqrt(1.5 * Area / N)
    
    area = render_w * render_h
    optimal_size = int(np.sqrt(2.0 * area / num_particles))
    optimal_size = max(2, optimal_size)  # Minimum size 2
    
    start_pos, target_pos, start_colors, end_colors = create_particle_system(
        source_img, target_img, num_particles=num_particles
    )
    
    # Pre-calculate deltas
    delta_pos = target_pos - start_pos
    delta_col = end_colors.astype(np.float32) - start_colors.astype(np.float32)
    
    for i in range(num_frames):
        # Progress 0.0 -> 1.0
        t = i / (num_frames - 1)
        
        # Apply easing
        eased_t = ease_in_out_cubic(t)
        
        # Interpolate position
        current_pos = start_pos + (delta_pos * eased_t)
        
        # Interpolate color
        if keep_colors:
            current_col = start_colors
        else:
            current_col = start_colors.astype(np.float32) + (delta_col * t)
        
        # Add slight explosive noise in the middle
        # expansion = np.sin(t * np.pi) * 50  # 50px random expansion peak
        # noise = np.random.uniform(-1, 1, current_pos.shape) * expansion
        # current_pos += noise
        
        yield current_pos.astype(np.int32), current_col.astype(np.uint8), target_size, optimal_size
