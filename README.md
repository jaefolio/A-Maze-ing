*This project has been created as part of the 42 curriculum by jifoo, zetan.*

# A-Maze-ing

## Description

A-Maze-ing generates rectangular mazes from a text configuration, finds a shortest
path between their entry and exit, exports the result, and displays it with
MiniLibX. The generation and solving code is also reusable independently of the
application and its graphical interface.

The generator supports origin shifting and randomized depth-first search (DFS).
It can produce a perfect maze, with no cycles, or a non-perfect maze with loops
for a Pac-Man-like board. A centered "42" pattern is formed from blocked cells
when the maze is large enough.

Implemented features include seeded randomness, matching shared walls, closed
external boundaries, connectivity checks, open-3x3 detection, and shortest-path
solving with breadth-first search (BFS). Non-perfect generation additionally
checks for at least two independent cycles, at most two dead ends, unblocked
corners, and at least one unblocked central cell.

### Perfect and non-perfect examples

These examples use `origin_shift`, `SEED=42`, and a 20×15 grid, rendered directly
from the application's image buffer at a documentation-sized resolution.

| Perfect: one route between each pair of walkable cells | Non-perfect: loops provide alternative routes |
| --- | --- |
| ![Perfect maze with closed exterior walls, tan 42 cells, and a blue solution from the green entry to the red exit](docs/images/perfect-maze.png) | ![Non-perfect maze with additional passages and a blue shortest path around the blocked 42 pattern](docs/images/non-perfect-maze.png) |
| 0 independent cycles · 87 dead ends · 47 solution steps | 73 independent cycles · 2 dead ends · 37 solution steps |

Green marks the entry, red marks the exit, blue follows one shortest path, and
tan cells form the blocked "42". The counts describe these particular examples,
not every maze produced by each mode.

### Visualization and controls

The MiniLibX renderer in `render.py` draws walls, a green entry, a red exit,
and a blue shortest-path line. Fully closed cells forming the "42" pattern are
filled with a contrasting tan colour. The window is currently 2400 by 1500
pixels.

Click the window to focus it, then use the top-row number keys:

| Key | Action |
| --- | --- |
| **1** | Generate and display a new maze with a fresh random seed. |
| **2** | Show or hide the shortest-path overlay. |
| **3** | Cycle wall colours: white, cyan, yellow, purple, and orange. |
| **4** | Quit. The window close button also requests exit. |
| **5** | Enable or disable animation for subsequent regenerations. |

Animation is off initially. Press **5**, then **1** to see generation progress.
The UI redraws every tenth generator callback, supporting both origin shifting
and DFS. The initial maze is generated and exported before the window opens;
animation applies to regeneration, not startup. The path is cleared during an
animated regeneration and restored when solving finishes.

In non-perfect mode, animation shows tree generation and then the final maze
with extra loops; loop additions are not individually animated. BFS computes
the solution, but its search is not animated. Animation redraws synchronously
during generation, so keyboard handling resumes once regeneration finishes.

Regeneration preserves dimensions, endpoints, algorithm, and perfect/non-perfect
mode. It changes the displayed maze only: the output file still contains the
initial maze exported by the main program. Regenerating does not reuse `SEED`;
rerun the application with the same configuration to reproduce its initial maze.

## Instructions

### Program flow

```mermaid
flowchart LR
    A[Configuration file] --> B[Parse and validate]
    B --> C[Generate maze]
    C --> D[BFS shortest path]
    D --> E[Export grid and path]
    E --> F[MiniLibX display]
```

This is the initial application flow. Keyboard regeneration generates, solves,
and redraws a new maze inside the renderer; it does not repeat the export step.

### Requirements and installation

- Python 3.10 or later, with virtual-environment support, pip, and Make.
- A Linux graphical desktop for the bundled MiniLibX binding. Its native library
  uses Vulkan/XCB and requires the corresponding system libraries.
- Internet access to install Pydantic, flake8, and mypy.

From the repository root on Ubuntu/Linux:

```sh
make install
make run
```

The current Makefile creates `.venv` automatically and installs the bundled
Ubuntu MLX wheel. Shell activation is not required for its targets. On Fedora,
use `minilibx/fedora/mlx-2.2-py3-none-any.whl` instead of the Ubuntu wheel in the
installation recipe. A virtual environment must be created on the machine where
it will run, rather than copied between operating systems.

The supplied Linux native library cannot run directly on macOS.

### Running with a configuration

The application accepts exactly one argument, the configuration filename:

```sh
.venv/bin/python a_maze_ing.py config.txt
```

Use another filename in that command to load a different configuration. Input
errors are reported on the console. The output file must not be the input
configuration file. Successful export replaces an existing output file.

### Makefile targets

| Target | Purpose |
| --- | --- |
| `make install` | Create `.venv` and install application and checking dependencies. |
| `make run` | Generate, export, and display the maze using `config.txt`. |
| `make debug` | Run the main script through Python's `pdb` debugger. |
| `make clean` | Remove application bytecode caches and `.mypy_cache`. |
| `make fclean` | Run `clean` and remove `.venv`. |
| `make lint` | Run flake8 and mypy with the subject's mandatory flags. |
| `make lint-strict` | Run flake8 and `mypy . --strict`. |

After `fclean`, run `make install` again. The lint targets check the current
working tree; a successful package build does not replace these checks.

## Configuration file

Each setting is a `KEY=VALUE` pair on its own line. Empty lines and lines whose
first non-whitespace character is `#` are ignored. Spaces around keys, values,
and coordinate components are allowed. Coordinates use `(x, y)` order, with
`(0, 0)` at the top-left, x increasing rightward, and y increasing downward.

```ini
# Required settings
WIDTH=20
HEIGHT=15
ENTRY=0,0
EXIT=19,14
OUTPUT_FILE=maze.txt
PERFECT=False

# Optional settings
SEED=42
ALGORITHM=origin_shift
```

| Key | Required | Format and meaning |
| --- | --- | --- |
| `WIDTH` | Yes | Positive integer; number of columns. |
| `HEIGHT` | Yes | Positive integer; number of rows. |
| `ENTRY` | Yes | Two comma-separated integers: `x,y`. |
| `EXIT` | Yes | Two comma-separated integers: `x,y`. |
| `OUTPUT_FILE` | Yes | Output filename or path; relative paths use the working directory. |
| `PERFECT` | Yes | Use `True` for a tree or `False` for a looped board. |
| `SEED` | No | Integer random seed. Omit it for automatic seeding. |
| `ALGORITHM` | No | `origin_shift` or `dfs`; defaults to `origin_shift`. |

Entry and exit must be different, within bounds, and outside the blocked pattern.
The pattern is omitted with a warning if width is below 9 or height is below 7.
Small dimensions can still make the requested topology impossible: a 2x2 grid,
for example, cannot provide two independent cycles. Non-perfect generation has a
100-attempt limit and reports failure if it cannot obtain a valid board.

Unknown keys are ignored. For repeated keys, the later value replaces the
earlier one. `PERFECT` is explicitly required by the current parser; set it to
`False` to request the default non-perfect generation mode.

## Algorithms and technical choices

### Origin shifting

Origin shifting is the default. The generator first builds a deterministic
spanning tree rooted at the bottom-right cell. Each cell points to its parent,
and the root points to `None`. It then performs `width * height * 10` random root
shifts. A shift makes the old root point to a neighbouring cell and removes that
neighbour's previous parent connection, preserving the tree structure.

The diagram below shows one shift from **R** to its neighbour **N**. Arrows
point from a cell to its parent. All connected pairs are orthogonal neighbours
at the coordinates shown. The red connection `N → P` is removed, and the green
connection `R → N` is added. The highlighted node has no parent: it is the root.

```mermaid
flowchart LR
    subgraph before[Before the shift]
        direction TB
        N1["N (1, 0)"] --> P1["P (1, 1)"]
        P1 --> Q1["Q (0, 1)"]
        Q1 --> R1["R (0, 0): root"]
    end
    subgraph after[After the shift]
        direction TB
        P2["P (1, 1)"] --> Q2["Q (0, 1)"]
        Q2 --> R2["R (0, 0)"]
        R2 --> N2["N (1, 0): root"]
    end
    classDef root fill:#facc15,color:#111827,stroke:#a16207
    class R1,N2 root
    linkStyle 0 stroke:#ef4444,stroke-width:3px
    linkStyle 5 stroke:#22c55e,stroke-width:3px
```

The maze stays connected and has three connections for four cells in both
states. If the chosen neighbour already points to the old root, the existing
passage remains open and only its parent direction changes.

The explicit parent map makes the tree invariant easy to
inspect and allows root movements to be visualized without recursive calls.
The deterministic initial tree is a starting structure; random root movements
change its layout. No claim of uniform sampling of all spanning trees is made.

### Randomized DFS

DFS uses an explicit stack and randomly chooses an unvisited, walkable neighbour.
It adds that neighbour to the tree and backtracks when no unvisited neighbours
remain. This provides a second algorithm for comparing layouts, with a direct
relationship between stack operations and passage construction.

DFS is straightforward to trace and provides an alternative to
origin shifting while reusing the same maze model, carving, and validation code.

```mermaid
flowchart TD
    A[Mark root discovered and push it] --> B{Is the stack empty?}
    B -->|Yes| F[Tree complete]
    B -->|No| C{Does the top cell have an unvisited walkable neighbour?}
    C -->|Yes| D[Choose one randomly, assign its parent, and push it]
    D --> B
    C -->|No| E[Pop the top cell to backtrack]
    E --> B
```

### Non-perfect mode and solving

Both algorithms initially produce a tree. For non-perfect mode, additional
passages are opened to create cycles and reduce dead ends. Openings that create
an open 3x3 area are rolled back; the result is validated and generation retries
when needed. A zero-dead-end result is not guaranteed.

The solver uses BFS. Because each passage has equal cost, BFS finds a shortest
route. It returns coordinates including both endpoints, or an empty list if the
exit is unreachable. Traversal respects blocked cells and checks that shared
passages are open on both sides.

## Output file format

The file contains one hexadecimal digit per cell, one row per line. A set bit
means a closed wall:

| Bit | Direction | Value |
| --- | --- | --- |
| 0 | North | `1` |
| 1 | East | `2` |
| 2 | South | `4` |
| 3 | West | `8` |

For example, `A` is binary `1010`: east and west are closed, north and south are
open. The bit order, from most to least significant, is west, south, east, north:

![Wall-bit example A equals 1010, with east and west closed and north and south open](docs/images/wall-bits.svg)

After the grid comes a blank line, followed by three lines: entry `x,y`,
exit `x,y`, and a shortest path encoded as `N`, `E`, `S`, `W`. Every line ends
with a newline. The path letters are moves from the entry toward the exit.

## Reusable code and usage

The `mazegen/` package uses only the Python standard library. It contains the
maze model, both generation algorithms, validation helpers, and the BFS solver.
It does not depend on Pydantic, configuration files, or MiniLibX.

```python
from mazegen.generator import MazeGenerator
from mazegen.solver import solve_maze
from mazegen.validator import is_perfect

generator = MazeGenerator(width=20, height=15, seed=42)
maze = generator.generate(
    algorithm="origin_shift",  # Use "dfs" for the other algorithm.
    perfect=True,
    entry=(0, 0),
    exit=(19, 14),
)

assert is_perfect(maze)
print(maze.walls[0][0])  # Integer wall bits; access cells as walls[y][x].
print(maze.blocked)     # Set of blocked (x, y) coordinates.
print(solve_maze(maze))  # Shortest route as a list of coordinates.
```

Fresh generators given the same seed and calls produce the same results. Reusing
a generator advances its random state, allowing successive mazes to differ.

`generate(..., on_step=callback)` also exposes animation data. The callback
receives the live parent map and highlighted coordinates: the root during origin
shifting, or the active DFS cell. Copy the map before retaining a frame; do not
modify it. A new parent-map object indicates a new attempt. Callbacks currently
exclude non-perfect loop additions; consumers must use the returned maze for the
final result.

### Building the installable package

`pyproject.toml` configures Setuptools to package only `mazegen`, excluding the
application and bundled MiniLibX files. The README is included as package
metadata and `LICENSE.md` supplies the reuse terms. From the repository root:

```sh
.venv/bin/python -m pip install build
.venv/bin/python -m build --wheel --outdir .
```

This creates `mazegen-1.0.0-py3-none-any.whl` at the repository root. Install the
wheel in a separate environment with:

```sh
python -m pip install /absolute/path/to/mazegen-1.0.0-py3-none-any.whl
```

Run the usage example from outside this repository so local source files cannot
mask a broken installation. Rebuild after changing code or documentation, and
include the resulting root-level wheel in the submission along with its source
and build configuration.

## Team and project management

### Roles

| Contributor | Main responsibility |
| --- | --- |
| `jifoo` | Maze model, generation algorithms, topology validation, generation callbacks, and reusable-package preparation. |
| `zetan` | Configuration parsing, BFS solver, MiniLibX rendering, keyboard interactions, and generation animation. |
| Shared | Application integration, reviews, debugging, testing, and documentation. |

### Planning and how it evolved

The work was divided into a reusable maze-generation track and an application
and visualization track. The integration sequence was configuration validation,
generation, shortest-path solving, export, and display. Keeping these boundaries
separate allowed the generator to be developed independently of MiniLibX.

The implementation evolved through the following recorded milestones:

| Period | Development milestone |
| --- | --- |
| November 11–17 | Configuration parsing, BFS, maze generation/validation, and the generation-to-export pipeline were brought together. |
| November 18–23 | Graphics integration progressed to a Python MiniLibX viewer, followed by wall-rendering corrections. |
| November 24–25 | Package structure, generation callbacks, license/build metadata, docstrings, and Makefile targets were added. |
| November 28 | Regeneration, wall-colour cycling, path toggling, path-line rendering, and further wall alignment fixes were integrated. |
| November 30 | Generation callbacks were connected to animated regeneration, the "42" cells gained a contrasting fill, and application docstrings were expanded. |

The initial graphical integration displayed a completed maze. Interactive
features and generation animation were added afterward. Supporting animation
required a callback contract between the core and renderer, while keeping MLX
out of the reusable package. Work also included resolving divergent Git changes
without discarding either contributor's updates.

### What worked well and what could improve

- Reusing one maze representation keeps algorithms, validation, and solving
  independent of the UI.
- Seeded examples and visual inspection help reproduce and investigate layouts.
- Validation helped identify wall inconsistencies, incorrect cycle counting,
  and open-area detection issues during development.
- Agreeing on callback data, frame ownership, and UI responsibilities earlier
  would reduce integration changes. Callbacks expose live mutable maps, so any
  renderer retaining frames must copy them.
- Further improvements include a maintained regression suite, animation driven
  by the event loop rather than a synchronous key handler, and consistent export
  behaviour after regeneration. Native graphics should be tested on the target
  Linux environment as well as checking generator behaviour independently.

### Tools

Python, Git/GitHub, virtual environments, pip, Make, Pydantic, MiniLibX, flake8,
mypy, `pdb`, and unittest-based checks have been used during development.
`uv` was also explored for environment and packaging workflows; the Makefile uses
Python's `venv` and pip.

## Resources

- The campus-provided **A-Maze-ing subject, version 2.3**, for requirements.
- [Python random documentation](https://docs.python.org/3/library/random.html)
  for independent, seedable random generators.
- [Python dataclasses documentation](https://docs.python.org/3/library/dataclasses.html)
  for the maze data model.
- [Maze generation algorithms](https://en.wikipedia.org/wiki/Maze_generation_algorithm)
  for background and DFS comparisons.
- [Origin shift video](https://www.youtube.com/watch?v=zbXKcDVV4G0&t=68s)
  for an explanation of origin-shift maze generation.
- [Breadth-first search](https://cp-algorithms.com/graph/breadth-first-search.html)
  for shortest-path reasoning in unweighted graphs.
- [Pydantic documentation](https://docs.pydantic.dev/latest/)
  for configuration conversion and validation.
- MiniLibX documentation and sources bundled in
  `minilibx/src/mlx_CLXV-2.2.tgz`, including its README and manual pages.
- [Python Packaging User Guide](https://packaging.python.org/en/latest/tutorials/packaging-projects/)
  for distribution metadata, wheel building, and installation.

### AI use

AI assistance was used to explain wall-bit operations and algorithms, review
validation and callback behaviour, investigate integration and typing problems,
connect parsing/generation/solving/export, prepare docstrings and Makefile
recipes, and provide packaging guidance. It also helped draft and update this
README, prepare its diagrams and renderer-based example images, and propose
approaches to animation.

AI-assisted changes were inspected and exercised with focused checks, including
generator/callback equivalence, wall-grid validation, isolated wheel installation,
and simulated MLX calls. The contributors remain responsible for understanding
and verifying the code. Simulated rendering checks do not replace testing a
native Linux window, and historical results do not certify every later change.

## License

The project-owned code is provided under the MIT license in [LICENSE.md](LICENSE.md).
Bundled third-party components, including MiniLibX, retain their own licenses.
