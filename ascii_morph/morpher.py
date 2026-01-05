"""Morpher module - generates animation frames for character morphing."""

from .config import ASCII_CHARS, DEFAULT_FRAMES
from .ascii_converter import matrix_to_indices, indices_to_ascii


def interpolate_value(start: int, end: int, progress: float) -> int:
    """
    Linearly interpolate between two integer values.
    
    Args:
        start: Starting value
        end: Ending value
        progress: Progress from 0.0 to 1.0
        
    Returns:
        Interpolated integer value
    """
    return int(start + (end - start) * progress)


def interpolate_matrices(
    source: list[list[int]], 
    target: list[list[int]], 
    progress: float
) -> list[list[int]]:
    """
    Interpolate between two index matrices.
    
    Args:
        source: Source index matrix
        target: Target index matrix
        progress: Progress from 0.0 (source) to 1.0 (target)
        
    Returns:
        Interpolated index matrix
    """
    height = len(source)
    width = len(source[0]) if height > 0 else 0
    
    result = []
    for y in range(height):
        row = []
        for x in range(width):
            src_val = source[y][x]
            tgt_val = target[y][x]
            interpolated = interpolate_value(src_val, tgt_val, progress)
            row.append(interpolated)
        result.append(row)
    
    return result


def generate_morph_frames(
    source_brightness: list[list[int]],
    target_brightness: list[list[int]],
    num_frames: int = DEFAULT_FRAMES,
    chars: str = ASCII_CHARS
) -> list[list[list[str]]]:
    """
    Generate all frames for morphing animation.
    
    Args:
        source_brightness: Source image brightness matrix (0-255)
        target_brightness: Target image brightness matrix (0-255)
        num_frames: Total number of animation frames
        chars: ASCII character set to use
        
    Returns:
        List of ASCII character matrices (one per frame)
    """
    num_chars = len(chars)
    
    # Convert brightness matrices to character indices
    source_indices = matrix_to_indices(source_brightness, num_chars)
    target_indices = matrix_to_indices(target_brightness, num_chars)
    
    frames = []
    for i in range(num_frames):
        progress = i / (num_frames - 1) if num_frames > 1 else 1.0
        interpolated = interpolate_matrices(source_indices, target_indices, progress)
        ascii_frame = indices_to_ascii(interpolated, chars)
        frames.append(ascii_frame)
    
    return frames


def generate_morph_frames_lazy(
    source_brightness: list[list[int]],
    target_brightness: list[list[int]],
    num_frames: int = DEFAULT_FRAMES,
    chars: str = ASCII_CHARS
):
    """
    Generator version - yields frames one at a time to save memory.
    
    Yields:
        ASCII character matrices one at a time
    """
    num_chars = len(chars)
    
    # Convert brightness matrices to character indices
    source_indices = matrix_to_indices(source_brightness, num_chars)
    target_indices = matrix_to_indices(target_brightness, num_chars)
    
    for i in range(num_frames):
        progress = i / (num_frames - 1) if num_frames > 1 else 1.0
        interpolated = interpolate_matrices(source_indices, target_indices, progress)
        ascii_frame = indices_to_ascii(interpolated, chars)
        yield ascii_frame
