from pydantic import (
    BaseModel,
    Field,
    field_validator,
    model_validator
)
import random
import typing


class MazeValidation(BaseModel):
    WIDTH: int
    HEIGHT: int
    ENTRY: tuple[int, int]
    EXIT: tuple[int, int]
    OUTPUT_FILE: str
    PERFECT: bool = False
    SEED: int = Field(default=None, validate_default=True)
    # ANIMATION: select which generator's steps the MLX viewer will replay.
    ALGORITHM: typing.Literal["origin_shift", "dfs"] = "origin_shift"
    """Validates and normalizes maze configuration fields using Pydantic.

    Attributes:
        WIDTH: Maze width in cells.
        HEIGHT: Maze height in cells.
        ENTRY: Entry ``(x, y)`` cell coordinate inside the maze.
        EXIT: Exit ``(x, y)`` cell coordinate inside the maze.
        OUTPUT_FILE: Destination file path for the generated maze output.
        PERFECT: Whether the generated maze must have a single unique path.
        SEED: Optional random seed for reproducible maze generation.
        ALGORITHM: Maze generation algorithm name, either ``"origin_shift"`` or
            ``"dfs"``.
    """
    @field_validator('SEED', mode='before')
    @classmethod
    def parse_seed(cls, value: typing.Any) -> int | typing.Any:
        """
        Assigns a random seed if the configuration value is empty or None.
        """
        if (value is None or
                (isinstance(value, str) and not value.strip())):
            return random.randint(0, 2**31 - 1)
        return value

    @field_validator('ALGORITHM', mode='before')
    @classmethod
    def parse_algo(cls, value: typing.Any) -> str | typing.Any:
        """
        Falls back to origin shift algorithm if the configuration
        value is empty or None and normalizes casing/whitespace.
        """
        if (value is None or
                isinstance(value, str) and not value.strip()):
            return "origin_shift"
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator('ENTRY', 'EXIT', mode='before')
    @classmethod
    def parse_coordinates(cls,
                          value: typing.Any
                          ) -> tuple[int, int] | typing.Any:
        """Parses comma-separated coordinate strings into integer tuples.

        Args:
            value: Raw coordinate input from configuration parsing.

        Returns:
            An ``(x, y)`` integer tuple if ``value`` is a
            comma-separated string, or ``value`` unchanged
            for further validation.
        """
        if isinstance(value, str) and ',' in value:
            x, y = value.split(',')
            return (int(x.strip()), int(y.strip()))
        return value

    @model_validator(mode='after')
    def validate_maze(self) -> 'MazeValidation':
        """Validates dimension bounds and mazae positions after field parsing.

        Returns:
            The validated ``MazeValidation`` instance.

        Raises:
            ValueError: If dimensions are non-positive,
                entry or exit coordinates fall outside grid bounds,
                or entry and exit share the same cell.
        """
        if self.WIDTH <= 0 or self.HEIGHT <= 0:
            raise ValueError(
                "Maze dimensions must be positive"
            )
        if not (0 <= self.ENTRY[0] < self.WIDTH and
                0 <= self.ENTRY[1] < self.HEIGHT):
            raise ValueError(
                f"ENTRY coordinates {self.ENTRY} are out of bounds"
            )
        if not (0 <= self.EXIT[0] < self.WIDTH and
                0 <= self.EXIT[1] < self.HEIGHT):
            raise ValueError(
                f"Exit coordinates {self.EXIT} are out of bounds"
            )
        if self.ENTRY == self.EXIT:
            raise ValueError(
                "Entry and Exit have the same coordinates"
            )
        return self


def parse_config(filename: str) -> dict[str, typing.Any]:
    """Reads a key-value configuration file and returns validated settings.

    Args:
        filename: Path to the configuration file.

    Returns:
        Dictionary of validated maze configuration values.

    Raises:
        ValueError: If a non-empty,
            non-comment line lacks ``=`` or a key name,
            or if validation fails.
    """
    items: dict[str, typing.Any] = {}

    with open(filename, 'r') as file:
        for number, line in enumerate(file, start=1):
            if line.lstrip().startswith('#') or not line.lstrip():
                continue
            key, separator, value = line.partition('=')
            if not separator or not key.strip():
                raise ValueError(f"Line {number}: expected KEY=VALUE")
            items[key.strip().upper()] = value.strip()
    return MazeValidation(**items).model_dump()
