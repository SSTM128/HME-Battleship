"""Local console interface. Screen clearing is a courtesy on a shared terminal."""

import os
import sys

from .board import Board, Cell, FLEET, ROWS, SIZE, Ship, TOTAL, occupied_cells, random_fleet
from .crypto import protect
from .game import Game


def clear():
    if sys.stdout.isatty():
        if os.name == "nt":
            os.system("cls")
        else:
            print("\033[2J\033[3J\033[H", end="", flush=True)


def ask(prompt: str) -> str:
    answer = input(prompt).strip().upper()
    if answer in ("Q", "QUIT"):
        raise EOFError
    return answer


def grid(marks: dict[Cell, str]) -> list[str]:
    lines = ["   " + "".join(f"{i:3}" for i in range(1, SIZE + 1))]
    for r, row in enumerate(ROWS):
        lines.append(f" {row} " + "".join(f"{marks.get(Cell(r, c), '.'):>3}" for c in range(SIZE)))
    return lines


def setup(player: int) -> Board:
    ask(f"Player {player}, take the keyboard. Other player, look away. Press Enter when ready. ")
    ships = []
    message = ""
    while True:
        clear()
        print(f"PLAYER {player}   /   PRIVATE SETUP     S = ship")
        if sys.stdout.isatty():
            print(*grid({cell: "S" for cell in occupied_cells(ships)}), sep="\n")
        else:
            print(f"{len(ships)} ships placed. Private grid hidden outside a terminal.")
        print("Random replaces the fleet. Undo removes the last ship. Q quits.")
        if message:
            print(message)
        ready = len(ships) == len(FLEET)
        prompt = ("Ready / Random / Undo > " if ready else
                  f"Length {FLEET[len(ships)]} | Enter both ends (e.g. A1 A{FLEET[len(ships)]}) / Random / Undo > ")
        command = ask(prompt)
        message = ""
        if command == "RANDOM":
            ships = random_fleet()
        elif command == "UNDO":
            if ships:
                ships.pop()
            else:
                message = "No ships to undo."
        elif ready:
            if command == "READY":
                clear()
                return Board(ships)
            message = "Type Ready to confirm your fleet."
        else:
            parts = command.split()
            if len(parts) != 2:
                message = "Enter two coordinates separated by a space."
                continue
            try:
                ship = Ship(Cell.parse(parts[0]), Cell.parse(parts[1]))
                if len(ship.cells()) != FLEET[len(ships)]:
                    raise ValueError(f"Place a ship of length {FLEET[len(ships)]}.")
                occupied_cells(ships + [ship])
                ships.append(ship)
            except ValueError as error:
                message = str(error)


def show_shots(game: Game):
    panels = []
    for player in (1, 2):
        shots = game.history(player)
        hits = game.hits(player)
        title = f"P{player} shots   {hits}/{TOTAL} hits   {len(shots) - hits} misses"
        panels.append([title] + grid({c: "X" if hit else "o" for c, hit in shots.items()}))
    print("X = HIT    o = MISS    . = untried\n")
    for left, right in zip(*panels):
        print(f"{left:36}  {right}")


def play(game: Game):
    clear()
    print("Both players can watch now. Take turns at the keyboard.")
    show_shots(game)
    while game.winner is None:
        player = game.turn
        guess = ask(f"Player {player}, fire at A1 to J10 (Q quits) > ")
        try:
            hit = game.fire(guess)
        except ValueError as error:
            print(error)
            continue
        clear()
        print(f"Player {player} fired at {guess}   {'HIT' if hit else 'MISS'}")
        show_shots(game)
    print(f"Player {game.winner} wins! All {TOTAL} occupied cells hit.")


def main():
    print("BATTLESHIP  |  Two players  |  Local Paillier simulation")
    print("All roles share one process without security isolation.")
    print("Use a private terminal. Scrollback may retain fleet layouts. Q quits.")
    try:
        while True:
            targets = []
            for player in (1, 2):
                board = setup(player)
                print("Generating a key pair and encrypting the fleet...")
                targets.append(protect(board))
                del board
            play(Game(*targets))
            if ask("Play again? [y/N] ") not in ("Y", "YES"):
                break
    except (EOFError, KeyboardInterrupt):
        clear()
        print("Game exited.")
