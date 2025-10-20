from __future__ import annotations

import argparse
import random
from typing import Dict, List, Optional

from common import GridStateApp


# State IDs for 29-state von Neumann CA (subsetted for implementation clarity)
# We map symbolic names to integers for rendering via a palette.
U = 0  # ground

# Sensitized states
S = 1
S0 = 2
S00 = 3
S000 = 4
S01 = 5
S1 = 6
S10 = 7
S11 = 8

# Confluent states
C00 = 9
C01 = 10
C10 = 11
C11 = 12

# Ordinary transmission (4 dirs x 2: excited/quiescent)
N_Q, N_E = 13, 14
S_Q, S_E = 15, 16
W_Q, W_E = 17, 18
E_Q, E_E = 19, 20

# Special transmission (4 dirs x 2)
SN_Q, SN_E = 21, 22
SS_Q, SS_E = 23, 24
SW_Q, SW_E = 25, 26
SE_Q, SE_E = 27, 28


PALETTE: Dict[int, str] = {
    U: "#303030",
    S: "#ff0000",
    S0: "#ff7d00",
    S00: "#ffaf32",
    S000: "#fbff00",
    S01: "#ffc84b",
    S1: "#ff9619",
    S10: "#ffff64",
    S11: "#fff87d",
    C00: "#00ff80",
    C01: "#21d7d7",
    C10: "#ffff80",
    C11: "#ff8040",
    N_Q: "#6a6aff",
    N_E: "#24c824",
    S_Q: "#8b8bff",
    S_E: "#6aff6a",
    W_Q: "#7a7aff",
    W_E: "#49ff49",
    E_Q: "#5959ff",
    E_E: "#1bb01b",
    SN_Q: "#ff3838",
    SN_E: "#bf49ff",
    SS_Q: "#ff5959",
    SS_E: "#cb6aff",
    SW_Q: "#ff4949",
    SW_E: "#c559ff",
    SE_Q: "#eb2424",
    SE_E: "#b938ff",
}


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Von Neumann 29-state CA (Tkinter GUI)")
    parser.add_argument("--width", type=int, default=200, help="Board width in cells")
    parser.add_argument("--height", type=int, default=100, help="Board height in cells")
    parser.add_argument("--steps", type=int, default=0, help="Generations (0 for infinite)")
    parser.add_argument("--interval", type=float, default=0.05, help="Seconds between frames")
    parser.add_argument("--cell-size", type=int, default=6, help="Pixel size per cell")
    parser.add_argument(
        "--start",
        type=str,
        default="cross",
        choices=[
            "cross",
            "sensitized",
            "transmission",
            "confluent",
            "mixed",
            "demo",
            "or_gate",
            "and_gate",
            "not_gate",
            "dff",
            "logic_suite",
        ],
        help="Starting state pattern",
    )
    parser.add_argument(
        "--seed-density",
        type=float,
        default=0.02,
        help="Density for random starts (0..1) when using non-cross starts",
    )
    return parser.parse_args(argv)


def get_inputs(grid: List[List[int]], x: int, y: int) -> List[int]:
    h = len(grid)
    w = len(grid[0]) if h else 0
    # Von Neumann neighbors: N,S,W,E
    inputs: List[int] = []
    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        nx, ny = x + dx, y + dy
        if 0 <= nx < w and 0 <= ny < h:
            inputs.append(grid[ny][nx])
    return inputs


def is_excited(state: int) -> bool:
    return state in {N_E, S_E, W_E, E_E, SN_E, SS_E, SW_E, SE_E, C10, C11}


def is_ordinary_dir(state: int, dx: int, dy: int) -> bool:
    if dy == -1:
        return state in {N_Q, N_E}
    if dy == 1:
        return state in {S_Q, S_E}
    if dx == -1:
        return state in {W_Q, W_E}
    if dx == 1:
        return state in {E_Q, E_E}
    return False


def is_special_dir(state: int, dx: int, dy: int) -> bool:
    if dy == -1:
        return state in {SN_Q, SN_E}
    if dy == 1:
        return state in {SS_Q, SS_E}
    if dx == -1:
        return state in {SW_Q, SW_E}
    if dx == 1:
        return state in {SE_Q, SE_E}
    return False


def antagonism(a_state: int, b_state: int, dx: int, dy: int) -> bool:
    # If A ordinary points to B special, or A special points to B ordinary → B becomes U
    if is_ordinary_dir(a_state, dx, dy) and is_special_dir(b_state, 0, 0):
        return True
    if is_special_dir(a_state, dx, dy) and is_ordinary_dir(b_state, 0, 0):
        return True
    return False


def step_grid(grid: List[List[int]]) -> List[List[int]]:
    h = len(grid)
    w = len(grid[0]) if h else 0
    next_grid: List[List[int]] = [row[:] for row in grid]

    # First pass: compute inputs and antagonism effects
    for y in range(h):
        for x in range(w):
            s = grid[y][x]
            # Destruction by antagonism
            # If any neighbor A points into (x,y) and is antagonistic, (x,y) -> U
            destroyed = False
            for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                nx, ny = x + dx, y + dy
                if not (0 <= nx < w and 0 <= ny < h):
                    continue
                a_state = grid[ny][nx]
                if antagonism(a_state, s, -dx, -dy):
                    destroyed = True
                    break
            if destroyed:
                next_grid[y][x] = U
                continue

            # Sensitization/construction tree (high-level simplified model):
            # Input is considered 1 if any incoming transmission neighbor is excited and pointing to this cell
            incoming = False
            for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                nx, ny = x + dx, y + dy
                if not (0 <= nx < w and 0 <= ny < h):
                    continue
                n_state = grid[ny][nx]
                # Ordinary incoming
                if is_ordinary_dir(n_state, -dx, -dy) and is_excited(n_state):
                    incoming = True
                # Special incoming
                if is_special_dir(n_state, -dx, -dy) and is_excited(n_state):
                    incoming = True

            # Update rules (very simplified vs. full spec):
            if s == U:
                next_grid[y][x] = S if incoming else U
            elif s == S:
                next_grid[y][x] = S1 if incoming else S0
            elif s == S0:
                next_grid[y][x] = S01 if incoming else S00
            elif s == S00:
                next_grid[y][x] = S1 if incoming else S000
            elif s == S000:
                # Default build E_Q; if input, build N_Q
                next_grid[y][x] = N_Q if incoming else E_Q
            elif s == S01:
                # Default build S_Q; if input, build E_E (special)
                next_grid[y][x] = E_E if incoming else S_Q
            elif s == S1:
                next_grid[y][x] = S11 if incoming else S10
            elif s == S10:
                next_grid[y][x] = W_E if incoming else SN_Q
            elif s == S11:
                next_grid[y][x] = C00 if incoming else SS_Q
            elif s in {C00, C01, C10, C11}:
                # Confluent: simple storage/delay behavior
                # Advance C01->C10 (excitation), C10->C00 (decay), C11->C11 keep, C00 keep
                if s == C01:
                    next_grid[y][x] = C10
                elif s == C10:
                    next_grid[y][x] = C00
                else:
                    next_grid[y][x] = s
            else:
                # Transmission states: excited if any appropriate upstream neighbor is excited (OR of inputs),
                # otherwise quiescent. Direction is preserved.
                # Determine incoming excitement from ordinary and special families separately
                incoming_ord = False
                incoming_spec = False

                # Left neighbor points east into (x,y) if E_*
                if x - 1 >= 0:
                    ns = grid[y][x - 1]
                    if ns in {E_E, E_Q}:
                        incoming_ord = incoming_ord or (ns == E_E)
                    if ns in {SE_E, SE_Q}:
                        incoming_spec = incoming_spec or (ns == SE_E)
                # Right neighbor points west into (x,y) if W_*
                if x + 1 < w:
                    ns = grid[y][x + 1]
                    if ns in {W_E, W_Q}:
                        incoming_ord = incoming_ord or (ns == W_E)
                    if ns in {SW_E, SW_Q}:
                        incoming_spec = incoming_spec or (ns == SW_E)
                # Up neighbor points south into (x,y) if S_*
                if y - 1 >= 0:
                    ns = grid[y - 1][x]
                    if ns in {S_E, S_Q}:
                        incoming_ord = incoming_ord or (ns == S_E)
                    if ns in {SS_E, SS_Q}:
                        incoming_spec = incoming_spec or (ns == SS_E)
                # Down neighbor points north into (x,y) if N_*
                if y + 1 < h:
                    ns = grid[y + 1][x]
                    if ns in {N_E, N_Q}:
                        incoming_ord = incoming_ord or (ns == N_E)
                    if ns in {SN_E, SN_Q}:
                        incoming_spec = incoming_spec or (ns == SN_E)

                # Confluent outputs: if neighbor confluent is excited, it can drive
                # transmissions that point away from the confluent.
                # West confluent drives E_*/SE_* at (x,y)
                if x - 1 >= 0 and grid[y][x - 1] in {C10, C11}:
                    incoming_ord = incoming_ord or (s in {E_Q, E_E})
                    incoming_spec = incoming_spec or (s in {SE_Q, SE_E})
                # East confluent drives W_*/SW_*
                if x + 1 < w and grid[y][x + 1] in {C10, C11}:
                    incoming_ord = incoming_ord or (s in {W_Q, W_E})
                    incoming_spec = incoming_spec or (s in {SW_Q, SW_E})
                # North confluent drives S_*/SS_*
                if y - 1 >= 0 and grid[y - 1][x] in {C10, C11}:
                    incoming_ord = incoming_ord or (s in {S_Q, S_E})
                    incoming_spec = incoming_spec or (s in {SS_Q, SS_E})
                # South confluent drives N_*/SN_*
                if y + 1 < h and grid[y + 1][x] in {C10, C11}:
                    incoming_ord = incoming_ord or (s in {N_Q, N_E})
                    incoming_spec = incoming_spec or (s in {SN_Q, SN_E})

                if s in {N_Q, N_E}:
                    next_grid[y][x] = N_E if incoming_ord else N_Q
                elif s in {S_Q, S_E}:
                    next_grid[y][x] = S_E if incoming_ord else S_Q
                elif s in {W_Q, W_E}:
                    next_grid[y][x] = W_E if incoming_ord else W_Q
                elif s in {E_Q, E_E}:
                    next_grid[y][x] = E_E if incoming_ord else E_Q
                elif s in {SN_Q, SN_E}:
                    next_grid[y][x] = SN_E if incoming_spec else SN_Q
                elif s in {SS_Q, SS_E}:
                    next_grid[y][x] = SS_E if incoming_spec else SS_Q
                elif s in {SW_Q, SW_E}:
                    next_grid[y][x] = SW_E if incoming_spec else SW_Q
                elif s in {SE_Q, SE_E}:
                    next_grid[y][x] = SE_E if incoming_spec else SE_Q

    return next_grid


def _seed_cross_sensitized(width: int, height: int) -> List[List[int]]:
    grid = [[U for _ in range(width)] for _ in range(height)]
    cx, cy = width // 2, height // 2
    for dx in range(-2, 3):
        if 0 <= cx + dx < width:
            grid[cy][cx + dx] = S
    for dy in range(-2, 3):
        if 0 <= cy + dy < height:
            grid[cy + dy][cx] = S
    return grid


def _seed_random_sensitized(width: int, height: int, density: float) -> List[List[int]]:
    grid = [[U for _ in range(width)] for _ in range(height)]
    p = max(0.0, min(1.0, density))
    for y in range(height):
        for x in range(width):
            if random.random() < p:
                grid[y][x] = S
    return grid


def _seed_random_transmission(width: int, height: int, density: float) -> List[List[int]]:
    grid = [[U for _ in range(width)] for _ in range(height)]
    p = max(0.0, min(1.0, density))
    dirs = [N_Q, S_Q, W_Q, E_Q]
    for y in range(height):
        for x in range(width):
            if random.random() < p:
                grid[y][x] = random.choice(dirs)
    return grid


def _seed_random_confluent(width: int, height: int, density: float) -> List[List[int]]:
    grid = [[U for _ in range(width)] for _ in range(height)]
    p = max(0.0, min(1.0, density))
    # Prefer quiescent confluent as baseline
    states = [C00, C01]
    for y in range(height):
        for x in range(width):
            if random.random() < p:
                grid[y][x] = random.choice(states)
    return grid


def _seed_mixed(width: int, height: int, density: float) -> List[List[int]]:
    grid = [[U for _ in range(width)] for _ in range(height)]
    p = max(0.0, min(1.0, density))
    ordinary = [N_Q, S_Q, W_Q, E_Q]
    special = [SN_Q, SS_Q, SW_Q, SE_Q]
    sens = [S, S0, S00, S000, S01, S1, S10, S11]
    confl = [C00, C01]
    for y in range(height):
        for x in range(width):
            if random.random() < p:
                kind = random.random()
                if kind < 0.4:
                    grid[y][x] = random.choice(ordinary)
                elif kind < 0.7:
                    grid[y][x] = random.choice(special)
                elif kind < 0.9:
                    grid[y][x] = random.choice(sens)
                else:
                    grid[y][x] = random.choice(confl)
    return grid


def make_initial_grid(start: str, width: int, height: int, density: float) -> List[List[int]]:
    if start == "cross":
        return _seed_cross_sensitized(width, height)
    if start == "sensitized":
        return _seed_random_sensitized(width, height, density)
    if start == "transmission":
        return _seed_random_transmission(width, height, density)
    if start == "confluent":
        return _seed_random_confluent(width, height, density)
    if start == "mixed":
        return _seed_mixed(width, height, density)
    if start == "demo":
        return _seed_demo(width, height)
    if start == "or_gate":
        return _seed_or_gate(width, height)
    if start == "and_gate":
        return _seed_and_gate(width, height)
    if start == "not_gate":
        return _seed_not_gate(width, height)
    if start == "dff":
        return _seed_dff(width, height)
    if start == "logic_suite":
        return _seed_logic_suite(width, height)
    return _seed_cross_sensitized(width, height)


def _seed_demo(width: int, height: int) -> List[List[int]]:
    # Dynamic crossing of ordinary (horizontal) and special (vertical) transmission lines
    # with alternating excited states to create visible interactions near the center.
    grid = [[U for _ in range(width)] for _ in range(height)]
    cx, cy = width // 2, height // 2

    # Horizontal ordinary line pointing into center from both sides
    span = max(10, min(30, min(width, height) // 3))
    for dx in range(-span, span + 1):
        x = cx + dx
        if not (0 <= x < width):
            continue
        if dx < 0:
            state_q, state_e = E_Q, E_E  # left side points east
        elif dx > 0:
            state_q, state_e = W_Q, W_E  # right side points west
        else:
            continue  # keep center as ground for interactions
        grid[cy][x] = state_e if (abs(dx) % 2 == 0) else state_q

    # Vertical special line pointing into center from both sides
    for dy in range(-span, span + 1):
        y = cy + dy
        if not (0 <= y < height):
            continue
        if dy < 0:
            state_q, state_e = SS_Q, SS_E  # above center points south
        elif dy > 0:
            state_q, state_e = SN_Q, SN_E  # below center points north
        else:
            continue
        # Stagger excitation opposite to horizontal for checker motion
        grid[y][cx] = state_e if (abs(dy) % 2 == 1) else state_q

    # Ring of sensitized cells around the center to undergo construction
    for dx in (-2, -1, 1, 2):
        x = cx + dx
        if 0 <= x < width:
            grid[cy - 2][x] = S
            grid[cy + 2][x] = S
    for dy in (-2, -1, 1, 2):
        y = cy + dy
        if 0 <= y < height:
            grid[y][cx - 2] = S
            grid[y][cx + 2] = S

    # Place a few confluent cells offset from center to flicker/delay
    for (ox, oy) in [(-4, -4), (4, -4), (-4, 4), (4, 4)]:
        x, y = cx + ox, cy + oy
        if 0 <= x < width and 0 <= y < height:
            grid[y][x] = C01  # next-excited; will step to C10 (excited) then C00

    return grid


# Logic block seeds (heuristic, illustrative in this simplified rule set)
def _seed_or_gate(width: int, height: int) -> List[List[int]]:
    grid = [[U for _ in range(width)] for _ in range(height)]
    cx, cy = width // 2, height // 2
    # Inputs from left and top (ordinary). Output to right (ordinary)
    for dx in range(-20, 0):
        x = cx + dx
        if 0 <= x < width:
            grid[cy][x] = E_Q
    for dy in range(-20, 0):
        y = cy + dy
        if 0 <= y < height:
            grid[y][cx] = S_Q
    # Merge region: a short bus to the right
    for dx in range(0, 20):
        x = cx + dx
        if 0 <= x < width:
            grid[cy][x] = E_Q
    # Seed a couple excited pulses as inputs
    if cx - 10 >= 0:
        grid[cy][cx - 10] = E_E
    if cy - 10 >= 0:
        grid[cy - 10][cx] = S_E
    return grid


def _seed_and_gate(width: int, height: int) -> List[List[int]]:
    grid = [[U for _ in range(width)] for _ in range(height)]
    cx, cy = width // 2, height // 2
    # Two inputs into a small confluent bridge that ANDs, then output east
    for dx in range(-18, 0):
        x = cx + dx
        if 0 <= x < width:
            grid[cy - 2][x] = E_Q
            grid[cy + 2][x] = E_Q
    # Confluent node in center
    grid[cy - 1][cx] = C01
    grid[cy + 1][cx] = C01
    # Output bus to the right
    for dx in range(0, 22):
        x = cx + dx
        if 0 <= x < width:
            grid[cy][x] = E_Q
    # Seed two pulses that arrive together
    if cx - 12 >= 0:
        grid[cy - 2][cx - 12] = E_E
        grid[cy + 2][cx - 12] = E_E
    return grid


def _seed_not_gate(width: int, height: int) -> List[List[int]]:
    grid = [[U for _ in range(width)] for _ in range(height)]
    cx, cy = width // 2, height // 2
    # Input from left ordinary, a parallel special line to cancel when present,
    # feeding an output to the right. When input absent, special line remains and
    # we route default excitation to output.
    for dx in range(-20, 0):
        x = cx + dx
        if 0 <= x < width:
            grid[cy][x] = E_Q
            grid[cy - 1][x] = SE_Q
    for dx in range(0, 20):
        x = cx + dx
        if 0 <= x < width:
            grid[cy][x] = E_Q
    # Seed a toggling source on special line and a single input pulse
    if cx - 12 >= 0:
        grid[cy - 1][cx - 12] = SE_E
    if cx - 10 >= 0:
        grid[cy][cx - 10] = E_E
    return grid


def _seed_dff(width: int, height: int) -> List[List[int]]:
    grid = [[U for _ in range(width)] for _ in range(height)]
    cx, cy = width // 2, height // 2
    # Very simplified D flip-flop sketch: data line (top), clock (bottom), storage via confluent delay
    for dx in range(-24, 0):
        x = cx + dx
        if 0 <= x < width:
            grid[cy - 3][x] = E_Q  # D in
            grid[cy + 3][x] = E_Q  # CLK in
    # Storage nodes
    grid[cy - 1][cx] = C01
    grid[cy + 1][cx] = C01
    # Output east
    for dx in range(0, 28):
        x = cx + dx
        if 0 <= x < width:
            grid[cy][x] = E_Q
    # Seed a data pulse and periodic clock
    if cx - 18 >= 0:
        grid[cy - 3][cx - 18] = E_E
    if cx - 12 >= 0:
        grid[cy + 3][cx - 12] = E_E
    return grid


def _seed_logic_suite(width: int, height: int) -> List[List[int]]:
    # Compose OR, AND, NOT demos in one grid, spaced apart to avoid interaction
    grid = [[U for _ in range(width)] for _ in range(height)]
    cx, cy = width // 2, height // 2

    # Helper lambdas to safely set states
    def set_cell(x: int, y: int, s: int) -> None:
        if 0 <= x < width and 0 <= y < height:
            grid[y][x] = s

    # --- OR gate block (upper-left quadrant) ---
    or_cx = cx - max(18, width // 6)
    or_cy = cy - max(10, height // 8)
    # Left input bus -> merge
    for x in range(or_cx - 20, or_cx):
        set_cell(x, or_cy, E_Q)
    # Top input bus -> merge
    for y in range(or_cy - 20, or_cy):
        set_cell(or_cx, y, S_Q)
    # Output bus to the right
    for x in range(or_cx, or_cx + 22):
        set_cell(x, or_cy, E_Q)
    # Seed pulses
    set_cell(or_cx - 12, or_cy, E_E)
    set_cell(or_cx, or_cy - 12, S_E)

    # --- AND gate block (lower-left quadrant) ---
    and_cx = cx - max(18, width // 6)
    and_cy = cy + max(10, height // 8)
    # Two parallel inputs arriving to confluent nodes
    for x in range(and_cx - 18, and_cx):
        set_cell(x, and_cy - 2, E_Q)
        set_cell(x, and_cy + 2, E_Q)
    set_cell(and_cx, and_cy - 1, C01)
    set_cell(and_cx, and_cy + 1, C01)
    # Output east
    for x in range(and_cx, and_cx + 24):
        set_cell(x, and_cy, E_Q)
    # Seed coincident pulses
    set_cell(and_cx - 12, and_cy - 2, E_E)
    set_cell(and_cx - 12, and_cy + 2, E_E)

    # --- NOT gate block (right side) ---
    not_cx = cx + max(18, width // 6)
    not_cy = cy
    # Input ordinary line and parallel special above
    for x in range(not_cx - 20, not_cx):
        set_cell(x, not_cy, E_Q)
        set_cell(x, not_cy - 1, SE_Q)
    # Output east
    for x in range(not_cx, not_cx + 24):
        set_cell(x, not_cy, E_Q)
    # Seed a special driver and a single input pulse
    set_cell(not_cx - 14, not_cy - 1, SE_E)
    set_cell(not_cx - 12, not_cy, E_E)

    return grid


def run(width: int, height: int, steps: int, interval: float, cell_size: int, start: str, seed_density: float) -> None:
    if width <= 0 or height <= 0:
        raise SystemExit("width and height must be positive")

    initial = make_initial_grid(start=start, width=width, height=height, density=seed_density)
    max_steps = steps if steps > 0 else None

    app = GridStateApp(
        width_cells=width,
        height_cells=height,
        cell_size=cell_size,
        interval_s=interval,
        initial_grid=initial,
        step_grid_fn=step_grid,
        palette=PALETTE,
        title="Von Neumann 29-state CA (simplified)",
        max_steps=max_steps,
    )
    app.root.mainloop()


def main(argv: Optional[list[str]] = None) -> None:
    args = parse_args(argv)
    run(
        width=args.width,
        height=args.height,
        steps=args.steps,
        interval=args.interval,
        cell_size=args.cell_size,
        start=args.start,
        seed_density=args.seed_density,
    )


if __name__ == "__main__":
    main()


