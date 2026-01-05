"""Image processing module for loading and preprocessing images."""

from pathlib import Path
from PIL import Image

from .config import DEFAULT_WIDTH


def load_image(image_path: str | Path) -> Image.Image:
    """Load an image from the given path."""
    return Image.open(image_path)


def resize_for_terminal(
    image: Image.Image, 
    width: int = DEFAULT_WIDTH,
    aspect_ratio_correction: float = 0.55
) -> Image.Image:
    """
    Resize image to fit terminal dimensions.
    
    Terminal characters are taller than wide, so we apply an aspect ratio
    correction to make the output look proportional.
    
    Args:
        image: PIL Image to resize
        width: Target width in characters
        aspect_ratio_correction: Factor to correct for character aspect ratio
                                 (typically 0.5-0.6 for most fonts)
    """
    original_width, original_height = image.size
    aspect = original_height / original_width
    height = int(width * aspect * aspect_ratio_correction)
    return image.resize((width, height), Image.Resampling.LANCZOS)


def to_grayscale(image: Image.Image) -> Image.Image:
    """Convert image to grayscale."""
    return image.convert("L")


def get_brightness_matrix(image: Image.Image) -> list[list[int]]:
    """
    Get a 2D matrix of brightness values (0-255) from a grayscale image.
    
    Returns:
        List of rows, each containing brightness values for each column
    """
    width, height = image.size
    pixels = list(image.getdata())
    
    matrix = []
    for y in range(height):
        row = []
        for x in range(width):
            row.append(pixels[y * width + x])
        matrix.append(row)
    
    return matrix


def process_image(
    image_path: str | Path, 
    width: int = DEFAULT_WIDTH
) -> list[list[int]]:
    """
    Full pipeline: load image, resize, convert to grayscale, return brightness matrix.
    
    Args:
        image_path: Path to the image file
        width: Target width in characters
        
    Returns:
        2D matrix of brightness values (0-255)
    """
    image = load_image(image_path)
    image = resize_for_terminal(image, width)
    image = to_grayscale(image)
    return get_brightness_matrix(image)
