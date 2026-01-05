"""Terminal renderer - handles ANSI escape codes for animation display."""

import sys
import time

from .config import DEFAULT_FPS
from .ascii_converter import ascii_to_string


# ANSI escape codes
CLEAR_SCREEN = "\033[2J"
CURSOR_HOME = "\033[H"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"


def clear_screen():
    """Clear the terminal screen."""
    sys.stdout.write(CLEAR_SCREEN)
    sys.stdout.write(CURSOR_HOME)
    sys.stdout.flush()


def hide_cursor():
    """Hide the terminal cursor."""
    sys.stdout.write(HIDE_CURSOR)
    sys.stdout.flush()


def show_cursor():
    """Show the terminal cursor."""
    sys.stdout.write(SHOW_CURSOR)
    sys.stdout.flush()


def render_frame(ascii_matrix: list[list[str]]):
    """
    Render a single ASCII frame to the terminal.
    
    Moves cursor to home position and overwrites existing content.
    """
    sys.stdout.write(CURSOR_HOME)
    sys.stdout.write(ascii_to_string(ascii_matrix))
    sys.stdout.flush()


def render_animation(
    frames: list[list[list[str]]] | None = None,
    frame_generator=None,
    fps: int = DEFAULT_FPS,
    show_progress: bool = True,
    total_frames: int = 0
):
    """
    Render an animation sequence to the terminal.
    
    Args:
        frames: Pre-generated list of ASCII matrices, OR
        frame_generator: Generator that yields ASCII matrices
        fps: Frames per second for playback
        show_progress: Whether to show frame counter
        total_frames: Total number of frames (for progress display with generator)
    """
    frame_delay = 1.0 / fps
    
    try:
        hide_cursor()
        clear_screen()
        
        if frames is not None:
            # Pre-generated frames
            total = len(frames)
            for i, frame in enumerate(frames):
                render_frame(frame)
                if show_progress:
                    progress = f"\n\nFrame {i + 1}/{total}"
                    sys.stdout.write(progress)
                    sys.stdout.flush()
                time.sleep(frame_delay)
        elif frame_generator is not None:
            # Generator-based frames
            for i, frame in enumerate(frame_generator):
                render_frame(frame)
                if show_progress and total_frames > 0:
                    progress = f"\n\nFrame {i + 1}/{total_frames}"
                    sys.stdout.write(progress)
                    sys.stdout.flush()
                time.sleep(frame_delay)
        
        # Show completion message
        sys.stdout.write("\n\n✓ Transformation complete! Press Enter to exit...")
        sys.stdout.flush()
        
    except KeyboardInterrupt:
        pass
    finally:
        show_cursor()


def render_static(ascii_matrix: list[list[str]]):
    """
    Render a single ASCII image (no animation).
    """
    try:
        hide_cursor()
        clear_screen()
        render_frame(ascii_matrix)
        sys.stdout.write("\n\nPress Enter to exit...")
        sys.stdout.flush()
        input()
    except KeyboardInterrupt:
        pass
    finally:
        show_cursor()
