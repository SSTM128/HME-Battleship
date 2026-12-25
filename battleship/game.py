"""Turn management. Targets expose only hit or miss for a valid shot."""

from dataclasses import dataclass
from typing import Protocol

from .board import Cell, TOTAL


class Target(Protocol):
    def is_hit(self, target: Cell) -> bool: ...


@dataclass(frozen=True)
class ShotTrace:
    """Display-only excerpts. No full ciphertexts or key material."""

    through: str
    before: str
    reply: str
    key_bits: int


@dataclass(frozen=True)
class Shot:
    player: int
    cell: Cell
    hit: bool
    trace: ShotTrace | None = None

    @property
    def response_preview(self) -> str | None:
        return self.trace.reply if self.trace else None


class Game:
    def __init__(self, player_one: Target, player_two: Target):
        self._targets = {1: player_two, 2: player_one}
        self._shots: dict[int, dict[Cell, bool]] = {1: {}, 2: {}}
        self.turn = 1
        self.winner: int | None = None
        self.last_shot: Shot | None = None

    def history(self, player: int) -> dict[Cell, bool]:
        return self._shots[player].copy()

    def hits(self, player: int) -> int:
        return sum(self._shots[player].values())

    def fire(self, coordinate: str) -> bool:
        if self.winner is not None:
            raise RuntimeError("The game has ended.")
        cell = Cell.parse(coordinate)
        shots = self._shots[self.turn]
        if cell in shots:
            raise ValueError(f"You already fired at {cell}.")
        target = self._targets[self.turn]
        hit = target.is_hit(cell)
        trace = getattr(target, "trace", None)
        self.last_shot = Shot(self.turn, cell, hit, trace if isinstance(trace, ShotTrace) else None)
        shots[cell] = hit
        if self.hits(self.turn) == TOTAL:
            self.winner = self.turn
        else:
            self.turn = 3 - self.turn
        return hit
