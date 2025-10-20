from __future__ import annotations

import random
import tkinter as tk
from typing import Callable, Iterable, Optional, Set, Tuple


Cell = Tuple[int, int]


def center_of_board(width: int, height: int) -> Cell:
    return (width // 2, height // 2)


def translate(pattern: Iterable[Cell], dx: int, dy: int) -> Set[Cell]:
    return {(x + dx, y + dy) for (x, y) in pattern}


def seed_random(width: int, height: int, density: float) -> Set[Cell]:
    live: Set[Cell] = set()
    total = width * height
    num_live = int(total * max(0.0, min(1.0, density)))
    indices = random.sample(range(total), num_live) if num_live < total else list(range(total))
    for idx in indices:
        x = idx % width
        y = idx // width
        live.add((x, y))
    return live


def moore_neighbors(cell: Cell, width: int, height: int, wrap: bool) -> Iterable[Cell]:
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


def vonneumann_neighbors(cell: Cell, width: int, height: int, wrap: bool) -> Iterable[Cell]:
    x, y = cell
    deltas = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    for dx, dy in deltas:
        nx, ny = x + dx, y + dy
        if wrap:
            yield (nx % width, ny % height)
        else:
            if 0 <= nx < width and 0 <= ny < height:
                yield (nx, ny)


def make_step_function(
    width: int,
    height: int,
    wrap: bool,
    neighbor_fn: Callable[[Cell, int, int, bool], Iterable[Cell]],
    birth_counts: Set[int],
    survive_counts: Set[int],
) -> Callable[[Set[Cell]], Set[Cell]]:
    def step_fn(live_cells: Set[Cell]) -> Set[Cell]:
        neighbor_counts: dict[Cell, int] = {}
        for cell in live_cells:
            for n in neighbor_fn(cell, width, height, wrap):
                neighbor_counts[n] = neighbor_counts.get(n, 0) + 1
        next_live: Set[Cell] = set()
        for cell, count in neighbor_counts.items():
            if count in birth_counts or (count in survive_counts and cell in live_cells):
                next_live.add(cell)
        return next_live

    return step_fn


class GridApp:
    def __init__(
        self,
        width_cells: int,
        height_cells: int,
        cell_size: int,
        interval_s: float,
        initial_live: Set[Cell],
        step_fn: Callable[[Set[Cell]], Set[Cell]],
        title: str,
        max_steps: Optional[int] = None,
        grid_color: str = "#444444",
        bg_color: str = "black",
        cell_color: str = "#f5f5f5",
    ) -> None:
        self.width_cells = width_cells
        self.height_cells = height_cells
        self.cell_size = max(2, cell_size)
        self.interval_ms = max(1, int(interval_s * 1000))
        self.max_steps = max_steps

        self.step_fn = step_fn
        self.title_base = title

        self.grid_color = grid_color
        self.bg_color = bg_color
        self.cell_color = cell_color

        self.live: Set[Cell] = set(initial_live)
        self.generation: int = 0

        self.root = tk.Tk()
        self.root.title(self.title_base)

        canvas_width = self.width_cells * self.cell_size
        canvas_height = self.height_cells * self.cell_size
        self.canvas = tk.Canvas(self.root, width=canvas_width, height=canvas_height, bg=self.bg_color)
        self.canvas.pack()

        self._draw_grid_lines()
        self._render_state()
        self._schedule_next_tick()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _on_close(self) -> None:
        self.root.destroy()

    def _draw_grid_lines(self) -> None:
        w_px = self.width_cells * self.cell_size
        h_px = self.height_cells * self.cell_size
        for x in range(self.width_cells + 1):
            x_px = x * self.cell_size
            self.canvas.create_line(x_px, 0, x_px, h_px, fill=self.grid_color, width=2)
        for y in range(self.height_cells + 1):
            y_px = y * self.cell_size
            self.canvas.create_line(0, y_px, w_px, y_px, fill=self.grid_color, width=2)

    def _render_state(self) -> None:
        self.canvas.delete("cell")
        for (x, y) in self.live:
            x0 = x * self.cell_size + 1
            y0 = y * self.cell_size + 1
            x1 = (x + 1) * self.cell_size - 1
            y1 = (y + 1) * self.cell_size - 1
            self.canvas.create_rectangle(x0, y0, x1, y1, fill=self.cell_color, outline="", tags=("cell",))
        self.root.title(f"{self.title_base} — gen {self.generation} — alive {len(self.live)}")

    def _schedule_next_tick(self) -> None:
        self.root.after(self.interval_ms, self._tick)

    def _tick(self) -> None:
        next_live = self.step_fn(self.live)
        self.generation += 1

        if next_live == self.live or (self.max_steps is not None and self.generation >= self.max_steps):
            self.live = next_live
            self._render_state()
            return

        self.live = next_live
        self._render_state()
        self._schedule_next_tick()


class GridStateApp:
    def __init__(
        self,
        width_cells: int,
        height_cells: int,
        cell_size: int,
        interval_s: float,
        initial_grid: list[list[int]],
        step_grid_fn: Callable[[list[list[int]]], list[list[int]]],
        palette: dict[int, str],
        title: str,
        max_steps: Optional[int] = None,
        grid_color: str = "#444444",
        bg_color: str = "black",
    ) -> None:
        self.width_cells = width_cells
        self.height_cells = height_cells
        self.cell_size = max(2, cell_size)
        self.interval_ms = max(1, int(interval_s * 1000))
        self.max_steps = max_steps

        self.step_grid_fn = step_grid_fn
        self.title_base = title
        self.palette = palette

        self.grid: list[list[int]] = [row[:] for row in initial_grid]
        self.generation: int = 0

        self.root = tk.Tk()
        self.root.title(self.title_base)

        canvas_width = self.width_cells * self.cell_size
        canvas_height = self.height_cells * self.cell_size
        self.canvas = tk.Canvas(self.root, width=canvas_width, height=canvas_height, bg=bg_color)
        self.canvas.pack()

        # draw grid
        w_px = self.width_cells * self.cell_size
        h_px = self.height_cells * self.cell_size
        for x in range(self.width_cells + 1):
            x_px = x * self.cell_size
            self.canvas.create_line(x_px, 0, x_px, h_px, fill=grid_color, width=2)
        for y in range(self.height_cells + 1):
            y_px = y * self.cell_size
            self.canvas.create_line(0, y_px, w_px, y_px, fill=grid_color, width=2)

        self._render_grid()
        self._schedule_next_tick()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _on_close(self) -> None:
        self.root.destroy()

    def _render_grid(self) -> None:
        self.canvas.delete("cell")
        for y in range(self.height_cells):
            row = self.grid[y]
            for x in range(self.width_cells):
                s = row[x]
                # Don't draw ground (assumed 0) to keep perf higher; background is black
                if s == 0:
                    continue
                color = self.palette.get(s, "#f5f5f5")
                x0 = x * self.cell_size + 1
                y0 = y * self.cell_size + 1
                x1 = (x + 1) * self.cell_size - 1
                y1 = (y + 1) * self.cell_size - 1
                self.canvas.create_rectangle(x0, y0, x1, y1, fill=color, outline="", tags=("cell",))
        self.root.title(f"{self.title_base} — gen {self.generation}")

    def _schedule_next_tick(self) -> None:
        self.root.after(self.interval_ms, self._tick)

    def _tick(self) -> None:
        self.grid = self.step_grid_fn(self.grid)
        self.generation += 1
        if self.max_steps is not None and self.generation >= self.max_steps:
            self._render_grid()
            return
        self._render_grid()
        self._schedule_next_tick()

