import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

from battleship.board import Board, Cell, Ship, occupied_cells, random_fleet
from battleship.cli import main
from battleship.game import Game


PLACEMENTS = ["A1 A5", "B4 B1", "C1 E1", "J10 I10", "C2 D2"]
HITS = "A1 A2 A3 A4 A5 B1 B2 B3 B4 C1 D1 E1 I10 J10 C2 D2".split()


def fleet():
    return [Ship(*map(Cell.parse, pair.split())) for pair in PLACEMENTS]


class BoardTests(unittest.TestCase):
    def test_touching_ships_and_reversed_endpoints(self):
        board = Board(fleet())
        for row in "ABCDEFGHIJ":
            for col in range(1, 11):
                label = f"{row}{col}"
                self.assertEqual(board.is_hit(Cell.parse(label)), label in HITS)

    def test_invalid_fleets(self):
        ships = fleet()
        for invalid in (ships[:-1], ships + [ships[0]], ships[:4] + [ships[2]],
                        ships[:4] + [Ship(Cell.parse("A5"), Cell.parse("A6"))],
                        ships[:4] + [Ship(Cell.parse("E5"), Cell.parse("F6"))],
                        ships[:4] + [Ship(Cell.parse("E5"), Cell.parse("E5"))]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                Board(invalid)

    def test_bounds(self):
        for row, col in ((-1, 0), (10, 0), (0, -1), (0, 10)):
            with self.assertRaises(ValueError):
                Cell(row, col)

    def test_random_fleets(self):
        for _ in range(10):
            ships = random_fleet()
            Board(ships)
            self.assertEqual(len(occupied_cells(ships)), 16)


class GameTests(unittest.TestCase):
    def test_opponent_selection_and_invalid_turns(self):
        first = Mock()
        second = Mock()
        first.is_hit.return_value = False
        second.is_hit.return_value = True
        game = Game(first, second)
        self.assertTrue(game.fire("a1"))
        self.assertEqual(game.turn, 2)
        self.assertFalse(game.fire("A1"))
        for bad in (" A1 ", "J11", "K1", "A0", "-1", "", "A01", "1A"):
            with self.assertRaises(ValueError):
                game.fire(bad)
            self.assertEqual(game.turn, 1)
        second.is_hit.assert_called_once_with(Cell(0, 0))
        first.is_hit.assert_called_once_with(Cell(0, 0))
        self.assertEqual(game.history(1), {Cell(0, 0): True})
        self.assertEqual(game.history(2), {Cell(0, 0): False})

    def test_second_player_wins_after_sixteen_hits(self):
        game = Game(Board(fleet()), Board(fleet()))
        for guess in HITS:
            game.fire("H10" if guess == "A1" else guess)
            self.assertIsNone(game.winner)
            game.fire(guess)
        self.assertEqual(game.winner, 2)
        self.assertEqual(game.hits(1), 15)
        with self.assertRaises(RuntimeError):
            game.fire("G1")

    @patch("battleship.crypto.KEY_BITS", 512)  # Fast test keys only.
    @patch("battleship.cli.clear")
    def test_console_game(self, clear):
        commands = ["", "RANDOM", "UNDO", "RANDOM", "READY", "", "A1 B2", *PLACEMENTS, "READY"]
        for i, guess in enumerate(HITS):
            commands.append(guess)
            if i < 15:
                commands.append(f"{'FG'[i // 10]}{i % 10 + 1}")
        output = io.StringIO()
        with patch("builtins.input", side_effect=commands + ["N"]), redirect_stdout(output):
            main()
        transcript = output.getvalue()
        self.assertIn("horizontal or vertical", transcript)
        public = transcript.split("Both players can watch now.")[1]
        self.assertNotIn(" S ", public)
        self.assertIn("Player 2 fired at F1", public)
        self.assertIn("Player 1 wins!", public)
