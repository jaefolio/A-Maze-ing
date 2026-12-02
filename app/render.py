from mlx import Mlx
from dataclasses import dataclass
from typing import Any
from mazegen.generator import MazeGenerator
from mazegen.solver import solve_maze
from mazegen.maze import Maze
import random


NORTH = 1 << 0  # 1 (0001)
EAST = 1 << 1   # 2 (0010)
SOUTH = 1 << 2  # 4 (0100)
WEST = 1 << 3   # 8 (1000)
ALL_WALLS = NORTH | SOUTH | EAST | WEST

WIDTH = 2400
HEIGHT = 1500
PADDING = 60

BG_COLOR = 0xFF1E1E2E
COLOR_PATH = 0xFF3B82F6
COLOR_START = 0xFF22C55E
COLOR_EXIT = 0xFFEF4444
COLOR_WALL = [
    0xFFFFFFFF,  # white
    0xFF38BDF8,  # cyan
    0xFFFACC15,  # yellow
    0xFFA855F7,  # purple
    0xFFFB923C,  # orange
]

# keyboard numbers (1 - 5)
KEY_1 = 49  # regenerate maze
KEY_2 = 50  # show/hide shortest path
KEY_3 = 51  # change wall colors
KEY_4 = 52  # exit key
KEY_5 = 53  # animation


@dataclass
class MazeState:
    """Holds MiniLibX connections, image buffer, and maze state.

    Attributes:
        m: Active MiniLibX client instance.
        mlx_ptr: Pointer to the initialized MiniLibX connection.
        mlx_window: Handle for the display window.
        img_ptr: Handle for the off-screen image buffer.
        buf: Memory view over the raw image pixel buffer.
        bpp: Bits per pixel for the image buffer.
        size_line: Row stride in bytes for the image buffer.
        grid: 2D grid of cell wall bitmasks indexed as ``[y][x]``.
        start: Starting ``(x, y)`` cell coordinate.
        exit: Ending ``(x, y)`` cell coordinate.
        path_str: Sequence of "N", "E", "S", and "W" path steps.
        data: Configuration dictionary containing maze dimensions and options.
        show_path: Whether to render the solution path overlay.
        color_index: Index into ``COLOR_WALL`` for wall rendering.
        animate: Whether to animate origin-shift steps during regeneration.
    """
    m: Mlx
    mlx_ptr: int
    mlx_window: int
    img_ptr: int
    buf: memoryview
    bpp: int
    size_line: int
    grid: list[list[int]]
    start: tuple[int, int]
    exit: tuple[int, int]
    path_str: str
    data: dict[str, Any]
    show_path: bool = True
    color_index: int = 0
    animate: bool = False
    origin: tuple[int, int] | None = None


def parse_maze(
        filepath: str
        ) -> tuple[list[list[int]], tuple[int, int], tuple[int, int], str]:
    """Loads a maze wall grid, endpoints, and path string from a text file.

    Args:
        filepath: Path to the serialized maze file.

    Returns:
        A tuple ``(grid, start, exit, path_str)`` containing the
        2D wall bitmask grid, starting ``(x, y)`` tuple,
        ending ``(x, y)`` tuple, and direction string.
    """
    with open(filepath, 'r', encoding="utf-8") as file:
        lines = [line.strip() for line in file]

    grid: list[list[int]] = []
    idx = 0
    # converts the maze back to integer format
    while idx < len(lines) and lines[idx] != "":
        grid.append([int(ch, 16) for ch in lines[idx]])
        idx += 1

    while idx < len(lines) and lines[idx] == "":
        idx += 1

    sx, sy = map(int, lines[idx].split(','))
    ex, ey = map(int, lines[idx + 1].split(','))
    path_str = lines[idx + 2] if idx + 2 < len(lines) else ""
    return grid, (sx, sy), (ex, ey), path_str


def refresh_maze(maze: MazeState) -> None:
    """Redraws and pushes the maze image buffer to the window and syncs output.

    Args:
        maze: Current visualizer state and MiniLibX handles.
    """
    draw_maze(maze)
    maze.m.mlx_put_image_to_window(
        maze.mlx_ptr, maze.mlx_window, maze.img_ptr, 0, 0
    )
    maze.m.mlx_do_sync(maze.mlx_ptr)


def draw_block(
        buf: memoryview,
        size_line: int,
        bpp: int,
        x: int,
        y: int,
        w: int,
        h: int,
        color: int) -> None:
    """Fills a clipped rectangular region of the image buffer with a color.

    Args:
        buf: Memory view over the target image pixel buffer.
        size_line: Number of bytes per row in ``buf``.
        bpp: Bits per pixel of ``buf``.
        x: Left edge X coordinate in pixels.
        y: Top edge Y coordinate in pixels.
        w: Rectangle width in pixels.
        h: Rectangle height in pixels.
        color: 32-bit ARGB color value in little-endian byte order.
    """
    x0 = x
    y0 = y
    x1 = min(WIDTH, x + w)
    y1 = min(HEIGHT, y + h)
    if x0 >= x1 or y0 >= y1:
        return

    bytes_per_pixel = bpp // 8
    row_bytes = color.to_bytes(4, byteorder='little') * (x1 - x0)
    row_len = len(row_bytes)
    for py in range(y0, y1):
        offset = (py * size_line) + (x0 * bytes_per_pixel)
        buf[offset: offset + row_len] = row_bytes


def draw_walls(
        maze: MazeState,
        tile: int,
        wall_t: int,
        offset_x: int,
        offset_y: int
        ) -> None:
    """Renders cell walls, outer boundaries, and closed blocks into the buffer.

    Args:
        maze: Current maze state containing the wall grid and color index.
        tile: Cell tile size in pixels.
        wall_t: Wall thickness in pixels.
        offset_x: Horizontal centering offset in pixels.
        offset_y: Vertical centering offset in pixels.
    """
    rows = len(maze.grid)
    cols = len(maze.grid[0])
    color = COLOR_WALL[maze.color_index]

    for y in range(rows):
        for x in range(cols):
            cell = maze.grid[y][x]
            px = offset_x + x * tile
            py = offset_y + y * tile

            if cell & NORTH:
                draw_block(
                    maze.buf, maze.size_line, maze.bpp,
                    px, py,
                    tile + wall_t, wall_t,
                    color
                )
            if y == rows - 1 and cell & SOUTH:
                draw_block(
                    maze.buf, maze.size_line, maze.bpp,
                    px, py + tile,
                    tile + wall_t, wall_t,
                    color
                )
            if cell & WEST:
                draw_block(
                    maze.buf, maze.size_line, maze.bpp,
                    px, py,
                    wall_t, tile + wall_t,
                    color
                )
            if x == cols - 1 and cell & EAST:
                draw_block(
                    maze.buf, maze.size_line, maze.bpp,
                    px + tile, py,
                    wall_t, tile + wall_t,
                    color
                )
            if cell == 15:
                corridor = tile - wall_t
                draw_block(
                    maze.buf,
                    maze.size_line,
                    maze.bpp,
                    px + wall_t,
                    py + wall_t,
                    corridor,
                    corridor,
                    0xFFDEB887,
                )


def draw_maze(maze: MazeState) -> None:
    """Renders the background, solution path, start/exit cells, and walls.

    Args:
        maze: Current visualizer state and pixel buffer.
    """
    rows: int = len(maze.grid)
    cols: int = len(maze.grid[0])
    # 48 pixels per tile
    tile: int = max(4, min((WIDTH - PADDING * 2) // cols,
                           (HEIGHT - PADDING * 2) // rows))
    wall_t: int = max(1, tile // 10)
    offset_x: int = (WIDTH - (cols * tile + wall_t)) // 2
    offset_y: int = (HEIGHT - (rows * tile + wall_t)) // 2
    line_t = max(2, tile // 5)
    margin = (tile + wall_t - line_t) // 2

    # window background color
    draw_block(maze.buf, maze.size_line, maze.bpp,
               0, 0, WIDTH, HEIGHT, BG_COLOR)

    current_x, current_y = maze.start
    moves = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
    corridor = tile - wall_t
    inner = max(2, corridor * 3 // 5)
    pad = wall_t + (corridor - inner) // 2

    # origin's position
    if maze.origin is not None:
        origin_x, origin_y = maze.origin
        draw_block(
            maze.buf, maze.size_line, maze.bpp,
            offset_x + (origin_x * tile) + pad,
            offset_y + (origin_y * tile) + pad,
            inner,
            inner,
            0xFFFF3B30
        )

    # path coloring
    if maze.show_path is True:
        for step in maze.path_str:
            direction_x, direction_y = moves[step]
            next_x = current_x + direction_x
            next_y = current_y + direction_y
            x1 = offset_x + current_x * tile + margin
            y1 = offset_y + current_y * tile + margin
            x2 = offset_x + next_x * tile + margin
            y2 = offset_y + next_y * tile + margin

            x = min(x1, x2)
            y = min(y1, y2)
            w = abs(x2 - x1) + line_t
            h = abs(y2 - y1) + line_t

            draw_block(
                maze.buf, maze.size_line, maze.bpp,
                x, y, w, h, COLOR_PATH
            )
            current_x = next_x
            current_y = next_y

    # starting coords
    draw_block(
        maze.buf, maze.size_line, maze.bpp,
        offset_x + maze.start[0] * tile + pad,
        offset_y + maze.start[1] * tile + pad,
        inner, inner, COLOR_START,
    )

    # ending coords
    draw_block(
        maze.buf, maze.size_line, maze.bpp,
        offset_x + maze.exit[0] * tile + pad,
        offset_y + maze.exit[1] * tile + pad,
        inner, inner,
        COLOR_EXIT
    )
    draw_walls(maze, tile, wall_t, offset_x, offset_y)


def wall_steps(
            parent: dict[tuple[int, int], tuple[int, int] | None],
            width: int,
            height: int,
            entry_point: tuple[int, int],
            exit_point: tuple[int, int],
            blocked: set[tuple[int, int]] | None = None,
        ) -> list[list[int]]:
    """Converts a parent spanning-tree dictionary into a 2D wall bitmask grid.

    Args:
        parent: Mapping from each cell ``(x, y)`` to its parent coordinate or
            ``None`` for the root.
        width: Maze width in cells.
        height: Maze height in cells.
        entry_point: Entry ``(x, y)`` coordinate for the temporary maze.
        exit_point: Exit ``(x, y)`` coordinate for the temporary maze.
        blocked: Optional set of ``(x, y)`` coordinates of walls closed.

    Returns:
        A ``height`` by ``width`` list of wall bitmask integers.
    """
    blocked_set = blocked if blocked is not None else set()
    current_maze = Maze(
        width=width,
        height=height,
        entry_point=entry_point,
        exit_point=exit_point,
        walls=[[ALL_WALLS for _ in range(width)] for _ in range(height)],
        blocked=blocked_set
    )

    for cell, p in parent.items():
        if p is None:
            continue
        if cell in blocked_set or p in blocked_set:
            continue
        if abs(p[0] - cell[0]) + abs(p[1] - cell[1]) != 1:
            continue
        current_maze.open_between(cell, p)

    return current_maze.walls


def compute_path(maze: Maze, data: dict[str, Any]) -> str:
    """Solves a maze and encodes the route as direction characters.

    Args:
        maze: Maze instance to solve from entry to exit.

    Returns:
        A string composed of ``"N"``, ``"E"``, ``"S"``, and ``"W"`` steps.

    Raises:
        ValueError: If no path exists from entry to exit.
    """
    path = solve_maze(maze)
    if not path:
        raise ValueError("No entry from entry to exit")

    directions = {
        (0, -1): "N", (1, 0): "E",
        (0, 1): "S", (-1, 0): "W",
    }
    path_str = "".join(
        directions[(x2 - x1, y2 - y1)]
        for (x1, y1), (x2, y2) in zip(path, path[1:])
    )
    with open(data["OUTPUT_FILE"], "w", encoding="utf-8") as file:
        for row in maze.walls:
            file.write("".join(f"{walls:X}" for walls in row) + "\n")
        file.write("\n")
        file.write(f"{maze.entry_point[0]},{maze.entry_point[1]}\n")
        file.write(f"{maze.exit_point[0]},{maze.exit_point[1]}\n")
        file.write(path_str + "\n")
    print(f"Maze saved to {data['OUTPUT_FILE']}")

    return path_str


def on_close(param: tuple[Mlx, int]) -> int:
    """Exits the MiniLibX event loop when the window close event fires.

    Args:
        param: Tuple of ``(m, mlx_ptr)`` containing the MiniLibX client and
            connection pointer.

    Returns:
        ``0`` after requesting event loop exit.
    """
    m, mlx_ptr = param
    m.mlx_loop_exit(mlx_ptr)
    return 0


def on_key(keycode: int, maze: MazeState) -> int:
    """Handles keyboard events for regenerating, toggling path, and animation.

    Args:
        keycode: Key code of the pressed key.
        maze: Mutable visualizer state updated in response to input.

    Returns:
        ``0`` after handling the key event.

    Raises:
        ValueError: If regenerating a maze produces no valid path.
    """
    if keycode == KEY_1:
        new_seed: int = random.randint(0, 2**32 - 1)
        cols: int = maze.data["WIDTH"]
        rows: int = maze.data["HEIGHT"]
        entry: tuple[int, int] = maze.data["ENTRY"]
        exit: tuple[int, int] = maze.data["EXIT"]
        step = [0]
        if maze.animate:
            maze.path_str = ""

        def on_step(
                parent: dict[tuple[int, int], tuple[int, int] | None],
                root: tuple[int, int]
                ) -> None:
            step[0] += 1
            if not maze.animate or step[0] % 10 != 0:
                return

            maze.origin = root
            maze.grid = wall_steps(
                parent, cols, rows, entry, exit
            )
            refresh_maze(maze)
        new_maze = MazeGenerator(cols, rows, new_seed).generate(
            algorithm=maze.data["ALGORITHM"],
            perfect=maze.data["PERFECT"],
            entry=entry,
            exit=exit,
            on_step=(on_step if maze.animate else None)
        )
        maze.origin = None

        try:
            new_path = compute_path(new_maze, maze.data)
        except ValueError as e:
            print(f"Maze generation error: {e}")
            maze.m.mlx_loop_exit(maze.mlx_ptr)
            return 1
        maze.grid = new_maze.walls
        maze.start = new_maze.entry_point
        maze.exit = new_maze.exit_point
        maze.path_str = new_path
        refresh_maze(maze)

    elif keycode == KEY_2:
        maze.show_path = not maze.show_path
        refresh_maze(maze)

    elif keycode == KEY_3:
        maze.color_index = (maze.color_index + 1) % len(COLOR_WALL)
        refresh_maze(maze)

    elif keycode == KEY_4:
        maze.m.mlx_loop_exit(maze.mlx_ptr)

    elif keycode == KEY_5:
        maze.animate = not maze.animate
        print(f"Animation: {'On' if maze.animate else 'Off'}")

    return 0



def generate_maze(grid: list[list[int]],
                  start: tuple[int, int],
                  exit: tuple[int, int],
                  path_str: str,
                  data: dict[str, Any]
                  ) -> None:
    """Initializes MiniLibX, runs the loop, and cleans up resources.

    Args:
        grid: Initial 2D wall bitmask grid indexed as ``[y][x]``.
        start: Initial starting ``(x, y)`` coordinate.
        exit: Initial ending ``(x, y)`` coordinate.
        path_str: Initial encoded solution path string.
        data: Configuration dictionary containing width, height, and generation
            settings.
    """
    m = Mlx()
    mlx_ptr = m.mlx_init()
    mlx_window = m.mlx_new_window(mlx_ptr, WIDTH, HEIGHT, "A_maze_ing")

    img_ptr = m.mlx_new_image(mlx_ptr, WIDTH, HEIGHT)
    buf, bpp, size_line, _endian = m.mlx_get_data_addr(img_ptr)

    maze = MazeState(
            m=m,
            mlx_ptr=mlx_ptr,
            mlx_window=mlx_window,
            img_ptr=img_ptr,
            buf=buf,
            bpp=bpp,
            size_line=size_line,
            grid=grid,
            start=start,
            exit=exit,
            path_str=path_str,
            data=data
    )

    draw_maze(maze)

    m.mlx_put_image_to_window(mlx_ptr, mlx_window, img_ptr, 0, 0)
    m.mlx_key_hook(mlx_window, on_key, maze)
    m.mlx_hook(mlx_window, 33, 0, on_close, (m, mlx_ptr))

    m.mlx_loop(mlx_ptr)

    m.mlx_destroy_image(mlx_ptr, img_ptr)
    m.mlx_destroy_window(mlx_ptr, mlx_window)
    m.mlx_release(mlx_ptr)
