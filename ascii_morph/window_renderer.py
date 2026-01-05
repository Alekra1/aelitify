"""GUI Window renderer using pygame for ASCII animation display."""

import pygame
import sys
import numpy as np
import cv2
import numpy as np
import cv2

from .config import ASCII_CHARS, DEFAULT_FPS


# Colors
BG_COLOR = (15, 15, 25)  # Dark blue-ish background
TEXT_COLOR = (0, 255, 100)  # Matrix green
ACCENT_COLOR = (100, 200, 255)  # Cyan accent


def init_pygame():
    """Initialize pygame."""
    pygame.init()
    pygame.display.set_caption("ASCII Morph - Photo Transformation")


def create_window(width: int, height: int) -> pygame.Surface:
    """Create a pygame window."""
    screen = pygame.display.set_mode((width, height), pygame.RESIZABLE)
    return screen


def get_font(size: int = 14) -> pygame.font.Font:
    """Get a monospace font for ASCII rendering."""
    # Try to use a good monospace font
    font_names = ["Consolas", "Monaco", "Courier New", "DejaVu Sans Mono", "monospace"]
    
    for name in font_names:
        try:
            font = pygame.font.SysFont(name, size)
            return font
        except:
            continue
    
    # Fallback to default font
    return pygame.font.Font(None, size)


def calculate_window_size(
    ascii_width: int, 
    ascii_height: int, 
    char_width: int = 10, 
    char_height: int = 16
) -> tuple[int, int]:
    """Calculate window size based on ASCII dimensions."""
    padding = 40  # Padding around the ASCII art
    return (
        ascii_width * char_width + padding * 2,
        ascii_height * char_height + padding * 2 + 40  # Extra for status bar
    )


def render_frame_to_surface(
    screen: pygame.Surface,
    ascii_matrix: list[list[str]],
    font: pygame.font.Font,
    frame_num: int = 0,
    total_frames: int = 0,
    char_width: int = 10,
    char_height: int = 16
):
    """Render a single ASCII frame to the pygame surface."""
    screen.fill(BG_COLOR)
    
    padding = 40
    
    # Render each character
    for y, row in enumerate(ascii_matrix):
        line = "".join(row)
        text_surface = font.render(line, True, TEXT_COLOR)
        screen.blit(text_surface, (padding, padding + y * char_height))
    
    # Render progress bar at bottom
    if total_frames > 0:
        progress = frame_num / total_frames
        bar_y = screen.get_height() - 30
        bar_width = screen.get_width() - padding * 2
        
        # Background bar
        pygame.draw.rect(screen, (40, 40, 50), (padding, bar_y, bar_width, 10))
        # Progress bar
        pygame.draw.rect(screen, ACCENT_COLOR, (padding, bar_y, int(bar_width * progress), 10))
        
        # Frame counter
        status = f"Frame {frame_num}/{total_frames}"
        status_surface = font.render(status, True, (150, 150, 150))
        screen.blit(status_surface, (padding, bar_y - 20))
    
    pygame.display.flip()


def render_animation_gui(
    frames: list[list[list[str]]] | None = None,
    frame_generator=None,
    fps: int = DEFAULT_FPS,
    total_frames: int = 0
):
    """
    Render ASCII animation in a pygame window.
    
    Args:
        frames: Pre-generated list of ASCII matrices, OR
        frame_generator: Generator that yields ASCII matrices
        fps: Frames per second for playback
        total_frames: Total number of frames (for progress display)
    """
    init_pygame()
    
    # Get first frame to determine dimensions
    if frames is not None:
        first_frame = frames[0]
        total = len(frames)
        frame_iter = iter(frames)
    elif frame_generator is not None:
        # We need to peek at first frame
        first_frame = next(frame_generator)
        total = total_frames
        
        # Create iterator that includes first frame
        def frame_iter_gen():
            yield first_frame
            yield from frame_generator
        frame_iter = frame_iter_gen()
    else:
        raise ValueError("Either frames or frame_generator must be provided")
    
    # Calculate sizes
    ascii_height = len(first_frame)
    ascii_width = len(first_frame[0]) if ascii_height > 0 else 0
    
    font_size = 14
    char_width = font_size * 0.6  # Approximate character width
    char_height = font_size + 2
    
    window_width, window_height = calculate_window_size(
        ascii_width, ascii_height, 
        int(char_width), int(char_height)
    )
    
    screen = create_window(window_width, window_height)
    font = get_font(font_size)
    
    # Get actual character dimensions from font
    char_width = font.size("M")[0]
    char_height = font.get_height()
    
    clock = pygame.time.Clock()
    running = True
    frame_num = 0
    animation_done = False
    
    for frame in frame_iter:
        # Handle events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                break
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                    break
        
        if not running:
            break
        
        frame_num += 1
        render_frame_to_surface(
            screen, frame, font, 
            frame_num, total,
            char_width, char_height
        )
        
        clock.tick(fps)
    
    animation_done = True
    
    # Keep window open until user closes it
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
                    running = False
        
        # Show completion message
        if animation_done:
            completion_font = get_font(18)
            msg = "✓ Transformation complete! Press ESC or close window to exit"
            msg_surface = completion_font.render(msg, True, ACCENT_COLOR)
            msg_x = (screen.get_width() - msg_surface.get_width()) // 2
            msg_y = screen.get_height() - 60
            
            # Draw a background for the message
            pygame.draw.rect(screen, BG_COLOR, (0, msg_y - 5, screen.get_width(), 30))
            screen.blit(msg_surface, (msg_x, msg_y))
            pygame.display.flip()
        
        clock.tick(10)  # Low FPS when idle
    
    pygame.quit()


def render_static_gui(ascii_matrix: list[list[str]]):
    """Render a single ASCII image in a window (no animation)."""
    init_pygame()
    
    ascii_height = len(ascii_matrix)
    ascii_width = len(ascii_matrix[0]) if ascii_height > 0 else 0
    
    font_size = 14
    char_width = font_size * 0.6
    char_height = font_size + 2
    
    window_width, window_height = calculate_window_size(
        ascii_width, ascii_height,
        int(char_width), int(char_height)
    )
    
    screen = create_window(window_width, window_height)
    font = get_font(font_size)
    
    char_width = font.size("M")[0]
    char_height = font.get_height()
    
    clock = pygame.time.Clock()
    running = True
    
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
                    running = False
        
        render_frame_to_surface(screen, ascii_matrix, font, 0, 0, char_width, char_height)
        clock.tick(30)
    
    pygame.quit()


def render_pixel_frame(
    screen: pygame.Surface,
    image: np.ndarray,
    frame_num: int = 0,
    total_frames: int = 0,
    font: pygame.font.Font | None = None
):
    """Render a single pixel frame (numpy array) to pygame surface."""
    # Convert BGR (OpenCV) to RGB (Pygame)
    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    
    # Create pygame surface from numpy array
    # Pygame expects (width, height, 3) but numpy is (height, width, 3)
    # make_surface expects (width, height, 3) so we need to transpose axes 0 and 1
    rgb_image = np.transpose(rgb_image, (1, 0, 2))
    surf = pygame.surfarray.make_surface(rgb_image)
    
    # Center surface on screen
    x = (screen.get_width() - surf.get_width()) // 2
    y = (screen.get_height() - surf.get_height()) // 2
    
    screen.fill(BG_COLOR)
    screen.blit(surf, (x, y))
    
    # Render progress bar
    if total_frames > 0:
        padding = 40
        progress = frame_num / total_frames
        bar_y = screen.get_height() - 30
        bar_width = screen.get_width() - padding * 2
        
        # Background bar
        pygame.draw.rect(screen, (40, 40, 50), (padding, bar_y, bar_width, 10))
        # Progress bar
        pygame.draw.rect(screen, ACCENT_COLOR, (padding, bar_y, int(bar_width * progress), 10))
    
    pygame.display.flip()


def render_pixel_animation(
    frame_generator,
    fps: int = 60,
    total_frames: int = 0
):
    """Render pixel-based animation (numpy arrays)."""
    init_pygame()
    
    # Peek at first frame
    try:
        first_frame = next(frame_generator)
    except StopIteration:
        return
    
    # Reconstruct generator
    def frame_iter_gen():
        yield first_frame
        yield from frame_generator
    
    h, w = first_frame.shape[:2]
    
    # Create window with some padding
    padding = 80
    screen = create_window(w + padding, h + padding)
    font = get_font(14)
    clock = pygame.time.Clock()
    
    running = True
    frame_num = 0
    animation_done = False
    
    for frame in frame_iter_gen():
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                break
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                    break
        
        if not running:
            break
        
        frame_num += 1
        render_pixel_frame(screen, frame, frame_num, total_frames, font)
        clock.tick(fps)
    
    animation_done = True
    
    # Wait for exit
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
                    running = False
        
        if animation_done:
            msg = "Transformation complete!"
            msg_surf = font.render(msg, True, ACCENT_COLOR)
            screen.blit(msg_surf, (20, 20))
            pygame.display.flip()
            
        clock.tick(10)
    
    pygame.quit()


def render_particle_frame(
    screen: pygame.Surface,
    positions: np.ndarray,
    colors: np.ndarray,
    target_size: tuple[int, int],
    frame_num: int = 0,
    total_frames: int = 0,
    font: pygame.font.Font | None = None,
    particle_size: int = 2
):
    """
    Render a single frame of particles.
    
    Args:
        screen: Pygame surface
        positions: (N, 2) array of (x, y) coordinates
        colors: (N, 3) array of BGR colors
        target_size: (width, height) of destination area
        particle_size: Size of each particle square
    """
    screen.fill(BG_COLOR)
    
    # Calculate offset to center the particles
    w, h = target_size
    off_x = (screen.get_width() - w) // 2
    off_y = (screen.get_height() - h) // 2
    
    # Render particles
    # Convert BGR colors to RGB for pygame
    colors_rgb = colors[:, [2, 1, 0]]
    
    for i in range(len(positions)):
        x, y = positions[i]
        c = colors_rgb[i]
        
        # Add offset
        dx = x + off_x
        dy = y + off_y
        
        # Check bounds
        if 0 <= dx < screen.get_width() and 0 <= dy < screen.get_height():
            pygame.draw.rect(screen, c, (dx, dy, particle_size, particle_size))
            
    # Render progress bar
    if total_frames > 0:
        padding = 40
        progress = frame_num / total_frames
        bar_y = screen.get_height() - 30
        bar_width = screen.get_width() - padding * 2
        
        # Background bar
        pygame.draw.rect(screen, (40, 40, 50), (padding, bar_y, bar_width, 10))
        # Progress bar
        pygame.draw.rect(screen, ACCENT_COLOR, (padding, bar_y, int(bar_width * progress), 10))
    
    pygame.display.flip()


def render_particle_animation(
    frame_generator,
    fps: int = 60,
    total_frames: int = 0
):
    """Render particle-based animation."""
    init_pygame()
    
    # Peek at first frame
    try:
        first_pos, first_col, target_size, p_size = next(frame_generator)
    except StopIteration:
        return
    
    # Reconstruct generator
    def frame_iter_gen():
        yield first_pos, first_col, target_size, p_size
        yield from frame_generator
    
    w, h = target_size
    
    # Create window with padding
    padding = 80
    screen = create_window(w + padding, h + padding)
    font = get_font(14)
    clock = pygame.time.Clock()
    
    running = True
    frame_num = 0
    animation_done = False
    
    for positions, colors, size, p_size in frame_iter_gen():
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                break
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                    break
        
        if not running:
            break
        
        frame_num += 1
        render_particle_frame(
            screen, positions, colors, size, 
            frame_num, total_frames, font, p_size
        )
        clock.tick(fps)
    
    animation_done = True
    
    # Wait for exit
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
                    running = False
        
        if animation_done:
            msg = "Transformation complete!"
            msg_surf = font.render(msg, True, ACCENT_COLOR)
            screen.blit(msg_surf, (20, 20))
            pygame.display.flip()
            
        clock.tick(10)
    
    pygame.quit()
