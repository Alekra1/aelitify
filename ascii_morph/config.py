"""Configuration settings for ASCII morph."""

# ASCII characters from dark to light (for white background)
# For dark terminal backgrounds, we use this order
ASCII_CHARS_DARK_BG = "@%#*+=-:. "

# For light terminal backgrounds
ASCII_CHARS_LIGHT_BG = " .:-=+*#%@"

# Default character set (assuming dark terminal background)
ASCII_CHARS = ASCII_CHARS_DARK_BG

# Animation settings
DEFAULT_FPS = 15
DEFAULT_FRAMES = 30
DEFAULT_WIDTH = 100  # characters

# Terminal settings
MIN_WIDTH = 20
MAX_WIDTH = 200
