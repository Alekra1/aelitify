"""CLI entry point for ASCII morph application."""

import argparse
from pathlib import Path

from .config import DEFAULT_FPS, DEFAULT_FRAMES, DEFAULT_WIDTH, MIN_WIDTH, MAX_WIDTH
from .image_processor import process_image
from .morpher import generate_morph_frames_lazy
from .terminal_renderer import render_animation
from .window_renderer import render_animation_gui


# Default target image (Aelita)
DEFAULT_TARGET = Path(__file__).parent.parent / "aelita.jpg"


def get_parser() -> argparse.ArgumentParser:
    """Create and return the argument parser."""
    parser = argparse.ArgumentParser(
        prog="ascii-morph",
        description="Transform any photo into ASCII or pixel art that morphs into Aelita's portrait",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m ascii_morph.cli morph photo.jpg
  python -m ascii_morph.cli morph photo.jpg --gui
  python -m ascii_morph.cli morph photo.jpg --style pixel
        """
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Morph command
    morph_parser = subparsers.add_parser(
        "morph", 
        help="Morph an input image into Aelita's portrait"
    )
    morph_parser.add_argument(
        "input_image",
        type=str,
        help="Path to the input image to transform"
    )
    morph_parser.add_argument(
        "--target",
        type=str,
        default=None,
        help=f"Path to target image (default: aelita.jpg)"
    )
    morph_parser.add_argument(
        "--gui",
        action="store_true",
        help="Display in a separate GUI window instead of terminal"
    )
    morph_parser.add_argument(
        "--style",
        choices=["ascii", "pixel"],
        default="ascii",
        help="Visual style: 'ascii' (default) or 'pixel' (direct image morphing)"
    )
    morph_parser.add_argument(
        "--fps",
        type=int,
        default=DEFAULT_FPS,
        help=f"Animation frames per second (default: {DEFAULT_FPS})"
    )
    morph_parser.add_argument(
        "--frames",
        type=int,
        default=DEFAULT_FRAMES,
        help=f"Total animation frames (default: {DEFAULT_FRAMES})"
    )
    morph_parser.add_argument(
        "--width",
        type=int,
        default=DEFAULT_WIDTH,
        help=f"Output width in characters (ascii mode only) (default: {DEFAULT_WIDTH})"
    )
    
    return parser


def validate_args(args) -> tuple[Path, Path]:
    """Validate command line arguments and return resolved paths."""
    input_path = Path(args.input_image)
    if not input_path.exists():
        raise FileNotFoundError(f"Input image not found: {input_path}")
    
    if args.target:
        target_path = Path(args.target)
    else:
        target_path = DEFAULT_TARGET
    
    if not target_path.exists():
        raise FileNotFoundError(f"Target image not found: {target_path}")
    
    if args.style == "ascii":
        if args.width < MIN_WIDTH or args.width > MAX_WIDTH:
            raise ValueError(f"Width must be between {MIN_WIDTH} and {MAX_WIDTH}")
    
    if args.fps < 1 or args.fps > 60:
        raise ValueError("FPS must be between 1 and 60")
    
    if args.frames < 2 or args.frames > 200:
        raise ValueError("Frames must be between 2 and 200")
    
    return input_path, target_path


def run_morph(args):
    """Execute the morph command."""
    input_path, target_path = validate_args(args)
    
    mode = "GUI window" if args.gui else "terminal"
    if args.style == "pixel":
        mode = "GUI window (Pixel Mode)"
    
    print(f"Loading images...")
    print(f"  Source: {input_path}")
    print(f"  Target: {target_path}")
    if args.style == "ascii":
        print(f"  Width: {args.width} chars")
    
    print(f"  Animation: {args.frames} frames at {args.fps} FPS")
    print(f"  Output: {mode}")
    
    if args.style == "pixel":
        # Pixel mode (always GUI)
        from .pixel_morpher import generate_particle_frames
        from .window_renderer import render_particle_animation
        
        print(f"\nOpening Pixel Morph window...")
        frame_gen = generate_particle_frames(
            input_path,
            target_path,
            num_frames=args.frames
        )
        render_particle_animation(
            frame_generator=frame_gen,
            fps=args.fps,
            total_frames=args.frames
        )
        return

    # ASCII Mode below
    
    # Process both images
    source_brightness = process_image(input_path, args.width)
    target_brightness = process_image(target_path, args.width)
    
    if args.gui:
        # GUI mode
        print(f"\nOpening GUI window...")
        frame_gen = generate_morph_frames_lazy(
            source_brightness,
            target_brightness,
            num_frames=args.frames
        )
        render_animation_gui(
            frame_generator=frame_gen,
            fps=args.fps,
            total_frames=args.frames
        )
    else:
        # Terminal mode
        print(f"\nStarting animation in 2 seconds...")
        import time
        time.sleep(2)
        
        frame_gen = generate_morph_frames_lazy(
            source_brightness,
            target_brightness,
            num_frames=args.frames
        )
        render_animation(
            frame_generator=frame_gen,
            fps=args.fps,
            total_frames=args.frames
        )


def main():
    """Main entry point."""
    parser = get_parser()
    args = parser.parse_args()
    
    if args.command is None:
        parser.print_help()
        return 1
    
    try:
        if args.command == "morph":
            run_morph(args)
            return 0
    except FileNotFoundError as e:
        print(f"Error: {e}")
        return 1
    except ValueError as e:
        print(f"Error: {e}")
        return 1
    except Exception as e:
        print(f"Unexpected error: {e}")
        return 1


if __name__ == "__main__":
    exit(main())
