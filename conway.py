"""GUI Conway's Game of Life (Tkinter pop-out window with grid lines).

Run with defaults:
    python conway.py

Examples:
    python conway.py --width 60 --height 25 --density 0.2 --interval 0.08 --cell-size 12
    python conway.py --preset glider --interval 0.15 --cell-size 18
    python conway.py --steps 200 --no-wrap
"""

from __future__ import annotations

import argparse
import random
import tkinter as tk
from typing import Dict, Iterable, List, Optional, Set, Tuple


Cell = Tuple[int, int]


def neighbors(cell: Cell, width: int, height: int, wrap: bool) -> Iterable[Cell]:
    """Yield neighbor coordinates of a cell, applying boundaries or wrapping."""
    x, y = cell
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx == 0 and dy == 0:
                continue
            nx, ny = x + dx, y + dy
            if wrap:
                yield (nx % width, ny % height)
            else:
                if 0 <= nx < width and 0 <= ny < height:
                    yield (nx, ny)


def step(live_cells: Set[Cell], width: int, height: int, wrap: bool) -> Set[Cell]:
    """Compute next generation using sparse neighbor counting."""
    neighbor_counts: Dict[Cell, int] = {}
    for cell in live_cells:
        for n in neighbors(cell, width, height, wrap):
            neighbor_counts[n] = neighbor_counts.get(n, 0) + 1

    next_live: Set[Cell] = set()
    for cell, count in neighbor_counts.items():
        if count == 3 or (count == 2 and cell in live_cells):
            next_live.add(cell)
    return next_live


def center_of_board(width: int, height: int) -> Cell:
    return (width // 2, height // 2)


def translate(pattern: Iterable[Cell], dx: int, dy: int) -> Set[Cell]:
    return {(x + dx, y + dy) for (x, y) in pattern}


def pattern_glider() -> Set[Cell]:
    # Classic glider oriented to move down-right
    return {(1, 0), (2, 1), (0, 2), (1, 2), (2, 2)}


def pattern_blinker() -> Set[Cell]:
    return {(0, 0), (1, 0), (2, 0)}


def seed_random(width: int, height: int, density: float) -> Set[Cell]:
    live: Set[Cell] = set()
    total = width * height
    num_live = int(total * max(0.0, min(1.0, density)))
    # Sample positions uniformly; use random choices without duplicates
    indices = random.sample(range(total), num_live) if num_live < total else list(range(total))
    for idx in indices:
        x = idx % width
        y = idx // width
        live.add((x, y))
    return live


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
    parser.add_argument("--width", type=int, default=300, help="Board width in cells")
    parser.add_argument("--height", type=int, default=200, help="Board height in cells")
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


class GameOfLifeApp:
    def __init__(
        self,
        width_cells: int,
        height_cells: int,
        cell_size: int,
        interval_s: float,
        wrap: bool,
        initial_live: Set[Cell],
        max_steps: Optional[int],
    ) -> None:
        self.width_cells = width_cells
        self.height_cells = height_cells
        self.cell_size = max(2, cell_size)
        self.interval_ms = max(1, int(interval_s * 1000))
        self.wrap = wrap
        self.max_steps = max_steps

        self.live: Set[Cell] = set(initial_live)
        self.generation: int = 0

        self.root = tk.Tk()
        self.root.title("Conway's Game of Life")

        canvas_width = self.width_cells * self.cell_size
        canvas_height = self.height_cells * self.cell_size
        self.canvas = tk.Canvas(self.root, width=canvas_width, height=canvas_height, bg="black")
        self.canvas.pack()

        # Draw static grid lines once
        self._draw_grid_lines()

        # Initial render
        self._render_state()

        # Start ticking
        self._schedule_next_tick()

        # Allow closing to stop simulation
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _on_close(self) -> None:
        self.root.destroy()

    def _draw_grid_lines(self) -> None:
        w_px = self.width_cells * self.cell_size
        h_px = self.height_cells * self.cell_size
        color = "#444444"
        for x in range(self.width_cells + 1):
            x_px = x * self.cell_size
            self.canvas.create_line(x_px, 0, x_px, h_px, fill=color, width=2)
        for y in range(self.height_cells + 1):
            y_px = y * self.cell_size
            self.canvas.create_line(0, y_px, w_px, y_px, fill=color, width=2)

    def _render_state(self) -> None:
        # Clear previously drawn cells (but keep grid lines) using tag
        self.canvas.delete("cell")
        for (x, y) in self.live:
            x0 = x * self.cell_size + 1
            y0 = y * self.cell_size + 1
            x1 = (x + 1) * self.cell_size - 1
            y1 = (y + 1) * self.cell_size - 1
            self.canvas.create_rectangle(x0, y0, x1, y1, fill="#f5f5f5", outline="", tags=("cell",))

        # Title update with generation
        self.root.title(f"Conway's Game of Life — gen {self.generation} — alive {len(self.live)}")

    def _schedule_next_tick(self) -> None:
        self.root.after(self.interval_ms, self._tick)

    def _tick(self) -> None:
        next_live = step(self.live, self.width_cells, self.height_cells, self.wrap)
        self.generation += 1

        # Stop if static or reached max steps
        if next_live == self.live or (self.max_steps is not None and self.generation >= self.max_steps):
            self.live = next_live
            self._render_state()
            return

        self.live = next_live
        self._render_state()
        self._schedule_next_tick()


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

    app = GameOfLifeApp(
        width_cells=width,
        height_cells=height,
        cell_size=cell_size,
        interval_s=interval,
        wrap=wrap,
        initial_live=live,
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



