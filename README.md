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
corners, and at least one unblocked central cell. In practice, the only dead
ends left are cells walled in against the "42" pattern, which the provided
`maze_analyzer.py` counts as enclosed rather than real dead ends.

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

The MiniLibX renderer in `app/render.py` draws walls, a green entry, a red exit,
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
mode. Each regenerated maze is also written to `OUTPUT_FILE`, replacing the
previous one, so the file always matches the maze on screen. Regenerating does
not reuse `SEED`; rerun the application with the same configuration to
reproduce its initial maze.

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
exports, and redraws a new maze inside the renderer.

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

The Makefile creates `.venv` automatically and installs the MLX wheel bundled
at the repository root (`mlx-2.2-py3-none-any.whl`). Shell activation is not
required for its targets. A virtual environment must be created on the machine
where it will run, rather than copied between operating systems.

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
| `make build` | Build the `mazegen` wheel into `dist/` inside a separate `.test` virtual environment and install it there. |

## Configuration file

Each setting is a `KEY=VALUE` pair on its own line. Keys are case-insensitive
(`width=20` is read as `WIDTH=20`). Empty lines and lines whose first
non-whitespace character is `#` are ignored. Spaces around keys, values,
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
| `PERFECT` | Yes | Use `True` for a tree or `False` for a looped board. If omitted, the parser falls back to `False`. |
| `SEED` | No | Integer random seed. Omit it for automatic seeding. |
| `ALGORITHM` | No | `origin_shift` or `dfs`; defaults to `origin_shift`. |

Entry and exit must be different, within bounds, and outside the blocked pattern.
The pattern is omitted with a warning if width is below 9 or height is below 7.
Small dimensions can still make the requested topology impossible: a 2x2 grid,
for example, cannot provide two independent cycles. Non-perfect generation has a
100-attempt limit and reports failure if it cannot obtain a valid board.

Unknown keys are ignored. For repeated keys, the later value replaces the
earlier one. `PERFECT` is listed as mandatory by the subject and is set in the
default `config.txt`; if it is missing, the parser uses `False`, the default
non-perfect mode.

Invalid configurations stop the program before any maze is generated, with one
message per problem naming the offending key, for example:

```text
Error: WIDTH: Field required
Error: PERFECT: Input should be a valid boolean, unable to interpret input
Error: ENTRY: invalid literal for int() with base 10: 'a'
```

Checks that involve several keys (bounds, entry equal to exit) are reported
with their own descriptive message, such as
`Error: Exit coordinates (20, 14) are out of bounds`.

## Algorithms and technical choices

### Origin shifting

Origin shifting is the default. The generator first builds a deterministic
spanning tree rooted at the bottom-right cell. Each cell points to its parent,
and the root points to `None`. It then performs `width * height * 10` random root
shifts. A shift makes the old root point to a neighbouring cell and removes that
neighbour's previous parent connection, preserving the tree structure.

#### 1. Build the initial tree

`_build_initial_tree()` discovers walkable cells using a last-in, first-out
stack. Assigning a parent marks a neighbour discovered immediately, preventing
another cell from assigning it a different parent later.

```mermaid
flowchart TD
    A["Choose bottom-right root<br/>parent = {root: None}<br/>stack = [root]"] --> B{"Is the stack empty?"}
    B -->|No| C["Pop the last cell from the stack<br/>This is the current cell"]
    C --> D["Examine the next neighbour<br/>Order: North, East, South, West"]
    D --> E{"In bounds, not blocked,<br/>and not already in parent?"}
    E -->|Yes| F["Set parent of neighbour to current cell<br/>Push neighbour onto the stack"]
    E -->|No| G{"More directions to check?"}
    F --> G
    G -->|Yes| D
    G -->|No| B
    B -->|Yes| H{"Discovered every walkable cell?"}
    H -->|No| I["Raise: walkable cells are disconnected"]
    H -->|Yes| J["Initial spanning tree is ready"]
    classDef default fill:#1e293b,color:#f8fafc,stroke:#94a3b8
    classDef success fill:#14532d,color:#f0fdf4,stroke:#4ade80
    classDef failure fill:#7f1d1d,color:#fff1f2,stroke:#fb7185
    class J success
    class I failure
    linkStyle default stroke:#94a3b8
```

#### 2. Run origin shifting and finish generation

`generate()` controls the iteration count and callbacks. `_shift_origin()`
selects a neighbour and changes the parent map; the final wall grid is carved
after the shifts finish.

```mermaid
flowchart TD
    A["Initial tree ready<br/>Report it if on_step is provided<br/>Set i = 0 and limit = width × height × 10"] --> B{"Is i less than limit?"}
    B -->|Yes| C["Collect orthogonal neighbours of root<br/>Keep only in-bounds cells present in parent"]
    C --> D{"Are any neighbours available?"}
    D -->|No| E["Keep the existing root and parent map"]
    D -->|Yes| F["Randomly choose neighbour N<br/>Let R be the current root"]
    F --> G["Set parent[R] = N<br/>The old root now points to N"]
    G --> H["Set parent[N] = None<br/>N loses its previous parent"]
    H --> I["Return N as the new root"]
    E --> J["Report updated parent map and root<br/>if on_step is provided<br/>Increment i"]
    I --> J
    J --> B
    B -->|No| K["Create a grid with all walls closed<br/>Carve every remaining parent-child connection"]
    K --> L{"PERFECT is True?"}
    L -->|Yes| M["Return the perfect maze"]
    L -->|No| N["Try adding extra passages to create loops"]
    N --> O{"Loop creation succeeded<br/>and non-perfect validation passes?"}
    O -->|Yes| P["Return the non-perfect maze"]
    O -->|No| Q{"Fewer than 100 attempts used?"}
    Q -->|Yes| R["Build a fresh initial tree<br/>using the first flowchart"]
    R --> A
    Q -->|No| S["Raise: failed to generate a valid non-perfect maze"]
    classDef default fill:#1e293b,color:#f8fafc,stroke:#94a3b8
    classDef success fill:#14532d,color:#f0fdf4,stroke:#4ade80
    classDef failure fill:#7f1d1d,color:#fff1f2,stroke:#fb7185
    class M,P success
    class S failure
    linkStyle default stroke:#94a3b8
```

#### 3. Follow the root through a small maze

This 3×3 example comes from our actual `_build_initial_tree()` and
`_shift_origin()` methods with seed `1`. Cells are labelled by position:

```text
A (0,0)   B (1,0)   C (2,0)
D (0,1)   E (1,1)   F (2,1)
G (0,2)   H (1,2)   I (2,2)
```

![Four actual states of a 3 by 3 maze: the root moves from I to F without changing walls, then to E and B while opening and closing passages](docs/images/origin-shift-walkthrough.svg)

- **Panel 0 — initial tree:** the stack-based traversal has connected all nine
  cells with eight passages. The bottom-right cell **I** is the root and has no
  parent. Every blue arrow points from a cell to its parent; following the
  arrows eventually reaches I.
- **Panel 1 — I → F:** F already points to I. Set I's parent to F, then set F's
  parent to `None`. The arrow reverses and F becomes the root, but the same
  passage stays open. **A root move does not always change a wall.**
- **Panel 2 — F → E:** E previously points to H. Set F's parent to E, then clear
  E's parent. **Remove the F–E wall** to open that passage, and **add the E–H
  wall** to close the previous connection. E is the new root.
- **Panel 3 — E → B:** B previously points to A. Open E–B and close B–A by
  updating E's parent to B and clearing B's parent. B becomes the root.

Yellow marks the root. Blue arrows are **parent pointers**, not the shortest
solution path. Green dashed segments mark walls removed by that step; red solid
segments mark walls added. The letter labels are only for this illustration;
actual parent-map keys are `(x, y)` tuples.

Every panel remains connected with **9 cells, 8 passages, and no cycles**.
The 3×3 maze is too small for the "42" pattern, so no cells are blocked here.
This walkthrough stops after three root moves; normal generation performs
`width * height * 10` moves, which is 90 for a 3×3 maze.

#### How these pictures relate to the code

1. `_build_initial_tree()` starts with only I on its stack. It pops a current
   cell, checks neighbours in North, East, South, West order, and assigns each
   newly discovered neighbour a parent before pushing it. A cell already in
   `parent` is not added again. The last cell pushed is explored next.
2. `_shift_origin()` chooses a random orthogonal neighbour of the current root
   from cells in the parent map. The shared wall does **not** have to be open
   already, as the move from F to E demonstrates.
3. It sets `parent[old_root] = new_root` and `parent[new_root] = None`, then
   returns the new root. The pictures show the walls implied by those parent
   connections; the method itself changes the dictionary, not `maze.walls`.
4. `generate()` repeats the shift and reports the current tree through `on_step`
   when a callback is provided. After shifting, `_carve_tree()` opens the
   remaining parent-child connections in a fresh wall grid.
5. Perfect mode returns that tree. Non-perfect mode adds extra passages and
   validates the result, retrying up to 100 attempts when necessary. Extra loop
   openings are not individually reported by the current callback.

#### Initial tree at the configured maze size

![Initial 20 by 15 spanning tree before origin shifting, with regular branching corridors, blocked 42 cells, and its root at the bottom-right](docs/images/initial-spanning-tree.png)

This is the initial tree produced by `_build_initial_tree()` using the 20×15
configuration, before any origin shifts. It has 282 walkable cells and 281
passages, so it is already connected and has no cycles. Green marks the entry;
the red bottom-right cell at `(19, 14)` is both the configured exit and the
initial root. The solution overlay is hidden to make the tree easier to inspect.
Its regular branching shape comes from the fixed neighbour order and stack
behaviour, not from randomness; the seed has not been used at this stage.

#### Why we chose origin shifting

- **The maze is always valid.** Every root move keeps a spanning tree, so at any
  moment all walkable cells are connected with no cycles. This is exactly the
  perfect-maze property the subject asks for.
- **The parent map is easy to inspect.** The whole state is one dictionary,
  which makes the tree invariant simple to check and to debug.
- **It suits animation.** Each step changes only a couple of parent pointers,
  so root movements can be visualized without recursive calls.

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
    classDef default fill:#1e293b,color:#f8fafc,stroke:#94a3b8
    classDef success fill:#14532d,color:#f0fdf4,stroke:#4ade80
    class F success
    linkStyle default stroke:#94a3b8
```

### Non-perfect mode and solving

Both algorithms initially produce a tree. For non-perfect mode, additional
passages are opened to create cycles and reduce dead ends. Openings that create
an open 3x3 area are rolled back; the result is validated and generation retries
when needed. The generator's own check allows up to two dead ends; in practice
the remaining ones sit against the "42" pattern.

### Checking output with `maze_analyzer.py`

The analysis script provided with the subject checks wall coherence and the
generation mode of an output file:

```sh
python3 maze_analyzer.py maze.txt
python3 maze_analyzer.py maze.txt --max-dead-ends 0   # no-dead-end bonus check
```

`PERFECT=True` outputs are reported as `PERFECT maze`. Default (`PERFECT=False`)
outputs are reported as `Pac-Man-USABLE` with `0 real` dead ends, so they also
pass the `--max-dead-ends 0` bonus check. This was verified on the default
configuration and on 300 generated mazes covering five sizes, both algorithms,
both modes, and 15 seeds each.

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
make build
```

This creates a fresh virtual environment in `.test`, installs the `build` tool,
writes `mazegen-1.0.0-py3-none-any.whl` to `dist/`, and installs it into `.test`.
To build by hand instead, writing the wheel straight to the repository root:

```sh
python3 -m venv .build-env
.build-env/bin/python -m pip install build
.build-env/bin/python -m build --wheel --outdir .
```

The committed `mazegen-1.0.0-py3-none-any.whl` at the repository root is the
submitted package. Install the wheel in a separate environment with:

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
| `jifoo` | Maze model, generation algorithms and progress reporting, topology validation, and reusable-package preparation. |
| `zetan` | Configuration parsing, BFS solver, MiniLibX rendering and animation, and keyboard interactions. |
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
- MiniLibX documentation shipped inside the bundled
  `mlx-2.2-py3-none-any.whl` (installed under `mlx/docs`).
- [Python Packaging User Guide](https://packaging.python.org/en/latest/tutorials/packaging-projects/)
  for distribution metadata, wheel building, and installation.

### AI use

AI assistance was used to explain wall-bit operations and algorithms, review
validation and callback behaviour, investigate integration and typing problems,
and connect parsing/generation/solving/export.

All AI suggestions were reviewed, tested, and understood by the team before
being kept.

## License

The project-owned code is provided under the MIT license in [LICENSE.md](LICENSE.md).
Bundled third-party components, including MiniLibX, retain their own licenses.
