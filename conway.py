from __future__ import annotations

import argparse
from typing import Iterable, Optional, Set, Tuple

from common import (
    Cell,
    GridApp,
    center_of_board,
    make_step_function,
    moore_neighbors,
    seed_random,
    translate,
)


def pattern_glider() -> Set[Cell]:
    # Classic glider oriented to move down-right
    return {(1, 0), (2, 1), (0, 2), (1, 2), (2, 2)}


def pattern_blinker() -> Set[Cell]:
    return {(0, 0), (1, 0), (2, 0)}


def seed_preset(name: str, width: int, height: int) -> Set[Cell]:
    name = name.lower()
    cx, cy = center_of_board(width, height)
    if name == "glider":
        pat = pattern_glider()
        # Center-ish placement
        return translate(pat, cx - 1, cy - 1)
    if name == "blinker":
        pat = pattern_blinker()
        return translate(pat, cx - 1, cy)
    raise ValueError(f"Unknown preset: {name}")


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Conway's Game of Life (Tkinter GUI)")
    parser.add_argument("--width", type=int, default=200, help="Board width in cells")
    parser.add_argument("--height", type=int, default=100, help="Board height in cells")
    parser.add_argument(
        "--density",
        type=float,
        default=0.15,
        help="Random seed density in [0,1] (ignored if --preset is used)",
    )
    parser.add_argument("--steps", type=int, default=0, help="Number of generations (0 for infinite)")
    parser.add_argument("--interval", type=float, default=0.05, help="Seconds between frames")
    parser.add_argument("--preset", type=str, default="", help="Seed preset: glider | blinker")
    parser.add_argument("--cell-size", type=int, default=6, help="Pixel size per cell")
    wrap_group = parser.add_mutually_exclusive_group()
    wrap_group.add_argument("--wrap", dest="wrap", action="store_true", help="Enable toroidal wrapping")
    wrap_group.add_argument("--no-wrap", dest="wrap", action="store_false", help="Disable wrapping (edges are boundaries)")
    parser.set_defaults(wrap=True)
    return parser.parse_args(argv)


def run(width: int, height: int, density: float, steps: int, interval: float, preset: str, wrap: bool, cell_size: int) -> None:
    if width <= 0 or height <= 0:
        raise SystemExit("width and height must be positive")

    if preset:
        try:
            live = seed_preset(preset, width, height)
        except ValueError as err:
            raise SystemExit(str(err))
    else:
        live = seed_random(width, height, density)

    max_steps = steps if steps > 0 else None

    step_fn = make_step_function(
        width=width,
        height=height,
        wrap=wrap,
        neighbor_fn=moore_neighbors,
        birth_counts={3},
        survive_counts={2, 3},
    )

    app = GridApp(
        width_cells=width,
        height_cells=height,
        cell_size=cell_size,
        interval_s=interval,
        initial_live=live,
        step_fn=step_fn,
        title="Conway's Game of Life",
        max_steps=max_steps,
    )
    app.root.mainloop()


def main(argv: Optional[List[str]] = None) -> None:
    args = parse_args(argv)
    run(
        width=args.width,
        height=args.height,
        density=args.density,
        steps=args.steps,
        interval=args.interval,
        preset=args.preset,
        wrap=args.wrap,
        cell_size=args.cell_size,
    )


if __name__ == "__main__":
    main()



