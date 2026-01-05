"""ASCII conversion module - maps brightness values to ASCII characters."""

from .config import ASCII_CHARS


def brightness_to_char(brightness: int, chars: str = ASCII_CHARS) -> str:
    """
    Map a brightness value (0-255) to an ASCII character.
    
    Args:
        brightness: Value from 0 (black) to 255 (white)
        chars: String of ASCII characters ordered from dark to light
        
    Returns:
        Single ASCII character
    """
    # Map 0-255 to index in chars string
    index = int((brightness / 255) * (len(chars) - 1))
    return chars[index]


def brightness_to_index(brightness: int, num_chars: int = len(ASCII_CHARS)) -> int:
    """
    Map a brightness value (0-255) to a character index.
    
    Args:
        brightness: Value from 0 (black) to 255 (white)
        num_chars: Number of available characters
        
    Returns:
        Index into character set
    """
    return int((brightness / 255) * (num_chars - 1))


def matrix_to_ascii(
    brightness_matrix: list[list[int]], 
    chars: str = ASCII_CHARS
) -> list[list[str]]:
    """
    Convert a 2D brightness matrix to a 2D ASCII character matrix.
    
    Args:
        brightness_matrix: 2D list of brightness values (0-255)
        chars: String of ASCII characters ordered from dark to light
        
    Returns:
        2D list of ASCII characters
    """
    return [
        [brightness_to_char(brightness, chars) for brightness in row]
        for row in brightness_matrix
    ]


def matrix_to_indices(
    brightness_matrix: list[list[int]], 
    num_chars: int = len(ASCII_CHARS)
) -> list[list[int]]:
    """
    Convert a 2D brightness matrix to a 2D index matrix.
    
    This is useful for morphing, where we interpolate between indices.
    
    Args:
        brightness_matrix: 2D list of brightness values (0-255)
        num_chars: Number of available characters
        
    Returns:
        2D list of character indices
    """
    return [
        [brightness_to_index(brightness, num_chars) for brightness in row]
        for row in brightness_matrix
    ]


def indices_to_ascii(
    index_matrix: list[list[int]], 
    chars: str = ASCII_CHARS
) -> list[list[str]]:
    """
    Convert a 2D index matrix to a 2D ASCII character matrix.
    
    Args:
        index_matrix: 2D list of character indices
        chars: String of ASCII characters
        
    Returns:
        2D list of ASCII characters
    """
    return [
        [chars[min(idx, len(chars) - 1)] for idx in row]
        for row in index_matrix
    ]


def ascii_to_string(ascii_matrix: list[list[str]]) -> str:
    """
    Convert a 2D ASCII matrix to a printable string.
    
    Args:
        ascii_matrix: 2D list of ASCII characters
        
    Returns:
        Multi-line string representation
    """
    return "\n".join("".join(row) for row in ascii_matrix)
