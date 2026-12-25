"""Fleet placement and plaintext shot evaluation."""

from dataclasses import dataclass
from secrets import choice
import re

ROWS = "ABCDEFGHIJ"
SIZE = len(ROWS)
FLEET = (5, 4, 3, 2, 2)
TOTAL = sum(FLEET)


@dataclass(frozen=True)
class Cell:
    row: int
    col: int

    def __post_init__(self):
        if any(type(i) is not int or not 0 <= i < SIZE for i in (self.row, self.col)):
            raise ValueError("Coordinate outside A1 to J10.")

    @classmethod
    def parse(cls, text: str) -> "Cell":
        label = text.strip().upper()
        if not re.fullmatch(r"[A-J](10|[1-9])", label):
            raise ValueError("Use a coordinate from A1 to J10.")
        return cls(ROWS.index(label[0]), int(label[1:]) - 1)

    def __str__(self):
        return f"{ROWS[self.row]}{self.col + 1}"


@dataclass(frozen=True)
class Ship:
    start: Cell
    end: Cell

    def cells(self) -> frozenset[Cell]:
        r, s = sorted((self.start.row, self.end.row))
        c, d = sorted((self.start.col, self.end.col))
        if r != s and c != d:
            raise ValueError("Ships must be horizontal or vertical.")
        return frozenset(Cell(i, j) for i in range(r, s + 1) for j in range(c, d + 1))


def occupied_cells(ships: list[Ship]) -> frozenset[Cell]:
    """Validate even a partial fleet, allowing ships in any order."""
    remaining = list(FLEET)
    occupied = set()
    for ship in ships:
        cells = ship.cells()
        if len(cells) not in remaining:
            raise ValueError(f"Remaining ship lengths are {remaining}.")
        if occupied.intersection(cells):
            raise ValueError("Ships cannot overlap.")
        remaining.remove(len(cells))
        occupied.update(cells)
    return frozenset(occupied)


class Board:
    def __init__(self, ships: list[Ship]):
        self._occupied = occupied_cells(ships)
        if len(ships) != len(FLEET):
            raise ValueError("Place all five ships before playing.")

    def is_hit(self, target: Cell) -> bool:
        return target in self._occupied


def random_fleet() -> list[Ship]:
    ships = []
    occupied = set()
    for length in FLEET:
        options = []
        for dr, dc in ((0, 1), (1, 0)):
            h, w = dr * (length - 1), dc * (length - 1)
            for r in range(SIZE - h):
                for c in range(SIZE - w):
                    ship = Ship(Cell(r, c), Cell(r + h, c + w))
                    if occupied.isdisjoint(ship.cells()):
                        options.append(ship)
        selected = choice(options)
        ships.append(selected)
        occupied.update(selected.cells())
    return ships
